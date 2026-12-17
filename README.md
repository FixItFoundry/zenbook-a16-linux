# Linux on the ASUS Zenbook A16 (`UX3607OA`)

[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20me%20a%20coffee-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/jcasco)

**Packaging, kernel delivery, and upstream contributor bridge for the ASUS Zenbook A16 UX3607OA**, powered by Qualcomm Snapdragon X2 Elite Extreme (`glymur`).

![Zenbook A16 running Linux](img/screenshot_20260816_080455.png)

## Project Status: Maintenance & Weekly Upstream Sync

Core hardware bringup on the ASUS Zenbook A16 (`UX3607OA`) is **feature-complete on Linux `7.3.9`** (`stable`, package revision 18). All primary laptop subsystems—built-in 3K 120 Hz OLED eDP, three simultaneous displays (eDP + HDMI + USB-C DP), HDMI/USB-C DP audio, 4× WSA884x speakers, internal DMICs, hardware video decode/encode (`iris`), RGB + IR cameras with IR emitter, Wi-Fi 7, QCC2072 Bluetooth, Adreno X2 GPU, EC fan control (including post-suspend recovery), SoCCP GIO RTC + `rtcwake`, Energy-Aware Scheduling (`schedutil` default), PCIe PHY thermal recalibration, SPEL power reporting, USB3 (including cold reverse-orientation plugs under `power/control=auto`), and `s2idle` suspend/resume (without `clk_ignore_unused`, `pd_ignore_unused`, or `glymur_pci_skip=5`)—are working and verified on hardware. Since `pkg15`, `s2idle` no longer reaches the `CXSD`/`AOSD`/`DDR` collapse that `pkg13`/`pkg14` did; that regression is under investigation.

Day-to-day work has moved to **upkeep and maintenance**:
- Checking upstream (`7.3.y` stable, `linux-next`, `qcom-next`, `linux-arm-msm` LKML, and `omacom/omarchy-pkgs`) weekly.
- Retiring local patches as mainline absorbs them and upstreaming remaining clean fixes.
- Building and shipping updated kernel packages for Fedora/Ubuntu A16 users.

Remaining optional/minor items: packaging the queued HDR output (`0315`–`0316`, [HDR](docs/hdr.md)), 3.5 mm WCD9378 headset playback (the jack and SDCA codec are carried in `pkg17`), USB4 host-router DT nodes, GPU zap shader TrustZone signing (fallback works), tracking `linux-next` on the `rc` development track (`7.4-rc`), monitoring load-correlated USB-C PD-hub resets under heavy draw, and confirming that `pkg17`'s eDP PHY v8 v2 (`0002`–`0003`) ends the rare black-screen flicker after a marginal link-training pass (a DPMS off/on cycle or refresh-rate change still recovers it).

---

## Why This Repository Pivoted: Packaging Layer + Upstream Track

Qualcomm is actively developing Snapdragon X2 (`glymur`) laptop support upstream across [`qcom-next`](https://github.com/qualcomm-linux/kernel/tree/qcom-next), [`laptops-kernel/topic/glymur-laptops`](https://github.com/linux-msm/laptops-kernel), and `linux-arm-msm` on LKML. Instead of maintaining an isolated out-of-tree fork, this repository serves as:

1. **A Distro Packaging & Update Layer**: Delivers side-by-side installable **Fedora RPMs**, **Ubuntu/Debian DEBs**, and portable bundles alongside early-DSP initramfs barriers (`dracut`, `initramfs-tools`), verified DTBs (`qcom,keep-runtime-active;`), ALSA UCM2 / WirePlumber audio routing, DMI-gated power/sleep rules (`90-asus-zenbook-a16-power.rules`, `zenbook-a16-sleep`), and firmware verification tools.
2. **A Two-Track Kernel Bridge (`stable` & `rc`)**:
   - **`stable` ([`kernel/stable/`](kernel/stable/README.md) + [`patches/stable/`](patches/stable/README.md))**: Pinned to **Linux `v7.3.9`** (`d88db0afbbce4f1e9d73fcd16ec4ed872b6a5bc5`) with 246 residual backported and local patches (`9d32eba137fd335c5e4701cf65d004b4e4712863`). `pkg18` has the first 244; the HDR pair `0315`–`0316` is not in a package yet (`pkg17` kept as fallback). Aligned with **`linux-omarchy 7.3`**.
   - **`rc` ([`kernel/rc/`](kernel/rc/README.md) + [`patches/rc/`](patches/rc/README.md))**: Pinned to **Linux `v7.4-rc6` `linux-next` (`next-20261211`, `b9e6e52465c9671bf006314041a9f8fd5277f9b1`)** with 159 residual patches (`1f8a7b0ab584b06255b7404e7dfc421c90a00665`; `PACKAGE_REVISION=4` has the first 157), mirroring `stable` (`pkg18`). Used for validating LKML series and tracking `linux-next`.

---

## Quick Start: Install, Upgrade, or Build

### 1. Build Kernel Packages (`RPM`, `DEB`, or Portable Bundle)

Supply any Linux Git repository containing the pinned base commit (`v7.3.9` for `stable`, `next-20261211` / `v7.4-rc6` for `rc`):

```sh
# Replay and verify both tracks in a temporary Git index (no checkout changes):
python3 scripts/ci.py --replay-only --track both --linux-git /path/to/linux.git

# Build the Linux 7.3.9 Stable Track (Fedora RPMs + portable bundle):
JOBS=4 PACKAGE_REVISION=18 ./kernel/stable/build.sh /path/to/linux.git /path/to/stable-out

# Build Ubuntu/Debian DEBs instead:
JOBS=4 PACKAGE_REVISION=18 BUILD_RPM=0 BUILD_DEB=1 \
  ./kernel/stable/build.sh /path/to/linux.git /path/to/stable-deb-out

# Build the RC Development Track:
JOBS=4 PACKAGE_REVISION=4 ./kernel/rc/build.sh /path/to/linux.git /path/to/rc-out
```

If a build is interrupted, pass `--resume` before `/path/to/linux.git` to reuse the verified worktree and compiled objects. Every package revision appends `-a16pkgN+` to the kernel release so upgrades install side-by-side and never overwrite your running or rollback kernel.

### 2. Install or Upgrade on Fedora / Ubuntu

> **Note for Omarchy users:** Do not install these Fedora/Ubuntu packages on Omarchy—use the published `linux-omarchy`, `linux-omarchy-dtbs`, `asus-zenbook-a16-firmware`, and `asus-zenbook-a16-support` packages instead ([status](docs/omarchy-status.md)).

Build and install on native aarch64 Linux; the [package contract](packaging/zenbook-a16-kernel/README.md) lists the build tools. Each build emits three packages that must be installed together (`zenbook-a16-support`, the versioned kernel payload `kernel-zenbook-a16-*` / `linux-image-*`, and the tracking package `zenbook-a16-kernel`):

```sh
# 1. Check board firmware (or fetch directly from ASUS with --from-asus; see firmware/README.md):
sudo ./iso/glymur-fetch-firmware.sh --check

# 2. Install all three packages together (Fedora):
sudo dnf install /path/to/stable-out/bundle/rpms/*.rpm

# Or on Ubuntu/Debian:
sudo apt install /path/to/stable-deb-out/bundle/debs/*.deb
```

What the install does and does not do:

- The new kernel is added beside the existing ones under its own `-a16pkgN+` release. **The boot default is not changed**; pick the new entry by hand for the first boot and keep the old one as rollback.
- Packaged A16 boot entries use the clean `7.3.9` command line (`selinux=0`, `asus_glymur_ec.fan_profile=2`; `cma=128M` was dropped in `pkg17` so the device tree's 256 MiB CMA pool is used; legacy `clk_ignore_unused`, `pd_ignore_unused`, and `glymur_pci_skip=5` are retired). `zenbook-a16-support` stages DMI-gated `90-asus-zenbook-a16-power.rules` and `zenbook-a16-sleep` for `s2idle` deep sleep.
- Nothing is signed for Secure Boot, `selinux=0` remains set, and no binary package repository is published yet, so updates mean building and installing a new revision.

For a fresh installation from live media, or to add the kernel-update hooks to an existing root:

```sh
# Full disk installation from live media, after the distro installer has finished:
sudo iso/zenbook-install-to-disk.sh /mnt

# Install persistent kernel-update hooks into a running root or mounted target:
sudo packaging/zenbook-a16-hooks/install-hooks.sh --root / --distro auto
sudo /usr/lib/zenbook-a16/activate-hardware
```

See the [Fedora/Ubuntu installation guide](iso/README.md), [package contract](packaging/zenbook-a16-kernel/README.md), and [Omarchy status](docs/omarchy-status.md).

For openSUSE, Michi ([@scalpel4k](https://github.com/scalpel4k)) maintains an [A16 installer](https://build.opensuse.org/package/show/home:scalpel4k:branches:systemsmanagement:Agama:Release/agama-installer) and [kernel package](https://src.opensuse.org/scalpel4k/kernel-qcom-laptops). It builds on these patches and adds fixes of its own.

---

## Repository Layout

| Path | Purpose |
|---|---|
| [`kernel/stable/`](kernel/stable/README.md) | **Stable Release Track (`v7.3.9`)**: `build.sh`, `replay.py`, `build.json`, Kconfig (`config`, `required.config`), and `SHA256SUMS`. |
| [`patches/stable/`](patches/stable/README.md) | **Stable Patch Queue (246 patches)**: Ordered `git format-patch` series for `v7.3.9` plus [`port-map.json`](patches/stable/port-map.json) tracking upstream equivalents. |
| [`kernel/rc/`](kernel/rc/README.md) | **RC / Upstream Development Track (`v7.4-rc6` / `next-20261211`)**: `build.sh`, `replay.py`, `build.json`, Kconfig (`config`, `required.config`), and `SHA256SUMS`. |
| [`patches/rc/`](patches/rc/README.md) | **RC Patch Queue (159 patches)**: Ordered `git format-patch` series for `next-20261211` (`b9e6e52465c9671bf006314041a9f8fd5277f9b1`) plus [`port-map.json`](patches/rc/port-map.json). |
| [`kernel/arch-7.2.10/`](kernel/arch-7.2.10/BUILD-AND-UPGRADE.txt) | **Legacy Arch Linux 7.2.10 Recipe**: Retained `PKGBUILD` generator with side-by-side UKI and header support. |
| [`packaging/`](packaging/zenbook-a16-kernel/README.md) | Distro packager ([`zenbook-a16-kernel/`](packaging/zenbook-a16-kernel/README.md)), shared post-install hooks and boot/initramfs verifiers ([`zenbook-a16-hooks/`](packaging/zenbook-a16-hooks/)), and Arch/Omarchy packaging ([`omarchy-a16-support/`](packaging/omarchy-a16-support/)). |
| [`iso/`](iso/README.md) | Live image builder (`build-live-images.sh`), disk installer (`zenbook-install-to-disk.sh`), and firmware presence check and copy helper (`glymur-fetch-firmware.sh`). |
| [`tweaks/`](tweaks/) | UX3607OA ALSA UCM2 profiles, WirePlumber rules, power/sleep udev & `systemd-sleep` hooks, `libcamera` IPA tuning, and CPU frequency profiles (`glymur-cpu-profile.sh`). |
| [`firmware/`](firmware/README.md) | Required Qualcomm/ASUS firmware manifest and upstream AudioReach topology build/verifier (no proprietary blobs are stored in Git). |
| [`scripts/`](scripts/ci.py) | Hardware-free CI runner (`ci.py`), disposable KVM guest harness (`ci-vm.sh`), and runtime triage utilities (`scripts/triage/`). |
| [`archive/`](archive/README.md) | Retired bringup snapshots (`rc3-20260919`, `rc5-20261002`, `rc5-20261008`, `rc5-20261013`, `rc5-20261031`, `next-202608*`) and historical standalone patches. |

---

## Upstream Contributions & LKML Tracking

A core goal of this repository is contributing back to mainline Linux (`Author:`, `Tested-by:`, and `Reviewed-by:` on `linux-arm-msm` / LKML) and validating upstream Snapdragon X2 (`glymur`) series on real UX3607OA hardware. Full commit-level provenance is recorded in [`UPSTREAM-CREDITS.md`](UPSTREAM-CREDITS.md).

### Upstreamed & Submitted Fixes (Jesse Casco)

- **Merged / Applied upstream**:
  - `drm/msm/dp: skip PUSH_IDLE when the link was never enabled` — merged in mainline Linux `7.3` (`e249a6e2a130`), backported to `6.18.54` / `7.2.8`.
  - `regulator: qcom-rpmh: Don't overwrite the initial mode with the boot readback` (`0144`) — applied by Mark Brown (`2026-11-17`).
  - `media: qcom: camss: x1e80100: Use the lite clocks for the lite CSIDs` (`0159`) — applied by Bryan O'Donoghue (`2026-11-26`).
  - `Bluetooth: hci_qca: Add M.2 pwrseq support` (`monza-wireless` v9 1/8, `0153`, carrying `Tested-by:`) — applied to `bluetooth-next` (`7fea07497112`).
- **Reviewed / On LKML**:
  - `drm/msm/dp` eDP 1.4 `LINK_RATE_SET` 2-patch series (`0001`, `0147`–`0149`) — `Reviewed-by: Dmitry Baryshkov` (`2026-11-27`).
  - `drm/msm/dpu: link Glymur layer mixers 4-7 to DSPPs 4-7` (`0198`) — `Reviewed-by: Dmitry Baryshkov` (`2026-12-06`; `20261127210857.65336-1-jesse.casco@gmail.com`).
  - `drm/msm/dp: retry eDP link training when no fallback can carry the mode` (`0158`) — v2 sent `2026-12-09` (`20261209122226.85817-1-jesse.casco@gmail.com`; v1 also merged in `omacom/omarchy-pkgs#3628`).
  - `clk: qcom: gdsc: unwind domains when registration fails` (`0112`), `rtc: interface` wakeup-source leak (`0145`), and `rtc: qcom-glink` read-only ops (`0146`) — sent to LKML.
- **Local / board-specific carries** (`patches/stable/`):
  - `HID: asus` Zenbook A16 keyboard & backlight (`0004`), `q6apm` SPF fast-retry (`0011`), SoundWire `qcom,keep-runtime-active` (`0058`), M.2 Wi-Fi/BT wiring (`0154`), RGB MCLK4 6 mA (`0155`), 7.3 `hm1092` `.set_fmt` (`0156`), PMH0101 IR emitter (`0157`), HDMI HPD on `&mdss_dp2` (`0170`), `iris` timeout firmware reload (`0201`), A16 DP/HDMI audio DAI links (now Srinivas Kandagatla's upstream DT, `0252`), `mahua.dtsi` recalib thermal-zone fix (`0287`), `dwc3-qcom` Type-C root-hub wake on connect (`0308`, #19), and `rc` `qmp_combo` `pipe_clk` suspend-WARN fix (`rc` `0192`).
  - Older combined snapshots (`0028`, `0050`–`0061`, `0104`–`0111`) remain local carries as individual fixes continue landing upstream.

### Tracked Qualcomm, LKML & Community Patches Carried in `stable`

- **Full `s2idle` deep sleep & power management** (*Akhil P Oommen*, *Haitao Xu*, *Bartosz Golaszewski*, *David Heinemeier Hansson / Omarchy*, *Abel Vesa*, *Michi (@scalpel4k)*): PM hibernation/sleep fixes (`0140`–`0142`), `cluster_cl5` 1000 s s2idle-only guard (`0205`), A16 `switch-lid` wakeup fix (`0206`), QCE core/crypto split (`0214`–`0216`), upstream Adreno GMU `sync_state` v2 (`0217`–`0224`), `hid-asus` `s2idle` keyboard backlight off/restore (`0228`), and MHI `oem_pk_hash` NULL-deref guard (`0229`).
- **Glymur DP PHY v8 & external displays** (*Ritesh Kumar*, *Nabige Aala*, *Saurabh Anand*, *Yongxing Mou*, *Konrad Dybcio*, *Michi (@scalpel4k)*): DP PHY v8 `glymur-phy-v3` v7 series (`0230`–`0240`), `qmp-combo` runtime-resume deadlock fix (`0227`), Type-C mux delay & DP sink-request guard (`0176`–`0177`), `pmic_glink_altmode` non-USB4/orientation fixes, `ucsi_glink` mux quirk, QMP combo DP/USB3 mode switching, and `aux-hpd` boot-time replay (`0183`–`0189`).
- **Hardware video (`iris`), SoundWire, SPEL, firmware declarations & USB/Wi-Fi resume** (*Michi (@scalpel4k)*, *Luke Macken*, *Vishnu Reddy*, *Filippo Falezza*, *Joonhoe Kim*, *Tapas Rana*, *Prashanth K*, *Krishna Kurapati*, *Wangao Wang*): `MODULE_FIRMWARE` declarations and `hid-asus` `fnlock_default` (`0171`–`0175`), Qualcomm `qcom-7.3` `iris` / `SPEL` backports (`0178`, `0179`, `0181`, `0182`), `dwc3-qcom` / `m31-eusb2` / `ath12k` fixes (`0190`–`0197`), `iris` suspend deadlock, output-buffer-count, and `tss[32]` UBSAN v2 fixes (`0199`, `0202`, `0225`), and SoundWire clock-stop link-disconnect wait v3 (`0226`).
- **USB3, EC, AudioReach, PCIe, Camera & QCC2072 BT** (*Konrad Dybcio*, *Zhangfei Gao*, *Fabian Renn-Giles*, *Oleg Keri*, *Qiang Yu*, *Mrinmay Sarkar*, *Nihal Kumar Gupta*, *Bryan O'Donoghue*, *Rahul Samana*, *Vivek Sahu*, *Krishna Chaitanya Chundru*, *Manivannan Sadhasivam*): `0143` USB3 PHY, `0023`–`0025` EC, `0114`–`0115`/`0121`/`0131`–`0132` audio, `0048`–`0049`/`0089` PCIe, `0100`–`0109`/`0159`–`0161` cameras, and `0150`–`0153` QCC2072 Bluetooth (`FROMLIST`).

---

## Hardware Status Summary

See [`docs/current-build.md`](docs/current-build.md) and [`docs/omarchy-status.md`](docs/omarchy-status.md) for per-boot hardware evidence and remaining limits:

| Subsystem | Status on `stable` (`v7.3.9`) |
|---|---|
| **Boot, NVMe & Btrfs** | **Working**: early-DSP (`qcadsp8480.mbn`, `qccdsp8480.mbn`) pre-root initramfs barrier (`pre-root-v1`), built-in `QCOM_TSENS`/`QFPROM` + PCIe PHY thermal recalibration (`0279`–`0283`, `0287`; 6/6 live recalibrations held `16.0 GT/s` with `0/0` AER), clean cmdline without `clk_ignore_unused`/`pd_ignore_unused`/`glymur_pci_skip=5`. |
| **Built-in 3K OLED eDP Display** | **Working**: native 2880x1800 @ 120 Hz (`phy-qcom-edp` v8 + `drm/msm/dp` `LINK_RATE_SET` and eDP fallback fixes). `pkg17` carries eDP PHY v8 v2 (`0002`–`0003`), which programs the lane drive levels behind the rare marginal-pass flicker; `ret=-110` failures self-retry via `0158`. HDR output (`Colorspace`/`HDR_OUTPUT_METADATA`, at 8 bpc) is queued in `0315`–`0316` and works on `stable` from KDE Plasma with a KWin workaround; see [HDR](docs/hdr.md). |
| **External Displays (HDMI / USB-C DP)** | **Working**: 3 simultaneous displays (`eDP-1` 2880x1800@120 + `HDMI-A-1` 1920x1080@60 + `DP-1` 1920x1080@120) from power-on and across DPMS cycles (`0162`–`0170`, `0176`–`0177`, `0183`–`0189`, `0198`). |
| **Hardware Video Codec (`iris`)** | **Working**: bit-exact H264/HEVC/VP9 decode (60/60 GStreamer), H264 encode (20/20 FFmpeg), and 5/5 forced firmware-hang recovery with clean runtime suspend (`0178`–`0179`, `0199`, `0201`–`0202`). Already includes the five Iris HFI Gen2 patches required by [`radxa-pkg/qcom-va-driver`](#optional-userspace-va-api--community-flakes). |
| **Speakers, DMICs & HDMI/DP Audio** | **Working**: 4× WSA884x speakers (`MM1`), internal DMICs (`MM2`), and HDMI/USB-C DP audio (`MM3`/`MM4`/`MM7` via `0252` + UCM `HDMI0`/`1`/`2` + scoped WirePlumber rules) on upstream `audioreach-topology` (`31eaaac0`). 3.5 mm WCD9378 headset jack and SDCA codec carried (`0242`–`0251`); headset playback not yet verified. |
| **Cameras (OV02C10 RGB / HM1092 IR)** | **Working**: full X1E80100 CSID/VFE tables (`0159`–`0161`), 6 mA RGB MCLK4 (`0155`), ganged PMH0101 IR emitter (`0157`), and `libcamera` `simple` IPA black-level tuning. See [Optional Userspace](#optional-userspace-va-api--community-flakes) for NixOS flakes and `libcamera 0.8.0` calibration work. |
| **Keyboard, Backlight & Touchpad** | **Working**: `hid-asus` UX3607OA I2C HID feature reports (`fnlock_default` via `0175`) and `i2c_hid_of`. |
| **Wi-Fi 7 & Bluetooth (QCC2072)** | **Working**: mainline M.2 connector (`0150`–`0154`), `board-2.bin`/`firmware-2.bin`, and `linux-firmware` `qca/orn*`; both resume cleanly from `s2idle`. |
| **Power, EC Fan, RTC & `s2idle`** | **Working**: Energy-Aware Scheduling (`schedutil` default, `sched_energy_aware=1`), USB-PD, `asus_glymur_ec` fan profile 2 + post-suspend recovery (`0305`), SoCCP GIO RTC + `rtcwake` (`0306`–`0307`), `SPEL`, `cluster_cl5` 1000 s runtime guard, and `s2idle` with clean NVMe/Wi-Fi/BT/speaker resume via `90-asus-zenbook-a16-power.rules` + `zenbook-a16-sleep`. **Regressed:** `pkg13`/`pkg14` reached 97.7–99.7% `APSS + CXSD + AOSD + DDR` residency; since `pkg15`, `CXSD`/`AOSD`/`DDR` stay at 0. |
| **USB-C / USB3 (`usb0`, `usb1`)** | **Working**: `0143`, `0284` (USB3 PLL bias/PCS), and `0308` (`dwc3-qcom` Type-C root-hub wake on connect, #19) verified 4/4 at 10 Gbps on untouched `power/control=auto` including cold reverse plugs; USB4 host-router DT nodes and heavy-load VIA PD-hub resets remain open. |

### Optional Userspace: VA-API & Community Flakes

- **VA-API hardware video decode/encode ([`radxa-pkg/qcom-va-driver`](https://github.com/radxa-pkg/qcom-va-driver))**: `pkg18` already carries all five Iris HFI Gen2 kernel patches required by `qcom-va-driver` (`0178`), so no extra kernel patches are needed. To build it from source without CDSP/Hexagon SDK downloads:
  ```sh
  meson setup build --buildtype=release --prefix=/usr -Dcdsp_vpp=disabled
  meson compile -C build
  # Test uninstalled before installing system-wide:
  LIBVA_DRIVERS_PATH="$PWD/build" LIBVA_DRIVER_NAME=qcom vainfo --display drm --device /dev/dri/renderD128
  LIBVA_DRIVERS_PATH="$PWD/build" LIBVA_DRIVER_NAME=qcom mpv --hwdec=vaapi clip.mp4
  ```
  For GStreamer VA elements, also set `GST_VA_ALL_DRIVERS=1`. Install with `sudo meson install -C build` once verified (installs `qcom_drv_video.so` plus the `msm` alias; pass `-Dv4l2_symlink=false` to skip the legacy `v4l2` symlink).
- **Community NixOS flakes & `libcamera 0.8.0` tuning**:
  - [`burk3/glymur-flake`](https://github.com/burk3/glymur-flake) (Burke Cates): NixOS UX3607OA flake including [`pkgs/libcamera-a16`](https://github.com/burk3/glymur-flake/tree/main/pkgs/libcamera-a16) (`libcamera 0.8.0` monochrome softISP / HM1092 IR patches and a CC0-1.0 ColorChecker-calibrated `ov02c10.yaml` with lens shading). Note that its `Lsc` section requires `libcamera 0.8.0+` under `ipa/softisp/` and fails with `-EINVAL` on stock `0.7.x` `ipa/simple/`.
  - [`dmfrpro/glymur-hardware`](https://github.com/dmfrpro/glymur-hardware) (Dmitry Alekhine): NixOS hardware flake with UX3607OA support.

## Reference

- [Kernel Track Policy & Lifecycle](docs/kernel-tracks.md) and [Current Build Record](docs/current-build.md)
- [Kernel Packages Overview](kernel/README.md) and [Patch Queues Overview](patches/README.md)
- [Upstream Credits & Provenance](UPSTREAM-CREDITS.md) and [Changelog](CHANGELOG.md)
- [Hardware Architecture](docs/hardware.md) and [Power & Thermal Notes](docs/power-and-thermal.md)

Kernel-derived sources and patches are **GPL-2.0-only**; see [LICENSE](LICENSE). Unofficial community packaging and kernel engineering project, not endorsed by ASUS or Qualcomm.
