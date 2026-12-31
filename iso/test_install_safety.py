#!/usr/bin/env python3
"""Installer regression checks using temporary files and command stubs only."""
import os
import runpy
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ISO = Path(__file__).resolve().parent
fixture = runpy.run_path(str(ISO.parent / "scripts/board2_fixture.py"))
board2 = fixture["board2"]


class InstallSafety(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def shell(self, script, body, *args):
        return subprocess.run(['bash', '-c', 'source "$1"; shift; ' + body,
                               'test', str(ISO / script), *map(str, args)],
                              text=True, capture_output=True)

    def write_exec(self, path, content):
        path.write_text(content)
        path.chmod(0o755)

    def modules(self):
        source = self.root / 'modules/k'
        source.mkdir(parents=True)
        (source / 'driver.ko').write_text('module')
        (source / 'zenbook-a16-boot.json').write_text('build metadata')
        (source / 'build').symlink_to('/not-in-installed-image')
        link = self.root / 'source-link'
        link.symlink_to(source, target_is_directory=True)
        return link

    def test_live_target_selection(self):
        for args, expected in (((), ('fedora',)), (('fedora',), ('fedora',)),
                               (('ubuntu',), ('ubuntu',)), (('--all',), ('fedora', 'ubuntu'))):
            with self.subTest(args=args):
                result = self.shell('build-live-images.sh',
                                    'STAGE="$1"; OUT="$1/out-live"; ST="$1/status.txt"; shift; '
                                    'preflight() { printf "selected=%s\\n" "${targets[*]}"; return 1; }; main "$@"',
                                    self.root, *args)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn('selected=' + ' '.join(expected) + '\n', result.stdout)
        result = self.shell('build-live-images.sh', 'main invalid-target')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unknown target', result.stderr)

    def test_module_symlink_and_existing_destination(self):
        source = self.modules()
        destination = self.root / 'target/lib/modules/k'
        destination.mkdir(parents=True)
        (destination / 'existing').write_text('keep')
        result = self.shell('zenbook-install-to-disk.sh', 'copy_modules "$1" "$2"', source, destination)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse(destination.is_symlink())
        self.assertEqual((destination / 'driver.ko').read_text(), 'module')
        self.assertEqual((destination / 'existing').read_text(), 'keep')
        self.assertFalse((destination / 'k').exists())
        self.assertFalse((destination / 'build').is_symlink())
        self.assertFalse((destination / 'zenbook-a16-dsp-abi').exists())

    def test_module_destination_symlink_is_rejected(self):
        source = self.modules()
        destination = self.root / 'destination'
        destination.symlink_to(self.root / 'elsewhere')
        result = self.shell('zenbook-install-to-disk.sh', 'copy_modules "$1" "$2"', source, destination)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / 'elsewhere').exists())

    def test_live_module_copy_is_repeatable(self):
        source = self.modules()
        (self.root / 'mods').mkdir()
        (self.root / 'mods/k').symlink_to(source, target_is_directory=True)
        result = self.shell('build-live-images.sh',
                            'MODS="$1/mods"; KREL=k; addmods "$1/live"; addmods "$1/live"', self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.root / 'live/lib/modules/k/driver.ko').read_text(), 'module')
        self.assertFalse((self.root / 'live/lib/modules/k/k').exists())

    def test_bundle_staging_copies_module_contents_without_forging_abi(self):
        self.modules()
        for name in ('Image', 'board.dtb'):
            (self.root / name).write_text(name)
        (self.root / 'no-repo/iso').mkdir(parents=True)
        (self.root / 'no-repo/packaging/omarchy-a16-support').mkdir(parents=True)
        (self.root / 'no-repo/packaging/omarchy-a16-support/PKGBUILD.in').write_text('arch')
        # Simulate rebuilding from a cached Fedora rootfs that already had the retired directory.
        stale = self.root / 'live/usr/share/zenbook-a16/bundle/packaging/omarchy-a16-support'
        stale.mkdir(parents=True)
        (stale / 'verify-boot.py').write_text('retired')
        shutil.copy(ISO / 'glymur-fetch-firmware.sh', self.root / 'no-repo/iso')
        result = self.shell('build-live-images.sh', '''
            MODS="$1/modules"; KREL=k; VM="$1/Image"; DTB="$1/board.dtb"
            FW="$1/no-fw"; REPO="$1/no-repo"; STAGE="$1/no-stage"
            stage_bundle_rootfs "$1/live"; stage_bundle_rootfs "$1/live"
        ''', self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        bundle = self.root / 'live/usr/share/zenbook-a16/bundle'
        self.assertEqual((bundle / 'lib/modules/k/driver.ko').read_text(), 'module')
        self.assertFalse((bundle / 'modules/k/k').exists())
        self.assertEqual((bundle / 'modules/k/zenbook-a16-boot.json').read_text(), 'build metadata')
        self.assertFalse((bundle / 'modules/k/omarchy-a16-dsp-abi').exists())
        self.assertFalse((bundle / 'modules/k/zenbook-a16-dsp-abi').exists())
        self.assertFalse((bundle / 'packaging/omarchy-a16-support').exists())

    def test_distro_root_options_are_preserved(self):
        directory = self.root / 'boot/loader/entries'
        directory.mkdir(parents=True)
        expected = 'root=UUID=1234 ro rootflags=subvol=@ quiet'
        (directory / 'existing.conf').write_text('options ' + expected + '\n')
        result = self.shell('zenbook-install-to-disk.sh', 'target="$1"; read_target_cmdline', self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), expected)
        (directory / 'existing.conf').write_text('options root=$kernelopts\n')
        result = self.shell('zenbook-install-to-disk.sh', 'target="$1"; read_target_cmdline', self.root)
        self.assertNotEqual(result.returncode, 0)

    def test_missing_or_live_root_command_line_is_rejected(self):
        directory = self.root / 'etc/kernel'
        directory.mkdir(parents=True)
        (directory / 'cmdline').write_text('root=live:LABEL=GLYMURLIVE rd.live.image\n')
        result = self.shell('zenbook-install-to-disk.sh', 'target="$1"; read_target_cmdline', self.root)
        self.assertNotEqual(result.returncode, 0)

    def test_boot_layout_rejects_shared_subvolume_but_accepts_top_level(self):
        for mount, fsroot, allowed in [('ROOT', '/@', False), ('BOOT', '/', True), ('ROOT', '/', True)]:
            with self.subTest(mount=mount, fsroot=fsroot):
                result = self.shell('zenbook-install-to-disk.sh', '''
                    target="$1"; mount_kind="$2"; fsroot="$3"
                    findmnt() {
                        if [[ "$*" == *FSROOT* ]]; then echo "$fsroot"
                        elif [[ "$mount_kind" == BOOT ]]; then echo "$target/boot"
                        else echo "$target"; fi
                    }
                    check_boot_layout
                ''', self.root, mount, fsroot)
                self.assertEqual(result.returncode == 0, allowed, result.stderr)

    def package_fixture(self, distro):
        directory = self.root / ('rpms' if distro == 'fedora' else 'debs')
        directory.mkdir()
        extension = 'rpm' if distro == 'fedora' else 'deb'
        payload = 'kernel-zenbook-a16-k' if distro == 'fedora' else 'linux-image-k'
        for name in ('zenbook-a16-support', payload, 'zenbook-a16-kernel'):
            (directory / f'{name}.{extension}').write_text('package fixture')
        return directory

    def test_package_discovery_includes_support_payload_and_meta(self):
        for distro in ('fedora', 'ubuntu'):
            with self.subTest(distro=distro):
                directory = self.package_fixture(distro)
                result = self.shell('zenbook-install-to-disk.sh', '''
                    BUNDLE="$1"; DISTRO="$2"; KREL=k; target="$1/target"
                    rpm() { basename "$4" .rpm; }
                    dpkg-deb() { basename "$2" .deb; }; dpkg() { :; }
                    discover_kernel_packages
                    printf '%s\n' "${package_files[@]}"
                ''', self.root, distro)
                self.assertEqual(result.returncode, 0, result.stderr)
                files = result.stdout.splitlines()
                self.assertEqual(len(files), 3)
                self.assertIn('zenbook-a16-support', files[0])
                self.assertIn('zenbook-a16-kernel', files[2])
                files[2] = Path(files[2])
                files[2].rename(files[2].with_stem('zenbook-a16-kernel-rc'))
                result = self.shell('zenbook-install-to-disk.sh', '''
                    BUNDLE="$1"; DISTRO="$2"; KREL=k; target="$1/target"
                    rpm() { basename "$4" .rpm; }
                    dpkg-deb() { basename "$2" .deb; }; dpkg() { :; }
                    discover_kernel_packages
                ''', self.root, distro)
                self.assertEqual(result.returncode, 0, result.stderr)
                shutil.rmtree(directory)

    def test_unexpected_and_accumulated_package_sets_are_rejected(self):
        directory = self.package_fixture('fedora')
        (directory / 'unrelated.rpm').write_text('unexpected package')
        result = self.shell('zenbook-install-to-disk.sh',
                            'BUNDLE="$1"; DISTRO=fedora; KREL=k; discover_kernel_packages', self.root)
        self.assertNotEqual(result.returncode, 0)
        (directory / 'unrelated.rpm').unlink()
        result = self.shell('zenbook-install-to-disk.sh', '''
            BUNDLE="$1"; DISTRO=fedora; KREL=another-release
            rpm() { basename "$4" .rpm; }
            discover_kernel_packages
        ''', self.root)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('unexpected package', result.stderr)

    def test_existing_release_is_rejected_and_old_release_preserved(self):
        paths = ('boot/vmlinuz-k', 'boot/config-k', 'boot/dtb-k', 'boot/glymur/k.dtb', 'boot/dtbs/k',
                 'boot/initramfs-k.img', 'boot/initrd.img-k', 'lib/modules/k', 'usr/lib/modules/k')
        for index, path in enumerate(paths):
            with self.subTest(path=path):
                target = self.root / str(index)
                existing = target / path
                existing.parent.mkdir(parents=True)
                existing.write_text('working artifact')
                result = self.shell('zenbook-install-to-disk.sh',
                                    'target="$1"; KREL=k; check_release_destinations', target)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(existing.read_text(), 'working artifact')
        target = self.root / 'new-target'
        old = target / 'boot/vmlinuz-old-release'
        old.parent.mkdir(parents=True)
        old.write_text('old kernel')
        result = self.shell('zenbook-install-to-disk.sh',
                            'target="$1"; KREL=k; check_release_destinations', target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(old.read_text(), 'old kernel')

    def test_package_failures_abort(self):
        for distro, command in [('fedora', 'rpm'), ('ubuntu', 'chroot')]:
            with self.subTest(distro=distro):
                result = self.shell('zenbook-install-to-disk.sh',
                                    f'target="$1"; DISTRO={distro}; package_files=(support payload meta); target_package_files=(/mnt/support /mnt/payload /mnt/meta); '
                                    f'{command}() {{ return 23; }}; '
                                    'install_kernel_packages; echo SUCCESS', self.root)
                self.assertEqual(result.returncode, 23)
                self.assertNotIn('SUCCESS', result.stdout)

    def test_fedora_rpm_install_skips_signatures_without_disabling_digests_or_file_checks(self):
        result = self.shell('zenbook-install-to-disk.sh', '''
            target="$1"; DISTRO=fedora; package_files=(support.rpm payload.rpm meta.rpm)
            rpm() { printf '%s\n' "$*"; }
            check_package_transaction
            install_kernel_packages
        ''', self.root)
        self.assertEqual(result.returncode, 0, result.stderr)
        lines = result.stdout.splitlines()
        self.assertEqual(len(lines), 2)
        self.assertIn('--nosignature --test', lines[0])
        self.assertIn('--nosignature', lines[1])
        self.assertNotIn('--test', lines[1])
        for line in lines:
            self.assertNotIn('--nodigest', line)
            self.assertNotIn('--replacefiles', line)

    def test_live_copied_orphan_modules_allowed_only_for_untracked_live_fedora(self):
        target = self.root / 'live-copy'
        (target / 'usr/lib/modules/k').mkdir(parents=True)
        (target / 'lib').symlink_to('usr/lib')
        result = self.shell('zenbook-install-to-disk.sh', '''
            target="$1"; DISTRO=fedora; KREL=k
            uname() { echo k; }
            rpm() { return 1; }
            check_release_destinations
            printf 'prune=%s\n' "$prune_live_modules"
        ''', target)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('prune=1', result.stdout)
        # Must remain untouched during check_release_destinations.
        self.assertTrue((target / 'usr/lib/modules/k').is_dir())

        # Any RPM ownership, build headers, /boot file, or mismatched kernel must still fail.
        owned = self.shell('zenbook-install-to-disk.sh', '''
            target="$1"; DISTRO=fedora; KREL=k
            uname() { echo k; }
            rpm() { return 0; }
            check_release_destinations
        ''', target)
        self.assertNotEqual(owned.returncode, 0)

        (target / 'usr/lib/modules/k/build').mkdir()
        headers = self.shell('zenbook-install-to-disk.sh', '''
            target="$1"; DISTRO=fedora; KREL=k
            uname() { echo k; }
            rpm() { return 1; }
            check_release_destinations
        ''', target)
        self.assertNotEqual(headers.returncode, 0)
        (target / 'usr/lib/modules/k/build').rmdir()

        (target / 'boot').mkdir()
        (target / 'boot/vmlinuz-k').write_text('kernel')
        with_boot = self.shell('zenbook-install-to-disk.sh', '''
            target="$1"; DISTRO=fedora; KREL=k
            uname() { echo k; }
            rpm() { return 1; }
            check_release_destinations
        ''', target)
        self.assertNotEqual(with_boot.returncode, 0)

    def test_package_dry_run_fails_before_any_target_writes(self):
        for distro in ('fedora', 'ubuntu'):
            with self.subTest(distro=distro):
                stage = self.root / distro
                stage.mkdir()
                directory = self.package_fixture(distro)
                bundle = stage / 'bundle'
                bundle.mkdir()
                directory.rename(bundle / directory.name)
                scripts = stage / 'iso'
                scripts.mkdir()
                shutil.copy(ISO / 'zenbook-install-to-disk.sh', scripts)
                (bundle / 'lib/modules/k').mkdir(parents=True)
                for filename in ('vmlinuz-k', 'glymur-asus-zenbook-a16-ux3607oa.dtb'):
                    (bundle / filename).write_text('build artifact')
                hooks = bundle / 'packaging/zenbook-a16-hooks/install-hooks.sh'
                hooks.parent.mkdir(parents=True)
                hooks.write_text('#!/bin/bash\nexit 0\n')
                hooks.chmod(0o755)
                verifier = bundle / 'packaging/zenbook-a16-hooks/boot-verify.py'
                verifier.parent.mkdir(parents=True, exist_ok=True)
                verifier.write_text('pass\n')
                (bundle / 'firmware/qcom').mkdir(parents=True)
                (bundle / 'glymur-fetch-firmware.sh').write_text('#!/bin/bash\nexit 0\n')
                target = stage / 'target'
                (target / 'etc/kernel').mkdir(parents=True)
                (target / 'mnt').mkdir()
                (target / 'etc/os-release').write_text(f'ID={distro}\n')
                (target / 'etc/kernel/cmdline').write_text('root=UUID=original ro\n')
                before = sorted(str(path.relative_to(target)) for path in target.rglob('*'))
                trace = stage / 'trace'
                result = subprocess.run(['bash', '-c', '''
                    source "$1"
                    trace="$3"
                    id() { echo 0; }; uname() { echo aarch64; }
                    mountpoint() { [[ "$2" != "$target/mnt" ]]; }
                    chroot() { if [[ "$2" == apt-get && "$3" == --simulate ]]; then return 37; fi; }
                    dtc() { :; }; fdtget() { :; }
                    findmnt() { if [[ "$*" == *FSROOT* ]]; then echo /; else echo "$target"; fi; }
                    mount() { printf 'mount %s\n' "$*" >> "$trace"; }
                    umount() { printf 'umount %s\n' "$*" >> "$trace"; }
                    rpm() { if [[ "$1" == -qp ]]; then basename "$4" .rpm; else return 37; fi; }
                    dpkg-deb() { basename "$2" .deb; }
                    KREL=k
                    main "$2"
                ''', 'test', str(scripts / 'zenbook-install-to-disk.sh'), str(target), str(trace)],
                                        text=True, capture_output=True)
                self.assertEqual(result.returncode, 37, result.stderr)
                if distro == 'ubuntu':
                    operations = trace.read_text().splitlines()
                    self.assertEqual(len(operations), 3)
                    self.assertIn('remount,bind,ro', operations[1])
                    self.assertTrue(operations[2].startswith('umount '))
                    self.assertTrue(all(str(target / 'mnt') in operation for operation in operations))
                else:
                    self.assertFalse(trace.exists())
                self.assertEqual(sorted(str(path.relative_to(target)) for path in target.rglob('*')), before)
                self.assertEqual((target / 'etc/kernel/cmdline').read_text(), 'root=UUID=original ro\n')

    def test_ubuntu_package_staging_refuses_a_busy_mnt(self):
        target = self.root / 'target'
        (target / 'mnt').mkdir(parents=True)
        (target / 'mnt/existing-data').write_text('preserve')
        result = self.shell('zenbook-install-to-disk.sh', '''
            target="$1"; BUNDLE="$1/bundle"; package_files=(support payload meta)
            mountpoint() { return 1; }
            mount() { echo UNEXPECTED_MOUNT; return 99; }
            bind_package_directory
        ''', target)
        self.assertNotEqual(result.returncode, 0)
        self.assertNotIn('UNEXPECTED_MOUNT', result.stdout)
        self.assertEqual((target / 'mnt/existing-data').read_text(), 'preserve')

    def test_initramfs_and_boot_failures_abort_before_success(self):
        for distro, failing in [('fedora', 'dracut'), ('fedora', 'kernel-install'),
                                ('fedora', 'grub2-mkconfig'), ('ubuntu', 'update-initramfs'),
                                ('ubuntu', '/etc/kernel/postinst.d/zz-zenbook-a16')]:
            with self.subTest(distro=distro, failing=failing):
                result = self.shell('zenbook-install-to-disk.sh', '''
                    target="$1"; DISTRO="$2"; KREL=k; failing="$3"
                    chroot() { [[ "$2" != "$failing" ]] || return 29; }
                    configure_boot; echo SUCCESS
                ''', self.root, distro, failing)
                self.assertEqual(result.returncode, 29, result.stderr)
                self.assertNotIn('SUCCESS', result.stdout)

    def test_live_kernel_becomes_preserved_fedora_default(self):
        state = self.root / 'var/lib/zenbook-a16/rollback.json'
        entries = self.root / 'boot/loader/entries'
        entries.mkdir(parents=True)
        for name in ('m-k.conf', 'm-k-a16-rescue.conf', 'm-stock.conf'):
            (entries / name).write_text('entry')
        body = '''
            target="$1"; DISTRO="$2"; KREL=k; running="$3"; fail="$4"; recorded="$5"
            uname() { echo "$running"; }
            chroot() {
                echo "${*:2}" >> "$target/trace"
                [[ "$2" != "$fail" ]] || return 29
                [[ "$2" != python3 ]] || printf '{"entry_id": "%s"}\\n' "$recorded" > "$target/var/lib/zenbook-a16/rollback.json"
            }
            adopt_live_default; echo ADOPTED
        '''
        adopt = ['grub2-set-default m-k', 'python3 /usr/lib/zenbook-a16/boot-artifacts.py preserve-default fedora']
        for distro, running, fail, recorded, code, calls in [
                ('fedora', 'k', '', 'm-k', 0, adopt),
                ('fedora', 'other', '', 'm-k', 0, []), ('ubuntu', 'k', '', 'm-k', 0, []),
                ('fedora', 'k', 'grub2-set-default', 'm-k', 1, adopt[:1]),
                ('fedora', 'k', '', 'm-k-a16-rescue', 1, adopt)]:
            with self.subTest(distro=distro, running=running, fail=fail, recorded=recorded):
                state.parent.mkdir(parents=True, exist_ok=True)
                state.write_text('{"entry_id": "m-stock"}')
                trace = self.root / 'trace'
                trace.unlink(missing_ok=True)
                result = self.shell('zenbook-install-to-disk.sh', body, self.root, distro, running, fail, recorded)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(trace.read_text().splitlines() if trace.exists() else [], calls)
                self.assertEqual('ADOPTED' in result.stdout, code == 0)
                if not calls:
                    self.assertEqual(state.read_text(), '{"entry_id": "m-stock"}')

    def test_rerun_detects_the_exact_installed_package_set(self):
        body = '''
            target="$1"; DISTRO="$2"; installed="$3"; package_files=(a.rpm b.rpm c.rpm)
            rpm() {
                if [[ "$1" == -qp ]]; then basename "$4" .rpm; return; fi
                [[ " $installed " == *" $4 "* ]]
            }
            packages_already_installed && echo INSTALLED || echo FRESH
        '''
        for distro, installed, expected in [('fedora', 'a b c', 'INSTALLED'), ('fedora', 'a b', 'FRESH'),
                                            ('fedora', '', 'FRESH'), ('ubuntu', 'a b c', 'FRESH')]:
            with self.subTest(distro=distro, installed=installed):
                result = self.shell('zenbook-install-to-disk.sh', body, self.root, distro, installed)
                self.assertEqual(result.stdout.strip(), expected, result.stderr)

    def test_missing_and_failed_verifier_prevent_success(self):
        for present in (False, True):
            with self.subTest(present=present):
                if present:
                    verifier = self.root / 'usr/lib/zenbook-a16/verify-boot.py'
                    verifier.parent.mkdir(parents=True)
                    verifier.write_text('verifier')
                result = self.shell('zenbook-install-to-disk.sh', '''
                    target="$1"; KREL=k; bootloader_check=grub-bls
                    chroot() { return 31; }
                    verify_boot; echo 'complete and verified'
                ''', self.root)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn('complete and verified', result.stdout)

    def test_live_build_propagates_helper_failure(self):
        stage = self.root / 'stage'
        (stage / 'fed_sqroot/usr/bin').mkdir(parents=True)
        (stage / 'fed_sqroot/usr/bin/fdtget').touch(0o755)
        (stage / 'modules/k').mkdir(parents=True)
        firmware = stage / 'firmware/qcom/glymur/ASUSTeK/UX3607OA'
        firmware.mkdir(parents=True)
        for name in ('qcadsp8480.mbn', 'adsp_dtbs.elf', 'qccdsp8480.mbn', 'cdsp_dtbs.elf', 'qcvss8480.mbn'):
            (firmware / name).write_text('firmware')
        for name in ('ath12k/QCC2072/hw1.0/board-2.bin', 'ath12k/QCC2072/hw1.0/firmware-2.bin',
                     'qca/ornbtfw11.tlv', 'qca/ornnv11.bin', 'qca/ornbcscal11.bin', 'qcom/gen80100_sqe.fw', 'qcom/gen80100_gmu.bin',
                     'qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin'):
            path = stage / 'firmware' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            # Valid board/topology content so only the cp failure below can abort the build.
            if name.endswith('board-2.bin'):
                path.write_bytes(board2())
                continue
            path.write_text(' '.join(f'MultiMedia{n} {d}' for n, d in ((1, 'Playback'), (2, 'Capture'),
                                     (3, 'Playback'), (4, 'Playback'), (5, 'Playback'), (6, 'Capture'),
                                     (7, 'Playback'))) if name.endswith('-tplg.bin') else 'firmware')
        for name in ('vmlinuz-k' , 'initramfs-live-k.img', 'k.dtb', 'systemd-bootaa64.efi'):
            (stage / name).write_text('artifact')
        stubs = self.root / 'stubs.sh'
        stubs.write_text('''
            uname() { echo aarch64; }; id() { echo 0; }; chroot() { :; }
            install() { :; }; python3() { if [[ $1 == -I ]]; then command python3 "$@"; fi; }; lsinitrd() { echo 'btrfs.ko dmsquash'; }
            mksquashfs() { :; }; parted() { :; }; losetup() { :; }
            mkfs.vfat() { :; }; mkfs.ext4() { :; }; blkid() { :; }
            dtc() { :; }; fdtget() { :; }; mountpoint() { return 1; }
            cp() { if [[ "$*" == *firmware/qcom* ]]; then return 37; fi; command cp "$@"; }
        ''')
        result = subprocess.run(['bash', str(ISO / 'build-live-images.sh'), 'fedora'],
                                env={**os.environ, 'BASH_ENV': str(stubs), 'STAGE': str(stage),
                                     'KREL': 'k', 'REPO': str(ISO.parent)},
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn('fedora: aborted', result.stdout)
        self.assertNotIn('squashing rootfs', result.stdout)
        self.assertFalse(list((stage / 'out-live').glob('*.img')))

    def test_fedora_build_extracts_iso_and_autodetects_krel(self):
        stage = self.root / 'stage'
        (stage / 'usr/share/doc/linux-zenbook-a16').mkdir(parents=True)
        (stage / 'usr/share/doc/linux-zenbook-a16/kernel-release').write_text('7.3.0-test-a16pkg9+\n')
        result = subprocess.run(
            ['bash', '-c', 'source "$1"; printf "%s\\n" "$KREL"', 'test', str(ISO / 'build-live-images.sh')],
            env={k: v for k, v in os.environ.items() if k != 'KREL'} | {'STAGE': str(stage)},
            text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), '7.3.0-test-a16pkg9+')

        missing = self.shell('build-live-images.sh',
                             'STAGE="$1"; ST="$1/status.txt"; build_fedora', stage)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn('Fedora-*aarch64*.iso', missing.stdout)

        (stage / 'Fedora-KDE-Desktop-Live-44-1.7.aarch64.iso').write_text('iso fixture')
        stubs = '''
            STAGE="$1"; ST="$1/status.txt"; REPO="$1/repo"
            mountpoint() { return 1; }
            mount() { [[ "$4" != */img ]] || mkdir -p "$4/usr/bin" "$4/etc"; }
            rmdir() { :; }
            dnf() { printf 'dnf:%s\\n' "$*"; }
            check_live_tools() { :; }; addmods() { :; }; addfw() { :; }
            add_power_tweaks() { :; }; stage_bundle_rootfs() { :; }; add_installer() { :; }
            bash() { :; }
            mklive() { printf 'mklive:%s:%s\\n' "$1" "$2"; }
        '''
        failed = self.shell('build-live-images.sh', stubs + '''
            cp() { mkdir -p "$3/usr/bin"; return 1; }
            build_fedora
        ''', stage)
        self.assertNotEqual(failed.returncode, 0)
        self.assertNotIn('mklive', failed.stdout)
        self.assertFalse((stage / 'fed_sqroot').exists())

        # A rootfs left by an earlier build is replaced, so files that build added cannot leak into this one.
        (stage / 'fed_sqroot/usr/bin').mkdir(parents=True)
        (stage / 'fed_sqroot/stale-from-earlier-build').write_text('stale')
        extracted = self.shell('build-live-images.sh', stubs + '''
            cp() {
                command cp -R "$2" "$3"; printf 'VERSION_ID=44\\n' > "$3/etc/os-release"
                mkdir -p "$3/usr/share/anaconda"; printf '# defaults\\n' > "$3/usr/share/anaconda/interactive-defaults.ks"
            }
            build_fedora
        ''', stage)
        self.assertEqual(extracted.returncode, 0, extracted.stderr + extracted.stdout)
        # Anaconda's modules read %post only from this kickstart; the A16 step runs on the target after install.
        kickstart = (stage / 'fed_sqroot/usr/share/anaconda/interactive-defaults.ks').read_text()
        self.assertEqual(kickstart.count('%post --nochroot --erroronfail'), 1)
        self.assertIn('/usr/local/bin/zenbook-install-to-disk "$target"', kickstart)
        self.assertEqual((stage / 'fed_sqroot/etc/environment.d/90-zenbook-a16-live.conf').read_text(),
                         'QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu\n')
        self.assertIn('extracting Fedora-KDE-Desktop-Live-44-1.7.aarch64.iso', extracted.stdout)
        self.assertIn(f'dnf:-y --installroot={stage}/fed_sqroot --use-host-config --releasever=44 install dtc', extracted.stdout)
        self.assertIn(f'mklive:{stage}/fed_sqroot:fedora-glymur-kde-live', extracted.stdout)
        self.assertFalse((stage / 'fed_sqroot.partial').exists())
        self.assertFalse((stage / 'fed_sqroot/stale-from-earlier-build').exists())

    def _populate_firmware_stage(self, fw_dir, board_bytes, tplg_bytes, board_ext='.xz', tplg_ext='', board_bin=None):
        def enc(data, ext):
            if ext == '.xz':
                return subprocess.run(['xz', '-z', '-c'], input=data, capture_output=True, check=True).stdout
            if ext == '.zst':
                return subprocess.run(['zstd', '-q', '-c'], input=data, capture_output=True, check=True).stdout
            return data

        for rel in (
            'ath12k/QCC2072/hw1.0/firmware-2.bin',
            'qca/ornbtfw11.tlv', 'qca/ornnv11.bin', 'qca/ornbcscal11.bin',
            'qcom/gen80100_sqe.fw', 'qcom/gen80100_gmu.bin',
            'qcom/glymur/ASUSTeK/UX3607OA/qcadsp8480.mbn',
            'qcom/glymur/ASUSTeK/UX3607OA/adsp_dtbs.elf',
            'qcom/glymur/ASUSTeK/UX3607OA/qccdsp8480.mbn',
            'qcom/glymur/ASUSTeK/UX3607OA/cdsp_dtbs.elf',
            'qcom/glymur/ASUSTeK/UX3607OA/qcvss8480.mbn',
        ):
            p = fw_dir / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b'staged-' + rel.encode())
        b2 = fw_dir / f'ath12k/QCC2072/hw1.0/board-2.bin{board_ext}'
        b2.write_bytes(enc(board_bytes, board_ext))
        if board_bin is not None:
            (fw_dir / f'ath12k/QCC2072/hw1.0/board.bin{board_ext}').write_bytes(enc(board_bin, board_ext))
        tp = fw_dir / f'qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin{tplg_ext}'
        tp.parent.mkdir(parents=True, exist_ok=True)
        tp.write_bytes(enc(tplg_bytes, tplg_ext))

    def test_addfw_and_install_firmware_survive_distro_firmware_upgrades(self):
        a16_board = board2()
        stock_board = a16_board.replace(b'e14f', b'e15a')
        good_tplg = b'\0'.join(f'MultiMedia{n} {d}'.encode() for n, d in (
            (1, 'Playback'), (2, 'Capture'), (3, 'Playback'), (4, 'Playback'),
            (5, 'Playback'), (6, 'Capture'), (7, 'Playback')))
        fw_src = self.root / 'fw-src'
        self._populate_firmware_stage(fw_src, a16_board, good_tplg, board_ext='.xz', tplg_ext='.xz')

        for mode in ('addfw', 'install_firmware'):
            for distro, distro_ext in (('fedora', '.xz'), ('ubuntu-zst', '.zst'), ('ubuntu-raw', '')):
                with self.subTest(mode=mode, distro=distro):
                    target = self.root / f'{mode}-{distro}'
                    distro_b2 = target / f'lib/firmware/ath12k/QCC2072/hw1.0/board-2.bin{distro_ext}'
                    distro_fw2 = target / f'lib/firmware/ath12k/QCC2072/hw1.0/firmware-2.bin{distro_ext}'
                    distro_crd = target / f'lib/firmware/qcom/glymur/GLYMUR-CRD-tplg.bin{distro_ext}'
                    distro_tp = target / f'lib/firmware/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin{distro_ext}'
                    distro_b2.parent.mkdir(parents=True, exist_ok=True)
                    distro_crd.parent.mkdir(parents=True, exist_ok=True)
                    distro_b2.write_bytes(b'distro-owned-board-2')
                    distro_fw2.write_bytes(b'distro-owned-fw-2')
                    distro_crd.write_bytes(b'crd-tplg')
                    distro_tp.symlink_to(distro_crd.name)

                    if mode == 'addfw':
                        res = self.shell('build-live-images.sh',
                                         'FW="$1"; REPO="$2"; addfw "$3"', fw_src, ISO.parent, target)
                    else:
                        res = self.shell('zenbook-install-to-disk.sh',
                                         'install_firmware "$1" "$2" "$3"',
                                         target, fw_src, ISO / 'glymur-fetch-firmware.sh')
                    self.assertEqual(res.returncode, 0, res.stderr + res.stdout)

                    # Distro-owned files untouched and non-override firmware not shadowed (AC2, AC4).
                    self.assertEqual(distro_b2.read_bytes(), b'distro-owned-board-2')
                    self.assertEqual(distro_fw2.read_bytes(), b'distro-owned-fw-2')
                    if distro_ext:
                        self.assertFalse((target / 'lib/firmware/ath12k/QCC2072/hw1.0/firmware-2.bin').exists())
                    self.assertTrue(distro_tp.is_symlink())

                    # Uncompressed overrides placed in updates/ (AC1, AC2).
                    self.assertEqual((target / 'lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin').read_bytes(), a16_board)
                    self.assertEqual((target / 'lib/firmware/updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin').read_bytes(), good_tplg)

                    # Simulate dnf/apt upgrade replacing distro board-2.bin with stock lacking 105b:e14f (AC1, AC2).
                    if distro_ext == '.xz':
                        upgraded = subprocess.run(['xz', '-z', '-c'], input=stock_board, capture_output=True, check=True).stdout
                    elif distro_ext == '.zst':
                        upgraded = subprocess.run(['zstd', '-q', '-c'], input=stock_board, capture_output=True, check=True).stdout
                    else:
                        upgraded = stock_board
                    distro_b2.write_bytes(upgraded)
                    check = subprocess.run(['bash', str(ISO / 'glymur-fetch-firmware.sh'), '--check'],
                                           env={**os.environ, 'DEST': str(target / 'lib/firmware')},
                                           capture_output=True, text=True)
                    self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
                    self.assertIn('OK       updates/ath12k/QCC2072/hw1.0/board-2.bin', check.stdout)
                    self.assertIn('OK       updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin', check.stdout)

    def test_board_bin_fallback_retains_base_board2_and_bundle_clears_stale_fw(self):
        stock_board = b'bus=pci,vendor=17cb,device=1112,subsystem-vendor=105b,subsystem-device=e15a,qmi-chip-id=33'
        good_tplg = b'\0'.join(f'MultiMedia{n} {d}'.encode() for n, d in (
            (1, 'Playback'), (2, 'Capture'), (3, 'Playback'), (4, 'Playback'),
            (5, 'Playback'), (6, 'Capture'), (7, 'Playback')))
        fw_src = self.root / 'fw-fallback'
        self._populate_firmware_stage(fw_src, stock_board, good_tplg, board_ext='.xz', tplg_ext='', board_bin=b'a16-board-bin')
        target = self.root / 'minimal-target'
        res = self.shell('zenbook-install-to-disk.sh',
                         'install_firmware "$1" "$2" "$3"',
                         target, fw_src, ISO / 'glymur-fetch-firmware.sh')
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertEqual((target / 'lib/firmware/updates/ath12k/QCC2072/hw1.0/board.bin').read_bytes(), b'a16-board-bin')
        self.assertTrue((target / 'lib/firmware/ath12k/QCC2072/hw1.0/board-2.bin.xz').is_file())
        check = subprocess.run(['bash', str(ISO / 'glymur-fetch-firmware.sh'), '--check'],
                               env={**os.environ, 'DEST': str(target / 'lib/firmware')},
                               capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)

        # stage_bundle_rootfs removes stale firmware left by an earlier build (AC6).
        self.modules()
        for name in ('Image', 'board.dtb'):
            (self.root / name).write_text(name)
        (self.root / 'r/iso').mkdir(parents=True)
        shutil.copy(ISO / 'glymur-fetch-firmware.sh', self.root / 'r/iso')
        stale = self.root / 'live-fw/usr/share/zenbook-a16/bundle/firmware/stale-file'
        stale.parent.mkdir(parents=True)
        stale.write_text('stale')
        res = self.shell('build-live-images.sh', '''
            MODS="$1/modules"; KREL=k; VM="$1/Image"; DTB="$1/board.dtb"
            FW="$2"; REPO="$1/r"; STAGE="$1/s"
            stage_bundle_rootfs "$1/live-fw"
        ''', self.root, fw_src)
        self.assertEqual(res.returncode, 0, res.stderr + res.stdout)
        self.assertFalse(stale.exists())
        self.assertTrue((self.root / 'live-fw/usr/share/zenbook-a16/bundle/firmware/ath12k/QCC2072/hw1.0/board.bin.xz').is_file())

    def test_bios314_variant_only_board2_rejected_and_bare_or_board_bin_accepted(self):
        good_tplg = b'\0'.join(f'MultiMedia{n} {d}'.encode() for n, d in (
            (1, 'Playback'), (2, 'Capture'), (3, 'Playback'), (4, 'Playback'),
            (5, 'Playback'), (6, 'Capture'), (7, 'Playback')))
        name = fixture["NAME"]
        variant = name + b",variant=UX3407Q"
        variant_only = board2(variant)
        bare_board = board2()
        dual_board = board2(variant, name)

        for i, (payload, ext) in enumerate((
                (board2(name.replace(b"1112", b"1111")), ""),
                (board2(name.replace(b"=33", b"=32")), ".zst"),
                (board2(name.replace(b"=255", b"=254")), ".xz"),
                (board2(variant, data=name), ""),
                (board2(data=b""), ""),
                (bare_board[:-1], ""),
                (name, ""))):
            with self.subTest(invalid=i):
                bad = self.root / f"bad-board-{i}"
                self._populate_firmware_stage(bad, payload, good_tplg, board_ext=ext)
                result = subprocess.run(["bash", str(ISO / "glymur-fetch-firmware.sh"), "--check"],
                                        env={**os.environ, "DEST": str(bad)}, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("WRONG    ath12k/QCC2072/hw1.0/board-2.bin", result.stdout)

        # 1. BIOS-312-only variant=UX3407Q board-2.bin without board.bin is rejected.
        fw_vonly = self.root / 'fw-variant-only'
        self._populate_firmware_stage(fw_vonly, variant_only, good_tplg, board_ext='.xz', tplg_ext='')
        check = subprocess.run(['bash', str(ISO / 'glymur-fetch-firmware.sh'), '--check'],
                               env={**os.environ, 'DEST': str(fw_vonly)}, capture_output=True, text=True)
        self.assertNotEqual(check.returncode, 0)
        self.assertIn('BIOS 314+', check.stdout)
        inst = subprocess.run(['bash', str(ISO / 'glymur-fetch-firmware.sh'), '--install-updates', str(fw_vonly)],
                              env={**os.environ, 'DEST': str(self.root / 'dest-vonly')}, capture_output=True, text=True)
        self.assertNotEqual(inst.returncode, 0)

        # 2. Variant-only board-2.bin WITH board.bin fallback passes and installs updates/board.bin.
        fw_vfall = self.root / 'fw-variant-fallback'
        self._populate_firmware_stage(fw_vfall, variant_only, good_tplg, board_ext='.xz', tplg_ext='',
                                      board_bin=b'a16-bdf-bios314')
        check = subprocess.run(['bash', str(ISO / 'glymur-fetch-firmware.sh'), '--check'],
                               env={**os.environ, 'DEST': str(fw_vfall)}, capture_output=True, text=True)
        self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
        dest_vfall = self.root / 'dest-vfall'
        inst = subprocess.run(['bash', str(ISO / 'glymur-fetch-firmware.sh'), '--install-updates', str(fw_vfall)],
                              env={**os.environ, 'DEST': str(dest_vfall)}, capture_output=True, text=True)
        self.assertEqual(inst.returncode, 0, inst.stdout + inst.stderr)
        self.assertEqual((dest_vfall / 'updates/ath12k/QCC2072/hw1.0/board.bin').read_bytes(), b'a16-bdf-bios314')
        self.assertFalse((dest_vfall / 'updates/ath12k/QCC2072/hw1.0/board-2.bin').exists())

        # 3. Bare non-variant and dual-name board-2.bin pass --check and install updates/board-2.bin.
        for label, payload in (('bare', bare_board), ('dual', dual_board)):
            with self.subTest(label=label):
                fw_ok = self.root / f'fw-{label}'
                self._populate_firmware_stage(fw_ok, payload, good_tplg, board_ext='.xz', tplg_ext='')
                check = subprocess.run(['bash', str(ISO / 'glymur-fetch-firmware.sh'), '--check'],
                                       env={**os.environ, 'DEST': str(fw_ok)}, capture_output=True, text=True)
                self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
                dest_ok = self.root / f'dest-{label}'
                inst = subprocess.run(['bash', str(ISO / 'glymur-fetch-firmware.sh'), '--install-updates', str(fw_ok)],
                                      env={**os.environ, 'DEST': str(dest_ok)}, capture_output=True, text=True)
                self.assertEqual(inst.returncode, 0, inst.stdout + inst.stderr)
                self.assertEqual((dest_ok / 'updates/ath12k/QCC2072/hw1.0/board-2.bin').read_bytes(), payload)

    def test_fedora_raw_target_selection_and_preflight(self):
        fake = self.root / 'bin'
        fake.mkdir()
        for name in ('losetup', 'blkid', 'dtc', 'fdtget', 'mountpoint', 'mount', 'umount',
                     'chroot', 'xz', 'zstd', 'sfdisk', 'udevadm', 'dnf', 'cmp'):
            self.write_exec(fake / name, '#!/bin/sh\nexit 0\n')
        self.write_exec(fake / 'uname', '#!/bin/sh\necho aarch64\n')
        self.write_exec(fake / 'id', '#!/bin/sh\necho 0\n')

        stage = self.root / 'stage'
        out = self.root / 'out'
        krel = '7.3.9-ZenbookA16-20261216-final1-a16pkg18+'
        (stage / f'vmlinuz-{krel}').parent.mkdir(parents=True)
        (stage / f'vmlinuz-{krel}').write_text('kernel')
        (stage / f'{krel}.dtb').write_text('dtb')
        (stage / f'modules/{krel}').mkdir(parents=True)
        (stage / 'firmware').mkdir(parents=True)

        repo = self.root / 'repo'
        (repo / 'packaging/zenbook-a16-hooks').mkdir(parents=True)
        (repo / 'iso').mkdir(parents=True)
        self.write_exec(repo / 'packaging/zenbook-a16-hooks/install-hooks.sh', '#!/bin/sh\nexit 0\n')
        self.write_exec(repo / 'iso/glymur-fetch-firmware.sh', '#!/bin/sh\nexit 0\n')
        (repo / 'packaging/zenbook-a16-hooks/boot-verify.py').write_text(
            'import sys\n'
            'assert "--validate-kernel" in sys.argv\n'
            'assert "--initramfs-image" not in sys.argv\n'
        )

        # Missing Fedora disk image fails preflight fast.
        missing = self.shell('build-live-images.sh', '''
            PATH="$1:$PATH" STAGE="$2" OUT="$3" REPO="$4" KREL="$5"
            VM="$STAGE/vmlinuz-$KREL" DTB="$STAGE/$KREL.dtb"
            MODS="$STAGE/modules" FW="$STAGE/firmware"
            LIVEINITRD="$STAGE/missing-live.img" SB="$STAGE/missing-sdboot.efi"
            ST="$STAGE/LIVE-STATUS.txt"
            targets=(fedora-raw)
            preflight
        ''', fake, stage, out, repo, krel)
        self.assertNotEqual(missing.returncode, 0)
        self.assertIn('MISSING Fedora disk image', missing.stdout)

        # With Fedora-*-Disk-*.aarch64.raw.xz staged, preflight passes without live initramfs or systemd-boot.
        (stage / 'Fedora-KDE-Desktop-Disk-44-1.7.aarch64.raw.xz').write_bytes(b'xz')
        pref = self.shell('build-live-images.sh', '''
            PATH="$1:$PATH" STAGE="$2" OUT="$3" REPO="$4" KREL="$5"
            VM="$STAGE/vmlinuz-$KREL" DTB="$STAGE/$KREL.dtb"
            MODS="$STAGE/modules" FW="$STAGE/firmware"
            LIVEINITRD="$STAGE/missing-live.img" SB="$STAGE/missing-sdboot.efi"
            ST="$STAGE/LIVE-STATUS.txt"
            targets=(fedora-raw)
            preflight
        ''', fake, stage, out, repo, krel)
        self.assertEqual(pref.returncode, 0, pref.stdout + pref.stderr)

        # Bad RPM count in $STAGE/rpms fails preflight before decompressing disk image.
        (stage / 'rpms').mkdir()
        (stage / 'rpms/only-one.rpm').write_text('x')
        bad_rpms = self.shell('build-live-images.sh', '''
            PATH="$1:$PATH" STAGE="$2" OUT="$3" REPO="$4" KREL="$5"
            VM="$STAGE/vmlinuz-$KREL" DTB="$STAGE/$KREL.dtb"
            MODS="$STAGE/modules" FW="$STAGE/firmware"
            LIVEINITRD="$STAGE/missing-live.img" SB="$STAGE/missing-sdboot.efi"
            ST="$STAGE/LIVE-STATUS.txt"
            targets=(fedora-raw)
            preflight
        ''', fake, stage, out, repo, krel)
        self.assertNotEqual(bad_rpms.returncode, 0)
        self.assertIn('must contain 0 or exactly 3', bad_rpms.stdout)

        # Target dispatch: fedora-raw and --fedora-raw map to build_fedora_raw; --all stays (fedora ubuntu).
        for idx, (argv, expected) in enumerate((
            ('fedora-raw', ['fedora_raw']),
            ('--fedora-raw', ['fedora_raw']),
            ('--all', ['fedora', 'ubuntu']),
        )):
            with self.subTest(argv=argv):
                log = self.root / f'dispatch-{idx}.log'
                res = self.shell('build-live-images.sh', '''
                    STAGE="$1/stage" OUT="$1/out" ST="$1/status.txt" LOG="$2"
                    preflight() { return 0; }
                    bash() {
                        local target="${@: -1}"
                        echo "${target//-/_}" >> "$LOG"
                    }
                    main "$3"
                ''', self.root, log, argv)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                self.assertEqual(log.read_text().splitlines(), expected)

    def test_convert_raw_to_gpt_preserves_sectors_and_tags_arm64_root(self):
        fake = self.root / 'bin-gpt'
        fake.mkdir()
        captured = self.root / 'sfdisk.in'
        sfdisk_args = self.root / 'sfdisk.args'
        img = self.root / 'disk.img'
        # 15 MiB MBR image where p3 ends right at the tail (< 64 free sectors), triggering +4 MiB pad.
        img.write_bytes(b'\0' * (15 * 1024 * 1024))
        self.write_exec(fake / 'sfdisk', f'''#!/bin/sh
if [ "$1" = "-d" ]; then
  cat <<'DUMP'
label: dos
label-id: 0x472ed816
device: $2
unit: sectors
sector-size: 512

disk.img1 : start= 2048, size= 4096, type=6
disk.img2 : start= 6144, size= 8192, type=ea
disk.img3 : start= 14336, size= 16384, type=83
DUMP
else
  echo "$*" > "{sfdisk_args}"
  cat > "{captured}"
fi
''')
        res = self.shell('build-live-images.sh', '''
            PATH="$1:$PATH"
            convert_raw_to_gpt "$2"
        ''', fake, img)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(img.stat().st_size, 19 * 1024 * 1024)
        gpt = captured.read_text()
        self.assertIn('label: gpt', gpt)
        self.assertIn('start=2048, size=4096, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B', gpt)
        self.assertIn('start=6144, size=8192, type=BC13C2FF-59E6-4262-A352-B275FD6F7172', gpt)
        self.assertIn('start=14336, size=16384, type=B921B045-1DF0-41C3-AF44-4C6F280D3FAE', gpt)

        # Fresh tight GPT image (34 trailing sectors < 64) with ARM64 root GUID MUST be a no-op
        # and MUST NOT be truncated/extended (C1 regression check).
        tight_gpt = self.root / 'tight-gpt.img'
        tight_size = (14336 + 16384 + 34) * 512
        tight_gpt.write_bytes(b'\0' * tight_size)
        captured.unlink()
        sfdisk_args.unlink()
        self.write_exec(fake / 'sfdisk', f'''#!/bin/sh
if [ "$1" = "-d" ]; then
  cat <<'DUMP'
label: gpt
unit: sectors
sector-size: 512

tight.img1 : start= 2048, size= 4096, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B
tight.img2 : start= 6144, size= 8192, type=BC13C2FF-59E6-4262-A352-B275FD6F7172
tight.img3 : start= 14336, size= 16384, type=B921B045-1DF0-41C3-AF44-4C6F280D3FAE
DUMP
else
  echo "$*" > "{sfdisk_args}"
  cat > "{captured}"
fi
''')
        noop = self.shell('build-live-images.sh', '''
            PATH="$1:$PATH"
            convert_raw_to_gpt "$2"
        ''', fake, tight_gpt)
        self.assertEqual(noop.returncode, 0, noop.stdout + noop.stderr)
        self.assertFalse(captured.exists())
        self.assertFalse(sfdisk_args.exists())
        self.assertEqual(tight_gpt.stat().st_size, tight_size)

        # GPT image with generic root GUID uses --part-type retag (preserves UUIDs/names/size).
        self.write_exec(fake / 'sfdisk', f'''#!/bin/sh
if [ "$1" = "-d" ]; then
  cat <<'DUMP'
label: gpt
unit: sectors
sector-size: 512

tight.img1 : start= 2048, size= 4096, type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B
tight.img2 : start= 6144, size= 8192, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4
tight.img3 : start= 14336, size= 16384, type=0FC63DAF-8483-4772-8E79-3D69D8477DE4
DUMP
else
  echo "$*" > "{sfdisk_args}"
fi
''')
        retag = self.shell('build-live-images.sh', '''
            PATH="$1:$PATH"
            convert_raw_to_gpt "$2"
        ''', fake, tight_gpt)
        self.assertEqual(retag.returncode, 0, retag.stdout + retag.stderr)
        self.assertEqual(tight_gpt.stat().st_size, tight_size)
        self.assertEqual(sfdisk_args.read_text().strip(),
                         f'--no-reread --part-type {tight_gpt} 3 B921B045-1DF0-41C3-AF44-4C6F280D3FAE')

    def test_mount_raw_fedora_tree_and_cmdline_validation(self):
        # Exercises real mount_raw_fedora_tree() fstab parser (quoted UUID, swap, trailing slash,
        # options that reduce to empty) and ensure_raw_fedora_cmdline() fallback/mismatch checks.
        case_dir = self.root / 'tree-check'
        mnt = case_dir / 'mnt'
        mnt.mkdir(parents=True)
        loop = case_dir / 'loop0'
        for n in (1, 2, 3, 4):
            (case_dir / f'loop0p{n}').write_text('')
        (mnt / 'etc').mkdir()
        (mnt / 'etc/fstab').write_text(
            'UUID="root-uuid-123" / btrfs x-systemd.growfs,subvol=root 0 1\n'
            'UUID="boot-uuid-456" /boot/ ext4 x-systemd.growfs,nofail 0 0\n'
            'UUID="esp-uuid-789" /boot/efi vfat umask=0077 0 0\n'
            'UUID="root-uuid-123" /var btrfs x-systemd.growfs,subvol=var 0 0\n'
            'UUID="swap-uuid-999" none swap defaults 0 0\n'
        )
        mounts_log = case_dir / 'mounts.log'
        res = self.shell('build-live-images.sh', '''
            ST="$1/status.txt" LOOP="$2" MNT="$3" LOG="$4"
            declare -A MOUNTED=()
            blkid() {
              local dev="${@: -1}"
              if [[ "$*" == *"TYPE"* ]]; then
                case "$dev" in
                  *p1) echo vfat ;; *p2) echo ext4 ;; *p3) echo btrfs ;; *p4) echo swap ;;
                esac
              else
                case "$dev" in
                  *p1) echo esp-uuid-789 ;; *p2) echo boot-uuid-456 ;;
                  *p3) echo root-uuid-123 ;; *p4) echo swap-uuid-999 ;;
                esac
              fi
            }
            mount() {
              local target="${@: -1}"
              echo "mount $*" >> "$LOG"
              MOUNTED["$target"]=1
            }
            umount() { unset "MOUNTED[$1]"; }
            mountpoint() { [[ -n "${MOUNTED[$2]:-}" ]]; }
            mount_raw_fedora_tree "$LOOP" "$MNT"
            echo "ROOT_UUID=$_RAW_ROOT_UUID" >> "$LOG"
        ''', case_dir, loop, mnt, mounts_log)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        log = mounts_log.read_text()
        self.assertIn('ROOT_UUID=root-uuid-123', log)
        # Stripped-to-empty opts default to "defaults" and never collapse fields (C3/H4).
        self.assertIn(f'mount -t ext4 -o defaults {loop}p2 {mnt}/boot', log)
        self.assertIn(f'mount -t btrfs -o subvol=var {loop}p3 {mnt}/var', log)
        self.assertIn(f'mount -t vfat -o umask=0077 {loop}p1 {mnt}/boot/efi', log)
        self.assertNotIn('swap', log)
        self.assertLess(log.index(f'{mnt}/boot\n'), log.index(f'{mnt}/boot/efi\n'))

        # ensure_raw_fedora_cmdline falls back to stock BLS entry when /etc/kernel/cmdline is absent.
        (mnt / 'boot/loader/entries').mkdir(parents=True)
        (mnt / 'boot/loader/entries/abc-6.19.conf').write_text(
            'title stock\noptions rhgb quiet root=UUID=root-uuid-123 rootflags=subvol=root\n'
        )
        ok_cmd = self.shell('build-live-images.sh', 'ensure_raw_fedora_cmdline "$1" "$2"', mnt, 'root-uuid-123')
        self.assertEqual(ok_cmd.returncode, 0, ok_cmd.stdout + ok_cmd.stderr)
        self.assertEqual((mnt / 'etc/kernel/cmdline').read_text().strip(),
                         'rhgb quiet root=UUID=root-uuid-123 rootflags=subvol=root')

        # Wrong/host root UUID is rejected.
        (mnt / 'etc/kernel/cmdline').write_text('root=UUID=host-wrong-uuid ro\n')
        bad_cmd = self.shell('build-live-images.sh', 'ensure_raw_fedora_cmdline "$1" "$2"', mnt, 'root-uuid-123')
        self.assertNotEqual(bad_cmd.returncode, 0)
        self.assertIn('root mismatch', bad_cmd.stderr)

    def test_discover_raw_fedora_rpms_in_chroot_enforces_exact_three_package_set(self):
        fake = self.root / 'bin-rpm'
        fake.mkdir()
        self.write_exec(fake / 'chroot', '''#!/bin/sh
mnt="$1"; shift
if [ "$1" = "rpm" ]; then
  case "$5" in
    *support*) echo zenbook-a16-support ;;
    *kernel-zenbook-a16*) echo kernel-zenbook-a16-7.3.9-zenbooka16-20261216-final1-a16pkg18+ ;;
    *zenbook-a16-kernel*) echo zenbook-a16-kernel ;;
    *) echo rogue-pkg ;;
  esac
fi
''')
        mnt = self.root / 'mnt-rpm'
        rpmdir = mnt / 'run/a16-rpms'
        rpmdir.mkdir(parents=True)
        krel = '7.3.9-ZenbookA16-20261216-final1-a16pkg18+'
        (rpmdir / 'zenbook-a16-kernel-1.rpm').write_text('m')
        (rpmdir / 'kernel-zenbook-a16-1.rpm').write_text('p')
        (rpmdir / 'zenbook-a16-support-1.rpm').write_text('s')

        ok = self.shell('build-live-images.sh', '''
            PATH="$1:$PATH" KREL="$2" STAGE="$3" ST="$3/status.txt"
            discover_raw_fedora_rpms_in_chroot "$4" "/run/a16-rpms"
            printf '%s\n' "${raw_chroot_rpms[@]}"
        ''', fake, krel, self.root, mnt)
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertEqual(ok.stdout.splitlines(), [
            '/run/a16-rpms/zenbook-a16-support-1.rpm',
            '/run/a16-rpms/kernel-zenbook-a16-1.rpm',
            '/run/a16-rpms/zenbook-a16-kernel-1.rpm',
        ])

        (rpmdir / 'zenbook-a16-kernel-1.rpm').unlink()
        (rpmdir / 'rogue-1.rpm').write_text('x')
        bad = self.shell('build-live-images.sh', '''
            PATH="$1:$PATH" KREL="$2" STAGE="$3" ST="$3/status.txt"
            discover_raw_fedora_rpms_in_chroot "$4" "/run/a16-rpms"
        ''', fake, krel, self.root, mnt)
        self.assertNotEqual(bad.returncode, 0)
        self.assertIn('unexpected RPM rogue-pkg', bad.stdout)

    def test_patch_fedora_raw_end_to_end_rpm_loose_and_trap_cleanup(self):
        for mode in ('rpm', 'loose', 'fail-cleanup', 'busy-umount'):
            with self.subTest(mode=mode):
                case_dir = self.root / f'e2e-{mode}'
                stage = case_dir / 'stage'
                out = case_dir / 'out'
                repo = case_dir / 'repo'
                mnt_backing = case_dir / 'backing'
                events = case_dir / 'events.log'
                krel = '7.3.9-ZenbookA16-20261216-final1-a16pkg18+'

                for d in (
                    stage / f'modules/{krel}', stage / 'firmware', out,
                    repo / 'packaging/zenbook-a16-hooks',
                    mnt_backing / 'etc/repart.d', mnt_backing / 'etc/kernel',
                    mnt_backing / 'boot/efi/EFI/BOOT', mnt_backing / 'boot/efi/EFI/fedora',
                    mnt_backing / 'boot/loader/entries',
                    mnt_backing / 'var/lib/zenbook-a16', mnt_backing / 'usr/lib/zenbook-a16',
                ):
                    d.mkdir(parents=True, exist_ok=True)
                (stage / f'vmlinuz-{krel}').write_text('kernel-bytes')
                (stage / f'config-{krel}').write_text('CONFIG_TCG_QCOM=y\n')
                (stage / f'{krel}.dtb').write_text('dtb-bytes')
                (stage / 'Fedora-KDE-Desktop-Disk-44-1.7.aarch64.raw.xz').write_bytes(b'xz')
                (mnt_backing / 'etc/os-release').write_text('VERSION_ID=44\n')
                (mnt_backing / 'etc/machine-id').write_text('uninitialized\n')
                (mnt_backing / 'etc/kernel/cmdline').write_text('root=UUID=root-uuid-123 ro rootflags=subvol=root\n')
                (mnt_backing / 'etc/repart.d/50-root.conf').write_text('[Partition]\nType=root')  # no trailing newline (L2)
                (mnt_backing / 'boot/efi/EFI/BOOT/BOOTAA64.EFI').write_text('shim')
                (mnt_backing / 'boot/efi/EFI/fedora/grub.cfg').write_text('search --fs-uuid --set=root boot-uuid\n')
                (mnt_backing / 'boot/loader/entries/e0487733f34743afbb48108a694e878b-6.19.10.conf').write_text('title stock\n')

                self.write_exec(repo / 'packaging/zenbook-a16-hooks/install-hooks.sh', '''#!/bin/sh
echo "install-hooks $*" >> "''' + str(events) + '''"
''')
                self.write_exec(mnt_backing / 'usr/lib/zenbook-a16/activate-hardware', '''#!/bin/sh
echo "activate-hardware $*" >> "''' + str(events) + '''"
''')

                if mode in ('rpm', 'fail-cleanup', 'busy-umount'):
                    rpms = stage / 'rpms'
                    rpms.mkdir()
                    (rpms / 'zenbook-a16-support-1.rpm').write_text('s')
                    (rpms / 'kernel-zenbook-a16-1.rpm').write_text('p')
                    (rpms / 'zenbook-a16-kernel-1.rpm').write_text('m')

                verify_rc = 1 if mode == 'fail-cleanup' else 0
                fail_umount = 1 if mode == 'busy-umount' else 0
                fake_loop = case_dir / 'loop99'
                for pnum in (1, 2, 3):
                    (case_dir / f'loop99p{pnum}').write_text('')

                script = f'''
                    STAGE="{stage}" OUT="{out}" REPO="{repo}" KREL="{krel}"
                    VM="$STAGE/vmlinuz-$KREL" DTB="$STAGE/$KREL.dtb"
                    MODS="$STAGE/modules" FW="$STAGE/firmware" ST="$STAGE/LIVE-STATUS.txt"
                    EVENTS="{events}"
                    BACKING="{mnt_backing}"
                    declare -A MOUNTED=()

                    xz() {{ : > "{stage}/fedora-glymur-kde-raw.img"; }}
                    convert_raw_to_gpt() {{ echo "convert_raw_to_gpt" >> "$EVENTS"; }}
                    losetup() {{
                      if [[ "$1" == "-d" ]]; then
                        echo "losetup -d $2" >> "$EVENTS"
                      else
                        echo "{fake_loop}"
                      fi
                    }}
                    udevadm() {{ :; }}
                    mktemp() {{ echo "$BACKING"; }}
                    mount_raw_fedora_tree() {{
                      _RAW_ROOT_UUID="root-uuid-123"
                      MOUNTED["$2"]=1
                      MOUNTED["$2/boot"]=1
                      MOUNTED["$2/boot/efi"]=1
                      _RAW_MOUNTS+=("$2" "$2/boot" "$2/boot/efi")
                    }}
                    mount() {{
                      local target="${{@: -1}}"
                      echo "mount $*" >> "$EVENTS"
                      MOUNTED["$target"]=1
                      if [[ "$*" == *"--bind"* && "$*" == *"/rpms"* ]]; then
                        mkdir -p "$target"
                        cp -a "$STAGE/rpms/." "$target/"
                      fi
                    }}
                    mountpoint() {{ [[ -n "${{MOUNTED[$2]:-}}" ]]; }}
                    umount() {{
                      echo "umount $1" >> "$EVENTS"
                      if [[ "{fail_umount}" == "1" && "$1" == "$BACKING/boot" ]]; then
                        return 1
                      fi
                      unset "MOUNTED[$1]"
                    }}
                    rmdir() {{ :; }}
                    df() {{ printf 'Avail\\n6200M\\n'; }}
                    addfw() {{ echo "addfw" >> "$EVENTS"; }}
                    add_power_tweaks() {{ echo "add_power_tweaks" >> "$EVENTS"; }}
                    zstd() {{
                      echo "zstd $*" >> "$EVENTS"
                      : > "$OUT/fedora-glymur-kde-raw.img.zst.tmp"
                    }}
                    chroot() {{
                      local m="$1"; shift
                      echo "chroot $*" >> "$EVENTS"
                      case "$1" in
                        /bin/sh) return 0 ;;
                        rpm)
                          if [[ "$2" == "-qp" ]]; then
                            case "$5" in
                              *support*) echo zenbook-a16-support ;;
                              *kernel-zenbook-a16*) echo kernel-zenbook-a16-7.3.9-zenbooka16-20261216-final1-a16pkg18+ ;;
                              *zenbook-a16-kernel*) echo zenbook-a16-kernel ;;
                            esac
                          elif [[ "$*" != *"--test"* ]]; then
                            cp "$VM" "$m/boot/vmlinuz-$KREL"
                            cp "$DTB" "$m/boot/dtb-$KREL"
                            mid=$(cat "$m/etc/machine-id")
                            printf 'version %s\\n' "$KREL" > "$m/boot/loader/entries/${{mid}}-$KREL.conf"
                          fi
                          ;;
                        dracut)
                          : > "$m/boot/initramfs-$KREL.img"
                          ;;
                        kernel-install)
                          mid=$(cat "$m/etc/machine-id")
                          printf 'version %s\\n' "$KREL" > "$m/boot/loader/entries/${{mid}}-$KREL.conf"
                          ;;
                        python3)
                          if [[ "$2" == *"verify-boot.py"* ]]; then
                            return {verify_rc}
                          elif [[ "$2" == *"boot-artifacts.py"* ]]; then
                            printf '{{"entry_id": "%s"}}\\n' "$(cat "$m/boot/grub2/default.entry")" > "$m/var/lib/zenbook-a16/rollback.json"
                          fi
                          ;;
                        grub2-set-default)
                          printf '%s\\n' "$2" > "$m/boot/grub2/default.entry"
                          ;;
                      esac
                    }}
                    build_fedora_raw
                '''
                res = subprocess.run(
                    ['bash', '--norc', '--noprofile', '-Eeuo', 'pipefail', '-c',
                     'source "$1"\n'
                     'eval "$(declare -f patch_fedora_raw | sed \'s/-b "${_RAW_LOOP}/-e "${_RAW_LOOP}/g\')"\n'
                     + script,
                     'bash', str(ISO / 'build-live-images.sh')],
                    capture_output=True, text=True,
                    env={k: v for k, v in os.environ.items() if k != 'BASH_ENV'},
                )
                log_text = events.read_text() if events.exists() else ''
                self.assertNotIn('unbound variable', res.stderr)
                if mode == 'fail-cleanup':
                    self.assertNotEqual(res.returncode, 0)
                    # Verify strict reverse unmount ordering before losetup -d.
                    idx_rpms = log_text.index(f'umount {mnt_backing}/run/a16-rpms')
                    idx_run = log_text.index(f'umount {mnt_backing}/run\n')
                    idx_efi = log_text.index(f'umount {mnt_backing}/boot/efi')
                    idx_boot = log_text.index(f'umount {mnt_backing}/boot\n')
                    idx_root = log_text.index(f'umount {mnt_backing}\n')
                    idx_loop = log_text.index(f'losetup -d {fake_loop}')
                    self.assertTrue(idx_rpms < idx_run < idx_efi < idx_boot < idx_root < idx_loop)
                elif mode == 'busy-umount':
                    # Strict teardown MUST fail before zstd compresses a busy filesystem (H1).
                    self.assertNotEqual(res.returncode, 0)
                    self.assertNotIn('zstd -T0', log_text)
                    self.assertFalse((out / 'fedora-glymur-kde-raw.img.zst').exists())
                else:
                    self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                    self.assertIn('mount -t tmpfs tmpfs', log_text)
                    self.assertNotIn('mount --bind /run ', log_text)
                    self.assertIn('command -v zstd', log_text)
                    self.assertIn(f'activate-hardware --root {mnt_backing} --kernel-release {krel} --force', log_text)
                    self.assertNotIn('grub2-mkconfig', log_text)
                    self.assertEqual((mnt_backing / 'etc/machine-id').read_text().strip(), 'uninitialized')
                    self.assertEqual((mnt_backing / 'etc/repart.d/50-root.conf').read_text(),
                                     '[Partition]\nType=root\nGrowFileSystem=yes\n')
                    self.assertIn(f'losetup -d {fake_loop}', log_text)
                    self.assertTrue((out / 'fedora-glymur-kde-raw.img.zst').is_file())
                    self.assertFalse((out / 'fedora-glymur-kde-raw.img.zst.tmp').exists())
                    if mode == 'rpm':
                        self.assertIn('chroot rpm -Uvh --nosignature --test', log_text)
                        self.assertIn('chroot rpm -Uvh --nosignature /run/a16-rpms/zenbook-a16-support-1.rpm', log_text)
                        self.assertIn('mount -o remount,ro,bind', log_text)
                    else:
                        self.assertEqual((mnt_backing / f'boot/config-{krel}').read_text(), 'CONFIG_TCG_QCOM=y\n')
                        self.assertIn(f'chroot dracut --force --no-hostonly --kver {krel}', log_text)
                        self.assertIn(f'chroot kernel-install add {krel}', log_text)
                        self.assertNotIn('95-zenbook-a16.install', log_text)


if __name__ == '__main__':
    unittest.main()
