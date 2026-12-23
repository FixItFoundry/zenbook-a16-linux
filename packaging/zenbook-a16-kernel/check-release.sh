#!/bin/sh
set -eu
release=${1:?kernel release required}
# Even a reinstall must not replace a running or rollback kernel in place.
for path in "/usr/lib/modules/$release" "/boot/vmlinuz-$release" "/boot/dtb-$release" \
    "/usr/lib/linux-image-$release" "/boot/dtbs/$release" "/boot/glymur/$release.dtb" "/boot/config-$release" \
    "/boot/initramfs-$release.img" "/boot/initrd.img-$release"; do
    [ ! -e "$path" ] && [ ! -L "$path" ] || {
        echo "Refusing to replace $path; build with a new PACKAGE_REVISION." >&2
        exit 1
    }
done
