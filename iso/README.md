# Zenbook A16 live images and installation

`build-live-images.sh` assembles Fedora or Ubuntu live media around the recorded
A16 kernel, or patches an official Fedora aarch64 raw disk image (`fedora-raw`)
so you can flash an install directly without running Anaconda.
`zenbook-install-to-disk.sh` installs that bundle after the distro installer
has created the target system. These scripts require native aarch64 Linux; the
local regression tests do not establish hardware boot acceptance.

## Supported installation contract

- Build the bundle with `kernel/stable/build.sh` (or `kernel/rc/build.sh`). Its
  `lib/modules/$KREL/zenbook-a16-boot.json` records the exact kernel and DTB
  hashes, source tree, required boot settings and pre-root DSP policy.
- Existing bundles with installer-created ABI markers must be rebuilt. The
  installer and image builder cannot declare arbitrary kernels compatible.
- Use a mounted target root and its distro-generated literal `root=` command
  line, including encryption and subvolume settings. Btrfs subvolume roots
  require a separately mounted `/boot`; the historical A16 top-level boot-copy
  arrangement is rejected because its parity is not verified here.
- Generic Arch/Manjaro installation is unsupported by these hooks. Omarchy keeps
  its separate packaged kernel, UKI and transaction-ordering contract under
  `packaging/omarchy-a16-support/`.
- DMI-gated power management (`90-asus-zenbook-a16-power.rules`) and `s2idle`
  deep-sleep hooks (`zenbook-a16-sleep`) are staged by `install-hooks.sh` and
  linked by `activate-hardware.sh`. Legacy xHCI-unbinding (`glymur-resume-guard`)
  and `a16-wifi-pci` hooks are not installed.
  [Current hardware limits](../docs/current-build.md) still apply.

## Prepare a live image

Build the matching kernel bundle first, then stage the firmware and live initramfs:

```sh
export KREL="$(cat /path/to/new-output/bundle/usr/share/doc/linux-zenbook-a16/kernel-release)"
export STAGE="$HOME/glymur-images"
mkdir -p "$STAGE"
cp -a /path/to/new-output/bundle/. "$STAGE/"
DEST="$STAGE/firmware" iso/glymur-fetch-firmware.sh --from-linux /path/to/firmware
```

See [firmware requirements](../firmware/README.md). The source must contain the
actual A16 firmware requests; older Bluetooth filenames do not satisfy them.
`build-live-images.sh` and `zenbook-install-to-disk.sh` install A16 Wi-Fi
(`board-2.bin` or `board.bin`) and audio topology (`GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin`)
overrides uncompressed under `/lib/firmware/updates/` without overwriting
distro-owned files in `/lib/firmware/`, so `dnf upgrade` / `apt upgrade` of
`atheros-firmware` or `linux-firmware` preserves them across both Fedora and Ubuntu.
Build a non-host-only live initramfs with `dmsquash-live` (from `dracut-live` on
Fedora), matching modules and
the installed A16 DSP hook, and stage `systemd-bootaa64.efi` (from
`systemd-boot-unsigned` on Fedora):

```sh
sudo dracut --force --no-hostonly --add dmsquash-live --kver "$KREL" \
  "$STAGE/initramfs-live-$KREL.img"
cp /usr/lib/systemd/boot/efi/systemd-bootaa64.efi "$STAGE/"
```

If `--no-hostonly` pulls in Plymouth/XKB and produces an oversized live initramfs
(reported on Fedora 45 VMs), pass `--omit "i18n plymouth"` to `dracut`.

The builder checks inputs and required tools before modifying the live rootfs.

Place a Fedora KDE Live aarch64 ISO (`Fedora-*aarch64*.iso`) or Ubuntu Desktop
arm64 ISO (`ubuntu-*-desktop-arm64.iso`) under `$STAGE`. The Fedora target also needs
`dnf` and network access to add `dtc` to the live rootfs. Then run:

```sh
sudo -E bash iso/build-live-images.sh
# This branch defaults to fedora; explicit fedora, fedora-raw, ubuntu and --all work
# (--all builds the live targets: fedora and ubuntu).
```

Output is a compressed partitioned live disk image under `$STAGE/out-live/`.
Write it to a dedicated USB drive using a disk-image writer. It contains an
installer bundle inside the live root filesystem, independent of the mounted ESP.

## Build a raw flashable Fedora disk image (`fedora-raw`)

To bypass Anaconda and flash Fedora directly to a dedicated USB SSD or NVMe
drive, stage the kernel bundle and firmware under `$STAGE` as above and place
an official Fedora aarch64 raw disk image (for example
`Fedora-KDE-Desktop-Disk-44-1.7.aarch64.raw.xz` or
`Fedora-Workstation-Disk-*.aarch64.raw.xz`, or its uncompressed `.raw`) in
`$STAGE`. `fedora-raw` does not require `initramfs-live-$KREL.img` or
`systemd-bootaa64.efi`; host prerequisites add `xz`, `zstd`, `sfdisk`,
`udevadm`, `cmp` and `dnf` (with network access if `dtc`, `grubby`, `xz` or
`zstd` are missing from the target image).

If `$STAGE/rpms/` contains the exact three current A16 RPMs, they are installed
natively inside the image's chroot and checked against the staged kernel/DTB;
otherwise the loose bundle and hooks are installed directly. Both paths run
`activate-hardware --force` so non-A16 aarch64 build hosts still enable A16
audio, power and suspend configuration, convert Fedora's MBR disk table to GPT
with the ARM64 root partition GUID and `GrowFileSystem=yes` in
`/etc/repart.d/50-root.conf` so `systemd-repart` auto-expands the root
partition and filesystem on first boot, verify GRUB BLS boot artifacts with
`verify-boot.py`, and preserve Fedora's first-boot setup (`plasma-setup` /
`gnome-initial-setup`).

```sh
sudo -E bash iso/build-live-images.sh fedora-raw
```

Output is `$STAGE/out-live/fedora-glymur-kde-raw.img.zst` (or
`fedora-glymur-workstation-raw.img.zst`). Flash directly to a whole block
device:

```sh
zstdcat "$STAGE/out-live/fedora-glymur-kde-raw.img.zst" \
  | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync
```

This overwrites the entire target disk (not for dual-booting alongside Windows
on the same drive). As with the live images, build-time verification establishes
artifact consistency, not hardware boot acceptance.

## Install onto disk

1. Boot the live image and complete the distro's base installation.
2. Keep the target root and its boot/EFI filesystems mounted.
3. Run `sudo zenbook-install-to-disk /mnt/sysimage` for an Anaconda target,
   or supply the actual target mount. The desktop launcher can autodetect
   `/mnt/sysimage`, `/target` or `/mnt`.
4. Resolve any error before rebooting. Missing tools, incompatible artifacts,
   failed package installation, initramfs generation or verification stop the
   script. Existing kernel entries remain available for recovery. Running it
   again on the same target after a later failure checks the already installed
   packages instead of refusing them.
5. Reboot. If the disk does not start on its own, pick it in the firmware boot
   menu (Esc or F8), where it is listed as "Fedora (<disk model>)" or as a UEFI
   disk entry. Fedora KDE asks for the user account on this first boot.

The Fedora live image runs step 3 automatically as a `%post` script in
Anaconda's default kickstart (`/usr/share/anaconda/interactive-defaults.ks`)
and saves its output to `/var/log/zenbook-a16-install.log` on the installed
system; an error stops Anaconda with the message. The desktop launcher remains
for a manual run.

On Fedora, `zenbook-a16-support` hides distribution kernel updates (`kernel`,
`kernel-core`, `kernel-modules*`, `kernel-uki-*`, `kernel-devel*`) from `dnf`
and Discover with `/usr/share/dnf5/libdnf.conf.d/90-zenbook-a16.conf`, because
they cannot boot the A16. `kernel-tools` and `kernel-headers` still update. To
lift it, put an empty file with the same name in `/etc/dnf/libdnf5.conf.d/`.
If a distribution kernel is installed anyway, Fedora makes it the GRUB default
and the A16 kernel-install hook then restores the preserved A16 default.

On Fedora, the live image boots with `inst.noefi`, so Anaconda does not write
a firmware boot entry or change the boot order (its `efibootmgr` writes failed
on the A16). The firmware adds the "Fedora (<disk model>)" entry itself.

Dual boot with Windows: Windows stays first in the firmware boot order, and
the A16 firmware setup does not expose a boot-order list. Use the Esc boot
menu to pick Fedora (or adjust the boot order from Windows / UEFI fallback);
firmware updates may reset this. Nothing is signed for Secure Boot, so turn it
off first, and have the BitLocker recovery key ready if Windows is encrypted.

When the live session runs the installed kernel release, the installer makes
that kernel the GRUB default and the preserved rollback entry, because the
distribution kernel cannot boot the A16. Installing onto an already running
system keeps the existing default.

For a bundle containing native packages, keep exactly the current payload,
`zenbook-a16-support` and `zenbook-a16-kernel` (or `zenbook-a16-kernel-rc`)
packages in `rpms/` or `debs/`.
The installer verifies their package identities and checks the transaction before
writing target artifacts. Fedora uses RPM; Ubuntu uses target APT with downloads
and package removals disabled. Ubuntu needs an existing empty, unmounted `/mnt`
in the target for a temporary read-only package bind. Install missing distro
dependencies before running the installer.

Native packages own the kernel, matching build headers and boot support hooks;
their maintainer scripts generate boot artifacts. Firmware and the installer's
existing platform preferences remain separate. A loose bundle uses the direct-copy
path and does not install external-module build headers. Both paths
refuse any existing artifact for the same kernel release: build a new package
revision instead of overwriting a working release.

The target needs Python, `dtc`, `fdtget`, `findmnt` and its native kernel tools.
Fedora verification uses `lsinitrd`; Ubuntu uses `unmkinitramfs` and `grub-probe`.
The installer lists missing prerequisites before writing target artifacts.

## Persistent updates

Fedora's kernel-install hook stages the matching DTB and updates generated BLS
entries. Ubuntu emits identified A16 GRUB entries with matching DTBs. To boot
with the DSPs off, add `zenbook.a16.dsp=off` to the kernel line in GRUB (`e`).
Both initramfs adapters reuse the same readiness
policy: exact board match, DSP-off flag, remoteproc readiness, root-mount guard
and device settling. Fedora runs it at pre-mount; Ubuntu at init-premount.
Neither phase is described as running before udev.

New kernel packages must supply matching build metadata. Hooks act on identified
A16 kernels; they cannot apply source patches to installed binary kernels. They
preserve the distro's root options and apply the exact build's additional boot
settings. The current development policy retains `selinux=0` and other recorded
workarounds; that is not a production security or power-management endorsement.

The verifier checks actual arm64 images, matching hashes, enabled SoundWire
keep-active properties, extracted DSP firmware and complete intended boot entries.
Passing it establishes artifact consistency, not successful boot or suspend.
The older v7.1 builders and one-time repository assembly script were retired;
their historical versions remain in Git.
