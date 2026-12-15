# Kernel Packages

Active kernel build recipes are organized into two maintained tracks (`stable` and `rc`), alongside the standalone Arch Linux `7.2.10` recipe (`arch-7.2.10`). Retired bringup recipes (`rc3-*`, `rc5-202610*`) live under [`../archive/kernel/`](../archive/kernel/).

| Directory | Track | Upstream Base | Patches | Replayed Source Tree | Status |
|---|---|---|---:|---|---|
| [`stable/`](stable/README.md) | **Stable Release Track** (`main`) | Linux `v7.3.9` (`d88db0afbbce4f1e9d73fcd16ec4ed872b6a5bc5`) | [246](../patches/stable/README.md) | `7aa4fddd4deb56ed5cc69b4540fbbe5ddd820edf` | `pkg18` (EAS `schedutil` default, PCIe PHY thermal recalibration + speed-switch wait, USB3 PLL tuning + Type-C root-hub wake `#19`, DPU SSPP handover, 17 upstream stability backports, EC post-suspend fan fix, SoCCP GIO RTC + `rtcwake`); `pkg17` is the fallback. |
| [`rc/`](rc/README.md) | **RC / Upstream Development Track** (`rc`) | Linux `next-20261211` (`b9e6e52465c9671bf006314041a9f8fd5277f9b1`, `v7.4-rc6`) | [157](../patches/rc/README.md) | `4dc829ab5f4785d3d07e3f12cfb06a7a8361485c` | Mirrors `stable`'s `pkg18` queue onto `next-20261211` (`PACKAGE_REVISION=4`), plus PDC extended SPI lid fix (`0182`) and `qmp_combo` `pipe_clk` suspend-WARN fix (`0192`). |
| [`arch-7.2.10/`](arch-7.2.10/BUILD-AND-UPGRADE.txt) | **Arch Linux 7.2.10 Recipe** | Linux `v7.2.10` | 127 | `4d6a5f56ffa9571ec5b5f053ecbe4861c158b2b2` | Standalone `PKGBUILD` generator with side-by-side UKI and header support. |
| [`../archive/kernel/`](../archive/kernel/) | **Retired Snapshots** | `v7.3-rc3` / `v7.3-rc5` | — | Historical | Retained `rc3-20260919`, `rc5-20261002`, `rc5-20261008`, `rc5-20261013`, and `rc5-20261031` recipes. |

## Replay and Build Commands

```sh
# Stable track (Linux 7.3.9, 246 patches):
python3 kernel/stable/replay.py /path/to/linux
JOBS=4 PACKAGE_REVISION=18 ./kernel/stable/build.sh /path/to/linux /path/to/stable-output

# RC track (Linux 7.4-rc6 linux-next next-20261211, 157 patches):
python3 kernel/rc/replay.py /path/to/linux
JOBS=4 PACKAGE_REVISION=4 ./kernel/rc/build.sh /path/to/linux /path/to/rc-output

# Replay both tracks with forward and reverse index checks:
python3 scripts/ci.py --replay-only --track both --linux-git /path/to/linux
```

Each `build.sh` verifies source checksums and tree identity in a temporary Git index, creates an isolated worktree, builds `Image`, modules, `glymur-asus-zenbook-a16-ux3607oa.dtb` (verifying `qcom,keep-runtime-active;` via `dtc`), external-module headers, and distro packages (`BUILD_RPM=1` for Fedora RPMs, `BUILD_DEB=1` for Ubuntu/Debian DEBs, `STAGE_BUNDLE=1` for the portable bundle). New builds append `-a16pkgN+` so they never overwrite an installed fallback kernel.

See the [package contract](../packaging/zenbook-a16-kernel/README.md), [track policy](../docs/kernel-tracks.md), and [board firmware guide](../firmware/README.md).
