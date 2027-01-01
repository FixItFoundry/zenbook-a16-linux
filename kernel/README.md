# Kernel Packages

Active kernel build recipes are organized into two maintained tracks (`stable` and `rc`), alongside the standalone Arch Linux `7.2.10` recipe (`arch-7.2.10`). Retired bringup recipes (`rc3-*`, `rc5-202610*`) live under [`../archive/kernel/`](../archive/kernel/).

| Directory | Track | Upstream Base | Patches | Replayed Source Tree | Status |
|---|---|---|---:|---|---|
| [`stable/`](stable/README.md) | **Stable Release Track** (`main`) | Linux `v7.3.11` (`5e357b17c0c27529e0b1b9f1cf9abac3050b4d6f`) | [363](../patches/stable/README.md) | `34e249c9ccd95a70164fa1cbcdaa6809742dcf3a` | `pkg24` (Linux sets the firmware clock, mainline fixes) on top of `pkg23` (USB-C display hotplug and link recovery, camera regulator v11), `pkg22` (TPM 2.0, EFI variable writes, HDMI colour depth, battery driver loop fix), `pkg21` (deep sleep while audio plays, external DisplayPort DSC), `pkg20` (full NVMe speed, experimental HDR output) and `pkg19` (SoundWire + LPASS pinctrl system sleep and `s2idle` deep sleep, 3.5 mm headset, USB-C display wake/recovery `#22`/`#20`, hardware mic mute, BTF); `pkg23` is the fallback. |
| [`rc/`](rc/README.md) | **RC / Upstream Development Track** (`rc`) | Linux `next-20261211` (`b9e6e52465c9671bf006314041a9f8fd5277f9b1`, `v7.4-rc6`) | [298](../patches/rc/README.md) | `e1c89eb387ead827af951f0d9d608f8313e54949` | Mirrors `stable`'s `pkg24` queue onto `next-20261211` (`PACKAGE_REVISION=10`) with Qualcomm's MST and DSC series for USB-C displays, plus PDC extended SPI lid fix (`0182`), `qmp_combo` `pipe_clk` suspend-WARN fix (`0192`) and SDCA/`wcd9378` jack fixes (`0203`–`0205`, `0283`). |
| [`arch-7.2.10/`](arch-7.2.10/BUILD-AND-UPGRADE.txt) | **Arch Linux 7.2.10 Recipe** | Linux `v7.2.10` | 127 | `4d6a5f56ffa9571ec5b5f053ecbe4861c158b2b2` | Standalone `PKGBUILD` generator with side-by-side UKI and header support. |
| [`../archive/kernel/`](../archive/kernel/) | **Retired Snapshots** | `v7.3-rc3` / `v7.3-rc5` | — | Historical | Retained `rc3-20260919`, `rc5-20261002`, `rc5-20261008`, `rc5-20261013`, and `rc5-20261031` recipes. |

## Replay and Build Commands

```sh
# Stable track (Linux 7.3.11, 363 patches):
python3 kernel/stable/replay.py /path/to/linux
JOBS=4 PACKAGE_REVISION=19 ./kernel/stable/build.sh /path/to/linux /path/to/stable-output

# RC track (Linux 7.4-rc6 linux-next next-20261211, 298 patches):
python3 kernel/rc/replay.py /path/to/linux
JOBS=4 PACKAGE_REVISION=5 ./kernel/rc/build.sh /path/to/linux /path/to/rc-output

# Replay both tracks with forward and reverse index checks:
python3 scripts/ci.py --replay-only --track both --linux-git /path/to/linux
```

Each `build.sh` verifies source checksums and tree identity in a temporary Git index, creates an isolated worktree, builds `Image`, modules, `glymur-asus-zenbook-a16-ux3607oa.dtb` (verifying `qcom,keep-runtime-active;` via `dtc`), external-module headers, and distro packages (`BUILD_RPM=1` for Fedora RPMs, `BUILD_DEB=1` for Ubuntu/Debian DEBs, `STAGE_BUNDLE=1` for the portable bundle). New builds append `-a16pkgN+` so they never overwrite an installed fallback kernel.

See the [package contract](../packaging/zenbook-a16-kernel/README.md), [track policy](../docs/kernel-tracks.md), and [board firmware guide](../firmware/README.md).
