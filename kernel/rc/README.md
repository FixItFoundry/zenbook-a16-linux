# Linux 7.4 RC (`next-20261211`) Development Track (`kernel/rc`)

Upstream development and LKML validation track for the **ASUS Zenbook A16 (`UX3607OA` / `glymur`)**, carried on **Linux `v7.4-rc6`'s `linux-next` tag `next-20261211`** (`b9e6e52465c9671bf006314041a9f8fd5277f9b1`). It has the same shape as [`kernel/stable`](../stable/README.md): every stable patch is either carried here or recorded as merged upstream.

| Identity | Value |
|---|---|
| Upstream `linux-next` base | `next-20261211`, commit `b9e6e52465c9671bf006314041a9f8fd5277f9b1` |
| Underlying mainline RC | `v7.4-rc6`, commit `b6a9fa34ce4187cb69d3c588a4bbffc31ce5db8f` |
| Ordered residual queue | [298 patches](../../patches/rc/README.md) ([`port-map.json`](../../patches/rc/port-map.json)) |
| Patched source tree | `e1c89eb387ead827af951f0d9d608f8313e54949` |
| Recorded release | `7.4.0-rc6-next-20261211+` (`PACKAGE_REVISION=10` → `7.4.0-rc6-next-20261211-a16pkg10+`) |
| Prior release | `7.4.0-rc1-next-20261103-zenbook-a16+` (`ae9780ba94c7`, package revision 6) |

## Sync with the `pkg24` stable queue, and Qualcomm's MST and DSC (`PACKAGE_REVISION=10`, January 1)

Expanded `next-20261211` from 257 to **298 patches** (`e1c89eb387ead827af951f0d9d608f8313e54949`):
- `0299`–`0301` mirror `stable` `0422`, `0423` and `0435` (SoundWire, USB-C and NVMe fixes), and `0340` and `0341` mirror `0436` and `0437` (Linux sets the firmware clock). The base has the other `pkg24` fixes.
- Added Qualcomm's MST v10 (`0302`–`0322`) and DSC v3 (`0323`–`0337`) for USB-C displays. They replace `0223` and `0224`, which `stable` still carries as `0342` and `0343`. `0238`, `0239` and `0278` are adjusted to match.
- `0338`: keep our link size and HDMI converter limits for compressed modes.
- `0339`: DSC v3 reads MST data for the built-in panel, which has none, so the kernel crashed in the first modeset and the A16 did not boot. Reported upstream.
- Untested here: DSC on a real monitor, and an MST hub.
- Test results: [Current build](../../docs/current-build.md).

## Sync with the `pkg23` stable queue (`PACKAGE_REVISION=9`, December 31)

Expanded `next-20261211` from 207 to **257 patches** (`4cad833cc034f99812cccbe7a6ccfcf5453b1491`):
- `0244`–`0282` and `0284`–`0298` mirror `stable` `0363`–`0416`: USB-C display hotplug, link recovery and unplug during sleep, the clock at boot, display mode limits, colour matrix fixes, camera regulator v11, `ath12k` multi-link switching, and `iris`, altmode and audio fixes. They replace `0047`, `0048`, `0159`, `0216` and `0236`.
- `0283`: handle headset interrupts when the headset is already plugged in at boot. `stable` has it as `0244`.
- Test results: [Current build](../../docs/current-build.md).

## Sync with the `pkg22` stable queue (`PACKAGE_REVISION=8`, December 29)

Expanded `next-20261211` from 193 to **207 patches** (`b5a135d5eb7f3042e57139eda932f9b24310c04f`):
- Added the firmware TPM (`0230`–`0233`), the `ath12k` firmware recovery fix (`0234`) and the DP to HDMI colour depth limit (`0235`), mirroring `stable` `0349`–`0354`, and the DisplayPort fixes (`0237`–`0241`) and second `ath12k` recovery fix (`0242`), mirroring `0355`–`0360`. Added the battery driver loop fix (`0243`), mirroring `0362`. Updated the colour-change fixes (`0218`, `0220`) to v5. The TPM driver uses fixed 4 KiB buffers here, because `TPM_BUFSIZE` is 8 KiB on this base and two of those do not fit the control area.
- `0236`: read a display that is already connected at power-on. The base returns early from the plug handler if `detect()` ran first, so the display had no EDID and no modes.
- Test results: [Current build](../../docs/current-build.md).

## Sync with the `pkg21` stable queue (`PACKAGE_REVISION=7`, December 26–28)

Expanded `next-20261211` from 184 to **193 patches** (`599c077b15c7beeca019e251c4d2de8d4d38b3cf`):
- Updated the Glymur USB-C DP combo PHY series (`0139`–`0148`) from v7 to v9.
- Added DSC and FEC for external DisplayPort (`0221`–`0224`), adapted to the MST stream rework in `msm/dp`. No DSC monitor has been tested yet.
- Added deep sleep while audio plays (`0225`–`0227`, `0229`) and the Wi-Fi 7 EHT-MCS 15 fix (`0228`), mirroring `stable` `0344`–`0348`.
- Verified on the A16 (boot `d2773e8b`, `tainted=0`): 86.9–92.6% `CXSD`/`DDR` in four suspends during playback and 97.8% idle, with audio working after each. The other checks ran on a test build of the same source; see [Current build](../../docs/current-build.md).

## Sync with the `pkg20` stable queue (`PACKAGE_REVISION=6`, December 22)

Expanded `next-20261211` from 176 to **184 patches** (`64a70465e7800038c7c725a22eec947d457f90d2`):
- Added experimental HDR output (`0213`–`0214`, #32), adapted to the MST stream rework in `msm/dp`: the SDPs are turned off per stream, the colour state is taken in the SST `pre_enable` path (MST streams keep the default colorimetry), and the metadata update checks `active_stream_mask`. See [HDR](../../docs/hdr.md).
- Added the USB-A LPM disable (`0215`), the live headphone compander switch (`0216`) and the display colour-change fixes (`0217`–`0220`), mirroring `stable` `0334`–`0339`.
- `CONFIG_IOMMU_DEFAULT_DMA_LAZY=y`. The base already has the NVMe fixes `stable` carries as `0328`–`0331`.
- Verified on the A16 (boot `fd241cf1`, `tainted=0`): boot health, NVMe at 6.8 GB/s read and 6.2 GB/s write, all four audio streams before and after `s2idle`, 98.4–101.7% `CXSD`/`DDR`, HDR signalling, the compander switch during playback, and night light with and without a USB-C display. The USB-A fix is untested with a drive that uses USB 2 LPM. `tx_macro` still logs the `ASoC error (-5)` lines described below.

## Sync with the `pkg19` stable queue (`PACKAGE_REVISION=5`, December 19–21)

Expanded `next-20261211` from 157 to **176 patches** (`74f725736de2ebadd8f6f2cf6bfd3f463ae5e6a7`), retiring `0026` (`qcom,keep-runtime-active`):
- Added SoundWire system sleep v4 (`0193`–`0196`) and the multi-master broadcast and SSP period fixes (`0197`–`0198`). The LPASS pinctrl half of `stable` `0309`–`0310` is not needed on `next-20261211`.
- Added the USB-C display wake and link recovery fixes from #31 (`0199`–`0202`), adapted to the MST rework.
- Added SDCA/`wcd9378` jack fixes (`0203`–`0205`): without them `next-20261211` reports the jack as always plugged, rejects the PDM stream, and lets the headphone gain go up to +128 dB.
- Added the `lpass-wsa-macro` default (`0206`), mic mute (`0207`–`0208`), GPI ring ordering (`0209`), two `iris` fixes (`0210`–`0211`) and the longer root-hub wake (`0212`).
- BTF stays off on `rc`.
- Verified on the A16 (boot `d4780ea2`, `tainted=0`): boot health, all four audio streams before and after `s2idle`, 99.6–100.3% `CXSD`/`DDR`, and the mic-mute switch with its LED. `tx_macro` still logs a few `ASoC error (-5)` lines on register `0x800` (cause not traced yet); recording works.

## Sync with the `pkg18` stable queue (`PACKAGE_REVISION=4`, December 15–16)

Expanded `next-20261211` from 142 to **157 patches** (`4dc829ab5f4785d3d07e3f12cfb06a7a8361485c`, retiring `0067` read-only RTC shim):
- Enabled `CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y` (EAS default) and built `CONFIG_NVMEM_QCOM_QFPROM=y` / `CONFIG_QCOM_TSENS=y` in.
- Added PCIe PHY temperature-drift recalibration (`0177`–`0180`), recalibration speed-switch wait (`0181`), and `mahua.dtsi` thermal-zone fix (`0186`).
- Added Troels Vognbjerg's Glymur PDC extended SPI mapping fix (`0182`, restoring lid switch IRQs and closed-lid `s2idle` on `v7.4-rc6`).
- Added Glymur USB3 QMP combo PHY PLL bias/PCS tuning (`0183`), DPU SSPP multi-CRTC handover (`0184`–`0185`), APR RX workqueue flush (`0187`), ASUS EC exit-standby on probe/resume (`0188`), SoCCP GIO RTC + TAD wake alarm (`0189`–`0190`), `dwc3-qcom` Type-C root-hub wake on connect (`0191`, #19), and the `next-20261211` `qmp_combo_usb_power_on()` `pipe_clk` suspend-WARN fix (`0192`).
- Verified on the A16 (boots `cae7affa` / `0bb47f80`, `tainted=0`, `0` warnings): boot health, EAS, audio, cameras, lid/lidsleep (`cae7affa`), `rtcwake` self-wake with `0 -> 0` warnings, post-suspend fans, and live PCIe `16.0 GT/s` PHY recalibration (`0/0` AER).

## Rebase onto `next-20261211` with the `pkg17` stable queue (December 11–15)

Rebased from `next-20261127` onto `next-20261211` (`v7.4-rc6`). 24 patches are now upstream and were retired (eDP `LINK_RATE_SET`, `dwc3`, LPASS v2.9, CAMSS Glymur, DP sink requests, `pmic_glink_altmode`, DPU DSPP mixers 4–7, DP audio DAI, the GMU driver series and the Iris OOB timestamp fix). The rest mirror `stable` `pkg17`: QCE v17 (`0131`), `micmute`, `fd-kms-fix-smmu` v5, eDP PHY v8 v2 (`0002`–`0003`), DP AUX I2C STOP, the `msm/dp` fixes, LPASS NPL and SoundWire fixes (`0160`, `0161`), the 256 MiB DT CMA reservation (`0162`), the `cfg80211`/`ath12k` multi-link fixes (`0163`–`0175`) and the HS park-mode quirk (`0176`). See the [changelog](../../CHANGELOG.md).

## Sync with the 181-patch `pkg16` stable queue (December 9)

Re-synced `rc` on `next-20261127` with the `pkg16` stable updates:
- Dropped `0006` and `0030` (retired SoundWire recovery experiment) and rebased `0017`, `0023`, `0026`, `0027` onto upstream `drivers/soundwire/qcom.c`.
- Upgraded `0043` (`schedutil` boost frequency handling) from v2 to v3 + DT pressure refresh (Omarchy `#4894`).
- Updated `0078` to eDP link-training retry v2 (`20261209122226.85817-1-jesse.casco@gmail.com`).
- Replaced Glymur USB-C DP combo PHY v4 (`0081`–`0088`) with v7 (`0139`–`0149`).
- Added `0134`–`0138` and `0150`: Iris timestamp UBSAN v2 (`0134`), SoundWire clock-stop wait v3 (`0135`), `qmp-combo` runtime-resume deadlock fix (`0136`, registering pure-software PHY clocks before `devm_pm_runtime_enable()` so `s2idle` collapses cleanly), `hid-asus` `s2idle` backlight off/restore (`0137`), MHI `oem_pk_hash` guard (`0138`), and DPCD `link_info` reset on every plug (`0150`).
- Both tracks now carry GMU `sync_state` v2 (`0123`–`0130` on `rc`, `0217`–`0224` on `stable`).

## Port from the 172-patch stable queue (November 28)

The rebase took the current stable series (after the November 28 dead-code drops) onto `next-20261127` instead of the previous rc series, so both tracks carry the same changes:

- **43 stable patches dropped as merged** in `next-20261127`, among them the ath12k QMI memory series, the a6xx RPMh arc-vote helpers, the PCIe outbound blocker, the LPASS macro runtime-PM clocks, the M.2 Bluetooth power sequencer, the EC driver itself and QCE v12.
- **30 adapted** to upstream changes: `hid-asus` Zenbook Duo support, SoundWire multi-master, the regulator labels moving into `glymur-sip.dtsi` (`vreg_<x>_eN` became `vreg_<x>N`), the reworked EC driver, battmgr USB temperature, DP MST, QMP combo USB4, and next's V4L2 `client_info` pad ops. Each adapted patch says what changed in its commit message.
- **GMU `sync_state`**: Akhil P Oommen's v2 series (`0123`–`0130`, written against linux-next) replaces stable's v1 RFT (`0207`–`0212`).
- **QCE**: Bartosz Golaszewski's v13 (`0131`) applies unchanged; v12 is already in next.
- **Two rc-only patches**: `0132` re-does Abel Vesa's revert of `drm/msm/a8xx: Enable CLX feature on Adreno X2-85` on next's catalog (prevents GMU `HFI_H2F_MSG_GX_BW_PERF_VOTE` timeouts), and `0133` removes `localversion-next` so `CONFIG_LOCALVERSION="-next-20261127-zenbook-a16"` names the build.

Booted once on the A16 (boot `27c9339f`, packaged cmdline without `glymur_pci_skip` or a sleep mask): `unsynced_count=0`, GMU and QCE bound, GPU, Wi-Fi (single-link 160 MHz), Bluetooth, NVMe Gen4 x4 with AER 0/0, and all four built-in sound sinks; the speaker plays. Known: a one-time `WARN_ON_ONCE` in upstream `qcom_swrm_port_target()` on the first speaker prepare (`tainted=512`), caused by `qcom_swrm_compute_params()` leaving `port_params.num` at 0 for ports without a word length. Not yet checked on rc: an MLO Wi-Fi association (upstream replaced our QCC2072 4-way-handshake fix) and `s2idle` residency.

## Verify Without Modifying a Checkout

```sh
python3 kernel/rc/replay.py /path/to/linux-git
python3 scripts/ci.py --replay-only --track rc --linux-git /path/to/linux-git
```

## Build Packages

```sh
# Fedora RPMs and portable bundle:
JOBS=4 PACKAGE_REVISION=5 \
  ./kernel/rc/build.sh /path/to/linux-git /path/to/rc-output

# Ubuntu/Debian packages instead:
JOBS=4 PACKAGE_REVISION=5 BUILD_RPM=0 BUILD_DEB=1 \
  ./kernel/rc/build.sh /path/to/linux-git /path/to/rc-deb-output
```

The retired `v7.3-rc5` layered RC recipe is archived under [`../../archive/kernel/rc5-20261031/`](../../archive/kernel/rc5-20261031/README.md). Earlier rc revisions are described in the [changelog](../../CHANGELOG.md).
