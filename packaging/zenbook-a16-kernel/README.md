# Managed A16 kernel packages

Fedora and Ubuntu use the same verified kernel payload. Arch uses the split
kernel and support package workflow with post-install hooks.
RPM install, boot and removal pass on Fedora 45. The Ubuntu
26.10 scripts have fixture coverage for install, upgrade, removal and purge.
The RC kernel still needs hardware testing.

## Build without installing

Two recipes are maintained: [`kernel/stable`](../../kernel/stable/README.md)
(Linux 7.3.11) and [`kernel/rc`](../../kernel/rc/README.md) (`next-20261211`).
Each builder applies its patch queue to a staged index without making commits,
preserving HEAD at the pinned upstream base.

Run from this repository on a native aarch64 Linux build machine. Supply a kernel
Git repository containing the pinned base named in the recipe's `build.json`.
The output directory must not exist for a fresh build. The helper creates a separate
source worktree. After fixing a build or packaging error, repeat the command with
`--resume` before `/path/to/linux`, keeping the same environment and output path.
Resume reuses the clean, fully patched source, saved configuration and build objects;
it refuses source changes, unrelated worktrees and incomplete patch application.

```sh
# Fedora:
JOBS=4 PACKAGE_REVISION=20 BUILD_RPM=1 BUILD_DEB=0 \
  ./kernel/stable/build.sh /path/to/linux /path/to/fedora-build

# Ubuntu:
JOBS=4 PACKAGE_REVISION=20 BUILD_RPM=0 BUILD_DEB=1 \
  ./kernel/stable/build.sh /path/to/linux /path/to/ubuntu-build
```

Both builds require Python, `dtc`, `fdtget`, GNU coreutils and the kernel's compiler,
libelf/OpenSSL development files, bison, flex, bc, pahole (`dwarves` on Fedora), Perl and rsync.
Builds do not install packages, generate host boot entries or change the default.
`BUILD_RPM=0 BUILD_DEB=0` stages only the portable bundle. Packages go in
`bundle/rpms/` or `bundle/debs/`.

On Ubuntu 26.10, the support package works with either `initramfs-tools` or
`dracut` (107-2 or newer). Both provide the `update-initramfs` command.
The kernel package also installs the board DTB under
`/usr/lib/linux-image-<release>/qcom/` so `flash-kernel` can find it when
the initramfs is updated.

The release ends in `-a16pkgN+`, replacing the recipe's final `+`, so its modules
cannot overwrite the installed baseline. Increase `PACKAGE_REVISION` for each
new rebuild; never distribute different bytes with the same release identity.
This is a source/configuration rebuild, not a promise of byte-identical binaries.

## Package ownership and post-install hook updates

Each native build produces three packages:

| Package | Owns |
|---|---|
| `kernel-zenbook-a16-<release>` (Fedora), `linux-image-<release>` (Ubuntu) | Versioned Image, modules, build headers, config, DTB, boot metadata, and `zenbook-a16-dsp-abi = 1` capability |
| `zenbook-a16-support` | Scoped initramfs hooks, boot generation, verification, rollback helpers, staged ALSA UCM2/WirePlumber/libcamera/power-udev/`systemd-sleep` configs, and `activate-hardware` post-install hook |
| `zenbook-a16-kernel` (stable), `zenbook-a16-kernel-rc` (rc) | Dependency on the exact current payload version |

From `pkg23` / rc `pkg9` on, the kernel and tracking packages are versioned by kernel
and package number (`7.3.12-23`, `7.4.0~rc6-9`) and carry `Epoch: 1`, because the older
date versions sort higher. The epoch can never be dropped. `zenbook-a16-support` is
shared by both tracks and keeps its date version (`20261229.22`), taken from
`promotion_date` in `build.json`.

`zenbook-a16-kernel` from rc `pkg8` or older is not replaced by `zenbook-a16-kernel-rc`.

Package names use the lowercase release; files retain its original spelling.
Headers live at `/usr/lib/modules/<release>/build`. Metadata there records the
source tree, release, package family/version, Image/DTB/config hashes, command line
and DSP policy. Packaging rejects missing/mismatched headers or artifacts.

The optional boolean build field `camera_enabled` defaults to false. When true,
metadata omits the legacy camera blacklist and records the flag so boot hooks
remove camera modules from inherited `modprobe.blacklist`/`module_blacklist`
lists while preserving other blocked modules. Recipes without the field keep
their existing metadata and boot policy.

A tracking-package upgrade adds a new payload package rather than replacing the
previous payload. It also updates shared support hooks and runs `activate-hardware`
in post-install to link UX3607OA audio/platform configs into `/etc` and conditionally
unmask `/dev/tpm0` and `/dev/tpmrm0` when `CONFIG_TCG_QCOM_TPM_QSEE` (or `CONFIG_TCG_QCOM`) is
enabled in the kernel config. Fedora marks payloads as install-only; Ubuntu supplies an APT never-auto-remove
rule for this family. There is no automatic kernel pruning. Fedora refuses removal
of the running or recorded rollback kernel. Ubuntu uses `linux-check-removal`,
which normally prompts for a running kernel and can skip confirmation in
noninteractive environments. It does not check the A16 rollback record. Boot
another kernel and check the selected default before removing an image.

Future package-manager updates require publishing each rebuilt/tested set to a
signed RPM/APT repository. No repository is configured or published here. A new
upstream source needs patch replay, conflict resolution and testing before a new
package is built. A post-install hook cannot apply these C/DTS patches to a binary
Fedora or Ubuntu kernel. Stock kernels bypass the A16 hooks.

## Boot and rollback contract

Install all three packages together. The live installer checks package
identities and dependency resolution first. Firmware
is supplied separately and must pass `glymur-fetch-firmware.sh --check`; these
packages do not replace the installer's audio/platform setup.

Fedora checks for release collisions before unpacking. Ubuntu image DEBs use
the four maintainer scripts and trigger declaration from the Ubuntu Kernel
Team's `linux-image-7.3.0-27-generic` (7.3.0-27.27, GPL-2.0-only). The copies
in [ubuntu/](ubuntu/) come from `/var/lib/dpkg/info/linux-image-7.3.0-27-generic.*`.
The packager substitutes the exact kernel release, including its case and
trailing `+`. Reinstalling the same DEB follows dpkg's upgrade path.

The Ubuntu image can unpack before support. Its `linux-update-<release>`
trigger runs the kernel hooks after support is configured. The early A16 hook
checks firmware, preserves the boot selection and activates hardware before
initramfs generation. The late hook verifies the result after GRUB updates.
After correcting a configuration failure, retry with `sudo dpkg --configure -a`.

Ubuntu runs removal hooks directly. The A16 prerm hook cleans up the board DTB
backup and matching links left by `flash-kernel`. Updated support also routes
older images' `package-kernel` removal calls through the Ubuntu scripts.
Removal does not attempt to restore a potentially stale GRUB selection.

The packages save the existing default in `/var/lib/zenbook-a16/rollback.json`.
Fedora requires an
installed literal root command line in `/etc/kernel/cmdline`. Ubuntu derives it
from the selected installed entry when absent. Both require an existing kernel
and a resolvable boot entry; the package does not create a bootloader from scratch.
Btrfs subvolume roots require a separately mounted `/boot`. The current machine's
historical top-level boot-copy arrangement remains unsupported.

Ubuntu pins a stable version-specific GRUB ID in
`/etc/default/grub.d/99-zenbook-a16-default.cfg`; its generic newest-kernel entry
cannot serve as a rollback identity. Fedora restores its saved BLS selection.
The packages preserve the GRUB default when adding a kernel. Ubuntu updates
the generic kernel and initrd symlinks independently of that selection.
If restoration fails, the transaction reports an error. Choose a new
entry manually for testing; do not reboot after an unsuccessful verification.
Changing the saved default later requires reviewing the stored rollback policy;
subsequent A16 upgrades refuse a conflicting default.
If the pinned Ubuntu image disappears, the next DEB configuration can recover
an unchanged package-generated GRUB ID pin. It verifies the running managed
A16 kernel's GRUB entry, image, DTB and initramfs before recording it as the
rollback target. A saved entry, an edited pin or a failed verification requires
manual review.

To retire a pinned A16 kernel, first boot and test another managed A16 release.
For an unchanged ID pin, explicitly make the running release the new default
and rollback target before purging the old image.

```sh
sudo python3 /usr/lib/zenbook-a16/boot-artifacts.py adopt-running ubuntu &&
    sudo update-grub
```

Confirm the selected release in `/var/lib/zenbook-a16/rollback.json` and purge
only the old image. Keep support installed while any managed image remains.
If support was forcibly removed, reinstall it from the complete DEB set before
attempting removal.

To adopt a different default manually on Ubuntu, remove `/var/lib/zenbook-a16/rollback.json`
and `/etc/default/grub.d/99-zenbook-a16-default.cfg` before upgrading.

Only metadata-identified A16 kernels receive DSP setup and board-specific entries.
Missing or damaged metadata on a managed release is an error. Legacy global
hooks are removed only when their hashes match the exact previously shipped
files; modified copies block migration for review. Migration also refuses to
remove the old global blacklist while an existing DSP-off rescue entry lacks
`module_blacklist=qcom_q6v5_pas`; review that entry first. New rescue entries carry
both flags. A previous kernel remains the independent rollback option.

Package transactions are not atomic across firmware, boot files and their package
database. A failed post-install can leave a new package unpacked/unconfigured;
the earlier kernel remains installed and selected. Keep its complete boot files
and an independent recovery device. Distro-managed kernels remain subject to
their distro's retention policy.

## Arch and release acceptance

Reuse the shared Arch kernel/support ABI (`zenbook-a16-dsp-abi = 1`) and Limine
post-install hook workflow described in the
[Arch support package](../omarchy-a16-support/PKGBUILD.in). The optional
[standalone Arch build](../../kernel/arch-7.2.10/BUILD-AND-UPGRADE.txt) now has
versioned payloads, headers, metadata and UKI presets. It does not claim the shared
DSP ABI. Automatic standalone Limine updates remain blocked by external global
DTB selection; explicit UKI generation/signing and verification are required.

Before publishing a stable channel, test RPM upgrades between two A16 versions,
stock-kernel updates and physical rollback.
Current GPU acceptance, sleep, hibernate, camera and IR limits remain in the
[hardware record](../../docs/current-build.md). The retained `selinux=0` and other
development boot settings also need a release decision.

Local fixture check: `python3 packaging/zenbook-a16-kernel/test_package.py`.
