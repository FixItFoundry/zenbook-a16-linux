#!/usr/bin/env python3
"""Package a verified A16 build without installing it on the build host."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DTB = 'glymur-asus-zenbook-a16-ux3607oa.dtb'
EPOCH = 1
CMDLINE = ['selinux=0', 'asus_glymur_ec.fan_profile=2',
           'modprobe.blacklist=i2c_qcom_cci,qcom_camss,ov02c10']


def write_metadata(bundle, build_file, revision):
    build = json.loads(build_file.read_text())
    camera_enabled = build.get('camera_enabled', False)
    if not isinstance(camera_enabled, bool):
        raise ValueError('camera_enabled must be a boolean')
    cmdline = CMDLINE.copy()
    if camera_enabled:
        cmdline.remove('modprobe.blacklist=i2c_qcom_cci,qcom_camss,ov02c10')
    if revision < 1 or not build['release'].endswith('+'):
        raise ValueError('positive package revision and recorded + release required')
    release = build['release'][:-1] + f'-a16pkg{revision}+'
    support_version = build['promotion_date'].replace('-', '') + f'.{revision}'
    kernel = re.match(r'(\d+\.\d+\.\d+)(?:-(rc\d+))?[+-]', release)
    if not kernel or not re.fullmatch(r'[A-Za-z0-9.+-]+', release) or not re.fullmatch(r'\d{8}\.\d+', support_version):
        raise ValueError('invalid package identity')
    # "~" sorts a release candidate before the final release.
    version = kernel[1] + (f'~{kernel[2]}' if kernel[2] else '') + f'-{revision}'
    paths = {'kernel_sha256': bundle / f'vmlinuz-{release}',
             'dtb_sha256': bundle / DTB, 'config_sha256': bundle / f'config-{release}'}
    data = {'schema': 1, 'package_family': 'zenbook-a16', 'package_version': version,
            'support_version': support_version, 'kernel_release': release, 'source_tree': build['source_tree'],
            'dsp_policy': 'pre-root-v1', 'cmdline': cmdline}
    if camera_enabled:
        data['camera_enabled'] = True
    data.update({key: hashlib.sha256(path.read_bytes()).hexdigest() for key, path in paths.items()})
    (bundle / f'lib/modules/{release}/zenbook-a16-boot.json').write_text(json.dumps(data, indent=2) + '\n')
    return data


def copy(source, destination, mode=None):
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    if mode is not None:
        destination.chmod(mode)


def stage(bundle, output, distro):
    release = (bundle / 'usr/share/doc/linux-zenbook-a16/kernel-release').read_text().strip()
    if not re.fullmatch(r'[A-Za-z0-9.+-]+-a16pkg[1-9][0-9]*\+', release):
        raise ValueError('build a versioned package release; refusing the installed baseline identity')
    modules = bundle / f'lib/modules/{release}'
    spec = importlib.util.spec_from_file_location('verify_boot', REPO / 'packaging/zenbook-a16-hooks/boot-verify.py')
    verifier = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verifier)
    kernel, dtb = bundle / f'vmlinuz-{release}', bundle / DTB
    verifier.verify_image(kernel)
    verifier.verify_dtb(dtb)
    data = verifier.validate_kernel_metadata(bundle, release, kernel, dtb, modules)
    version, support_version = data.get('package_version', ''), data.get('support_version', '')
    if (data.get('package_family') != 'zenbook-a16'
            or not re.fullmatch(r'\d+\.\d+\.\d+(~rc\d+)?-[1-9][0-9]*', version)
            or not re.fullmatch(r'\d{8}\.[1-9][0-9]*', support_version)):
        raise ValueError('missing managed package identity')
    config = bundle / f'config-{release}'
    if data.get('config_sha256') != hashlib.sha256(config.read_bytes()).hexdigest():
        raise ValueError('kernel configuration hash mismatch')
    if not (modules / 'build/Makefile').is_file() or (modules / 'build').is_symlink():
        raise ValueError('matching external-module build headers are required')
    if (modules / 'build/include/config/kernel.release').read_text().strip() != release:
        raise ValueError('kernel build headers belong to another release')
    for path in modules.rglob('*'):
        if path.is_symlink() and not path.resolve().is_relative_to(modules.resolve()):
            raise ValueError(f'module/header symlink escapes staged build: {path}')
    suffix = re.sub(r'[^a-z0-9+.-]', '-', release.lower())
    name = ('kernel-zenbook-a16-' if distro == 'fedora' else 'linux-image-') + suffix
    roots = {kind: output / kind for kind in ('kernel', 'support', 'tracking')}
    for root in roots.values():
        root.mkdir(parents=True, exist_ok=False)
    payload = roots['kernel']
    shutil.copytree(modules, payload / f'usr/lib/modules/{release}', symlinks=True)
    copy(kernel, payload / f'boot/vmlinuz-{release}')
    for dest in (f'boot/dtb-{release}', f'boot/glymur/{release}.dtb',
                 f'boot/dtbs/{release}/qcom/{DTB}', f'usr/lib/modules/{release}/dtb/qcom/{DTB}'):
        copy(dtb, payload / dest)
    if distro == 'ubuntu':
        # Let postinst generate depmod indexes and postrm purge them
        module_dir = payload / f'usr/lib/modules/{release}'
        for pattern in ('modules.*.bin', 'modules.alias', 'modules.dep', 'modules.devname',
                        'modules.softdep', 'modules.symbols', 'modules.weakdep'):
            for index in module_dir.glob(pattern):
                index.unlink()
        # flash-kernel searches here before copying the DTB into /boot/dtbs.
        copy(dtb, payload / f'usr/lib/linux-image-{release}/qcom/{DTB}')
    copy(config, payload / f'boot/config-{release}')
    copy(REPO / 'LICENSE', payload / f'usr/share/doc/{name}/LICENSE')
    copy(modules / 'zenbook-a16-boot.json', payload / f'usr/share/doc/{name}/build.json')
    support = roots['support']
    subprocess.run(['bash', str(REPO / 'packaging/zenbook-a16-hooks/install-hooks.sh'),
                    '--root', str(support), '--distro', distro], check=True)
    copy(HERE / 'check-release.sh', support / 'usr/lib/zenbook-a16/check-release', 0o755)
    copy(HERE / 'package-kernel.sh', support / 'usr/lib/zenbook-a16/package-kernel', 0o755)
    copy(REPO / 'iso/glymur-fetch-firmware.sh', support / 'usr/lib/zenbook-a16/check-firmware', 0o755)
    copy(REPO / 'LICENSE', support / 'usr/share/doc/zenbook-a16-support/LICENSE')
    if distro == 'fedora':
        # Stock Fedora kernels cannot boot the A16; hide their updates from dnf and Discover (libdnf5).
        mask = support / 'usr/share/dnf5/libdnf.conf.d/90-zenbook-a16.conf'
        mask.parent.mkdir(parents=True)
        mask.write_text('[main]\nexcludepkgs=kernel,kernel-core,kernel-modules*,kernel-uki-*,kernel-devel*\n')
    if distro == 'ubuntu':
        copy(HERE / 'ubuntu/01-zenbook-a16', support / 'usr/share/kernel/postinst.d/01-zenbook-a16', 0o755)
        copy(HERE / 'ubuntu/zenbook-a16-dtb', support / 'usr/share/kernel/prerm.d/zenbook-a16-dtb', 0o755)
        # Older DEBs pass the kernel release to package-kernel for removal
        for filename in ('prerm', 'postrm'):
            ubuntu_script(support / 'usr/lib/zenbook-a16', filename, '${A16_RELEASE:?}')
        keep = support / 'etc/apt/apt.conf.d/01zenbook-a16-keep-kernels'
        keep.parent.mkdir(parents=True)
        keep.write_text('APT::NeverAutoRemove { "^linux-image-.*-a16pkg[0-9]+\\+$"; "^linux-image-.*-zenbooka16-.*$"; };\n')
    marker = roots['tracking'] / f'usr/share/doc/{tracking_name(release)}/kernel-release'
    marker.parent.mkdir(parents=True)
    marker.write_text(release + '\n')
    return roots, name, release, version, support_version


def tracking_name(release):
    # rc versions always sort above stable, so each track needs its own package.
    return 'zenbook-a16-kernel' + ('-rc' if re.search(r'-(rc\d|next-)', release) else '')


def script(action, distro, release):
    return f'/usr/lib/zenbook-a16/package-kernel {action} {distro} {release}'


def migration_check():
    migration = (REPO / 'packaging/zenbook-a16-hooks/migrate-hooks.sh').read_text()
    return "bash -s -- --check <<'A16_MIGRATE'\n" + migration + 'A16_MIGRATE\n'


def rpm_spec(roots, name, release, version, support_version):
    tracking = tracking_name(release)
    rpm_version, rpm_release = version.split('-')
    support_files = '\n'.join('/' + str(p.relative_to(roots['support']))
                              for p in sorted(roots['support'].rglob('*')) if p.is_file() or p.is_symlink())
    # Disable buildroot rewriting: modules already carry the kernel build's signatures.
    return f'''%global __os_install_post %{{nil}}
%global debug_package %{{nil}}
Name: {tracking}
# Versions up to pkg22 were dates, which sort above kernel versions. Never drop the epoch.
Epoch: {EPOCH}
Version: {rpm_version}
Release: {rpm_release}
Summary: Track the tested Zenbook A16 kernel
License: GPL-2.0-only
URL: https://github.com/FixItFoundry/zenbook-a16-linux
Source0: payload.tar
ExclusiveArch: aarch64
AutoReqProv: no
Requires: {name} = {EPOCH}:{version}

%description
Tracks a versioned kernel. Earlier kernel packages are retained for rollback.

%package -n {name}
Summary: Versioned Zenbook A16 kernel, modules, DTB and build headers
AutoReqProv: no
Requires: zenbook-a16-support >= {support_version}
Requires(pre): zenbook-a16-support >= {support_version}
Provides: installonlypkg(kernel)
Provides: zenbook-a16-dsp-abi = 1

%description -n {name}
Build-identified A16 kernel. Installing it preserves existing kernel versions.

%package -n zenbook-a16-support
Epoch: 0
Version: {support_version}
Release: 1
Summary: Zenbook A16 boot integration and verification
AutoReqProv: no
Requires: bash, coreutils, python3, kmod, util-linux, dtc, dracut, systemd, systemd-udev, grubby, grub2-tools, xz, zstd
Recommends: lsp-plugins-lv2, pipewire-module-filter-chain-lv2
Requires(pre): bash, coreutils

%description -n zenbook-a16-support
Scoped initramfs and boot hooks for managed A16 kernels. Firmware is not included.

%prep
%setup -q -c

%build

%install
mkdir -p %{{buildroot}}
cp -a kernel/. support/. tracking/. %{{buildroot}}/

%pre -n zenbook-a16-support
{migration_check().replace('%', '%%')}
%post -n zenbook-a16-support
/usr/lib/zenbook-a16/migrate-hooks
/usr/lib/zenbook-a16/activate-hardware

%pre -n {name}
{script('pre', 'fedora', release)}

%post -n {name}
{script('post', 'fedora', release)}

%preun -n {name}
if [ "$1" = 0 ]; then
  {script('remove-check', 'fedora', release)}
fi

%postun -n {name}
if [ "$1" = 0 ]; then
  {script('remove', 'fedora', release)}
fi

%files
%defattr(-,root,root,-)
/usr/share/doc/{tracking}

%files -n {name}
%defattr(-,root,root,-)
/usr/lib/modules/{release}
/boot/vmlinuz-{release}
/boot/config-{release}
/boot/dtb-{release}
/boot/dtbs/{release}
/boot/glymur/{release}.dtb
/usr/share/doc/{name}

%files -n zenbook-a16-support
%defattr(-,root,root,-)
{support_files}
'''


def ubuntu_script(directory, filename, release):
    # Preserve the case of the kernel release in Ubuntu hooks and the dpkg trigger
    stock = (HERE / 'ubuntu' / filename).read_text()
    path = directory / filename
    path.write_text(stock.replace('7.3.0-27-generic', release))
    path.chmod(0o644 if filename == 'triggers' else 0o755)


def debian_controls(roots, name, release, version, support_version):
    for kind, pkg in (('kernel', name), ('support', 'zenbook-a16-support'), ('tracking', tracking_name(release))):
        control_dir = roots[kind] / 'DEBIAN'
        control_dir.mkdir()
        # Debian dracut added update-initramfs in 107-2.
        relations = {'kernel': f'Depends: zenbook-a16-support (>= {support_version}), kmod, linux-base (>= 4.5ubuntu1~16.04.1), debianutils (>= 5.22)\nProvides: zenbook-a16-dsp-abi (= 1)\n',
                     'support': 'Depends: bash, coreutils, python3, kmod, linux-base, debianutils (>= 5.22), util-linux, device-tree-compiler, initramfs-tools | dracut (>= 107-2), udev, grub-common, grub2-common, xz-utils, zstd\nRecommends: lsp-plugins-lv2, libspa-0.2-modules-extra\n',
                     'tracking': f'Depends: {name} (= {EPOCH}:{version})\n'}[kind]
        (control_dir / 'control').write_text(
            f'Package: {pkg}\nVersion: {support_version if kind == "support" else f"{EPOCH}:{version}"}\nArchitecture: arm64\n'
            'Maintainer: Jesse Casco <jesse.casco@gmail.com>\n'
            'Section: kernel\nPriority: optional\n' + relations +
            'Homepage: https://github.com/FixItFoundry/zenbook-a16-linux\n'
            'Description: Managed Zenbook A16 kernel support\n'
            ' Versioned artifacts and scoped boot hooks; firmware is supplied separately.\n')
    for filename in ('preinst', 'postinst', 'prerm', 'postrm', 'triggers'):
        ubuntu_script(roots['kernel'] / 'DEBIAN', filename, release)
    for filename, body in [('preinst', 'case "$1" in\ninstall|upgrade)\n' + migration_check() + ';;\nesac\n'),
                           ('postinst', 'case "$1" in\nconfigure) /usr/lib/zenbook-a16/migrate-hooks && /usr/lib/zenbook-a16/activate-hardware ;;\nesac\n')]:
        path = roots['support'] / 'DEBIAN' / filename
        path.write_text('#!/bin/sh\nset -eu\n' + body)
        path.chmod(0o755)


def build_packages(bundle, output, distro):
    output.mkdir(parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix='a16-packaging-', dir=output.parent) as directory:
        work = Path(directory)
        roots, name, release, version, support_version = stage(bundle, work / 'payload', distro)
        if distro == 'fedora':
            for sub in ('BUILD', 'BUILDROOT', 'SPECS', 'SOURCES', 'RPMS', 'SRPMS'):
                (work / sub).mkdir()
            with tarfile.open(work / 'SOURCES/payload.tar', 'w') as archive:
                for kind, root in roots.items():
                    archive.add(root, arcname=kind)
            spec = work / 'SPECS/zenbook-a16.spec'
            spec.write_text(rpm_spec(roots, name, release, version, support_version))
            subprocess.run(['rpmbuild', '-bb', '--target', 'aarch64', '--define', f'_topdir {work}', str(spec)], check=True)
            packages = list((work / 'RPMS').rglob('*.rpm'))
            if len(packages) != 3:
                raise ValueError('expected kernel, support and tracking RPMs')
            for path in packages:
                shutil.copy2(path, output / path.name)
        else:
            debian_controls(roots, name, release, version, support_version)
            for kind, pkg in [('kernel', name), ('support', 'zenbook-a16-support'), ('tracking', tracking_name(release))]:
                subprocess.run(['dpkg-deb', '--root-owner-group', '--build', str(roots[kind]),
                                str(output / f'{pkg}_{support_version if kind == "support" else version}_arm64.deb')], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    metadata = commands.add_parser('metadata')
    metadata.add_argument('bundle', type=Path)
    metadata.add_argument('build_file', type=Path)
    metadata.add_argument('revision', type=int)
    build = commands.add_parser('build')
    build.add_argument('distro', choices=('fedora', 'ubuntu'))
    build.add_argument('bundle', type=Path)
    build.add_argument('output', type=Path)
    args = parser.parse_args()
    if args.command == 'metadata':
        write_metadata(args.bundle, args.build_file, args.revision)
    else:
        build_packages(args.bundle.resolve(), args.output.resolve(), args.distro)


if __name__ == '__main__':
    main()
