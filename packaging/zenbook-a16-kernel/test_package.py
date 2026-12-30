"""Exercise staged package contents and lifecycle failures without installing anything."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('package', HERE / 'package.py')
package = importlib.util.module_from_spec(spec)
spec.loader.exec_module(package)


class Packages(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.bundle = self.root / 'bundle'
        self.bundle.mkdir()
        self.build = self.root / 'build.json'
        self.build.write_text(json.dumps({'release': '7.3.12+',
                                         'promotion_date': '2026-10-13', 'source_tree': 'e' * 40}))
        self.env = os.environ.copy()
        if sys.platform == 'darwin':
            # GNU install -D shim affects only the temporary package tree.
            shim = self.root / 'bin/install'
            shim.parent.mkdir()
            shim.write_text('#!' + sys.executable + '\nimport pathlib,shutil,sys\n'
                            'dest=pathlib.Path(sys.argv[-1]); dest.parent.mkdir(parents=True,exist_ok=True)\n'
                            'shutil.copyfile(sys.argv[-2],dest); dest.chmod(int(sys.argv[1][-3:],8))\n')
            shim.chmod(0o755)
            self.env['PATH'] = str(shim.parent) + os.pathsep + self.env['PATH']

    def fixture(self, revision):
        release = json.loads(self.build.read_text())['release'][:-1] + f'-a16pkg{revision}+'
        modules = self.bundle / f'lib/modules/{release}'
        (modules / 'build/include/config').mkdir(parents=True)
        (modules / 'build/include/config/kernel.release').write_text(release + '\n')
        (modules / 'build/Makefile').write_text('# generated external-module build headers\n')
        (modules / 'driver.ko').write_bytes(b'signed module fixture')
        image = bytearray(4096)
        image[56:60] = b'ARM\x64'
        struct.pack_into('<Q', image, 16, 8192)
        (self.bundle / f'vmlinuz-{release}').write_bytes(image)
        (self.bundle / package.DTB).write_bytes(b'DTB fixture validated by the DT-tool adapter')
        (self.bundle / f'config-{release}').write_text('CONFIG_TEST=y\n')
        marker = self.bundle / 'usr/share/doc/linux-zenbook-a16/kernel-release'
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(release + '\n')
        package.write_metadata(self.bundle, self.build, revision)
        return release

    def dt_tools(self, args, **kwargs):
        if args[0] == 'dtc':
            return '// fixture\n'
        self.assertEqual(args[0], 'fdtget')
        if args[-1] == 'compatible':
            return 'asus,zenbook-a16-ux3607oa\n' if args[-2] == '/' else 'qcom,soundwire-v3.1.0\n'
        self.assertEqual(args[-1], 'status')
        return 'okay\n'

    def stage(self, distro, suffix):
        with patch.dict(os.environ, self.env), patch.object(package.subprocess, 'check_output', side_effect=self.dt_tools):
            return package.stage(self.bundle, self.root / suffix, distro)

    def test_both_formats_include_exact_boot_metadata_and_headers(self):
        release = self.fixture(1)
        for distro in ('fedora', 'ubuntu'):
            with self.subTest(distro=distro):
                roots, name, actual, version, support_version = self.stage(distro, distro)
                self.assertEqual(actual, release)
                self.assertEqual((version, support_version), ('7.3.12-1', '20261013.1'))
                modules = roots['kernel'] / f'usr/lib/modules/{release}'
                flash_dtb = roots['kernel'] / f'usr/lib/linux-image-{release}/qcom/{package.DTB}'
                if distro == 'ubuntu':
                    self.assertEqual(flash_dtb.read_bytes(), (modules / 'dtb/qcom' / package.DTB).read_bytes())
                else:
                    self.assertFalse(flash_dtb.exists())
                data = json.loads((modules / 'zenbook-a16-boot.json').read_text())
                self.assertEqual(data['package_family'], 'zenbook-a16')
                self.assertEqual(data['kernel_sha256'], hashlib.sha256((roots['kernel'] / f'boot/vmlinuz-{release}').read_bytes()).hexdigest())
                self.assertTrue((modules / 'build/Makefile').is_file())
                self.assertFalse((modules / 'omarchy-a16-dsp-abi').exists())
                self.assertTrue((roots['support'] / 'usr/lib/zenbook-a16/package-kernel').is_file())
                self.assertTrue((roots['support'] / 'usr/lib/zenbook-a16/activate-hardware').is_file())
                self.assertTrue((roots['support'] / 'usr/share/zenbook-a16/51-glymur-ucm.conf').is_file())
                self.assertTrue((roots['support'] / 'usr/share/zenbook-a16/60-zenbook-a16-speakers.conf').is_file())
                self.assertTrue((roots['support'] / 'usr/share/zenbook-a16/remoteproc-blacklist.conf').is_file())
                self.assertFalse((roots['support'] / 'usr/share/omarchy-a16').exists())
                self.assertFalse((roots['support'] / 'usr/share/alsa/ucm2/Qualcomm/omarchy-a16').exists())
                self.assertTrue((roots['support'] / 'usr/share/zenbook-a16/libcamera/ipa/simple/ov02c10.yaml').is_file())
                self.assertTrue((roots['support'] / 'usr/share/zenbook-a16/libcamera/ipa/simple/hm1092.yaml').is_file())
                self.assertTrue((roots['support'] / 'usr/share/zenbook-a16/99-glymur-leds.rules').is_file())
                self.assertTrue((roots['support'] / 'usr/share/zenbook-a16/90-asus-zenbook-a16-power.rules').is_file())
                self.assertTrue((roots['support'] / 'usr/share/zenbook-a16/zenbook-a16-sleep').is_file())
                for retired in ('clk_ignore_unused', 'pd_ignore_unused', 'glymur_pci_skip=5', 'cma=128M'):
                    self.assertNotIn(retired, data['cmdline'])
                self.assertTrue((roots['support'] / 'usr/share/alsa/ucm2/conf.d/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA.conf').is_file())
                self.assertTrue((roots['support'] / 'usr/share/alsa/ucm2/conf.d/glymur/ASUSTeKCOMPUTERINC.-ZenbookA16UX3607OA-1.0-UX3607OA.conf').is_symlink())
                self.assertTrue((roots['support'] / 'usr/share/alsa/ucm2/Qualcomm/zenbook-a16/HiFi.conf').is_file())
                self.assertFalse((roots['support'] / 'usr/share/alsa/ucm2/Qualcomm/glymur/HiFi.conf').exists())
                self.assertFalse((roots['support'] / 'usr/share/alsa/ucm2/Qualcomm/glymur/glymur.conf').exists())
                self.assertFalse((roots['support'] / 'usr/lib/firmware').exists())
                if distro == 'fedora':
                    recipe = package.rpm_spec(roots, name, release, version, support_version)
                    self.assertIn('Requires(pre): zenbook-a16-support >= 20261013.1', recipe)
                    self.assertIn(f'Requires: {name} = 1:7.3.12-1\n', recipe)
                    self.assertIn('Recommends: lsp-plugins-lv2, pipewire-module-filter-chain-lv2', recipe)
                    self.assertIn('Provides: installonlypkg(kernel)', recipe)
                    self.assertIn('Provides: zenbook-a16-dsp-abi = 1', recipe)
                    self.assertNotIn('omarchy-a16-dsp-abi', recipe)
                    self.assertNotIn('kernel-uname-r =', recipe)
                    self.assertNotIn('Obsoletes:', recipe)
                    self.assertIn('%global __os_install_post %{nil}', recipe)
                    self.assertIn('%pre -n zenbook-a16-support\nbash -s -- --check', recipe)
                    self.assertIn('%post -n zenbook-a16-support\n/usr/lib/zenbook-a16/migrate-hooks\n/usr/lib/zenbook-a16/activate-hardware', recipe)
                    self.assertIn('/usr/share/dnf5/libdnf.conf.d/90-zenbook-a16.conf', recipe)
                    import fnmatch
                    mask = (roots['support'] / 'usr/share/dnf5/libdnf.conf.d/90-zenbook-a16.conf').read_text()
                    excluded = mask.split('excludepkgs=')[1].strip().split(',')
                    for stock in ('kernel', 'kernel-core', 'kernel-modules-extra', 'kernel-uki-dtbloader'):
                        self.assertTrue(any(fnmatch.fnmatch(stock, p) for p in excluded), stock)
                    for kept in (name, 'zenbook-a16-kernel', 'kernel-tools', 'kernel-headers'):
                        self.assertFalse(any(fnmatch.fnmatch(kept, p) for p in excluded), kept)
                else:
                    package.debian_controls(roots, name, release, version, support_version)
                    support = roots['support']
                    self.assertIn('initramfs-tools | dracut (>= 107-2)', (support / 'DEBIAN/control').read_text())
                    self.assertTrue((support / 'etc/initramfs-tools/hooks/zenbook-a16').is_file())
                    for hook in ('module-setup.sh', 'zenbook-a16-pre-udev.sh'):
                        self.assertTrue((support / 'usr/lib/dracut/modules.d/90zenbook-a16' / hook).is_file())
                    control = (roots['kernel'] / 'DEBIAN/control').read_text()
                    self.assertNotIn('Pre-Depends:', control)
                    self.assertIn('\nDepends: zenbook-a16-support (>= 20261013.1)', control)
                    self.assertIn('Provides: zenbook-a16-dsp-abi (= 1)\n', control)
                    self.assertNotIn('omarchy-a16-dsp-abi', control)
                    self.assertNotIn('Replaces:', control)
                    apt_keep = (roots['support'] / 'etc/apt/apt.conf.d/01zenbook-a16-keep-kernels').read_text()
                    self.assertIn('NeverAutoRemove', apt_keep)
                    import re as _re
                    patterns = _re.findall(r'"([^"]+)"', apt_keep)
                    for pkg_name in ('linux-image-7.3.0-zenbooka16-20261022-final1-a16pkg8+',
                                     'linux-image-7.4.0-rc1-next-20261103-zenbook-a16-a16pkg6+',
                                     'linux-image-7.3.12-a16pkg23+'):
                        self.assertTrue(any(_re.search(pat, pkg_name) for pat in patterns), pkg_name)
                    for script in ('preinst', 'postinst', 'prerm', 'postrm'):
                        subprocess.run(['sh', '-n', str(roots['kernel'] / 'DEBIAN' / script)], check=True)
                    for script in ('preinst', 'postinst'):
                        subprocess.run(['sh', '-n', str(roots['support'] / 'DEBIAN' / script)], check=True)
                    self.assertIn('bash -s -- --check', (roots['support'] / 'DEBIAN/preinst').read_text())
                    self.assertIn('Recommends: lsp-plugins-lv2, libspa-0.2-modules-extra', (roots['support'] / 'DEBIAN/control').read_text())
                    self.assertIn('/usr/lib/zenbook-a16/migrate-hooks && /usr/lib/zenbook-a16/activate-hardware', (roots['support'] / 'DEBIAN/postinst').read_text())

    def test_deb_preinst_checks_collisions_without_support(self):
        release = self.fixture(1)
        roots, name, _, version, support_version = self.stage('ubuntu', 'deb')
        package.debian_controls(roots, name, release, version, support_version)
        script = (roots['kernel'] / 'DEBIAN/preinst').read_text()
        self.assertNotIn('/usr/lib/zenbook-a16/', script)
        script = script.replace('/usr/lib/', f'{self.root}/usr/lib/').replace('/boot/', f'{self.root}/boot/')
        for action in ('install', 'upgrade'):
            subprocess.run(['sh', '-c', script, 'preinst', action], check=True)
        artifact = self.root / f'boot/vmlinuz-{release}'
        artifact.parent.mkdir()
        artifact.symlink_to('missing')
        for action in ('install', 'upgrade'):
            result = subprocess.run(['sh', '-c', script, 'preinst', action], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('Refusing to replace', result.stderr)

    def test_unconfigured_image_removal_without_support(self):
        release = self.fixture(1)
        roots, name, _, version, support_version = self.stage('ubuntu', 'deb')
        package.debian_controls(roots, name, release, version, support_version)
        initrd = self.root / f'boot/initrd.img-{release}'
        initrd.parent.mkdir()
        for filename in ('prerm', 'postrm'):
            script = (roots['kernel'] / 'DEBIAN' / filename).read_text()
            for prefix in ('/usr/lib/', '/boot/', '/var/lib/'):
                script = script.replace(prefix, str(self.root) + prefix)
            command = ['sh', '-c', script, filename, 'remove']
            subprocess.run(command, check=True)
            initrd.touch()
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('Reinstall zenbook-a16-support', result.stderr)
            initrd.unlink()

    def test_versions_and_tracking_name_follow_the_kernel(self):
        for recorded, version, tracking in (
                ('7.3.12+', '7.3.12-1', 'zenbook-a16-kernel'),
                ('7.4.0-rc6-next-20261211+', '7.4.0~rc6-1', 'zenbook-a16-kernel-rc'),
                ('7.4.0-next-20261221+', '7.4.0-1', 'zenbook-a16-kernel-rc')):
            with self.subTest(recorded=recorded):
                self.build.write_text(json.dumps({'release': recorded, 'promotion_date': '2026-10-13',
                                                  'source_tree': 'e' * 40}))
                release = self.fixture(1)
                roots, name, _, actual, support_version = self.stage('ubuntu', f'track-{version}-{tracking}')
                self.assertEqual(actual, version)
                self.assertTrue((roots['tracking'] / f'usr/share/doc/{tracking}/kernel-release').is_file())
                self.assertIn(f'\nName: {tracking}\n', package.rpm_spec(roots, name, release, actual, support_version))
                package.debian_controls(roots, name, release, actual, support_version)
                control = (roots['tracking'] / 'DEBIAN/control').read_text()
                self.assertIn(f'Package: {tracking}\nVersion: 1:{version}\n', control)
                self.assertIn('\nVersion: 20261013.1\n', (roots['support'] / 'DEBIAN/control').read_text())
        self.build.write_text(json.dumps({'release': 'next+', 'promotion_date': '2026-10-13', 'source_tree': 'e' * 40}))
        with self.assertRaisesRegex(ValueError, 'invalid package identity'):
            package.write_metadata(self.bundle, self.build, 1)

    def test_revisions_have_disjoint_kernel_files(self):
        self.fixture(1)
        first = self.stage('fedora', 'first')
        self.fixture(2)
        second = self.stage('fedora', 'second')
        self.assertNotEqual(first[1], second[1])
        files = lambda root: {str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() or p.is_symlink()}
        self.assertFalse(files(first[0]['kernel']) & files(second[0]['kernel']))

    def test_camera_policy_is_per_build_and_preserves_legacy_metadata(self):
        release = self.fixture(1)
        metadata = self.bundle / f'lib/modules/{release}/zenbook-a16-boot.json'
        blacklist = 'modprobe.blacklist=i2c_qcom_cci,qcom_camss,ov02c10'
        self.assertIn(blacklist, json.loads(metadata.read_text())['cmdline'])
        self.assertNotIn('camera_enabled', json.loads(metadata.read_text()))
        build = json.loads(self.build.read_text())
        build['camera_enabled'] = True
        self.build.write_text(json.dumps(build))
        data = package.write_metadata(self.bundle, self.build, 1)
        self.assertEqual(data['cmdline'], [arg for arg in package.CMDLINE if arg != blacklist])
        self.assertEqual(data['dsp_policy'], 'pre-root-v1')
        self.assertIs(data['camera_enabled'], True)
        self.assertIn(blacklist, package.CMDLINE)
        build['camera_enabled'] = False
        self.build.write_text(json.dumps(build))
        self.assertIn(blacklist, package.write_metadata(self.bundle, self.build, 1)['cmdline'])
        for value in ('false', 1, None):
            with self.subTest(value=value):
                build['camera_enabled'] = value
                self.build.write_text(json.dumps(build))
                before = metadata.read_bytes()
                with self.assertRaisesRegex(ValueError, 'camera_enabled must be a boolean'):
                    package.write_metadata(self.bundle, self.build, 1)
                self.assertEqual(metadata.read_bytes(), before)

    @unittest.skipUnless(shutil.which('rpmbuild') and shutil.which('rpm'), 'RPM build tools required')
    def test_native_rpm_tools_build_arm_packages_and_reject_x86_target(self):
        self.fixture(1)
        output = self.root / 'rpms'
        with patch.dict(os.environ, self.env), patch.object(package.subprocess, 'check_output', side_effect=self.dt_tools):
            package.build_packages(self.bundle, output, 'fedora')
        packages = list(output.glob('*.rpm'))
        self.assertEqual(len(packages), 3)
        for path in packages:
            self.assertEqual(subprocess.check_output(
                ['rpm', '-qp', '--qf', '%{ARCH}', str(path)], text=True), 'aarch64')
        versions = {subprocess.check_output(['rpm', '-qp', '--qf', '%{NAME} %{EPOCHNUM}:%{VERSION}-%{RELEASE}', str(path)], text=True)
                    for path in packages}
        self.assertEqual(versions, {'zenbook-a16-kernel 1:7.3.12-1', 'kernel-zenbook-a16-7.3.12-a16pkg1+ 1:7.3.12-1',
                                    'zenbook-a16-support 0:20261013.1-1'})
        roots, name, release, version, support_version = self.stage('fedora', 'wrong-target')
        spec = self.root / 'wrong-target.spec'
        spec.write_text(package.rpm_spec(roots, name, release, version, support_version))
        result = subprocess.run(['rpmbuild', '-bb', '--target', 'x86_64',
                                 '--define', f'_topdir {self.root}', str(spec)],
                                capture_output=True, text=True, env={**os.environ, 'LC_ALL': 'C'})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Architecture is not included: x86_64', result.stderr)

    def test_tampered_image_config_and_headers_fail_before_staging(self):
        release = self.fixture(1)
        for target in (self.bundle / f'vmlinuz-{release}', self.bundle / f'config-{release}',
                       self.bundle / f'lib/modules/{release}/build/include/config/kernel.release'):
            with self.subTest(target=target.name):
                original = target.read_bytes()
                target.write_bytes(b'wrong')
                with self.assertRaises((ValueError, OSError)):
                    self.stage('fedora', 'bad')
                self.assertFalse((self.root / 'bad').exists())
                target.write_bytes(original)

    def test_external_module_symlink_rejected(self):
        release = self.fixture(1)
        (self.bundle / f'lib/modules/{release}/outside').symlink_to(self.build)
        with self.assertRaisesRegex(ValueError, 'escapes'):
            self.stage('fedora', 'bad')

    def test_no_baseline_replacement_identity(self):
        self.fixture(1)
        marker = self.bundle / 'usr/share/doc/linux-zenbook-a16/kernel-release'
        marker.write_text(json.loads(self.build.read_text())['release'])
        with self.assertRaisesRegex(ValueError, 'baseline identity'):
            self.stage('fedora', 'bad')


class Lifecycle(unittest.TestCase):
    def test_existing_kernel_artifact_stops_before_firmware_or_boot_changes(self):
        release = '7.3-ZenbookA16-a16pkg1+'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'lifecycle.sh'
            script.write_text((HERE / 'package-kernel.sh').read_text().replace('/usr/lib/', str(root / 'usr/lib') + '/').replace('/boot/', str(root / 'boot') + '/'))
            check = root / 'usr/lib/zenbook-a16/check-release'
            check.parent.mkdir(parents=True)
            check.write_text((HERE / 'check-release.sh').read_text().replace('/boot/', f'{root}/boot/'))
            check.chmod(0o755)
            artifact = root / f'boot/vmlinuz-{release}'
            artifact.parent.mkdir()
            artifact.write_bytes(b'working kernel')
            result = subprocess.run(['bash', str(script), 'pre', 'fedora', release], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('Refusing to replace', result.stderr)
            self.assertEqual(artifact.read_bytes(), b'working kernel')

    def test_running_and_saved_rollback_kernels_cannot_be_removed(self):
        release = '7.3-ZenbookA16-a16pkg1+'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'lifecycle.sh'
            script.write_text((HERE / 'package-kernel.sh').read_text().replace('/var/lib/', str(root / 'var/lib') + '/'))
            uname = root / 'uname'
            uname.write_text('#!/bin/sh\nprintf "%s\\n" "$RUNNING"\n')
            uname.chmod(0o755)
            env = os.environ | {'PATH': str(root) + os.pathsep + os.environ['PATH'], 'RUNNING': release}
            result = subprocess.run(['bash', str(script), 'remove-check', 'ubuntu', release], env=env, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('running A16 kernel', result.stderr)
            state = root / 'var/lib/zenbook-a16/rollback.json'
            state.parent.mkdir(parents=True)
            state.write_text(json.dumps({'kernel': '/boot/vmlinuz-' + release}))
            result = subprocess.run(['bash', str(script), 'remove-check', 'ubuntu', release], env=env | {'RUNNING': 'stock'}, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn('preserved rollback kernel', result.stderr)

    def test_failed_boot_generation_or_removal_restores_default_and_stops(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'package-kernel.sh'
            script.write_text((HERE / 'package-kernel.sh').read_text().replace(
                '/usr/lib/zenbook-a16/', str(root / 'usr/lib/zenbook-a16') + '/').replace('/etc/kernel/cmdline', str(root / 'cmdline')))
            (root / 'cmdline').write_text('root=UUID=test')
            for tool in ('check-firmware', 'migrate-hooks'):
                path = root / 'usr/lib/zenbook-a16' / tool
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('#!/bin/sh\necho ' + tool + ' >> "$TRACE"\n')
                path.chmod(0o755)
            commands = {'python3': 'echo "$*" >> "$TRACE"; exit 0',
                        'depmod': 'echo depmod >> "$TRACE"',
                        'dracut': 'echo dracut >> "$TRACE"; exit 23',
                        'update-initramfs': 'echo update-initramfs >> "$TRACE"; exit 23',
                        'kernel-install': 'echo kernel-install >> "$TRACE"; exit 91'}
            for name, body in commands.items():
                path = root / name
                path.write_text('#!/bin/sh\n' + body + '\n')
                path.chmod(0o755)
            trace = root / 'trace'
            for action, distro, failure in (('post', 'fedora', 23), ('post', 'ubuntu', 23),
                                            ('remove', 'fedora', 91), ('remove', 'ubuntu', 23)):
                with self.subTest(action=action, distro=distro):
                    trace.write_text('')
                    result = subprocess.run(['bash', str(script), action, distro, '7.3-ZenbookA16-a16pkg1+'],
                        env=os.environ | {'PATH': str(root) + os.pathsep + os.environ['PATH'], 'TRACE': str(trace)}, capture_output=True)
                    self.assertEqual(result.returncode, failure)
                    lines = trace.read_text().splitlines()
                    self.assertIn('restore-default', lines[-1])
                    if action == 'post':
                        self.assertNotIn('kernel-install', lines)
                        if distro == 'ubuntu':
                            self.assertEqual(lines[:2], ['migrate-hooks', 'check-firmware'])
                            self.assertIn('preserve-default ubuntu', lines[2])
                            self.assertIn(' managed ', lines[3])

    def test_fedora_initramfs_keeps_kernel_mtime_when_clock_is_behind(self):
        release = '7.3-ZenbookA16-a16pkg1+'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / 'lifecycle.sh'
            script.write_text((HERE / 'package-kernel.sh').read_text().replace('/usr/lib/', str(root / 'usr/lib') + '/').replace('/boot/', str(root / 'boot') + '/'))
            # dracut writes with a clock behind the build; 20-grub.install would delete an older initramfs.
            commands = {'python3': 'exit 0', 'depmod': 'exit 0',
                        'dracut': 'for a; do :; done; : > "$a"; touch -t 202610170000 "$a"',
                        'kernel-install': '[ ! "$4" -ot "$3" ] || exit 42'}
            for name, body in commands.items():
                path = root / name
                path.write_text('#!/bin/bash\n' + body + '\n')
                path.chmod(0o755)
            kernel = root / f'boot/vmlinuz-{release}'
            kernel.parent.mkdir()
            kernel.write_bytes(b'kernel')
            os.utime(kernel, (1795000000, 1795000000))
            result = subprocess.run(['bash', str(script), 'post', 'fedora', release], capture_output=True, text=True,
                                    env=os.environ | {'PATH': str(root) + os.pathsep + os.environ['PATH']})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual((root / f'boot/initramfs-{release}.img').stat().st_mtime, kernel.stat().st_mtime)

    def test_invalid_release_cannot_reach_native_tools(self):
        for release in ('../bad', '7.3-baseline+', '7.3-a16pkg0+', '7.3-a16pkg1+;bad'):
            result = subprocess.run(['bash', str(HERE / 'package-kernel.sh'), 'post', 'fedora', release], capture_output=True)
            self.assertEqual(result.returncode, 2)


if __name__ == '__main__':
    unittest.main()
