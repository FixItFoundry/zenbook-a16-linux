# Kernel Packages

Active kernel build recipes are organized into two maintained tracks (`stable` and `rc`), alongside the standalone Arch Linux `7.2.10` recipe (`arch-7.2.10`). Retired bringup recipes (`rc3-*`, `rc5-202610*`) live under [`../archive/kernel/`](../archive/kernel/).

| Directory | Track | Upstream Base | Patches | Replayed Source Tree | Status |
|---|---|---|---:|---|---|
| [`stable/`](stable/README.md) | **Stable Release Track** (`main`) | Linux `v7.3.6` (`1a0388846138eda9f6eb4258ff227a223afc2f52`) | [180](../patches/stable/README.md) | `ecb6c49f56d6a76a76aec361592cfb794b4a6326` | Feature-complete maintenance baseline (`pkg15` promoted default, 172-patch tree `cff377d4de09`; the 180-patch queue is the `pkg16` candidate with GMU v2, `glymur-phy-v3` v7, eDP retry v2, Iris UBSAN v2, SoundWire clock-stop wait v3, `qmp-combo` deadlock fix, `hid-asus` s2idle backlight, and MHI `oem_pk_hash` guard). |
| [`rc/`](rc/README.md) | **RC / Upstream Development Track** (`rc`) | Linux `next-20261127` (`e5aad2bdbbee783611d32599f89cea3f12f9593d`, `v7.4-rc4`) | [139](../patches/rc/README.md) | `0099f84d84000c6edbbe2d4eab0e816746369903` | Mirrors `stable`'s `pkg16` queue onto `next-20261127` (43 patches merged upstream, SoundWire recovery experiment dropped, GMU `sync_state` v2, QCE v13, `glymur-phy-v3` v7). |
| [`arch-7.2.10/`](arch-7.2.10/BUILD-AND-UPGRADE.txt) | **Arch Linux 7.2.10 Recipe** | Linux `v7.2.10` | 127 | `4d6a5f56ffa9571ec5b5f053ecbe4861c158b2b2` | Standalone `PKGBUILD` generator with side-by-side UKI and header support. |
| [`../archive/kernel/`](../archive/kernel/) | **Retired Snapshots** | `v7.3-rc3` / `v7.3-rc5` | — | Historical | Retained `rc3-20260919`, `rc5-20261002`, `rc5-20261008`, `rc5-20261013`, and `rc5-20261031` recipes. |

## Replay and Build Commands

```sh
# Stable track (Linux 7.3.6, 180 patches):
python3 kernel/stable/replay.py /path/to/linux
JOBS=4 PACKAGE_REVISION=16 ./kernel/stable/build.sh /path/to/linux /path/to/stable-output

# RC track (Linux 7.4-rc4 linux-next next-20261127, 139 patches):
python3 kernel/rc/replay.py /path/to/linux
JOBS=4 PACKAGE_REVISION=1 ./kernel/rc/build.sh /path/to/linux /path/to/rc-output

# Replay both tracks with forward and reverse index checks:
python3 scripts/ci.py --replay-only --track both --linux-git /path/to/linux
```

Each `build.sh` verifies source checksums and tree identity in a temporary Git index, creates an isolated worktree, builds `Image`, modules, `glymur-asus-zenbook-a16-ux3607oa.dtb` (verifying `qcom,keep-runtime-active;` via `dtc`), external-module headers, and distro packages (`BUILD_RPM=1` for Fedora RPMs, `BUILD_DEB=1` for Ubuntu/Debian DEBs, `STAGE_BUNDLE=1` for the portable bundle). New builds append `-a16pkgN+` so they never overwrite an installed fallback kernel.

See the [package contract](../packaging/zenbook-a16-kernel/README.md), [track policy](../docs/kernel-tracks.md), and [board firmware guide](../firmware/README.md).
