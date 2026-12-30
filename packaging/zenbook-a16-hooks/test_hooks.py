#!/usr/bin/env python3
"""Fixture-only checks: no mounts, initramfs generation or real DSP startup."""
import hashlib
import importlib.util
import json
import os
import re
import runpy
from pathlib import Path
import subprocess
import tempfile
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
fixture = runpy.run_path(str(REPO / "scripts/board2_fixture.py"))
board2 = fixture["board2"]
spec = importlib.util.spec_from_file_location('artifacts', HERE / 'boot-artifacts.py')
artifacts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(artifacts)
verifier_spec = importlib.util.spec_from_file_location(
    'verify_boot', HERE / 'boot-verify.py')
verifier = importlib.util.module_from_spec(verifier_spec)
verifier_spec.loader.exec_module(verifier)


class BootHooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        prefix = patch.object(artifacts, 'boot_prefix', return_value='')
        prefix.start()
        self.addCleanup(prefix.stop)
        self.release = '7.3.0-ZenbookA16-test-a16pkg1+'
        self.kernel = self.put(f'boot/vmlinuz-{self.release}', b'kernel fixture')
        self.dtb = self.put(f'usr/lib/modules/{self.release}/dtb/qcom/{artifacts.DTB}', b'dtb fixture')
        self.put('usr/lib/zenbook-a16/verify-boot.py',
                 (HERE / 'boot-verify.py').read_bytes())
        self.metadata = self.put(f'usr/lib/modules/{self.release}/zenbook-a16-boot.json', b'')
        self.policy = {'package_family': 'zenbook-a16', 'source_tree': 'a' * 40, 'schema': 1, 'kernel_release': self.release, 'dsp_policy': 'pre-root-v1',
                       'kernel_sha256': hashlib.sha256(self.kernel.read_bytes()).hexdigest(),
                       'dtb_sha256': hashlib.sha256(self.dtb.read_bytes()).hexdigest(),
                       'cmdline': ['clk_ignore_unused', 'pd_ignore_unused', 'glymur_pci_skip=5']}
        self.metadata.write_text(json.dumps(self.policy))
        self.put('etc/kernel/cmdline', b'root=UUID=root-device ro glymur_pci_skip=4')
        self.put(f'boot/initrd.img-{self.release}', b'initramfs fixture')
        self.put(f'boot/initramfs-{self.release}.img', b'initramfs fixture')

    def put(self, name, data):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def bls(self):
        return self.put('boot/loader/entries/test.conf',
                        f'title Linux\nversion {self.release}\nlinux /vmlinuz-{self.release}\n'
                        f'initrd /initramfs-{self.release}.img\noptions root=UUID=root ro glymur_pci_skip=4\n'.encode())

    def test_bls_rewrite_drops_blank_lines_grub_would_stop_at(self):
        entry = self.put('boot/loader/entries/test.conf',
                         f'title Linux\nversion {self.release}\nlinux /vmlinuz-{self.release}\n'
                         f'initrd /initramfs-{self.release}.img\noptions root=UUID=root ro\n'
                         'grub_users $grub_users\ngrub_class fedora\n\n'.encode())
        artifacts.update_bls(self.root, self.release)
        self.assertNotIn('', entry.read_text().splitlines())

    def test_bls_exact_pair_idempotent_without_rescue_entry(self):
        entry = self.bls()
        artifacts.update_bls(self.root, self.release)
        first = entry.read_text()
        artifacts.update_bls(self.root, self.release)
        self.assertEqual(entry.read_text(), first)
        self.assertFalse(entry.with_name('test-a16-rescue.conf').exists())
        self.assertNotIn('zenbook.a16.dsp=off', first)
        self.assertIn(f'devicetree /dtbs/{self.release}/qcom/{artifacts.DTB}', first)
        self.assertIn('glymur_pci_skip=5', first)
        self.assertNotIn('glymur_pci_skip=4', first)
        self.assertEqual((self.root / f'boot/dtb-{self.release}').read_bytes(), self.dtb.read_bytes())

    def test_camera_build_removes_inherited_camera_blacklists_only(self):
        existing = ('root=UUID=root ro modprobe.blacklist=i2c_qcom_cci,other,qcom-camss,ov02c10 '
                    'module_blacklist=keep,ov02c10')
        self.assertIn('i2c_qcom_cci', artifacts.options(existing, self.policy))
        self.policy['camera_enabled'] = True
        normal = artifacts.options(existing, self.policy)
        self.assertIn('modprobe.blacklist=other', normal)
        self.assertIn('module_blacklist=keep', normal)
        for name in ('i2c_qcom_cci', 'qcom-camss', 'ov02c10'):
            self.assertNotIn(name, normal)
        clean = artifacts.options('root=UUID=root modprobe.blacklist=qcom_camss', self.policy)
        self.assertNotIn('modprobe.blacklist=', clean)

    def test_systemd_loader_copies_normalized_for_separate_and_shared_boot(self):
        for prefix in ('', '/boot'):
            with self.subTest(prefix=prefix):
                entry = self.put('boot/loader/entries/systemd.conf',
                    (f'title Kernel\nversion {self.release}\nlinux /machine-token/{self.release}/linux\n'
                     f'initrd /machine-token/{self.release}/initrd\noptions root=UUID=root ro\n').encode())
                with patch.object(artifacts, 'boot_prefix', return_value=prefix):
                    artifacts.update_bls(self.root, self.release)
                text = entry.read_text()
                self.assertIn(f'linux {prefix}/vmlinuz-{self.release}\n', text)
                self.assertIn(f'initrd {prefix}/initramfs-{self.release}.img\n', text)
                self.assertIn(f'devicetree {prefix}/dtbs/{self.release}/qcom/{artifacts.DTB}\n', text)
                self.assertNotIn('machine-token', text)

    def test_same_file_staging(self):
        artifacts.stage(self.root, self.release)
        self.dtb.unlink()
        artifacts.stage(self.root, self.release)

    def test_no_bls_entry_rejected(self):
        with self.assertRaisesRegex(ValueError, 'no generated BLS'):
            artifacts.update_bls(self.root, self.release)

    def test_similar_release_not_modified(self):
        entry = self.bls()
        entry.write_text(entry.read_text().replace(self.release, self.release + '-other'))
        with self.assertRaisesRegex(ValueError, 'no generated BLS'):
            artifacts.update_bls(self.root, self.release)
        self.assertNotIn('devicetree', entry.read_text())

    def test_missing_malformed_metadata_rejected_before_entry_mutation(self):
        entry = self.bls()
        original = entry.read_text()
        for bad in (None, '', '{}', '[]', '{'):
            with self.subTest(bad=bad):
                if bad is None:
                    self.metadata.unlink(missing_ok=True)
                else:
                    self.metadata.write_text(bad)
                with self.assertRaises((OSError, ValueError, AttributeError)):
                    artifacts.update_bls(self.root, self.release)
                self.assertEqual(entry.read_text(), original)

    def test_mismatched_identity_rejected(self):
        for field, bad in [('kernel_release', 'wrong'), ('kernel_sha256', '0'*64),
                           ('dtb_sha256', '0'*64), ('dsp_policy', '1'), ('cmdline', ['a', 'a']),
                           ('camera_enabled', 'true'), ('camera_enabled', 1)]:
            with self.subTest(field=field):
                self.metadata.write_text(json.dumps(self.policy | {field: bad}))
                with self.assertRaises(ValueError):
                    artifacts.stage(self.root, self.release)

    def test_unversioned_dtb_never_fallback(self):
        self.dtb.unlink()
        self.put(f'usr/share/zenbook-a16/dtb/{artifacts.DTB}', b'dtb fixture')
        with self.assertRaises(OSError):
            artifacts.stage(self.root, self.release)

    def test_grub_emits_linked_pair_without_rescue(self):
        artifacts.stage(self.root, self.release)
        with patch.object(artifacts.subprocess, 'check_output', side_effect=['boot-uuid', 'ext2', '/boot']):
            text = artifacts.grub_entries(self.root)
        self.assertTrue(text.startswith('insmod fdt\n'))
        self.assertEqual(text.count('menuentry '), 1)
        self.assertIn(f"--id 'zenbook-a16-{self.release}'", text)
        self.assertIn(f'linux /vmlinuz-{self.release} root=UUID=root-device ro', text)
        self.assertIn(f'devicetree /dtb-{self.release}', text)
        self.assertIn('search --no-floppy --fs-uuid --set=root boot-uuid', text)
        self.assertNotIn('a16.dsp=off', text)
        self.assertNotIn('arm64.nopauth', text)

    def test_generation_keeps_legacy_unmanifested_kernel_as_distro_fallback(self):
        old = '7.3.0-ZenbookA16-recorded+'
        (self.root / f'usr/lib/modules/{old}').mkdir(parents=True)
        kernel = self.put(f'boot/vmlinuz-{old}', b'working old kernel')
        old_entry = self.put('boot/loader/entries/old.conf', f'linux /vmlinuz-{old}\n'.encode())
        with patch.object(artifacts.subprocess, 'check_output', side_effect=['boot-uuid', 'ext2', '/boot']):
            output = artifacts.grub_entries(self.root)
        self.assertIn(self.release, output)
        self.assertNotIn(old, output)
        self.assertEqual(kernel.read_bytes(), b'working old kernel')
        self.assertEqual(old_entry.read_bytes(), f'linux /vmlinuz-{old}\n'.encode())
        with self.assertRaises(OSError):
            artifacts.managed(self.root, old)

    def test_missing_verifier_rejected(self):
        (self.root / 'usr/lib/zenbook-a16/verify-boot.py').unlink()
        with self.assertRaises(OSError):
            artifacts.stage(self.root, self.release)

    def test_shared_btrfs_boot_rejected(self):
        with patch.object(artifacts.subprocess, 'check_output', side_effect=['btrfs /@', '/']):
            with self.assertRaisesRegex(ValueError, 'separately mounted /boot'):
                artifacts.reject_shared_btrfs_boot()

    def test_check_and_install_sources(self):
        env = os.environ.copy()
        if sys.platform == 'darwin':
            # Only emulate GNU install's -D on this macOS development host.
            install = self.put('test-bin/install', (
                '#!' + sys.executable + '\nimport pathlib, shutil, sys\n'
                'dest = pathlib.Path(sys.argv[-1])\ndest.parent.mkdir(parents=True, exist_ok=True)\n'
                'shutil.copyfile(sys.argv[-2], dest)\ndest.chmod(int(sys.argv[1][-3:], 8))\n').encode())
            install.chmod(0o755)
            env['PATH'] = str(install.parent) + os.pathsep + env['PATH']
        for distro in ('fedora', 'ubuntu'):
            subprocess.run(['bash', str(HERE / 'install-hooks.sh'), '--root', str(self.root),
                            '--distro', distro, '--check'], check=True, capture_output=True)
            self.assertFalse((self.root / 'etc/grub.d').exists())
            subprocess.run(['bash', str(HERE / 'install-hooks.sh'), '--root', str(self.root),
                            '--distro', distro], check=True, capture_output=True, env=env)
            self.assertEqual((self.root / 'usr/lib/zenbook-a16/dsp-policy.sh').read_text(),
                             (HERE / 'dsp-policy.sh').read_text())
            self.assertFalse((self.root / 'usr/share/omarchy-a16').exists())
            self.assertFalse((self.root / 'usr/share/alsa/ucm2/Qualcomm/omarchy-a16').exists())
            self.assertTrue((self.root / 'usr/share/alsa/ucm2/Qualcomm/zenbook-a16/HiFi.conf').is_file())
            self.assertFalse((self.root / 'usr/share/alsa/ucm2/Qualcomm/glymur/HiFi.conf').exists())
            self.assertFalse((self.root / 'usr/share/alsa/ucm2/Qualcomm/glymur/glymur.conf').exists())
            self.assertIn('/Qualcomm/zenbook-a16/HiFi.conf',
                          (self.root / 'usr/share/alsa/ucm2/conf.d/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA.conf').read_text())
            for _, source in verifier.initramfs_policy_files(
                    self.root, {'fedora': 'lsinitrd', 'ubuntu': 'unmkinitramfs'}[distro]):
                self.assertTrue(source.is_file(), source)

    def test_speaker_tuning_takes_every_sink_channel(self):
        conf = (HERE.parents[1] / 'tweaks/etc/pipewire/pipewire.conf.d/60-zenbook-a16-speakers.conf').read_text()
        self.assertEqual(re.findall(r'audio\.position\s*= \[ (.+) \]', conf), ['FL FR RL RR'] * 2)

    def test_ubuntu_initramfs_tool(self):
        self.put('usr/bin/lsinitrd', b'')
        self.put('usr/bin/unmkinitramfs', b'')
        self.put('usr/sbin/update-initramfs', b'# Taken from initramfs-tools and adapted for dracut\n')
        self.assertEqual(verifier.ubuntu_initramfs_tool(self.root), 'lsinitrd')
        self.put('usr/sbin/update-initramfs', b'mkinitramfs\n')
        self.assertEqual(verifier.ubuntu_initramfs_tool(self.root), 'unmkinitramfs')

    def test_arch_rejected_without_writes(self):
        result = subprocess.run(['bash', str(HERE / 'install-hooks.sh'), '--root', str(self.root),
                                 '--distro', 'arch'], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Omarchy', result.stderr)
        self.assertFalse((self.root / 'etc/mkinitcpio.conf.d').exists())

    def test_two_managed_versions_keep_old_boot_artifacts_and_loader_default(self):
        self.bls()
        artifacts.update_bls(self.root, self.release)
        loader = self.put('boot/loader/loader.conf', b'default test.conf\n')
        old = {path: path.read_bytes() for path in (self.root / 'boot').rglob('*') if path.is_file()}
        new = self.release.replace('a16pkg1', 'a16pkg2')
        self.put(f'boot/vmlinuz-{new}', self.kernel.read_bytes())
        self.put(f'boot/initrd.img-{new}', b'new initramfs')
        self.put(f'boot/initramfs-{new}.img', b'new initramfs')
        self.put(f'usr/lib/modules/{new}/dtb/qcom/{artifacts.DTB}', self.dtb.read_bytes())
        self.put(f'usr/lib/modules/{new}/zenbook-a16-boot.json', json.dumps(self.policy | {'kernel_release': new}).encode())
        self.put('boot/loader/entries/new.conf',
                 f'title New\nversion {new}\nlinux /vmlinuz-{new}\noptions root=UUID=root ro\n'.encode())
        artifacts.update_bls(self.root, new)
        for path, content in old.items():
            self.assertEqual(path.read_bytes(), content)
        self.assertEqual(loader.read_bytes(), b'default test.conf\n')
        self.assertTrue((self.root / f'boot/dtb-{new}').is_file())
        with patch.object(artifacts.subprocess, 'check_output', side_effect=['boot-uuid', 'ext2', '/boot']):
            entries = artifacts.grub_entries(self.root)
        self.assertEqual(entries.count('menuentry '), 2)
        self.assertIn(f"--id 'zenbook-a16-{self.release}'", entries)
        self.assertIn(f"--id 'zenbook-a16-{new}'", entries)


class InitramfsModules(unittest.TestCase):
    def test_dracut_core_required_platform_optional_and_hostonly_scoped(self):
        source = HERE / 'fedora/90zenbook-a16/module-setup.sh'
        script = r'''
source "$1"
a16_managed_kernel() { return 0; }
hostonly=yes
instmods() {
    [[ -z $hostonly ]] || exit 81
    if [[ $1 == -c ]]; then
        [[ " $* " == *' qrtr_smd '* ]] || exit 82
        for module in pinctrl_sm8650_lpass_lpi q6prm_clocks q6apm_dai q6apm_lpass_dais; do
            [[ " $* " == *" $module "* ]] || exit 92
        done
        [[ " $* " != *' phy_qcom_qmp_pcie_multiphy '* ]] || exit 83
        [[ ${missing_core:-0} == 0 ]] || return 1
    else
        [[ " $* " == *' lpasscc_glymur '* ]] || exit 87
        [[ " $* " == *' snd_soc_wcd9378_sdw '* ]] || exit 88
        [[ " $* " == *' rtc_qcom_glink '* ]] || exit 89
        [[ " $* " == *' pwrseq_pcie_m2 '* ]] || exit 90
        [[ " $* " == *' tpm_qcom '* ]] || exit 91
        [[ " $* " == *' tpm_qcom_qsee '* ]] || exit 93
    fi
}
installkernel || exit 84
[[ $hostonly == yes ]] || exit 85
missing_core=1
if installkernel; then exit 86; fi
'''
        subprocess.run(['bash', '-c', script, 'test', str(source)], check=True, capture_output=True)

    def test_ubuntu_audio_closure_and_missing_service_failure(self):
        text = (HERE / 'ubuntu/initramfs-hook-zenbook-a16').read_text()
        modules = text[text.index('# 2. Add early Qualcomm DSP'):]
        with tempfile.TemporaryDirectory() as directory:
            log = Path(directory) / 'modules'
            script = ("set -e\nversion=fixture\n"
                      'modinfo() { [[ $3 != "${missing:-}" ]]; }\n'
                      'manual_add_modules() { echo "$1" >> "$log"; }\n' + modules)
            env = dict(os.environ, log=str(log))
            subprocess.run(['bash', '-c', script], check=True, capture_output=True, env=env)
            installed = log.read_text().splitlines()
            for module in ('pinctrl_sm8650_lpass_lpi', 'q6prm_clocks', 'q6apm_dai', 'q6apm_lpass_dais'):
                self.assertIn(module, installed)
                result = subprocess.run(['bash', '-c', script], capture_output=True,
                                        env=dict(env, missing=module))
                self.assertNotEqual(result.returncode, 0, module)

    def test_activate_hardware_model_gate_and_qcom_tpm_bridge(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for rel in ('usr/share/zenbook-a16/51-glymur-ucm.conf',
                        'usr/share/zenbook-a16/60-zenbook-a16-speakers.conf',
                        'usr/share/zenbook-a16/battery-baseline.conf',
                        'usr/share/zenbook-a16/glymur-s2idle.conf',
                        'usr/share/zenbook-a16/libcamera/ipa/simple/ov02c10.yaml',
                        'usr/share/zenbook-a16/libcamera/ipa/simple/hm1092.yaml',
                        'usr/share/zenbook-a16/99-glymur-leds.rules',
                        'usr/share/zenbook-a16/90-asus-zenbook-a16-power.rules',
                        'usr/share/zenbook-a16/zenbook-a16-sleep'):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text('# staged config\n')
            compat = root / 'compatible'
            compat.write_bytes(b'qcom,glymur\0')
            # 1. Unrelated Glymur board is untouched without --force
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat)], check=True)
            self.assertFalse((root / 'etc/wireplumber/wireplumber.conf.d/51-glymur-ucm.conf').exists())
            self.assertFalse((root / 'etc/pipewire/pipewire.conf.d/60-zenbook-a16-speakers.conf').exists())
            self.assertFalse((root / 'etc/libcamera/ipa/simple/ov02c10.yaml').exists())
            self.assertFalse((root / 'etc/libcamera/ipa/simple/hm1092.yaml').exists())
            self.assertFalse((root / 'etc/udev/rules.d/99-glymur-leds.rules').exists())
            self.assertFalse((root / 'etc/udev/rules.d/90-asus-zenbook-a16-power.rules').exists())
            self.assertFalse((root / 'usr/lib/systemd/system-sleep/zenbook-a16-sleep').exists())
            self.assertFalse((root / 'etc/systemd/system/dev-tpm0.device').exists())

            # 2. A16 board without CONFIG_TCG_QCOM links configs and masks bare-metal TPM
            compat.write_bytes(b'asus,zenbook-a16-ux3607oa\0qcom,glymur\0')
            cfg = root / 'boot/config-7.3-a16pkg1+'
            cfg.parent.mkdir(parents=True, exist_ok=True)
            cfg.write_text('# CONFIG_TCG_QCOM is not set\n')
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat),
                            '--kernel-release', '7.3-a16pkg1+'], check=True)
            self.assertTrue((root / 'etc/wireplumber/wireplumber.conf.d/51-glymur-ucm.conf').is_symlink())
            self.assertTrue((root / 'etc/pipewire/pipewire.conf.d/60-zenbook-a16-speakers.conf').is_symlink())
            self.assertTrue((root / 'etc/libcamera/ipa/simple/ov02c10.yaml').is_symlink())
            self.assertTrue((root / 'etc/libcamera/ipa/simple/hm1092.yaml').is_symlink())
            self.assertTrue((root / 'etc/udev/rules.d/99-glymur-leds.rules').is_symlink())
            self.assertTrue((root / 'etc/udev/rules.d/90-asus-zenbook-a16-power.rules').is_symlink())
            self.assertTrue((root / 'usr/lib/systemd/system-sleep/zenbook-a16-sleep').is_symlink())
            self.assertEqual((root / 'etc/modules-load.d/zenbook-a16.conf').read_text(), 'scmi-cpufreq\n')
            self.assertEqual(os.readlink(root / 'etc/systemd/system/dev-tpm0.device'), '/dev/null')
            self.assertEqual(os.readlink(root / 'etc/systemd/system/dev-tpmrm0.device'), '/dev/null')

            # 3. Kernel with a Qualcomm fTPM driver unmasks TPM devices
            masks = [root / 'etc/systemd/system' / f'{name}.device' for name in ('dev-tpm0', 'dev-tpmrm0')]
            for option, masked in (('CONFIG_TCG_QCOM=m', False), ('# CONFIG_TCG_QCOM_TPM_QSEE is not set', True),
                                   ('CONFIG_TCG_QCOM_TPM_QSEE=m', False)):
                cfg.write_text(option + '\n')
                subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                                '--root', str(root), '--compatible-file', str(compat),
                                '--kernel-release', '7.3-a16pkg1+'], check=True)
                self.assertEqual([mask.is_symlink() for mask in masks], [masked] * 2, option)

    def test_activate_hardware_migrates_firmware_overrides_with_model_gate(self):
        a16_board = board2()
        stock_board = a16_board.replace(b'e14f', b'e15a')
        good_tplg = b'\0'.join(f'MultiMedia{n} {d}'.encode() for n, d in (
            (1, 'Playback'), (2, 'Capture'), (3, 'Playback'), (4, 'Playback'),
            (5, 'Playback'), (6, 'Capture'), (7, 'Playback')))
        xz = lambda b: subprocess.run(['xz', '-z', '-c'], input=b, capture_output=True, check=True).stdout
        zst = lambda b: subprocess.run(['zstd', '-q', '-c'], input=b, capture_output=True, check=True).stdout

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            compat = root / 'compatible'
            # 1. Non-A16 board does not touch firmware.
            compat.write_bytes(b'qcom,glymur\0')
            b2 = root / 'lib/firmware/ath12k/QCC2072/hw1.0/board-2.bin.xz'
            b2.parent.mkdir(parents=True)
            b2.write_bytes(xz(a16_board))
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat)], check=True)
            self.assertFalse((root / 'lib/firmware/updates').exists())

            # 2. A16 board with stock or BIOS-312-only variant board-2.bin.xz + CRD symlink does NOT poison updates/.
            compat.write_bytes(b'asus,zenbook-a16-ux3607oa\0qcom,glymur\0')
            variant_only = board2(fixture["NAME"] + b",variant=UX3407Q")
            b2.write_bytes(xz(variant_only))
            crd = root / 'lib/firmware/qcom/glymur/GLYMUR-CRD-tplg.bin.xz'
            crd.parent.mkdir(parents=True)
            crd.write_bytes(xz(b'crd'))
            tp = root / 'lib/firmware/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin.xz'
            tp.symlink_to(crd.name)
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat)], check=True)
            self.assertFalse((root / 'lib/firmware/updates').exists())
            b2.write_bytes(xz(stock_board))
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat)], check=True)
            self.assertFalse((root / 'lib/firmware/updates').exists())

            # 3. A16 board with valid .xz board-2.bin + topology migrates uncompressed, cleans siblings, is idempotent.
            b2.write_bytes(xz(a16_board))
            tp.unlink()
            tp.write_bytes(xz(good_tplg))
            stale = root / 'lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin.zst'
            stale.parent.mkdir(parents=True)
            stale.write_bytes(b'stale')
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat)], check=True)
            upd_b2 = root / 'lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin'
            upd_tp = root / 'lib/firmware/updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin'
            self.assertEqual(upd_b2.read_bytes(), a16_board)
            self.assertEqual(upd_tp.read_bytes(), good_tplg)
            self.assertFalse(stale.exists())
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat)], check=True)
            self.assertEqual(upd_b2.read_bytes(), a16_board)

            # 4. Shadowed compressed updates/board-2.bin.xz next to stock .zst in base is rescued.
            upd_b2.unlink()
            b2.unlink()
            (root / 'lib/firmware/ath12k/QCC2072/hw1.0/board-2.bin.zst').write_bytes(zst(stock_board))
            shadowed = root / 'lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin.xz'
            shadowed.write_bytes(xz(a16_board))
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat)], check=True)
            self.assertEqual(upd_b2.read_bytes(), a16_board)
            self.assertFalse(shadowed.exists())

            # 5. board.bin.xz fallback migrates when board-2.bin is stock; corrupt archive warns without failing %post.
            upd_b2.unlink()
            b1 = root / 'lib/firmware/ath12k/QCC2072/hw1.0/board.bin.xz'
            b1.write_bytes(b'corrupt xz data')
            res = subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                                  '--root', str(root), '--compatible-file', str(compat)],
                                 capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn('warning:', res.stderr)
            self.assertEqual(list((root / 'lib/firmware').rglob('.tmp.*')), [])
            b1.write_bytes(xz(b'a16-bdf-fallback'))
            subprocess.run(['bash', str(HERE / 'activate-hardware.sh'),
                            '--root', str(root), '--compatible-file', str(compat)], check=True)
            self.assertEqual((root / 'lib/firmware/updates/ath12k/QCC2072/hw1.0/board.bin').read_bytes(),
                             b'a16-bdf-fallback')

    def test_zenbook_a16_sleep_hook_pre_post_and_dmi_gate(self):
        hook = REPO / 'tweaks/usr/lib/systemd/system-sleep/zenbook-a16-sleep'
        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            sysfs = tmp / 'sys'
            run_dir = tmp / 'run'
            board = sysfs / 'class/dmi/id/board_name'
            board.parent.mkdir(parents=True)
            sdw0_ctrl = sysfs / 'bus/platform/devices/6c80000.soundwire/power/control'
            sdw0_stat = sysfs / 'bus/platform/devices/6c80000.soundwire/power/runtime_status'
            sdw1_ctrl = sysfs / 'bus/platform/devices/6ca0000.soundwire/power/control'
            sdw1_stat = sysfs / 'bus/platform/devices/6ca0000.soundwire/power/runtime_status'
            usb0_wake = sysfs / 'bus/platform/devices/a400000.usb/power/wakeup'
            usb1_wake = sysfs / 'bus/platform/devices/a600000.usb/power/wakeup'
            wifi_wake = sysfs / 'bus/pci/devices/0004:01:00.0/power/wakeup'
            for p, val in ((sdw0_ctrl, 'on\n'), (sdw0_stat, 'suspended\n'),
                           (sdw1_ctrl, 'auto\n'), (sdw1_stat, 'suspended\n'),
                           (usb0_wake, 'enabled\n'), (usb1_wake, 'disabled\n'),
                           (wifi_wake, 'enabled\n')):
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(val)
            rfkill_log = tmp / 'rfkill.log'
            fake_rfkill = tmp / 'rfkill'
            fake_rfkill.write_text(
                f'#!/bin/bash\n'
                f'if [[ $1 == -n ]]; then\n'
                f'  printf "0 bluetooth unblocked\\n1 bluetooth blocked\\n2 wlan unblocked\\n"\n'
                f'else\n'
                f'  printf "%s %s\\n" "$1" "$2" >>"{rfkill_log}"\n'
                f'fi\n'
            )
            fake_rfkill.chmod(0o755)
            env = os.environ | {
                'ZA16_SLEEP_SYSFS': str(sysfs),
                'ZA16_SLEEP_RUN_DIR': str(run_dir),
                'ZA16_SLEEP_RFKILL': str(fake_rfkill),
                'ZA16_SLEEP_SDW_WAIT_MS': '50',
                'ZA16_SLEEP_SDW_POLL_MS': '10',
                'ZA16_SLEEP_BT_SETTLE': '0',
            }
            # Non-A16 board is a no-op
            board.write_text('OTHER_BOARD\n')
            subprocess.run(['bash', str(hook), 'pre', 'suspend'], check=True, env=env)
            self.assertEqual(sdw0_ctrl.read_text().strip(), 'on')
            self.assertEqual(usb0_wake.read_text().strip(), 'enabled')
            self.assertEqual(wifi_wake.read_text().strip(), 'enabled')
            self.assertFalse(rfkill_log.exists())

            # UX3607OA pre/post saves and restores only modified state
            board.write_text('UX3607OA\n')
            subprocess.run(['bash', str(hook), 'pre', 'suspend'], check=True, env=env)
            self.assertEqual(sdw0_ctrl.read_text().strip(), 'auto')
            self.assertEqual(sdw1_ctrl.read_text().strip(), 'auto')
            self.assertEqual(usb0_wake.read_text().strip(), 'disabled')
            self.assertEqual(usb1_wake.read_text().strip(), 'disabled')
            self.assertEqual(wifi_wake.read_text().strip(), 'disabled')
            self.assertEqual(rfkill_log.read_text().splitlines(), ['block 0'])

            subprocess.run(['bash', str(hook), 'post', 'suspend'], check=True, env=env)
            self.assertEqual(sdw0_ctrl.read_text().strip(), 'on')
            self.assertEqual(sdw1_ctrl.read_text().strip(), 'auto')
            self.assertEqual(usb0_wake.read_text().strip(), 'enabled')
            self.assertEqual(usb1_wake.read_text().strip(), 'disabled')
            self.assertEqual(wifi_wake.read_text().strip(), 'disabled')
            self.assertEqual(rfkill_log.read_text().splitlines(), ['block 0', 'unblock 0'])


class DspAdapters(unittest.TestCase):
    def test_shared_policy_all_failure_paths(self):
        # The shared runtime's own fixtures cover ready/crashed/offline/rescue, exact board,
        # driver failure, settle ordering and /root, /sysroot, /new_root mount guards.
        subprocess.run(['bash', str(REPO / 'packaging/omarchy-a16-support/test.sh')], check=True,
                       capture_output=True, text=True)

    def test_adapter_runtime_uses_shared_readiness_rescue_and_board_gate(self):
        for name in ('fedora/90zenbook-a16/zenbook-a16-pre-udev.sh', 'ubuntu/init-premount-zenbook-a16'):
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                policy = (HERE / 'dsp-policy.sh').read_text()
                for old, new in (('/sys/firmware/devicetree/base/compatible', 'compatible'),
                                 ('/sys/class/remoteproc', 'remote'), ('/proc/mounts', 'mounts')):
                    policy = policy.replace(old, str(root / new))
                (root / 'policy').write_text(policy)
                for number, processor, state in ((0, 'adsp', 'running'), (1, 'cdsp', 'running'), (2, 'soccp', 'attached')):
                    remote = root / f'remote/remoteproc{number}'
                    remote.mkdir(parents=True)
                    (remote / 'name').write_text(processor)
                    (remote / 'state').write_text(state)
                adapter = (HERE / name).read_text().replace(
                    'if [ -r /lib/dracut-lib.sh ]; then . /lib/dracut-lib.sh; else . /usr/lib/dracut-lib.sh; fi', ':')
                adapter = adapter.replace('/usr/lib/zenbook-a16/dsp-policy.sh', str(root / 'policy'))
                adapter = adapter.replace('/proc/cmdline', str(root / 'cmdline'))
                adapter = '\n'.join(line for line in adapter.splitlines() if line != 'run_hook')
                for mode in ('ready', 'rescue', 'legacy-rescue', 'other-board', 'missing-board', 'module-failure', 'not-ready', 'settle-failure', 'root-mounted'):
                    with self.subTest(adapter=name, mode=mode):
                        (root / 'compatible').write_bytes(b'asus,zenbook-a16-ux3607oa\0qcom,glymur\0')
                        cmdline = ('zenbook.a16.dsp=off' if mode == 'rescue'
                                   else 'omarchy.a16.dsp=off' if mode == 'legacy-rescue' else '')
                        (root / 'cmdline').write_text(cmdline)
                        (root / 'mounts').write_text('/dev/sda /root ext4 rw 0 0\n' if mode == 'root-mounted' else '')
                        (root / 'remote/remoteproc1/state').write_text('offline' if mode == 'not-ready' else 'running')
                        if mode == 'other-board':
                            (root / 'compatible').write_bytes(b'qcom,glymur\0')
                        if mode == 'missing-board':
                            (root / 'compatible').unlink()
                        setup = """
info() { :; }; warn() { :; }; sleep() { :; }
getarg() { [ "$1" = "$DSP_ARG" ] && printf '%s' "$DSP_MODE"; }
"""
                        checks = """
modprobe() { echo "load:$*"; test "$MODE" != module-failure; }
udevadm() { echo settle; test "$MODE" != settle-failure; }
a16_emergency() { echo "emergency:$*"; exit 29; }
run_hook
echo finished
"""
                        dsp_arg = ('zenbook.a16.dsp' if mode == 'rescue'
                                   else 'omarchy.a16.dsp' if mode == 'legacy-rescue' else '')
                        dsp_mode = 'off' if mode in ('rescue', 'legacy-rescue') else ''
                        result = subprocess.run(['sh', '-c', setup + adapter + checks], text=True,
                                                capture_output=True, env=os.environ | {'MODE': mode, 'DSP_ARG': dsp_arg, 'DSP_MODE': dsp_mode})
                        if mode in ('module-failure', 'not-ready', 'settle-failure', 'root-mounted'):
                            self.assertEqual(result.returncode, 29)
                            self.assertNotIn('finished', result.stdout)
                            self.assertIn('emergency:', result.stdout)
                        else:
                            self.assertEqual(result.returncode, 0, result.stderr)
                            self.assertIn('finished', result.stdout)
                        if mode in ('rescue', 'legacy-rescue', 'other-board', 'missing-board', 'root-mounted'):
                            self.assertNotIn('load:', result.stdout)
                        if mode == 'ready':
                            self.assertIn('settle', result.stdout)

    def test_adapter_emergencies_never_resume_root_mount(self):
        for name in ('fedora/90zenbook-a16/zenbook-a16-pre-udev.sh', 'ubuntu/init-premount-zenbook-a16'):
            with self.subTest(adapter=name):
                text = (HERE / name).read_text()
                text = '\n'.join(line for line in text.splitlines()
                                 if not line.startswith('. ') and 'dracut-lib.sh' not in line and line != 'run_hook')
                text = text.replace('/bin/sh -i </dev/console >/dev/console 2>&1', 'true')
                script = 'warn() { :; }; info() { :; };\n' + text + '\na16_emergency test\nexit 93\n'
                with self.assertRaises(subprocess.TimeoutExpired):
                    subprocess.run(['sh', '-c', script], timeout=0.1, capture_output=True)


class DefaultPreservation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        guard = patch.object(artifacts, 'reject_shared_btrfs_boot')
        guard.start()
        self.addCleanup(guard.stop)
        self.put('boot/vmlinuz-old', 'old kernel')
        self.put('boot/initrd.img-old', 'old initramfs')
        self.put('boot/dtb-old', 'old dtb')
        self.put('etc/default/grub', 'GRUB_DEFAULT=0\n')
        self.old = "menuentry 'Old Linux' $menuentry_id_option 'old-id' {\n linux /boot/vmlinuz-old root=UUID=installed-root ro quiet $vt_handoff\n initrd /boot/initrd.img-old\n}\n"
        self.put('boot/grub/grub.cfg', self.old)

    def put(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return path

    def test_ubuntu_numeric_default_pinned_across_two_versions(self):
        old_files = {path: path.read_bytes() for path in (self.root / 'boot').glob('*') if path.is_file()}
        state = artifacts.preserve_default(self.root, 'ubuntu')
        snapshot = (self.root / 'var/lib/zenbook-a16/rollback.json').read_bytes()
        self.assertEqual(state['entry_id'], 'old-id')
        self.assertEqual((self.root / 'etc/default/grub').read_text(), 'GRUB_DEFAULT=0\n')
        self.assertEqual((self.root / 'etc/kernel/cmdline').read_text(), 'root=UUID=installed-root ro quiet\n')
        self.put('boot/vmlinuz-new', 'new kernel')
        self.put('boot/grub/grub.cfg', "menuentry 'New' --id 'new-id' {\n linux /boot/vmlinuz-new root=UUID=installed-root ro\n}\n" + self.old)
        artifacts.restore_default(self.root)
        artifacts.preserve_default(self.root, 'ubuntu')
        self.assertEqual(artifacts.grub_default(self.root), 'old-id')
        self.assertEqual((self.root / 'var/lib/zenbook-a16/rollback.json').read_bytes(), snapshot)
        for path, value in old_files.items():
            self.assertEqual(path.read_bytes(), value)

    def test_ubuntu_simple_id_pins_equivalent_versioned_entry(self):
        simple = self.old.replace('old-id', 'gnulinux-simple-bootuuid')
        versioned = self.old.replace('old-id', 'gnulinux-old-advanced-bootuuid')
        advanced = "submenu 'Advanced' --id 'gnulinux-advanced-bootuuid' {\n" + versioned + '}\n'
        self.put('boot/grub/grub.cfg', simple + advanced)
        state = artifacts.preserve_default(self.root, 'ubuntu')
        self.assertEqual(state['entry_id'], 'gnulinux-advanced-bootuuid>gnulinux-old-advanced-bootuuid')
        self.put('boot/vmlinuz-new', 'new kernel')
        self.put('boot/grub/grub.cfg', simple.replace('vmlinuz-old', 'vmlinuz-new') + advanced)
        artifacts.restore_default(self.root)
        self.assertEqual(artifacts.grub_default(self.root), state['entry_id'])

    def test_ubuntu_unversioned_simple_default_without_equivalent_refused(self):
        self.put('boot/grub/grub.cfg', self.old.replace('old-id', 'gnulinux-simple-bootuuid'))
        with self.assertRaisesRegex(ValueError, 'versioned Advanced'):
            artifacts.preserve_default(self.root, 'ubuntu')
        self.assertFalse((self.root / 'var/lib/zenbook-a16/rollback.json').exists())

    def test_later_grub_override_refused_before_snapshot(self):
        self.put('etc/default/grub.d/zz-override.cfg', 'GRUB_DEFAULT=0\n')
        with self.assertRaisesRegex(ValueError, r'later GRUB drop-in.*zz-override\.cfg.*\'0\''):
            artifacts.preserve_default(self.root, 'ubuntu')
        self.assertFalse((self.root / 'var/lib/zenbook-a16/rollback.json').exists())
        self.assertFalse((self.root / 'etc/default/grub.d/99-zenbook-a16-default.cfg').exists())

    def test_unresolvable_grub_default_names_its_file(self):
        self.put('etc/default/grub.d/zz-override.cfg', 'GRUB_DEFAULT=33\n')
        with self.assertRaisesRegex(ValueError, r'existing GRUB default: 33 \(from /etc/default/grub\.d/zz-override\.cfg\)'):
            artifacts.preserve_default(self.root, 'ubuntu')

    def test_ubuntu_policy_mismatch_names_source_and_explains_mode(self):
        artifacts.preserve_default(self.root, 'ubuntu')
        self.put('etc/default/grub.d/zz-override.cfg', 'GRUB_DEFAULT=saved\n')
        for fn in (lambda: artifacts.preserve_default(self.root, 'ubuntu'),
                   lambda: artifacts.restore_default(self.root)):
            with self.assertRaises(ValueError) as ctx:
                fn()
            msg = str(ctx.exception)
            self.assertIn('/etc/default/grub.d/zz-override.cfg', msg)
            self.assertIn('/var/lib/zenbook-a16/rollback.json', msg)
            self.assertIn('/etc/default/grub.d/99-zenbook-a16-default.cfg', msg)
            self.assertIn("'saved'", msg)
            self.assertIn("'old-id'", msg)
            self.assertIn('mode "saved"', msg)
            self.assertIn('mode "id"', msg)

    def test_ubuntu_policy_mismatch_recovery_adopts_new_default(self):
        self.put('boot/vmlinuz-alt', 'alt kernel')
        alt = "menuentry 'Alt Linux' --id 'alt-id' {\n linux /boot/vmlinuz-alt root=UUID=installed-root ro\n}\n"
        self.put('boot/grub/grub.cfg', self.old + alt)
        artifacts.preserve_default(self.root, 'ubuntu')
        (self.root / 'etc/default/grub.d/99-zenbook-a16-default.cfg').unlink()
        self.put('etc/default/grub', 'GRUB_DEFAULT=1\n')
        with self.assertRaises(ValueError) as ctx:
            artifacts.preserve_default(self.root, 'ubuntu')
        self.assertIn('/var/lib/zenbook-a16/rollback.json', str(ctx.exception))
        self.assertIn('/etc/default/grub', str(ctx.exception))
        (self.root / 'var/lib/zenbook-a16/rollback.json').unlink()
        state = artifacts.preserve_default(self.root, 'ubuntu')
        self.assertEqual(state['entry_id'], 'alt-id')
        self.assertEqual(artifacts.grub_default(self.root), 'alt-id')

    def test_rollback_rejects_unversioned_simple_entry(self):
        for entry_id in ('gnulinux-simple-bootuuid', 'gnulinux-advanced-bootuuid>gnulinux-simple-bootuuid'):
            with self.subTest(entry_id=entry_id):
                state = {'schema': 1, 'distro': 'ubuntu', 'kernel': '/boot/vmlinuz-old',
                         'entry_id': entry_id, 'mode': 'saved'}
                self.put('var/lib/zenbook-a16/rollback.json', json.dumps(state))
                for fn in (lambda: artifacts.preserve_default(self.root, 'ubuntu'),
                           lambda: artifacts.restore_default(self.root)):
                    with self.assertRaisesRegex(ValueError, 'unversioned Ubuntu simple entry'):
                        fn()

    def test_fedora_missing_cmdline_refused_before_snapshot(self):
        with self.assertRaisesRegex(ValueError, '/etc/kernel/cmdline'):
            artifacts.preserve_default(self.root, 'fedora')
        self.assertFalse((self.root / 'var/lib/zenbook-a16/rollback.json').exists())

    def test_ubuntu_saved_default_restored(self):
        self.put('etc/default/grub', 'GRUB_DEFAULT=saved\n')
        with patch.object(artifacts.subprocess, 'check_output', return_value='saved_entry=old-id\n'), patch.object(artifacts.subprocess, 'run'):
            artifacts.preserve_default(self.root, 'ubuntu')
        with patch.object(artifacts.subprocess, 'run') as run:
            artifacts.restore_default(self.root)
        self.assertEqual(run.call_args.args[0], ['grub-editenv', '/boot/grub/grubenv', 'set', 'saved_entry=old-id'])

    def test_changed_saved_default_is_not_silently_overridden(self):
        self.put('etc/default/grub', 'GRUB_DEFAULT=saved\n')
        with patch.object(artifacts.subprocess, 'check_output', return_value='saved_entry=old-id\n'), patch.object(artifacts.subprocess, 'run'):
            artifacts.preserve_default(self.root, 'ubuntu')
        snapshot = (self.root / 'var/lib/zenbook-a16/rollback.json').read_bytes()
        with patch.object(artifacts.subprocess, 'check_output', return_value='saved_entry=user-changed-id\n'), patch.object(artifacts.subprocess, 'run') as run:
            with self.assertRaises(ValueError) as ctx:
                artifacts.preserve_default(self.root, 'ubuntu')
            msg = str(ctx.exception)
            self.assertIn('saved boot default changed', msg)
            self.assertIn('/var/lib/zenbook-a16/rollback.json', msg)
            self.assertIn("'old-id'", msg)
            self.assertIn("'user-changed-id'", msg)
            run.assert_not_called()
        self.assertEqual((self.root / 'var/lib/zenbook-a16/rollback.json').read_bytes(), snapshot)

    def test_ubuntu_submenu_index_becomes_stable_id_path(self):
        self.put('etc/default/grub', 'GRUB_DEFAULT="1>0"\n')
        self.put('boot/grub/grub.cfg', self.old + "submenu 'Advanced' --id 'advanced-id' {\n" + self.old + '}\n')
        state = artifacts.preserve_default(self.root, 'ubuntu')
        self.assertEqual(state['entry_id'], 'advanced-id>old-id')
        artifacts.restore_default(self.root)

    def test_existing_kernel_cmdline_preserved(self):
        self.put('etc/kernel/cmdline', 'root=UUID=user-choice rw\n')
        artifacts.preserve_default(self.root, 'ubuntu')
        self.assertEqual((self.root / 'etc/kernel/cmdline').read_text(), 'root=UUID=user-choice rw\n')

    def test_ambiguous_or_dynamic_defaults_fail_before_snapshot(self):
        for value in ('"$DEFAULT"', '99', 'unknown-id'):
            with self.subTest(value=value):
                self.put('etc/default/grub', 'GRUB_DEFAULT=' + value + '\n')
                with self.assertRaises(ValueError):
                    artifacts.preserve_default(self.root, 'ubuntu')
                self.assertFalse((self.root / 'var/lib/zenbook-a16/rollback.json').exists())

    def test_missing_rollback_image_cannot_be_restored_or_replaced_by_saved_entry(self):
        self.put('etc/default/grub', 'GRUB_DEFAULT=saved\n')
        with patch.object(artifacts.subprocess, 'check_output', return_value='saved_entry=old-id\n'), \
                patch.object(artifacts.subprocess, 'run'):
            artifacts.preserve_default(self.root, 'ubuntu')
        (self.root / 'boot/vmlinuz-old').unlink()
        with self.assertRaisesRegex(ValueError, 'rollback kernel'):
            artifacts.restore_default(self.root)
        with self.assertRaisesRegex(ValueError, 'unchanged A16 GRUB pin'):
            artifacts.preserve_default(self.root, 'ubuntu')

    def running_entry(self):
        self.put('boot/vmlinuz-running', 'running kernel')
        self.put('boot/grub/grub.cfg', self.old + self.old.replace('old-id', 'zenbook-a16-running')
                 .replace('vmlinuz-old', 'vmlinuz-running'))

    def test_missing_ubuntu_image_recovers_only_to_verified_running_entry(self):
        artifacts.preserve_default(self.root, 'ubuntu')
        (self.root / 'boot/vmlinuz-old').unlink()
        self.running_entry()
        pin = self.root / 'etc/default/grub.d/99-zenbook-a16-default.cfg'
        state = self.root / 'var/lib/zenbook-a16/rollback.json'
        original = pin.read_text(), state.read_text()
        with patch.object(artifacts.os, 'uname') as uname, patch.object(artifacts, 'managed') as managed, \
                patch.object(artifacts, 'verifier') as loader:
            uname.return_value.release = 'running'
            managed.return_value = False
            with self.assertRaisesRegex(ValueError, 'unmanaged running kernel'):
                artifacts.preserve_default(self.root, 'ubuntu')
            managed.return_value = True
            verify = loader.return_value.verify_grub_ubuntu
            verify.side_effect = ValueError('broken initrd')
            with self.assertRaisesRegex(ValueError, 'broken initrd'):
                artifacts.preserve_default(self.root, 'ubuntu')
            self.assertEqual((pin.read_text(), state.read_text()), original)
            verify.side_effect = None
            pin.write_text(original[0] + '# local change\n')
            with self.assertRaisesRegex(ValueError, 'unchanged A16 GRUB pin'):
                artifacts.preserve_default(self.root, 'ubuntu')
            self.assertEqual(state.read_text(), original[1])
            pin.write_text(original[0])
            updated = artifacts.preserve_default(self.root, 'ubuntu')
            verify.assert_called_with(self.root, 'running')
        self.assertEqual(updated['kernel'], '/boot/vmlinuz-running')
        self.assertEqual(artifacts.grub_default(self.root), 'zenbook-a16-running')
        self.assertEqual(json.loads(state.read_text()), updated)
        artifacts.restore_default(self.root)
        self.assertEqual(artifacts.preserve_default(self.root, 'ubuntu'), updated)

    def test_valid_ubuntu_pin_requires_explicit_handoff(self):
        original = artifacts.preserve_default(self.root, 'ubuntu')
        self.running_entry()
        with patch.object(artifacts.os, 'uname') as uname, patch.object(artifacts, 'managed', return_value=True), \
                patch.object(artifacts, 'verifier') as loader:
            uname.return_value.release = 'running'
            self.assertEqual(artifacts.preserve_default(self.root, 'ubuntu'), original)
            loader.assert_not_called()
            updated = artifacts.preserve_default(self.root, 'ubuntu', adopt_running=True)
            loader.return_value.verify_grub_ubuntu.assert_called_once_with(self.root, 'running')
        self.assertEqual(updated['kernel'], '/boot/vmlinuz-running')
        artifacts.restore_default(self.root)

    def test_fedora_default_identity_preserved(self):
        self.put('etc/kernel/cmdline', 'root=UUID=old ro\n')
        info = 'index=0\nkernel="/boot/vmlinuz-old"\nargs="root=UUID=old ro"\nid="old-id"\n'
        with patch.object(artifacts.subprocess, 'check_output', side_effect=['/boot/vmlinuz-old\n', info]):
            state = artifacts.preserve_default(self.root, 'fedora')
        self.assertEqual(state['entry_id'], 'old-id')
        with patch.object(artifacts.subprocess, 'check_output', side_effect=[info, '/boot/vmlinuz-old\n', info]), patch.object(artifacts.subprocess, 'run') as run:
            artifacts.restore_default(self.root)
        self.assertEqual(run.call_args.args[0], ['grub2-set-default', 'old-id'])

    def test_distro_kernel_update_restores_only_a_preserved_a16_default(self):
        self.put('etc/kernel/cmdline', 'root=UUID=old ro\n')
        info = 'index=0\nkernel="/boot/vmlinuz-old"\nargs="root=UUID=old ro"\nid="old-id"\n'
        with patch.object(artifacts.subprocess, 'check_output', side_effect=['/boot/vmlinuz-old\n', info]):
            artifacts.preserve_default(self.root, 'fedora')
        for is_a16, calls in ((False, 0), (True, 1)):
            with self.subTest(is_a16=is_a16), patch.object(artifacts, 'managed', return_value=is_a16) as managed, \
                    patch.object(artifacts.subprocess, 'check_output', side_effect=[info, '/boot/vmlinuz-old\n', info]), \
                    patch.object(artifacts.subprocess, 'run') as run:
                artifacts.restore_default(self.root, only_managed=True)
                managed.assert_called_once_with(self.root, 'old')
                self.assertEqual(run.call_count, calls)

    def test_fedora_a16_default_is_selected_by_entry_not_shared_image(self):
        # The rescue entry sorts first and shares the kernel image with the normal entry.
        self.put('etc/kernel/cmdline', 'root=UUID=old ro\n')
        self.put('boot/vmlinuz-a16', 'kernel')
        info = ('index=0\nkernel="/boot/vmlinuz-a16"\nid="m-a16-a16-rescue"\n'
                'index=1\nkernel="/boot/vmlinuz-a16"\nid="m-a16"\n')
        with patch.object(artifacts.subprocess, 'check_output', side_effect=['/boot/vmlinuz-a16\n', info, '1\n']):
            state = artifacts.preserve_default(self.root, 'fedora')
        self.assertEqual(state['entry_id'], 'm-a16')
        with patch.object(artifacts.subprocess, 'check_output', side_effect=[info, '/boot/vmlinuz-a16\n', info, '1\n']), \
                patch.object(artifacts.subprocess, 'run') as run:
            artifacts.restore_default(self.root)
        self.assertEqual(run.call_args.args[0], ['grub2-set-default', 'm-a16'])
        with patch.object(artifacts.subprocess, 'check_output', side_effect=[info, '/boot/vmlinuz-a16\n', info, '0\n']), \
                patch.object(artifacts.subprocess, 'run'), self.assertRaisesRegex(ValueError, 'failed to restore'):
            artifacts.restore_default(self.root)


class KernelScope(unittest.TestCase):
    def test_boot_prefix_matches_real_root_or_separate_boot_surface(self):
        for target, prefix in (('/boot', ''), ('/', '/boot')):
            with patch.object(artifacts.subprocess, 'check_output', return_value=target + '\n'):
                self.assertEqual(artifacts.boot_prefix(Path('/')), prefix)
        with patch.object(artifacts.subprocess, 'check_output', return_value='/boot/efi\n'):
            with self.assertRaisesRegex(ValueError, 'unsupported boot mount'):
                artifacts.boot_prefix(Path('/'))

    def test_stock_kernel_is_silent_noop(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertFalse(artifacts.managed(root, '6.17.1-stock'))
            self.assertIsNone(artifacts.stage(root, '6.17.1-stock'))
            self.assertIsNone(artifacts.update_bls(root, '6.17.1-stock'))
            with patch.object(artifacts.subprocess, 'check_output') as command:
                self.assertEqual(artifacts.grub_entries(root), '')
                command.assert_not_called()

    def test_named_managed_kernel_cannot_skip_missing_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for release in ('7.3.0-ZenbookA16-20261013+', '7.3.0-next-a16pkg1+'):
                with self.subTest(release=release), self.assertRaises(OSError):
                    artifacts.managed(root, release)

    def test_stock_and_missing_managed_build_and_postinst_hooks(self):
        with tempfile.TemporaryDirectory() as directory:
            for name in ('fedora/95-zenbook-a16.install', 'ubuntu/zz-zenbook-a16', 'ubuntu/initramfs-hook-zenbook-a16'):
                text = (HERE / name).read_text()
                # Use the real metadata predicate with a fixture module tree; all further commands must remain unreachable.
                prefix = ('python3() { [[ "$2" != restore-default ]] || { echo "$2 $3"; return 0; }; '
                          'command python3 ' + str(HERE / 'boot-artifacts.py') + ' managed "$3" ' + directory + '; }\n')
                for release, success in (('6.17.1-stock', True), ('7.3.0-ZenbookA16-missing+', False)):
                    args = ['add', release] if name.startswith('fedora') else [release]
                    result = subprocess.run(['bash', '-c', prefix + text, 'test', *args], text=True,
                                            capture_output=True, env=os.environ | {'version': release})
                    self.assertEqual(result.returncode == 0, success, result.stderr)
                    if success:
                        # Only Fedora's hook runs after a distro hook that may have moved the default.
                        expected = 'restore-default --if-managed\n' if name.startswith('fedora') else ''
                        self.assertEqual(result.stdout + result.stderr, expected)

    def test_dracut_config_does_not_force_module_for_stock_kernels(self):
        text = (HERE / 'fedora/99-zenbook-a16.conf').read_text()
        active = '\n'.join(line for line in text.splitlines() if not line.lstrip().startswith('#'))
        self.assertNotIn('add_dracutmodules', active)
        self.assertNotIn('early_microcode', active)

    def test_dracut_stock_check_excludes_module_even_when_forced_install_is_called(self):
        text = (HERE / 'fedora/90zenbook-a16/module-setup.sh').read_text()
        script = 'python3() { return 4; };\n' + text + '\nkernel=6.17.1-stock\nif check; then exit 89; fi\ninstall\ninstallkernel\n'
        result = subprocess.run(['bash', '-c', script], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout + result.stderr, '')


class LegacyMigration(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        sources = {
            'etc/modprobe.d/zenbook-a16-remoteproc.conf': HERE / 'remoteproc-blacklist.conf',
            'etc/grub.d/09_zenbook_a16': HERE / 'ubuntu/09_zenbook_a16',
            'etc/initramfs-tools/scripts/init-premount/zenbook-a16': HERE / 'ubuntu/init-premount-zenbook-a16',
        }
        self.paths = []
        for name, source in sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.read_bytes())
            self.paths.append(path)

    def run_migration(self, *extra):
        return subprocess.run(['bash', str(HERE / 'migrate-hooks.sh'), '--root', str(self.root), *extra],
                              capture_output=True, text=True)

    def test_known_files_checked_then_retired(self):
        self.assertEqual(self.run_migration('--check').returncode, 0)
        self.assertTrue(all(path.exists() for path in self.paths))
        old_kernel = self.root / 'boot/vmlinuz-old'
        old_kernel.parent.mkdir()
        old_kernel.write_text('working kernel')
        result = self.run_migration()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(any(path.exists() for path in self.paths))
        self.assertEqual(old_kernel.read_text(), 'working kernel')

    def test_modified_legacy_file_prevents_all_removal(self):
        self.paths[1].write_text('# user customization\n')
        result = self.run_migration()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requires review', result.stderr)
        self.assertTrue(all(path.exists() for path in self.paths))
        self.assertEqual(self.paths[1].read_text(), '# user customization\n')

    def test_old_rescue_requires_hard_blacklist_before_any_migration(self):
        for token in ('zenbook.a16.dsp=off', 'omarchy.a16.dsp=off'):
            for relative, command in (('boot/loader/entries/old-rescue.conf', 'options'),
                                      ('boot/grub/grub.cfg', 'linux /boot/vmlinuz-old'),
                                      ('boot/grub2/grub.cfg', 'linuxefi /vmlinuz-old')):
                with self.subTest(token=token, config=relative):
                    entry = self.root / relative
                    entry.parent.mkdir(parents=True, exist_ok=True)
                    content = command + f' root=UUID=root {token}\n'
                    entry.write_text(content)
                    result = self.run_migration('--check')
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(str(entry), result.stderr)
                    self.assertIn('module_blacklist=qcom_q6v5_pas', result.stderr)
                    self.assertTrue(all(path.exists() for path in self.paths))
                    self.assertEqual(entry.read_text(), content)
                    entry.unlink()

    def test_hard_guarded_rescue_allows_migration_without_entry_rewrite(self):
        entry = self.root / 'boot/grub/grub.cfg'
        entry.parent.mkdir(parents=True)
        content = 'linux /boot/vmlinuz-old root=UUID=root zenbook.a16.dsp=off module_blacklist=other,qcom_q6v5_pas\n'
        entry.write_text(content)
        result = self.run_migration()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(any(path.exists() for path in self.paths))
        self.assertEqual(entry.read_text(), content)

    def test_legacy_symlink_is_never_removed(self):
        self.paths[1].unlink()
        self.paths[1].symlink_to(self.paths[0])
        self.assertNotEqual(self.run_migration().returncode, 0)
        self.assertTrue(self.paths[1].is_symlink())
        self.assertTrue(all(path.exists() for path in self.paths))


if __name__ == '__main__':
    unittest.main()
