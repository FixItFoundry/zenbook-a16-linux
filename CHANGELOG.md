# Changelog

Dated changes and corrections; [current status](docs/current-build.md) is recorded separately.

## 2027-01-01 — `pkg24` (`stable`) and `pkg10` (`rc`): Linux sets the firmware clock, mainline fixes, and Qualcomm's display code on `rc`

- [`patches/stable/`](patches/stable/README.md): 342 → **364 patches** on `v7.3.11` (tree `04427d30351a30e2df32e92d1cf4df269d46f2be`, `7.3.11-a16pkg24+`).
  - Linux now corrects the firmware clock from network time (`0436`, `0437`, scalpel4k, #15). `pkg23` could only read it. The time zone that Windows stores is kept, so dual boot with Windows keeps the right time.
  - **Clock limits:** on a laptop with no stored time zone, Linux writes UTC, and a Windows installed later can be hours off until it syncs. Windows set to use UTC (`RealTimeIsUniversal`) and a daylight saving change are untested.
  - Backported 20 mainline fixes: GPU and display (`0417`–`0421`), SoundWire (`0422`), USB-C and USB (`0423`, `0424`), the video encoder and decoder (`0425`–`0427`), cameras (`0428`–`0430`), firmware services (`0431`–`0434`, and `0438`, which corrects `0432`) and NVMe (`0435`).
- [`patches/rc/`](patches/rc/README.md): 257 → **298 patches** on `next-20261211` (tree `e1c89eb387ead827af951f0d9d608f8313e54949`, `7.4.0-rc6-next-20261211-a16pkg10+`). `0299`–`0301` mirror `stable` `0422`, `0423` and `0435`, `0340` and `0341` mirror `0436` and `0437`, and the base has the other fixes. `rc` now uses Qualcomm's own code for DSC and multi-stream (MST) displays on USB-C. `stable` keeps Jim Martin's DSC patches.
  - Added the rest of Qualcomm's MST series, v10 (`0302`–`0322`, patches 10–25 and 27–31 of 31): several monitors behind one USB-C MST hub or dock can each get their own picture.
  - Replaced Jim Martin's DSC patches (`0223`, `0224`) with Qualcomm's DSC series, v3 (`0323`–`0337`). It also covers MST. Both series are still in review upstream.
  - Kept our link size and HDMI converter limits for compressed modes (`0338`, local), and fixed a crash in the DSC series that stopped the A16 from booting (`0339`, local, reported upstream).
  - `0238`, `0239` and `0278` are adjusted to match.
  - Untested here: DSC on a real monitor, and an MST hub.
- Test results, known issues and what is not covered: [Current build](docs/current-build.md).

## 2026-12-31 — `pkg23` (`stable`) and `pkg9` (`rc`): USB-C displays that recover by themselves, headset and camera fixes

- [`patches/stable/`](patches/stable/README.md): 292 → **342 patches** on `v7.3.11` (tree `0476bf6ae225df6d68bb639d87078a49a789b040`, `7.3.11-a16pkg23+`).
  - Fixed a USB-C display that stayed dark after the first suspend of each boot (`0400`, `0401`, local). `pkg22` has this bug.
  - Added a restart for a display that loses its link and shows "no signal" (`0409`, local). With a monitor on a USB-C hub, a screen off/on left it without a picture 5 times in 24 before and 0 in 24 after.
  - Shortened the freeze after unplugging a USB-C monitor while the laptop sleeps (`0410`–`0414`, #15): the desktop now responds after 2.5 seconds, and took about 7 on `pkg22`. `0410`–`0413` come from scalpel4k, and `0414` is ours.
  - Fixed the system clock starting wrong on some boots (`0415`, local): the driver now registers the clock once the firmware can answer. `0416`, from scalpel4k, makes that clock `rtc0`.
  - Added Dmitry Baryshkov's IRQ_HPD series, v8 (`0402`–`0408`, patches 1–5, 7 and 8 of 9): USB-C displays can now tell the driver that their link has a problem, and it is trained again at once.
  - Added the rest of Gianfranco Mariotti's DisplayPort hotplug series (`0395`–`0399`). It replaces our runtime PM fix `0262`.
  - Added Cyprien Singez's fix from #20 (`0363`): the link is never trained at a size that is too small for the picture.
  - Added Qualcomm's display mode limits, v5 (`0379`–`0383`, `0386`), and Jialin Yang's colour matrix fixes (`0364`, `0365`).
  - Updated the camera regulator support to v11 (`0387`–`0394`, replaces `0104` and `0105`) and the headphone compander fix to v3 (`0385`, replaces `0335`).
  - Added Miaoqing Pan's `ath12k` series for switching links on Wi-Fi 7 multi-link networks (`0372`–`0378`). Untested here: we have no such access point.
  - Added Gourav Kumar's error handling fixes for the video decoder (`0366`–`0370`), Liviu Nicoara's locking fix for USB-C port state (`0371`) and Brian Norris's speaker amplifier fix (`0384`).
- [`patches/rc/`](patches/rc/README.md): 207 → **257 patches** on `next-20261211` (tree `4cad833cc034f99812cccbe7a6ccfcf5453b1491`, `7.4.0-rc6-next-20261211-a16pkg9+`): `0244`–`0282` and `0284`–`0298` mirror `stable`, and `0047`, `0048`, `0159`, `0216` and `0236` are replaced. `0283` (Bill Burton) fixes booting with a headset plugged in, which flooded the log with `Reached MAX_RETRY on alert read` and left the headset undetected. `rc pkg8` has that bug; `stable` does not.
- `packaging/`: kernel packages are now versioned by kernel release and package number, for example `7.3.11-23`, and `rc` has its own `zenbook-a16-kernel-rc` package. The epoch is now 1, so the new versions sort above the old ones that used a date.
- Test results, known issues and what is not covered: [Current build](docs/current-build.md).

## 2026-12-29 — `pkg22` (`stable`) and `pkg8` (`rc`): TPM 2.0, EFI variable writes, and display, Wi-Fi and battery fixes

- [`patches/stable/`](patches/stable/README.md): 278 → **292 patches** on `v7.3.11` (tree `87693d829c7ddb50c3ca5d7da99b063c2349801e`, `7.3.11-ZenbookA16-20261229-final1-a16pkg22+`).
  - Added the firmware TPM (`0349`–`0352`, #44, #45), contributed by rafi67000: Xilin Wu's QSEE TPM driver, and Burke Cates's finding that Linux must leave two QUP clocks alone. The same clocks broke EFI variable writes, so tools like `efibootmgr` can now change boot entries.
  - Added two `ath12k` fixes from Christopher Griffin (`0353`, `0360`, #46) for kernel crashes while Wi-Fi recovers from a firmware failure.
  - Added a colour depth fix from Luma (`0354`): modes that a DP to HDMI converter cannot carry in 10-bit, such as 4K at 60 Hz on the built-in HDMI port, now use 8-bit. Before, near-black and near-white shades could merge.
  - Added five DisplayPort fixes from Gianfranco Mariotti (`0355`–`0359`): signal levels set on every lane, no second link training on plug, retraining only while a picture is being sent, a possible hang when hotplug detection is turned off, and an EDID re-read so that a port that was turned off and on again does not stay at 640x480. The rest of that series reworks hotplug and suspend handling and is left for later.
  - Backported a mainline fix from Loïc Minier (`0361`): the built-in screen now starts at 24-bit colour. Before, the first mode set after boot could leave it at 18-bit until the next suspend. `rc` has it in its base.
  - Fixed an endless loop in the battery driver (`0362`, #49, reported by esboych). On `pkg17` to `pkg21`, a connected USB-C charger can show as offline and the driver keeps sending events, about 40 events and 1,200 interrupts per second on the A16 tested here.
  - Updated the night-light and gamma fix to v5 (`0337`, `0339`): old colour settings can no longer stay behind on a display that reuses the hardware. `0339` replaces the Omarchy fix that did part of this.
- [`patches/rc/`](patches/rc/README.md): 193 → **207 patches** on `next-20261211` (tree `b5a135d5eb7f3042e57139eda932f9b24310c04f`, `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg8+`): `0230`–`0235` and `0237`–`0242` mirror `stable` `0349`–`0360`, `0243` mirrors `0362`, and `0218` and `0220` are updated like `0337` and `0339`. `0236` fixes a display that is plugged in at power-on: it got no picture, and Hyprland crashed in a loop. `rc pkg7` has that bug; `stable` does not.
- The TPM driver is in the initramfs on Fedora, Ubuntu/Debian and Omarchy, and the hooks remove the old `/dev/tpm*` masks when the kernel has the driver.
- **Going back to `pkg21` or older:** those kernels have no TPM driver, so without the masks systemd waits 45 s for the TPM twice and the boot takes about 1 min 45 s. To avoid it, add `systemd.mask=dev-tpm0.device systemd.mask=dev-tpmrm0.device systemd.tpm2_wait=0` to that kernel's command line.
- Test results, known issues and what is not covered: [Current build](docs/current-build.md).

## 2026-12-28 — `pkg21` (`stable`) and `pkg7` (`rc`): Linux `7.3.11`, deep sleep while audio plays, and DSC for external displays

- [`patches/stable/`](patches/stable/README.md): rebased onto **Linux `v7.3.11`** (`5e357b17c0c27529e0b1b9f1cf9abac3050b4d6f`), 269 → **278 patches** (tree `8b488a460d0ec90ac4cfb56928dcd6c51af85e21`, `7.3.11-ZenbookA16-20261226-final1-a16pkg21+`). The rebase retired and refreshed nothing.
  - Added Stuart Foy's series from `omarchy-pkgs` that stops audio streams over system sleep (`0344`–`0346`), and a local SoundWire fix (`0348`) that lets the bus sleep once they are stopped. Suspending while audio plays now reaches deep sleep; it read 0 before.
  - Added DSC and FEC for external DisplayPort (`0340`–`0343`, #33) from Jim Martin and Dmitry Baryshkov, through `omarchy-pkgs`. Modes that fit the link stay uncompressed. We have no monitor that needs it, so it is untested here.
  - Added David Heinemeier Hansson's `mac80211` fix (`0347`): Wi-Fi could stall on Wi-Fi 7 access points that disable EHT-MCS 15.
  - Updated Ritesh Kumar's Glymur USB-C DP PHY series (`0230`–`0239`) from v7 to v9.
- [`patches/rc/`](patches/rc/README.md): 184 → **193 patches** on `next-20261211` (tree `599c077b15c7beeca019e251c4d2de8d4d38b3cf`, `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg7+`): `0221`–`0229` mirror `stable` `0340`–`0348`, and `0139`–`0148` move to v9.
- `kernel/stable/`: refreshed `config` for `v7.3.11`, and `build.sh` now checks for `pahole` first.
- `iso/glymur-fetch-firmware.sh`: SpaceshipCreative's opt-in check for the USB4 router firmware (#38). USB4 itself still does not work.
- Test results, known issues and what is not covered: [Current build](docs/current-build.md).

## 2026-12-22 — `pkg20` (`stable`) and `pkg6` (`rc`): full NVMe speed, experimental HDR output, USB-A and display fixes

- [`patches/stable/`](patches/stable/README.md): 257 → **269 patches** on Linux `v7.3.10` (tree `50d05055134bbeafdd479bbf05118eada9a2c0f0`, `7.3.10-ZenbookA16-20261222-final1-a16pkg20+`).
  - Added Marek Szyprowski's `a0aa8306adbb` (`0328`). Since 7.3, `dma_iova_destroy()` flushed the IOMMU TLB on every NVMe request, even in lazy mode.
  - Added Christoph Hellwig's `2e8e30b3cf9f` (`0329`), which lifts the 128 KiB NVMe request limit (512 KiB on our SN850X).
  - Added the mainline drive quirks that `0329` needs: Luke Macken's for the UMIS AM6B0 (`0330`, can hang) and Omar Alzand's for the Micron 2200 (`0331`, can return bad data on 132 KiB reads).
  - `0328`–`0331` are in mainline; `v7.3.10` has none of them.
  - Added Cyprien Singez's HDR output from #32 as experimental (`0332`–`0333`), carried from `rafi67000/zenbook-a16-dkms`: `Colorspace` and `HDR_OUTPUT_METADATA` on the DP/eDP connectors, and new metadata without a modeset. HDR is off until the desktop turns it on, runs at 8 bpc, and needs workarounds on KDE and Hyprland; see [HDR](docs/hdr.md).
  - Added SpaceshipCreative's USB 2 LPM disable for the USB-A port's controller (`0334`, `omarchy-pkgs#6341`): an idle flash drive running at USB 2 speed disconnected every 16 seconds.
  - Added Roman Stingler's `lpass-rx-macro` fix (`0335`, LKML): the headphone compander switches now also work while the path is powered. Our UCM already turns them off, because they can leave one ear quiet.
  - Added Beat M. Liechti's `dpu-no-resource-swap` v4 (`0336`–`0338`, LKML): a night-light or gamma change no longer moves an active screen to other display blocks, which could corrupt an external screen. The first such change can now need a modeset that the desktop has to allow. Added Birk Skyum's DSPP ownership fix (`0339`, Omarchy) with it.
- [`patches/rc/`](patches/rc/README.md): 176 → **184 patches** on `next-20261211` (tree `64a70465e7800038c7c725a22eec947d457f90d2`, `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg6+`): `0213`–`0220` mirror `stable` `0332`–`0339`. The base already has the NVMe fixes.
- `kernel/{stable,rc}/config`: `CONFIG_IOMMU_DEFAULT_DMA_LAZY=y`, also in `required.config`. It replaces strict invalidation for every device behind the IOMMU, so a device can reach a just-unmapped buffer slightly longer. Boot with `iommu.strict=1` to go back.
- `60-zenbook-a16-speakers.conf`: the speaker tuning takes four channels instead of two. Sound sent to one rear channel, as in the GNOME speaker test, had no port to link to and hung the app (`wrong ports`, #13). Rear channels now play through their side's tuning; stereo sounds the same.
- `kernel/{stable,rc}/build.sh`: SpaceshipCreative's check that the DTB has the PDC interrupt mapping its kernel expects (#37).
- `iso/glymur-fetch-firmware.sh`: SpaceshipCreative's exact QCC2072 board check (#35), and Daniel J Blueman's update to ASUS package `V1.314.4500.0` (#40).
- `packaging/`: Daniel J Blueman's support for dracut and `flash-kernel` on Ubuntu 26.10 (#41).
- `packaging/`: Daniel J Blueman's fixes for DEB install order, upgrades and kernel removal on Ubuntu (#42), and a fix to detect dracut when `initramfs-tools-core` is also installed. Install, upgrade, recovery and purge pass on Ubuntu 26.10; the RPMs install, boot and uninstall on Fedora 45.
- Tested on the A16 (BIOS `UX3607OA.314`, WD SN850X on Gen4 x4):
  - Peak sequential NVMe speed, idle machine, two runs each: read 1.59 → 6.26 GB/s, write 1.58 → 5.91 GB/s (`pkg19` → `pkg20`).
  - Clean build before `0330`–`0331` (`8182a060`): 5.96 GB/s reads for 45 s with every core busy, `tainted=0`, no failed units, no AER or Btrfs errors. Audio streams run before and after `s2idle`; two 25 s suspends reach 97.9% and 99.2% `CXSD`. Wi-Fi lost 1 of 200 pings under that load.
  - A test build of the same patches (`0125294c`) compiled that clean build and its RPMs in 39 minutes (`JOBS=12`) with no new AER errors.
  - Incremental rebuild with `0330`–`0331` (`e0d69f1e`): the same tests pass, at 6.25 GB/s read and 5.87 GB/s write; `CXSD` 99.7% and 99.0%.
  - Clean builds with HDR (`stable` `d63cb167`, `rc` `0365ece2`): the same tests pass, at 6.26 and 6.83 GB/s peak reads, with 200 of 200 pings.
  - Final clean builds with all patches (`stable` `197c1c83`, `rc` `fd241cf1`): the same tests pass, at 6.26 and 6.81 GB/s peak reads; see [Current build](docs/current-build.md). The compander switch now reaches the hardware during playback, and night-light changes work without display errors. They were also checked with a USB-C display attached (`stable` boot `0e71f9ae`), including with the built-in screen turned off and on again: no screen moved to other display blocks. On the same boot a headset and its mic work, and an external screen stays on with the lid closed.
  - Not exercised: Gen5 drives, the two drives `0330`–`0331` are for and a flash drive that uses USB 2 LPM on the USB-A port (`0334`); a USB 2.00 drive, which has no LPM, stayed connected while idle. HDR was only checked for signalling, not picture quality.

## 2026-12-21 — `pkg19`: Linux `7.3.10` (`stable`) and `next-20261211` `pkg5` (`rc`)

- [`patches/stable/`](patches/stable/README.md): rebased onto **Linux `v7.3.10`** (`ea5adf2e9e933a41805de530979d773340ee0cc0`), 244 → **257 patches** (tree `ec4b292ae26e787531d43d20f97d873ef609307b`, `7.3.10-ZenbookA16-20261221-final1-a16pkg19+`).
  - Retired `0085`, `0113`, `0289`, `0290` and `0291` (in `v7.3.10`); refreshed `0054`, `0059` and `0186`.
  - Retired `0058` (`qcom,keep-runtime-active`): the speaker SoundWire buses now runtime-suspend at idle.
  - Added Gopi Chandra Sekhar Reddy Kanala's LPASS LPI pinctrl system-sleep v2 (`0309`–`0310`) and SoundWire system-sleep v4 (`0311`–`0314`). With them, `s2idle` reaches `CXSD`/`AOSD`/`DDR` collapse again (95% or more), which had read 0 since `pkg17`. A suspend while a stream is open still gets no deep sleep (by design in `0314`).
  - Added Srinivas Kandagatla's SoundWire multi-master broadcast fan-out and SSP period fixes (`0315`–`0316`). The 3.5 mm headset now plays and records, before and after `s2idle`.
  - Added Cyprien Singez's USB-C display fixes from #31 (`0317`–`0320`): monitors wake after screen-off (#22), and AUX/link-training recovery and fallback now run on USB-C (#20).
  - Added Cyprien Singez's mic mute from #29 (`0322`–`0323`): F10 mutes the internal mic in hardware and drives its LED.
  - Added a local `lpass-wsa-macro` register default (`0321`), clearing the `-16` write error on `0x480` seen without `0058`.
  - Added Tyler Baker's GPI ring ordering fix (`0324`), Lorenzo Golluscio's two `iris` fixes (`0325`–`0326`), and a longer root-hub wake on Type-C connect for slow docks (`0327`, #24).
  - Enabled `CONFIG_DEBUG_INFO_BTF` and `CONFIG_DEBUG_INFO_BTF_MODULES` (#30) in `config` and `required.config`. Packaged modules are stripped (`INSTALL_MOD_STRIP=1`); building now needs `pahole`.
- [`patches/rc/`](patches/rc/README.md): **157 → 176 patches** on `next-20261211` (tree `74f725736de2ebadd8f6f2cf6bfd3f463ae5e6a7`, `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg5+`): retired `0026` (`0058`'s twin) and mirrored `stable` `0311`–`0327` as `0193`–`0212`, including Srinivas Kandagatla's and Bill Burton's SDCA/`wcd9378` jack fixes (`0203`–`0205`), which `next-20261211` needs for the headset. `rc` does not need the pinctrl patches.
- `tweaks/`: UCM `Headphones` and `Headset` devices with jack detection (from `omacom/omarchy-pkgs#4650`), added only on kernels without `qcom,keep-runtime-active` (older kernels jam the headset link); `VA Capture Switch` as the mic's hardware mute; `snd_ctl_led` loaded for the mic-mute LED; a 1 s WirePlumber suspend timeout on headphones so an idle stream does not block deep sleep.
- Tested on the A16 (BIOS `UX3607OA.314`):
  - 7.3.9 test builds of the same SoundWire, headset and UCM changes (`4c25e8f7`, `22003716`, `6cc373b7`): `CXSD`/`DDR` 97.3–98.8% on charger and 97.8–101.0% unplugged (the counter reads past 100%); speaker, headphone, mic and headset-mic streams running before and after `s2idle`; headset plug/unplug switches outputs on its own both ways, also across a lid-close suspend; 50/50 playback starts after a runtime suspend with no bus clash.
  - `rc` headset fixes (`0203`–`0205`) as modules on `a16pkg5` (`28662d08`): jack reads off when unplugged, all streams running before and after `s2idle`, `CXSD` 97.0/99.6%.
  - Final `pkg19` (`stable`, `bc6c9626`, `98548cce`) and `pkg5` (`rc`, `d4780ea2`) builds: `tainted=0`, no failed units, no AER or Btrfs errors. Speaker, headphone, mic and headset-mic streams run before and after `s2idle`; six 25 s suspends on `stable` reached `CXSD`/`DDR` for 95.6–99.6%, and two on `rc` for 99.6–100.3%. Muting the mic turns off `VA Capture Switch`, records silence and lights the LED (`stable`; on `rc` only the switch and LED were checked).
  - Known on `rc`: `tx_macro` logs a few `ASoC error (-5)` lines on register `0x800` (cause not traced yet); recording still works.
  - Not exercised: the USB-C display fixes on our own two-monitor setup (tested by their author on 7.3.8 and 7.3.9), `0327` with the #24 dock, a headset plugged into the final builds, the F10 key itself, headset buttons, Wi-Fi 7 MLO, and a long soak.

## 2026-12-16 — `pkg18`: Linux `7.3.9` (`stable`) and `next-20261211` `pkg4` (`rc`)

- [`patches/stable/`](patches/stable/README.md): rebased onto **Linux `v7.3.9`** (`d88db0afbbce4f1e9d73fcd16ec4ed872b6a5bc5`), 215 → **244 patches** (tree `a9a6c23fadd5cd0774ab408bf963e9890578adae`, `7.3.9-ZenbookA16-20261216-final1-a16pkg18+`).
  - Retired `0146` (read-only RTC shim, replaced by `0306`–`0307`) and refreshed `0068` for `v7.3.9`.
  - Enabled Energy-Aware Scheduling by default (`CONFIG_CPU_FREQ_DEFAULT_GOV_SCHEDUTIL=y` in `kernel/{stable,rc}/config` and `governor=schedutil` in `tweaks/etc/tuned/profiles/glymur-{balanced,powersave}/tuned.conf`, #26).
  - Added Manivannan Sadhasivam's PCIe PHY temperature-drift recalibration (`0279`–`0282`, built `CONFIG_NVMEM_QCOM_QFPROM=y` and `CONFIG_QCOM_TSENS=y` in so `pcie5` root NVMe never defers), Toshit Chawda's recalibration speed-switch wait (`0283`, #13), and the local `mahua.dtsi` thermal-zone build fix (`0287`).
  - Added Tapas Rana's Glymur USB3 QMP combo PHY PLL bias and PCS tuning (`0284`), Burke Cates's DPU SSPP multi-CRTC handover fixes (`0285`–`0286`), and 17 upstream stability backports (`0288`–`0304`, covering `pmic_glink_altmode`, `i2c-qcom-geni`, `audioreach`, `drm/msm`, `uefisecapp`, `qcom_battmgr`, `dispcc-glymur`, `iris`, `soundwire`, `SDCA`, `apr`, `serial-qcom-geni`, `hci_qca`, `smp2p`, `aoss`, and `pdr`).
  - Added Roman Stingler's ASUS Glymur EC exit-standby fix on probe/resume (`0305`), Burke Cates's SoCCP GIO RTC + TAD wake-alarm patches (`0306`–`0307`), and the local `dwc3-qcom` Type-C root-hub wake fix on connect (`0308`, #19).
- [`patches/rc/`](patches/rc/README.md): **142 → 157 patches** on **`next-20261211` / `v7.4-rc6`** (`b9e6e52465c9671bf006314041a9f8fd5277f9b1`, tree `4dc829ab5f4785d3d07e3f12cfb06a7a8361485c`, `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg4+`): retired `0067` (read-only RTC shim), mirrored `stable`'s `pkg18` additions (`0177`–`0181`, `0183`–`0191`, with `0187` APR RX flush), added Troels Vognbjerg's Glymur PDC extended SPI mapping fix (`0182`, restoring lid switch IRQs on `v7.4-rc6`), and fixed a `next-20261211` `qmp_combo_usb_power_on()` `pipe_clk` double-disable suspend WARN (`0192`).
- [`iso/glymur-fetch-firmware.sh`](iso/README.md) & [`firmware/README.md`](firmware/README.md): added `--from-asus` to download and SHA-256 verify the UX3607OA Qualcomm firmware files directly from ASUS's public installer archive without a Windows partition (#26). Verified on the A16 with `/usr/bin/7z` (`394.7 MiB`, all 9 file checksums matched).
- Tested on the A16 (BIOS `UX3607OA.314`):
  - `stable` (`c8b8eea6` Batch 2, `88eee34f` final `pkg18`): `tainted=0`, 0 warnings, 0 failed units/deferred probes/pending `sync_state()`, `sched_energy_aware=1` (`schedutil` on all 3 policies), NVMe `16.0 GT/s` with `0/0` AER across 6 live PCIe PHY recalibrations during a 1-hour dual-kernel compile, 4/4 SoundWire amps + WCD9378 attached, `ov02c10` (30.1 fps) + `hm1092` (29.7 fps), early-boot RTC + `rtcwake` self-wake, post-suspend fans (`5880/5100 RPM`, 0 EC errors), 4m 31s closed-lid `s2idle`, and **4/4 USB3 10 Gbps plugs on untouched `power/control=auto`** starting with a cold `reverse`-orientation plug (`815/806/815 MB/s`, post-unplug `runtime_usage=0`).
  - `rc` (`cae7affa` Batch 2 `a16pkg3+`, `0bb47f80` final `a16pkg4+`): `tainted=0`, 0 warnings, `sched_energy_aware=1`, audio + cameras, 4/4 lid close/open IRQs + 2m 08s closed-lid `s2idle` (`cae7affa`), `rtcwake` self-wake with `0 -> 0` warnings after `0192`, post-suspend fans (`5880/5100 RPM`), and live PCIe PHY recalibration holding `16.0 GT/s` (`0/0` AER).
  - Not exercised: physical USB3 re-plug on `rc` `a16pkg4+` (`0191` matches `stable` `0308`), hardware cursor planes for DPU SSPP handover (`0285`–`0286`), MLO Wi-Fi association, and 3.5 mm headset playback. `CXSD`/`AOSD`/`DDR` still read 0, a regression that came in with `pkg17`.

## 2026-12-15 — `pkg17`: Linux `7.3.8` (`stable`) and `next-20261211` (`rc`)

- [`patches/stable/`](patches/stable/README.md): rebased onto **Linux `v7.3.8`** (`5c986616994475d0e5f56f22dfddd2fadcd2c07b`), 181 → **215 patches** (tree `5bf78faaa54c3785c833558f17edd3a9e832c3ae`, `7.3.8-ZenbookA16-20261211-final1-a16pkg17+`).
  - Retired `0132` (in `v7.3.8`) and `0203` (replaced upstream by `a8e134dfba89`); refreshed `0054`, `0059`, `0090` and `0114`; synced `0157` with upstream; upgraded QCE (`0216`) from v13 to v17.
  - Added `qcom-arm64-for-7.5-2` (`videocc` sleep clock, LPASS macros and SoundWire, A16 WCD9378 headset DT, A16 DP audio DAI links), the WCD9378 SDCA headset stack with the Glymur LPASSCC and TX macro ADPT fix (`0242`–`0253`), the `platform::micmute` LED, Dmitry Baryshkov's `fd-kms-fix-smmu` v5 (`0254`–`0256`, #13), DP AUX DDC/CI I2C STOP (`0258`), failed-enable reporting (`0259`) and three `msm/dp` fixes from #20/#22 (`0260`–`0262`).
  - Fixed the LPASS NPL clock flag on Glymur and added SoundWire multi-master and PDM stream support (`0263`, `0264`).
  - Replaced Bjorn Andersson's eDP PHY v8 series v1 with v2 (`0002`, `0003`). v2 programs the lane drive levels that v1 left at zero, the likely cause of the occasional eDP flicker. Retired `0257` (UEFI end-of-power-on values), which made no difference on v2.
  - Added Birk Skyum's `cfg80211`/`ath12k` multi-link fixes (`0265`–`0277`, `omacom/omarchy-pkgs#5494`) and the HS park-mode quirk on both Type-C controllers (`0278`, #24).
- [`patches/rc/`](patches/rc/README.md): rebased onto **`next-20261211` / `v7.4-rc6`** (`b9e6e52465c9671bf006314041a9f8fd5277f9b1`), 140 → **142 patches** (tree `73ffe9765d7941d9b0e2a174c627cfee67a06955`). 24 patches are now upstream; the rest mirror `stable`, including the 256 MiB DT CMA reservation (`0162`).
- [`packaging/zenbook-a16-kernel/`](packaging/zenbook-a16-kernel/README.md): dropped `cma=128M` from the boot command line so the device tree's 256 MiB CMA pool is used.
- Tested on the A16 (`stable` boot `e2f3fe4b`, `rc` boot `c4894e3d`), with no failures on either track:
  - boot health: `tainted=0`, no failed units, deferred probes or pending `sync_state()`; 256 MiB CMA; GUCTL1 bit 16 set on both Type-C controllers.
  - speaker playback.
  - eDP link locked with 0 symbol errors across DPMS off/on cycles: 119 of 120 on `stable` (the other was interrupted by the idle timer) and 20 of 20 on `rc`. No link-training retries; `pkg16` needed them on 13 of 107 cycles.
  - `pm_test` freezer, devices and platform.
  - 10 Wi-Fi reconnects.
  - an attended `s2idle` cycle (3.1 h on `stable`, 5 min on `rc`) with Wi-Fi back within 1 s.
  - Not exercised: an MLO association (the test AP is single-link).
  - `CXSD`/`AOSD`/`DDR` read 0 after `s2idle`, a regression from `pkg16`.

## 2026-12-09 — `pkg16` queue assembly (`stable` + `rc` sync) and docs/tweaks cleanup

- [`patches/stable/`](patches/stable/README.md): 170 → **181 patches** (tree `a1e121e1823348e59e744b1345b1587b32c497e7`, `7.3.6-ZenbookA16-20261209-final1+`).
  - Retired GMU `sync_state` v1 RFT (`0207`–`0212`) and added upstream GMU `sync_state` v2 (`0217`–`0224`, Akhil P Oommen / Haitao Xu, adapted for 7.3.6).
  - Retired Glymur USB-C DP combo PHY v4 (`0162`–`0169`) and added `glymur-phy-v3` v7 (`0230`–`0240`, Ritesh Kumar / Nabige Aala): fixes v4's `dp_mode_ignore_reverse` over-suppression of 2-lane `PD_CTL` orientation flip, updates `dp_tx` `CLKBUF_ENABLE` (`0x8f`), drops the redundant `COM_CMN_STATUS BIT(1)` poll, and propagates `configure_dp_phy()` errors in `qmp_combo_dp_power_on()` while keeping `DP_PHY_PD_CTL_PSR_PWRDN` on error.
  - Updated `0158` to eDP link-training retry v2 (`20261209122226.85817-1-jesse.casco@gmail.com`) and upgraded `0090` (`schedutil` boost handling) from v2 to v3 + DT pressure refresh (Roman Stingler / Ananthu C V / Sibi Sankar, Omarchy `#4894`).
  - Added Vishnu Reddy's Iris `tss[32]` UBSAN OOB v2 fix (`0225`), Luke Macken's SoundWire clock-stop link-disconnect wait v3 (`0226`), `phy-qcom-qmp-combo` runtime-resume self-deadlock fix (`0227`, based on `@scalpel4k`'s `0808` and reworked to register pure-software PHY clocks before `devm_pm_runtime_enable()` and hold a runtime PM ref across `com_init`→`com_exit` so `dwc3` probe never races `power/control=auto` while `pipe_clk` still unprepares across `s2idle`), `hid-asus` `s2idle` keyboard backlight off/restore (`0228`), MHI `oem_pk_hash` sysfs NULL-deref guard (`0229`), and DPCD `link_info` reset on every plug (`0241`, `@scalpel4k` `0812`).
- [`patches/rc/`](patches/rc/README.md): 133 → **140 patches** on `next-20261127` (tree `c1ebe3e8887da8362b09c8ca21c783e52db0206f`), mirroring `stable`: dropped retired SoundWire experiment (`0006`, `0030`) and rebased `0017`/`0023`/`0026`/`0027`, upgraded `0043` (`schedutil` boost) to v3 + DT pressure refresh, updated `0078` to eDP retry v2, replaced `0081`–`0088` with `glymur-phy-v3` v7 (`0139`–`0149`), and added `0134`–`0138` and `0150` (Iris UBSAN v2, SoundWire clock-stop wait v3, `qmp-combo` deadlock fix, `hid-asus` `s2idle` backlight, MHI `oem_pk_hash` guard, DPCD `link_info` reset).
- [`iso/`](iso/README.md), [`packaging/zenbook-a16-hooks/`](packaging/zenbook-a16-hooks/), and [`firmware/README.md`](firmware/README.md): install and migrate A16 `ath12k` (`board-2.bin` / `board.bin`) and audio topology (`GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin`) overrides **uncompressed** under `/lib/firmware/updates/` via `iso/glymur-fetch-firmware.sh` (`--install-updates`, `--migrate-updates`) so Fedora `atheros-firmware` and Ubuntu `linux-firmware` upgrades never overwrite custom A16 firmware (and Linux's `firmware_loader` Pass 1 picks up the override ahead of `.zst`/`.xz` stock files).
- Docs and `tweaks/` cleanup: retired obsolete `tweaks/var/lib/alsa/asound.state`, `tweaks/etc/systemd/system/wsa-mix-boost.service`, and `tweaks/etc/NetworkManager/conf.d/default-wifi-powersave-on.conf`; removed `qcom-qmp-combo-phy` from `tweaks/etc/udev/rules.d/90-asus-zenbook-a16-power.rules` (leaving it at upstream's `pm_runtime_forbid` default); updated `LOCAL-TWEAKS.md`, `iso/README.md` (A16 BIOS boot-order note), `firmware/tplg/README.md` (PipeWire restart note), `docs/hardware.md` (efivars read/write update), and `docs/modifications.md` (`glymur_pci_skip` retired in `pkg14`).

## 2026-11-30 — Stable drops the SoundWire recovery experiment

- [`patches/stable/`](patches/stable/README.md): 172 → **170 patches** (tree `0b17d8b9b3707524340fd1c01536a8db15c0e21d`).
  - Retired `0009` (LOCAL EXPERIMENT `qcom.c` recovery, FIFO and boot-attach changes) and `0064`, which only relaxed `0009`'s boot-enumeration wait. A live A/B/A on package revision 15 (rebinding `soundwire-qcom` with and without it) showed no difference in probe, speaker-amp attach, stream starts, DMIC capture or 20 PCM close/reopen cycles.
  - Adapted `0014`, `0028`, `0054`, `0058` and `0059`: their `qcom.c` hunks that only patched `0009` code are dropped and the rest are rebased onto upstream `qcom.c`. The tree differs from revision 15 only in `drivers/soundwire/qcom.c`.
  - Not yet built as a package; cold-boot attach and `s2idle` resume still need a boot test.

## 2026-11-28 — Stable QCE v13 and dead-code drops; rc rebased to `next-20261127`

- [`patches/stable/`](patches/stable/README.md): 185 → **172 patches** (tree `cff377d4de09f5acb809004b7b8fb710e9a0eaa5`).
  - Retired `0213` (QCE `crypto@1dfa000` disable) and added Bartosz Golaszewski's QCE v12 `qce-fixes-broken-label` (`0214`, `0215`) and v13 core/crypto split (`0216`). `qce-core` binds the crypto engine and drops its interconnect vote when idle; `CONFIG_QCOM_CRYPTO_CORE=m`, `CONFIG_CRYPTO_DEV_QCE` off.
  - Dropped 13 patches whose code never ran on the A16: SCMI `memlat` (`0180`, `0204`; no 0x80 protocol device, the modules never loaded), the QTEE kernel-client/TEE-EFI/TPM stack (`0092`–`0099`), the Glymur LPASS clock controller (`0070`), CRD-only EC thermal zones (`0091`) and the unused hibernation config fragment (`0060`). `0182` keeps only the SPEL node. Removed their options from `kernel/stable/config` and `required.config`.
  - Built and booted as a package revision 15 candidate (`tainted=0`, `unsynced_count=0`, `qce-core` bound, SPEL, Wi-Fi/BT, audio, GPU); not promoted. Retested `0058`: still required (without it the speaker SoundWire bus clashes on its first runtime resume and PipeWire loses the built-in card).
- [`patches/rc/`](patches/rc/README.md): rebased from `next-20261103` (114 patches) to **`next-20261127` / `v7.4-rc4`, 133 patches** (tree `d7d5efecc1c385c1dd09acbb51c8dee9f23a7121`), ported from the 172-patch stable queue so both tracks have the same shape: 93 ported, 30 adapted, 43 dropped as merged, GMU `sync_state` v2 (`0123`–`0130`) in place of v1, QCE v13 as posted, and the Adreno X2-85 CLX revert and `localversion-next` removal as rc-only patches. Release `7.4.0-rc4-next-20261127-zenbook-a16+`; built and booted once on the A16.
- Corrected the README: `memlat` was listed as working, but it only ever ran when loaded by hand.

## 2026-11-27 — Package revision 12: external displays (HDMI / USB-C / 3-screen), openSUSE carry-overs, and `iris` video

- Expanded [`patches/stable/`](patches/stable/README.md) from 161 to **201 patches** on Linux `v7.3` (`c03c1a14507dfaf8b856c2608f9ac216021fc222`), replaying to **`c9073bc3daaf012b47e5c0631316308f4a3f3a7c`**:
  - Dropped legacy `0062` (and refreshed `0120` context), replaced by `0176`, `0187`, and `0188`.
  - Added Ritesh Kumar's Glymur DP PHY v8 series (`0162`–`0169`), HDMI HPD pinctrl on `&mdss_dp2` (`0170`), and Glymur DPU `LM_4`–`LM_7` → `DSPP_4`–`DSPP_7` mapping (`0198`) to resolve `-119` third-display refusals.
  - Integrated 27 patches from Michi (`@scalpel4k`)'s openSUSE `kernel-qcom-laptops` stack (`0171`–`0197`): firmware declarations, `hid-asus` `fnlock_default`, `qcom-7.3` `iris` / SCMI `memlat` / `SPEL` backports, Type-C/DP/USB3 mode-switching and `aux-hpd` replay, `dwc3-qcom`/`m31-eusb2`, and `ath12k` resume fixes.
  - Added four `iris` stability/decode fixes (`0199`–`0202`): `iris_pm_suspend` deadlock fix, `sys_error_handler` removal cancel, firmware reload on session command timeout, and firmware-reported minimum output buffer count.
  - Enabled `CONFIG_CLK_GLYMUR_VIDEOCC=m`, `CONFIG_QCOM_SCMI_GENERIC_EXT=m`, `CONFIG_DEVFREQ_GOV_REMOTE=m`, `CONFIG_SCMI_QCOM_MEMLAT_DEVFREQ=m`, `CONFIG_QCOM_SPEL=m`, `CONFIG_NETCONSOLE_EXTENDED_LOG=y`, and buddy hardlockup detector in [`kernel/stable/config`](kernel/stable/config) (plus `CONFIG_CLK_GLYMUR_VIDEOCC=m` and `CONFIG_VIDEO_QCOM_IRIS=m` in [`kernel/stable/required.config`](kernel/stable/required.config)).
- Validated **`7.3.0-ZenbookA16-20261022-final1-a16pkg12+`** on the A16 (boot `f3bdc616`, `taint=0`, 0 failed units, 0 oops, 0/0 PCIe AER) and promoted it to default boot: 3 simultaneous displays confirmed visually (`eDP-1` 2880x1800@120, `DP-1` 1920x1080@120, `HDMI-A-1` 1920x1080@60), DPMS cycles (`HDMI-A-1` 10/10, `DP-1` 10/10, `eDP-1` 20/20 with 1 recovered retry), USB3 read via VIA hub without `0062` (`match=OK`), `iris` (60/60 GStreamer decode, 5/5 hang recovery, 20/20 H264 encode), Wi-Fi, BT, upstream `MM1`/`MM2` audio, cameras, `memlat`, `SPEL`, and a 24-round load/idle soak (12 balanced + 12 boost, 0 resets, 0/0 AER).
- Open limits preserved honestly: load-correlated `usb 6-1` VIA PD-hub resets (10× under load during soak), unresolved historical silent resets / intermittent NVMe AER, physical hotplug, 4K60, suspend/resume, and native `dnf`/`apt` transactions.

## 2026-11-12 — eDP, QCC2072 Bluetooth, M.2 wiring and RGB camera carried forward

- Added nine patches to each track after the RPMh/RTC fixes: stable `0147`–`0155` (155 total, tree `bd1327aac6e1431668eaa53f69e5867d3400b4a0`) and rc `0104`–`0112` (112 total, tree `ed1c21244abbeae943f39c5a4824ea05c1c613ba`). These are the changes the working revision-2 build carried; revision 5 was built without them and is superseded by revision 6.
- Corrected eDP rate-set training: omit the redundant `LINK_BW_SET` write, restore the table index on lane down-shift, and stop rate fallback at the lowest table entry.
- Carried patches 1–3 of Rahul Samana's QCC2072 v2 series and Manivannan Sadhasivam's M.2 `hci_qca` power-sequencing patch as `FROMLIST`, preserving their original authorship. Restored mainline's M.2 connector wiring for Wi-Fi and Bluetooth.
- Set the A16 RGB camera's MCLK4 (GPIO100) drive strength to 6 mA. A 7.3 A/B/A test eliminated microphone-triggered RAW10 banding and frame-time stretch at 6 mA; both returned at 2 mA. IR capture and microphone audio quality were not validated by that test.
- Source checksums and forward/reverse replay are verified. Stable revision 6 boots on the A16 with the display and Wi-Fi working; an unexplained reset between two boots is unresolved, so stability is not accepted. RC revision 6 is built and not booted. Native package-manager installation remains untested.
- README: corrected the contribution list to match the patch queues, and marked the package install path as development status.

## 2026-11-03 — Linux 7.4 RC (`next-20261103`) development track & 7.3 final stable rebase

- Transitioned [`kernel/rc/`](kernel/rc/README.md) and [`patches/rc/`](patches/rc/README.md) from `v7.3-rc5` to **Linux 7.4's latest RC in `linux-next` (`next-20261103`, `d6bcfc94eb4da6e089c5473970cd96727292fd97`, built on `v7.4-rc1` `6628e7d4c6b25c8d18f1345e3a20d21829aae7e4`)**, target release `7.4.0-rc1-next-20261103-zenbook-a16+` (tree `f5c8bd36414eae4cea1cd2c0bf51de2ccf3b5caa`):
  - Audited all 143 patches in `patches/stable/` against `next-20261103`, retiring **45 upstreamed patches** with their non-merge upstream commit SHAs recorded in [`patches/rc/port-map.json`](patches/rc/port-map.json), adapting **14 patches** to `v7.4-rc1` / `next-20261103` API changes (including rebasing `LOCAL: keep HID ownership of Zenbook keyboard backlight with EC v3` onto upstream `db3a9dddab5f`), porting **84 patches** cleanly, and adding `0001-LOCAL-drop-localversion-next-the-build-name-carries-.patch` plus Abel Vesa's Adreno X2-85 CLX revert (`0100-Revert-drm-msm-a8xx-Enable-CLX-feature-on-Adreno-X2-.patch`, `d448c66b9e47` reverting `93b6c8d10fad` / `c2a6bcfbebce`) for **100 patches total**.
  - Archived the retired `v7.3-rc5` layered RC recipe and patch stack under [`archive/kernel/rc5-20261031/`](archive/kernel/rc5-20261031/README.md) and [`archive/patches/rc5-20261031/`](archive/patches/rc5-20261031/README.md).
  - Verified clean forward and reverse `git apply --cached` replay, ARM64 `Image`, `Image.gz`, modules, and `qcom/glymur-asus-zenbook-a16-ux3607oa.dtb` (`qcom,keep-runtime-active;` and `snps,resume-hs-terminations;`) compilation, portable bundle (`zenbook-a16-boot.json`), Fedora `aarch64` RPMs, and disposable KVM guest package lifecycle on `.19`.
- Rebased [`patches/stable/`](patches/stable/README.md) and [`kernel/stable/`](kernel/stable/README.md) onto `v7.3` (`c03c1a14507dfaf8b856c2608f9ac216021fc222`) with 32 additional patches (`0112`–`0143`), expanding the `stable` (`7.3-final`) stack from 111 to 143 patches (tree `11f818cf609ff60e6f826f47e757f939b5442adc`, pre-USB3 tree `004cf498d432dba102ea3d4c9f9389446d40c1bd`).
- Integrated the in-repo GDSC failed-registration unwind RFC (`0112`, Jesse Casco), genpd freed-state clear (`0113`), AudioReach multichannel PCM + stale `channel_map` clears (`0114`–`0115`), M31 eUSB2 SE0 recovery + Glymur USB `snps,resume-hs-terminations` + USB2 clock + QMP USB/combo PM suspend/resume + Glymur USB3 QMP PHY settings (`0116`–`0120`, `0143`), APR/Q6APM/AudioReach/Q6AFE/SM8250 DSP lifecycle & ring-buffer fixes (`0121`–`0131`), SoundWire IRQ disable before `hclk` gate (`0132`), Rivian camera PLL + Glymur GCC UFS PHY muxes (`0133`–`0134`), Qualcomm SMMU-500 `TLBIVAL` granule workaround (`0135`), SDHCI brownout prevention (`0136`), `qcom_battmgr` charger online notification + full-battery status (`0137`–`0138`), `ath12k` ML management TX link selection (`0139`), and PM sleep + Adreno a6xx GMU hibernation restore fixes (`0140`–`0142`).

## 2026-10-22 — Stable and rc maintenance transition

- Defined 7.3 final as the stable target and pinned linux-next snapshots as the opt-in `rc` target, carrying the existing A16 work and reviewed Qualcomm enablement.
- Put installation and ongoing hardware support first in the README; recorded source comparison results, camera validation limits and the package/installer checks required before promotion.
- Prepared the complete 7.3 final source port: 111 patches reproduce `9ff6f6c65601156c8e0d1992fec83be31d7c5d7c`, with three upstream equivalents omitted and two patches adapted for overlap. Added the pkg3-derived config input, required-driver checks and per-build camera boot policy; compilation, package/boot acceptance and the linux-next port remain pending.

## 2026-10-21 — Omarchy revision 24 validation and publication status

- Recorded the locally built and booted shared `linux-omarchy 7.2.8-24` candidate, its source identity, automated checks and user-confirmed audio, keyboard, touchscreen, charger transitions and Bluetooth calls/audio.
- Recorded revision 24 as the current tested and running Omarchy build, alongside the retained Fedora rc5 tracks. Camera/suspend remain unvalidated; package submission and publication still precede runtime/ISO merge.

## 2026-10-18 — Mainline release + `qcom-next` and `qcom-topics` bridge with post-install hooks

- Refactored the kernel and packaging pipeline around a pull from the mainline release (`v7.3-rc5`), bridged with Qualcomm's `qcom-next` and `qcom-topics` repositories, and updated on target systems via scoped post-install hooks.
- Completed a 4-way diff audit across mainline `v7.3-rc5`, `v7.3-rc7`, `linux-next` (`next-20261016`), and Qualcomm's `qcom-next` (`qcom-next-7.3-rc4-20261014`) and `qcom-topics` (`tech/*`) branches:
  - Verified that 15 local A16 patches (`0006`–`0008`, `0014`–`0016`, `0033`–`0043`) have already landed in `v7.3-rc7` or `linux-next`.
  - Exported the 40-patch [`patches/qcom-glymur-bridge-20261018/`](patches/qcom-glymur-bridge-20261018/README.md) bridge series: 2 local bridge fixes (`soundwire-qcom` deferred codec probing when `adsp_audio_pd` is not yet mapped, and `i2c-qcom-geni` 32 MHz source-clock selection) plus 38 clean-applying `qcom-next` / `qcom-topics` commits covering USB GDSC `PWRSTS_RET_ON`, eUSB2 repeater SMB power leakage, `ucsi_glink` wakeup guard, `dwc3-qcom` core PHY skip, ADSP SMMU SIDs, `lpasscc-glymur` clock/reset controller, LPASS v2.9 + runtime PM clock management, `qcom_battmgr` multi-port USB-C + capacity, PMIC GLINK RTC (`rtc-qcom-glink`), Adreno X2-90 GMU compatible, `drm/msm/dp` threaded HPD & LTTPR skip, CDSP `compute-cb` SIDs & `iris` video, `ath12k` QCC2072 MLO handshake & station power save, `pcie-qcom` disable halting, boost-aware `capacity_freq_ref`, EC thermal zones, `qcom_tee_uefisecapp` + `tpm_qcom` fTPM, and Glymur CAMSS/CSIPHY/CCI/MCLK DT nodes.
- Added [`kernel/rc5-qcom-bridge-20261018/`](kernel/rc5-qcom-bridge-20261018/README.md) (`7.3.0-rc5-ZenbookA16-20261018-rc5-qcom1+`) and [`kernel/qcom-glymur-bridge.config`](kernel/qcom-glymur-bridge.config). Replaying all 104 patches (`64` base + `40` bridge) from `72d3fcf802c45d00b300f25b848a93c3a2bd7c7e` reproduces source tree `65fd4b07749a5d6b48f5b2dbbfc3e78681f04bf1`.
- Updated `packaging/zenbook-a16-kernel/package.py`, `packaging/zenbook-a16-hooks/install-hooks.sh`, initramfs hooks (`dracut`, `initramfs-tools`, `mkinitcpio`), and `iso/zenbook-install-to-disk.sh`:
  - Kernel packages record the audited DSP ABI marker (`zenbook-a16-dsp-abi = 1`).
  - `zenbook-a16-support` stages ALSA UCM2 configs, WirePlumber keep-awake policy, and platform drop-ins under `/usr/share/`, and invokes [`packaging/zenbook-a16-hooks/activate-hardware.sh`](packaging/zenbook-a16-hooks/activate-hardware.sh) in post-install hooks to link UX3607OA configs and conditionally unmask `dev-tpm0.device` / `dev-tpmrm0.device` when `CONFIG_TCG_QCOM` is enabled.
  - Initramfs hooks include the `qcom-next` / `qcom-topics` bridge modules (`lpasscc_glymur`, `snd_soc_lpass_rx_macro`, `snd_soc_lpass_tx_macro`, `snd_soc_wcd9378_sdw`, `snd_soc_sdca`, `rtc_qcom_glink`, `pwrseq_pcie_m2`, `qcom_tee_uefisecapp`, `tpm_qcom`) when present.

## 2026-10-14 — soc2 baseline

- Promoted `7.3.0-rc5-ZenbookA16-20261013-rc5-soc2+` as the repository and future-testing baseline after ordinary-boot validation.
- Added the exact config and 64-patch package; the prior 59 patches are unchanged. Five commits add error/cleanup fixes, DMA/SoundWire/Bluetooth/DP changes, QMP/Type-C ownership handling and a hibernation config fragment.
- Verified source replay, 8,487 installed hashes and current boot/module provenance. Retained the same-binary scrub, short CPU/Vulkan tests and user physical checks.
- The Btrfs free-space-cache error has not returned after cache rebuild; its cause remains unproven and no soc2 filesystem fix is claimed.
- USB1 SuperSpeed, Bluetooth peer tests, sleep, battery and long-duration stability remain unaccepted. Audio retains the keep-active workaround; saved boot fallback and Windows route are unchanged.

## 2026-10-12 — Booted audiopm1 promoted as the working audio baseline

- Promoted `7.3.0-rc5-ZenbookA16-20261008-rc5-audiopm1+` after the user confirmed
  all four physical channels. Both SoundWire controllers remain runtime active
  under a local board opt-in; this is not efficient PM or detach-cause closure.
- Added the exact native build config, a complete 59-patch export, checksums and
  the existing replay/build workflow in `kernel/rc5-20261008/`. Replay produces
  tree `14fd463c06510c760dde22ef215fcbd0bff9a898`. Old packages remain intact.
- Verified all 8,469 installed payload hashes, five firmware-visible candidate
  boot files and 627 saved fallback hashes. Release, root, live DT and EC profile
  match. Four labelled audio clips had balanced transport and retained attachment.
- On verified USB-PD power, a guarded 95-second CPU/Vulkan screen passed:
  80 samples, peak 50.5 C, NVMe 29.85 C, monitored AER sum 0 and no new kernel
  messages. USB0 hub Ethernet passed five interface-bound gateway replies.
- Updated the current status/build pages; archived the October 2 build record.
  Historical silent resets, suspend, battery drain, repeated audio transitions,
  USB1, other audio routes and full platform acceptance remain open. Current
  boot firmware omissions are recorded rather than carrying older Bluetooth
  success forward.
- Saved GRUB default, EFI order, Windows and fallback artifacts were preserved.
  This repository promotion did not reinstall or rebuild the running kernel,
  change audio runtime policy, reboot, suspend or select a new persistent default.

## 2026-10-02 — RC5 promoted, patch audit, GRUB cleanup, and a suspend negative result

- **Baseline upgraded to Linux v7.3-rc5** (`72d3fcf802c45d00b300f25b848a93c3a2bd7c7e`),
  promoting `7.3.0-rc5-ZenbookA16-20261002-rc5-integrated1+` to GRUB default:
  - **Correction**: the 2026-09-30 entry below targeted v7.3-rc4 (`93f51579e7df`),
    which was already one RC behind when written. rc5 is the current release
    candidate and is what this build uses. No rc4 kernel was ever built or
    installed here, so the `zenbook-a16-rc4` entry described in that entry and in
    `docs/current-build.md` never existed.
  - Image, 8463 modules, DTB and a 61.6 MB initramfs built and installed. The DTB
    contains `embedded-controller@76`; the initramfs carries the four ADSP blobs
    and the A16 AudioReach topology required for early audio.
  - **This kernel has not been booted.** Promotion is not a validation sign-off.
    The RC3 baseline is retained as the proven-good fallback entry.
- **Patch audit against rc5** (all 24 RC3 patches replayed on a throwaway index):
  - Retired 1 patch: `drm/msm/dp: skip PUSH_IDLE when the link was never enabled`
    is now upstream (`e249a6e2a130`), as the 2026-09-30 entry predicted.
  - The other 23 applied unchanged — none needed rebasing, none found obsolete.
  - Added 5: the EC v3 series (4) and PMH0104 camera LDOs (1), for 28 total.
  - The camera LDO diff arrived headerless and was rewritten as a real commit so
    the series replays with `git am`. It remains inert until a DT node consumes it.
  - Config delta versus RC3 is two lines: `CONFIG_EC_ASUS_GLYMUR=m` and the
    retargeted `LOCALVERSION`.
- **GRUB restructured from 38 entries to 10**:
  - Default is the new RC5 baseline; the cmdline is deliberately identical to the
    RC3 baseline so the kernel is the only variable across the promotion.
  - The proven RC3 baseline moved into FALLBACKS as the first choice. The two
    Fedora entries stay marked UNVERIFIED.
  - The 24-entry "Earlier builds" archive and six superseded USB1 experiments left
    the menu. **No artifacts were deleted** — kernels, modules, DTBs and
    initramfs all remain in `/boot` and `/lib/modules`, and the previous menu is
    preserved under `~/kernel-build/backups/`.
- **Spontaneous silent reset on 2026-10-02 — the restart is NOT a build crash and NOT a suspend failure**:
  - The build completed successfully at 09:35:43. The machine then reset at
    **09:38:08**, about 2.5 minutes later, with no build running: an ordinary
    desktop session (tailscaled, D-Bus, an Electron app) simply stops logging.
    No orderly shutdown, no panic, oops, `Call trace`, AER, thermal or watchdog
    message, empty `/sys/fs/pstore/`.
  - This is a third unexplained silent reset, and it is better evidence than the
    earlier "high-parallelism build resets" notes because it happened with nothing
    compiling. Heavy manifest-verification I/O was in flight at the time; that is
    a plausible but unproven contributor and no causal claim is made.
- **Retraction — the earlier reading of the 09:39:57 event was wrong**:
  - An earlier revision of this entry claimed a power-key suspend reset the SoC
    and thereby contradicted `99-glymur-suspend.conf`. Both halves of that were
    incorrect. The attribution came from `journalctl -b -1`, and this machine's
    journal boot list is corrupt (`--list-boots` reports September dates; every
    kernel-start marker is stamped `Sep 13 20:00:00`). Keying on `_BOOT_ID` shows
    four separate boots today, not two.
  - Corrected: the 09:39:57 power-key press was user-initiated and belongs to boot
    `696b5d8c`, the boot *after* the reset. The reset was the silent 09:38:08 death
    of boot `c1016cc2f`, which involved no suspend at all.
  - Withdrawn: the claim that the `glymur_pci_skip=5` mitigation was shown
    insufficient. The knob was present, but the event is confounded — the machine
    resets silently on its own, so a boot ending at the suspend entry is equally
    consistent with a suspend failure and with an unrelated reset.
  - Still open: the journal holds zero resume events across all six recorded
    suspend attempts, so either every suspend failed or resume is not logged.
- **GRUB was reading a different config than the one being edited** (found when
  the RC5 promotion did not appear in the boot menu):
  - Two `/boot/grub2/grub.cfg` files exist here. GRUB reads the **btrfs top-level
    subvolume (ID 5)** because `EFI/fedora/grub.cfg` searches a *filesystem* UUID
    with no subvolume selector; the running root is subvol 259. Each `menuentry`
    re-searches, so kernels load from 259 while the config comes from 5.
  - `grub2-mkconfig -o /boot/grub2/grub.cfg` therefore updates a file the
    bootloader never reads. The RC5 promotion was invisible for exactly this
    reason, and the top-level copy had been stale since 2026-09-30.
  - That stale copy also held `next_entry=zenbook-a16-usb1-winseq1-20260925`, a
    one-shot id that predated the cleanup and outranks `saved_entry`; had no
    fallbacks submenu at all; and left a dozen entries loose at the top level.
  - Fixed by installing the generated config to **both** subvolumes and setting
    `saved_entry` on all three `grubenv` files (top level, running root, ESP),
    clearing the stale `next_entry` on each.
  - A second, separate bug: the per-entry `search --set=root --fs-uuid` resolves
    to the **top level** too, not to the running root. GRUB therefore loads
    `vmlinuz`, `initrd` and `devicetree` from the top-level `/boot`, while the
    kernel mounts root from the default subvolume via `rootflags` and reads
    `/lib/modules` from there. Installing the kernel only into the running root
    produced a menu entry that failed with "file not found" for all three. The
    rc5 artifacts are now mirrored into subvol 5 and all 36 entries audit clean
    against it. New `boot-kit/install-boot-artifacts.sh` does the mirroring,
    clears stale `next_entry` on every `grubenv`, and audits every entry.
  - Side effect worth knowing: the top-level `dualport1` entry was **missing**
    `phy_qcom_qmp_combo.usb1_diag=1`, so runs booted from it had the 100ms PCS
    sampler inactive despite the entry being the sampler control. Re-added.

- **Fixed a manifest bug inherited from the RC3 build script**: `build.sh` hashed
  `SHA256SUMS` into itself, because the shell creates the file for the redirection
  before `find` runs. `sha256sum -c` therefore always reported one spurious
  failure. The manifest now excludes itself and verifies 8481/8481.

---

## 2026-09-30 — Upgrading to v7.3-rc4, retiring mainline DP patch, promoting EC v3, and staging PMH0104 camera LDOs

- **Baseline upgrade target: Linux v7.3-rc4**:
  - Advancing the kernel baseline target from `v7.3-rc3` to `v7.3-rc4` (`93f51579e7df248780214094418f205253383cc5`).
- **Retiring `drm/msm/dp: skip PUSH_IDLE when the link was never enabled` (Patch 0007)**:
  - Retired from our out-of-tree patch queue. The patch has landed upstream in mainline Linux (commit `e249a6e2a130c08bb4d8b0a55cbe29754307e5c9`), included in the combined display fixes update for Linux 7.3 and backported into stable releases (`6.18.54`, `7.2.8`).
  - Gating `DP_STATE_CTRL_PUSH_IDLE` on `->power_on` is now standard in upstream `drivers/gpu/drm/msm/dp/dp_display.c`.
- **Promoting ASUS Embedded Controller (EC) v3 integration into the promoted series**:
  - Konrad Dybcio's v3 EC series (`platform: arm64: Add a driver for the EC found on ASUS Glymur machines`, dt-bindings, and A16 DT node; `patches/rc3-ec-v3-hid-20260923/`) has been verified on hardware in the `usbdiag2ecv3hid1+` / `usb1hubdiag1+` test kernels and reported helping in daily use. Promoted from test-kernel status into the primary baseline stack.
  - Carried alongside Jesse's local follow-up patch (`LOCAL: keep HID ownership of Zenbook keyboard backlight with EC v3`) to ensure keyboard backlight ownership remains exclusively with the proven `hid-asus` driver rather than registering a competing EC LED endpoint.
- **Staging PMH0104 camera LDO support (`glymur-pmh0104-camera-ldos.patch`)**:
  - Incorporating `ldo4` (1.8 V dovdd) and `ldo7` (2.8 V avdd/dvdd) definitions into `drivers/regulator/qcom-rpmh-regulator.c` under `pmh0104_vreg_data[]` on PMIC `I_E0`.
  - Unblocks power delivery for the OmniVision OV02C10 front camera sensor on `cci1_i2c0` in preparation for upcoming camera bring-up.

---

## 2026-09-19 — RC3 working baseline and boot housekeeping

- Promoted `7.3.0-rc3-ZenbookA16-20260919-rc3-integrated1+` as the working default,
  retaining test3 and the older baseline as fallbacks. Archived obsolete GRUB
  entries without removing their artifacts.
- Integrated selected next backports and local board compatibility on v7.3-rc3;
  camera changes remain separate. See [build status](docs/current-build.md).
- Packaged the exact 24-patch RC3 series and config; source-tree replay matches
  the running build's source. Added tested diagnostic cleanup, bounded storage
  and stricter service gates; installed the persistent collector as root-owned files.
- Corrected mixer startup, quarantined malformed crash data, and cleaned up
  session startup. Measured boot time fell from 50.8 s to 15.6 s.
- Removed EasyEffects and the obsolete standalone SOCCP module-load entry.
- **Audio remains unresolved:** manual device cycling recovered silent channels
  on RC3 without restarting the audio daemons. Physical cold-boot/idle validation
  and investigation of spontaneous resets remain open.

## 2026-09-16 — SoundWire audio speaker pops eliminated, multi-slave alert demotion fixed, dead stream resolved

> Superseded by the 2026-09-19 status: single-sided audio and recovery remain
> unresolved. The heading below records the original conclusion, not current validation.

- **Speaker pop and dead audio stream root causes identified and resolved**:
  Investigated loud pops on start/stop/seek of audio and reproducible single-sided playback
  (left channel permanently dying while right channel plays) on ASUS Zenbook A16 (`UX3607OA`):
  1. **Multi-Slave Alert Demotion**: `drivers/soundwire/qcom.c`'s `qcom_swrm_get_alert_slave_dev_num()`
     only wrote `ctrl->status[devnum] = SDW_SLAVE_ALERT` for the alerting slave, leaving sibling
     slaves (the Woofer/Tweeter pair on `swr0` or `swr3`) with 0 (`SDW_SLAVE_UNATTACHED`).
     `sdw_handle_slave_status()` observed `UNATTACHED` for the sibling and called
     `wsa884x_update_status()`, marking `hw_init = false` and setting the regmap cache-only.
     This permanently silenced that speaker channel until reboot.
     *Fix*: Call `qcom_swrm_get_device_status(ctrl)` inside `qcom_swrm_get_alert_slave_dev_num(ctrl)`
     so the full register `SWRM_MCP_SLV_STATUS` is decoded for all devices before status processing.
  2. **Destructive Reset on Bus Clash (`MASTER_CLASH_DET`) & Port Collisions**: Earlier local commits
     (`c9cb9438c4e8`, `b6b0bb267d62`) hooked `SWRM_INTERRUPT_STATUS_MASTER_CLASH_DET`, `DOUT_PORT_COLLISION`,
     and `READ_EN_RD_VALID_MISMATCH` to a hard controller reset (`SWRM_COMP_SW_RESET`).
     During live playback, transient bus clashes routinely occur; resetting the master controller
     severed clock and framing, causing loud speaker pops, parity errors on the WSA8845 amplifiers,
     and dropped streams.
     *Fix*: Restored upstream Linux kernel behavior: mask the interrupt bit and log rate-limited,
     preserving the active stream and preventing mid-playback controller resets.
  3. **Non-Destructive Command FIFO Flush**: Aligned `RD_FIFO_UNDERFLOW` and `RD_FIFO_OVERFLOW` with
     `WR_CMD_FIFO_OVERFLOW` and `CMD_ERROR` by flushing the command FIFO (`ctrl->reg_write(ctrl, SWRM_CMD_FIFO_CMD, 0x1)`)
     instead of resetting the controller.
  4. **Probe-Time Cold-Boot 3x Reset Storm on `swr0` (Left Channel)**: During probe, checking
     `ctrl->status[slave->dev_num] != SDW_SLAVE_ATTACHED` in `qcom_swrm_all_slaves_attached()`
     failed on every boot because `ctrl->status` is only populated by IRQs, not during probe.
     This triggered 3 consecutive hardware resets at boot, leaving `swr0` stuck at Dev 0.
     *Fix*: Reverted `qcom_swrm_all_slaves_attached()` to verify `!slave->dev_num`, stopping the probe reset loop.
  5. **Status Wipe on Dev 0 Attachment**: Restored `ctrl->slave_status = slave_status` tracking and removed
     spurious execution of status handlers when Dev 0 attaches before enumeration finishes.
  6. **Quad Channel Map Swap Resolved**: WirePlumber configuration `/etc/wireplumber/wireplumber.conf.d/51-glymur-ucm.conf`
     had `audio.position = [ FL RL FR RR ]`, swapping Front Right and Rear Left channels. Corrected to `[ FL FR RL RR ]`
     to match hardware ALSA PCM order, restoring correct spatial alignment across all 4 speakers.
- **Artifacts Produced**:
  - Patch: `patches/0002-soundwire-qcom-alert-status-and-recovery-fix.patch`.
  - Internal doc: `internal-docs/audio-pop-and-drop-triage-2026-09-16.md`.
  - Test kernel: `7.2.0-ZenbookA16-20260916-audiofix` built via `build-0916-audiofix.sh`,
    installed via `install-0916-audiofix.sh` with safe one-shot `next_entry` GRUB test arming.
    The known-good baseline fallback entry `zenbook-a16` (`7.2.0-ZenbookA16-20260819+`) was preserved.

---

## 2026-09-16 — Wi-Fi 7 (QCC2072) cold-boot enumeration fixed, ath12k softirq storm eliminated, crash resolved

- **Crash triage (`2026-09-16 20:29:08 EDT`)**: Resolved the system panic and journal corruption.
  The crash was preceded by `NOHZ tick-stop error: local softirq work is pending, handler #280/#80`,
  context switch spikes to 133k ctxsw/s, and core 4 pegged at ~400% CPU system time. Traced
  to `drivers/net/wireless/ath/ath12k/pci.c`: `ath12k_pci_ext_grp_napi_poll()` unconditionally
  re-enabled group IRQs even when `napi_complete_done()` returned false, causing an immediate
  interrupt loop in softirq context. Guarded with `if (napi_complete_done(napi, work_done))`.
- **Root cause of missing / intermittent Wi-Fi resolved**:
  The ASUS Zenbook A16 uses a Qualcomm QCC2072 Wi-Fi 7 package (`17cb:1112`) on PCIe controller 4
  (`pcie@1bf0000`, root port `pcie4_port0`). Three compounding issues prevented reliable boot:
  1. `drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.c` lacked the `pci17cb,1112` compatible string,
     so the power sequencer never bound to the Wi-Fi PCIe device node.
  2. `arch/arm64/boot/dts/qcom/glymur-asus-zenbook-a16-ux3607oa.dts` omitted `wifi@0` under
     `pcie4_port0` entirely, instead attempting an artificial `wlan-connector` graph node
     connected across both `pcie4_port0` and `uart14`. This created an OF cycle that `fw_devlink`
     broke non-deterministically.
  3. `CONFIG_POWER_SEQUENCING_QCOM_WCN` and `CONFIG_PCI_PWRCTRL_PWRSEQ` were compiled as modules (`=m`).
     Because `pcie-qcom` is built into the kernel (`=y`), it attempted PCIe link training at early
     boot (`t ~ 0.001s`) before modules could load. With `tlmm 117` (`wlan-enable-gpios`) low,
     PCIe link training failed on cold boot and the device never enumerated.
- **Fix deployed**:
  - Added `pci17cb,1112` to `pwrseq_pwrctrl_of_match[]` in `drivers/pci/pwrctrl/pci-pwrctrl-pwrseq.c`.
  - Added user prompt to `PCI_PWRCTRL_PWRSEQ` in `drivers/pci/pwrctrl/Kconfig` and built both
    `CONFIG_POWER_SEQUENCING_QCOM_WCN=y` and `CONFIG_PCI_PWRCTRL_PWRSEQ=y` directly into the kernel.
  - Added `wifi@0` node with full PMU regulator supplies to `&pcie4_port0` and removed `wlan-connector`
    and `uart14` endpoints in `glymur-asus-zenbook-a16-ux3607oa.dts`. Synced to `dts/glymur-asus-zenbook-a16-ux3607oa-merged.dts`.
  - Patch created at `patches/0001-PCI-pwrctrl-ath12k-glymur-wifi7-qcc2072-pwrseq.patch`.
  - Internal doc written at `internal-docs/wifi-qcc2072-pwrseq-triage-2026-09-16.md`.
  - Kernel built as `7.2.0-ZenbookA16-20260916-wififix` (`build-0916-wififix.sh`), installed via
    `install-0916-wififix.sh` with a one-shot `next_entry` GRUB test arming. Default baseline
    entry `zenbook-a16` (`7.2.0-ZenbookA16-20260819+`) was preserved untouched.

---

## 2026-09-06 — camera board wiring recovered from the AeoB blobs; `cci0_i2c0` retracted

- **Method that unlocked it: decode BOTH sensors' AeoB power-sequence blobs together.**
  `CAMF_RES_QRD.bin` (front) and `CAMI_RES_QRD.bin` (aux) encode the literal Windows
  power-up/power-down sequence. A field identical in both is a *shared* resource; one that
  differs is per-sensor. That single distinction is what turns a pile of GPIO numbers into
  an unambiguous mapping. Cross-checked against `drivers/pinctrl/qcom/pinctrl-glymur.c`,
  whose per-pin function tables turn raw mux indices into names.
- **⚠️ RETRACTION: the sensor is not on `cci0_i2c0`.** The 2026-08-21 node's own comment
  called that bus "a genuine guess … the one dimension most likely to be wrong", and it
  was. The blob's `TLMMGPIO_V2` entry muxes `{gpio=0x6a=106, func=1}`; `PINGROUP()` places
  `msm_mux_gpio` at `funcs[0]`, so func 1 on pin 106 is `cci_i2c_scl`. The three
  `cci_i2c_scl`-capable pins are 102/104/106, giving bus pairs `cci0_i2c0` (101/102),
  `cci0_i2c1` (103/104), **`cci1_i2c0` (105/106)**. The entry is identical in both blobs,
  which is exactly what a shared control bus looks like.
- **Recovered, with evidence grades in `docs/hardware.md`:** MCLK4 pin **TLMM 100**
  (`cam_asc_mclk4` — the only MCLK4-capable pin; `cam_mclk_groups[]` is gpio96–99 =
  MCLK0–3); front reset **TLMM 239**; aux reset **TLMM 109**; `dovdd` = **LDO4 on PMIC
  `I_E0`** @ 1.8 V (in both blobs — shared); `avdd`+`dvdd` = **LDO7 on `I_E0`** @ 2.8 V;
  aux analog = LDO3 on `I_E0`; module boost = BUCK_BOOST1 on `B_E0` @ 3.4 V; CPAS AHB
  80 MHz. `I_E0` is `pmh0104_i_e0` — the board dts already uses the identical id
  convention (`qcom,pmic-id = "B_E0"` matches the blob string `..._B_E0` exactly).
- **"Missing DVDD" was never missing.** The blob votes only two LDOs because `avdd` and
  `dvdd` share the 2.8 V rail — the same wiring the ASUS Zenbook A14 uses.
- **⛔ New blocker found: `pmh0104` has no LDOs in the kernel.** `pmh0104_vreg_data[]` in
  `drivers/regulator/qcom-rpmh-regulator.c` declares `smps1`–`smps4` only, and the board
  dts had no `I_E0` `rpmh-regulators` node at all. Staged as
  `patches/glymur-pmh0104-camera-ldos.patch`: `ldo4` (`pmic5_nldo530`, which spans
  320000+n*8000 up to 2.0 V) and `ldo7` (`pmic5_pldo530_mvp150` — 2.8 V is out of nldo
  range and *must* be a pldo). The three `pldo530_mvp{150,300,600}` variants differ only
  in `hpm_min_load_uA`, not voltage, so the pick cannot yield a wrong voltage.
  ⚠️ `CONFIG_REGULATOR_QCOM_RPMH=y` — this is a **full kernel rebuild**, not a module swap.
- **Verified the failure mode of shipping the DT ahead of the kernel.**
  `rpmh_regulator_init_vreg()` returns `-EINVAL` on an unknown subnode and
  `rpmh_regulator_probe()` bails immediately — so on the current kernel `regulators-5`
  simply fails to probe and the sensor defers forever. Blast radius is that node only;
  the other PMICs are separate platform devices. Safe to boot, just inert.
- **Two DTBs staged**, both built clean from `wt-baseline-combined`, both verified by
  decompile to place `camera@36` under `cci@ac16000/i2c-bus@0`:
  - `…-ov02c10-cci1i2c0.dtb` — corrected bus/pins, **no supplies** (dummy regulators).
    Runs on the current kernel; answers the bus question *if* UEFI left the rails voted up
    across the handoff, which RPMh vote persistence makes plausible.
  - `…-ov02c10-full.dtb` — full wiring incl. `regulators-5`. Needs the LDO kernel.
  GRUB entries `zenbook-a16-ov02c10-cci1i2c0` and `zenbook-a16-ov02c10-full` added under
  "Test DTBs". **Default is untouched** (`zenbook-a16`). `grub.cfg` backed up to
  `grub-backups/grub.cfg.bak-pre-camera-20260906`, `40_custom` to
  `40_custom.bak-pre-camera-20260906`; `40_custom` re-synced and confirmed by a
  `grub2-mkconfig` dry-run diffing **identical** to the live `grub.cfg`, so a future
  regeneration will not silently delete these entries (the 2026-08-23 trap).
- **`README.md` camera bullet was badly stale** — it still claimed CAMSS has no support for
  this SoC generation and that the sensor was unidentified, both untrue since 2026-08-21.
  Rewritten.
- **Nothing in the latest rc helps.** `v7.3-rc1` is the newest tag and `zenbook-next-0831`
  is `next-20260831` on top of it. Last commit to `drivers/media/platform/qcom/camss/`
  anywhere is 2026-06-04 (a macro rename); last `ov02c10.c` commit is 2025-12-08. No
  `qcom,glymur-camss` compatible exists, and no upstream DT carries a camss node for
  x1e80100 either. Rebasing gains the camera nothing.

---

## 2026-08-23 — GRUB loadenv error fixed, Wi-Fi/GPIO regression ruled out, CCI baseline promoted

- **GRUB `load_env` error on every boot, fixed.** `/boot/grub/grubenv` carried a stale
  `env_block=512+1` variable (Fedora's raw-block BLS environment feature). `GRUB_ENABLE_BLSCFG=false`
  here and root is btrfs on `nvme0n1p17` with no `bios_grub`/reserved area backing that block
  range, so the unconditional `00_header` boilerplate (`if [ "${env_block}" ]; then ... load_env
  -f "(${root})512+1"; fi`) tried to load a nonexistent raw environment block every boot. Cleared
  with `grub2-editenv /boot/grub/grubenv unset env_block`; `saved_entry`/`boot_success` etc. are
  untouched. Reversible with `grub2-editenv /boot/grub/grubenv set env_block=512+1`.
- **Wi-Fi "baseline has no Wi-Fi" — not a GPIO regression.** Decompiled and diffed the baseline
  DTB (`7.2.0-ZenbookA16-20260819+.dtb`) against the CCI-camera test DTBs: the diff is purely
  additive (`camss@acb7000`, `cci@ac15000` nodes) plus phandle renumbering. `wcn7850-pmu`
  (`wlan-enable-gpios`/`bt-enable-gpios`) and `gpio-reserved-ranges` are byte-identical across
  baseline and all three camera test DTBs. The camera GPIO work did not touch Wi-Fi's pins.
  Not independently reproduced live on the plain baseline entry this session (was booted on
  `ov02c10-test` throughout, where Wi-Fi is confirmed working) — if it recurs, it isn't the DT.
- **Baseline promoted to the CCI-test DTB.** `zenbook-a16` (id, default) now boots
  `7.2.0-ZenbookA16-20260819-cci-test.dtb`'s content (CCI0/CCI1 registration, `i2c_qcom_cci`
  blacklisted so nothing autoprobes) instead of the pre-camera DTB. Old baseline preserved as
  `7.2.0-ZenbookA16-20260819-precamera.dtb`, reachable via Test DTBs → "prev baseline: 20260819,
  pre-camera" (`prev-20260819-precamera`). Edited `/boot/grub/grub.cfg` directly (backed up to
  `grub.cfg.bak-pre-cci-promote-20260823`) rather than regenerating via `grub2-mkconfig`, since
  `/etc/grub.d/40_custom` has drifted out of sync — it's missing the `ov02c10-test`/`camss-test`/
  `cci-test` entries entirely, which live only as hand-edits in `grub.cfg`. Regenerating would
  have silently deleted them.
- **`/etc/grub.d/40_custom` reconciled with `grub.cfg`.** Extracted the live custom section
  (between grub2-mkconfig's own `### BEGIN/END /etc/grub.d/40_custom ###` markers) back into
  `/etc/grub.d/40_custom`, so it now regenerates byte-identical to the hand-edited `grub.cfg`.
  ⚠️ Trap hit and fixed during this: a `cp`-made backup of the old `40_custom` left inside
  `/etc/grub.d/` inherited the executable bit and got picked up by `grub2-mkconfig` as its own
  script, duplicating the entire menu — caught via a dry-run (`grub2-mkconfig -o <scratch file>`,
  diffed before touching anything live) before it hit `/boot/grub/grub.cfg`. Backups belong
  outside `/etc/grub.d/`; `/home/jcasco/grub-backups/` is the existing convention for that.
  Then ran `grub2-mkconfig -o /boot/grub/grub.cfg` for real (backed up to
  `grub-backups/grub.cfg.bak-pre-real-mkconfig-20260823`): the only change was `set default=`
  reverting from the session's manual `zenbook-a16-ov02c10-test` override back to
  `GRUB_DEFAULT=zenbook-a16` (now the CCI-promoted baseline) — done deliberately, at Jesse's
  choice, not a side effect.

---

## 2026-08-21 — Windows-partition cross-check: thermal doc reconciliation, camera sensor IDs

- **Repo sync**: pulled 2 commits from the workstation (`ff91ad5` eDP v8 PHY power-on
  sequencing fix retiring the HBR3-force hack + wsa884x `pm_runtime` fix, `012bddf`
  UPSTREAM-CREDITS.md trim) that hadn't reached `origin/main` or `loazen` yet. Fast-forward,
  no conflicts.
- **New method: mounting the BitLocker-encrypted Windows partition (`nvme0n1p14`) read-only**
  for driver/ACPI archaeology, via `cryptsetup bitlkOpen` (native BitLocker support in
  `cryptsetup` 2.8+, no `dislocker` needed) + `ntfs-3g`. The BitLocker header reports a
  volume size larger than the partition (~950 GiB vs. the actual 929 GiB) — a stale FVE
  metadata field left over from whatever shrank the partition to make room for the Fedora
  install; NTFS's own on-disk geometry matches the real partition exactly, so this is
  cosmetic, not corruption. `ntfs-3g` independently refused read-write on its own (Windows
  Fast Startup left the volume hibernated/dirty) regardless of the mount flags requested —
  worth knowing that safety net exists and fires correctly.
- **Camera — sensor identity resolved.** `docs/hardware.md` originally marked the sensors
  blocked on driver-store extraction. Cross-referencing board-specific extension packages
  in `setupapi.dev.log` against generic reference-design packages resolved both parts:
  - **Front/main sensor**: OmniVision **OV02C10** (2 MP), staged via `qccamfrontsensor_extension8480.inf` (`com.qti.sensormodule.ov02c10.{bin,json}`).
  - **Aux/IR sensor (Windows Hello)**: SK Hynix **HM1092**, staged via `qccamauxsensor_extension8480.inf` (`com.qti.sensormodule.hm1092.{bin,json}`).
  - *(Retraction)* An initial read of generic `.sys` probe strings suggested Azurewave/OV9234 and OV08X/IMX688 candidates; these were reference-design fallbacks, not the board-populated sensors.
  - `CAMP` MMIO/IRQ resources in the Windows dump match the existing DSDT extraction.
- **Thermal — reconciled stale docs, cross-checked against Windows, no new gap found.**
  `docs/power-and-thermal.md` still framed `cooling-maps` as "★ NEXT" though they landed
  2026-07-31/08-02 (`docs/hardware.md`/`docs/modifications.md` already had this right) —
  added a stale-status note and struck the item. Cross-checked the Windows ACPI thermal
  device inventory (`SUMMARY_REPORT.txt`) against Linux: the 9 `Qualcomm Temperature Sensor
  Device` nodes map 1:1 to the 9 SPMI PMIC `temp-alarm` zones already bound; the 3
  "mitigation" nodes are software policy with a Linux equivalent for 2 of 3 (CPU governor +
  `cooling-maps`, `ath12k_thermal`) and no equivalent for the third (NSP0/CDSP, an NPU
  bring-up gap, out of scope here). Grepped the full Windows device dump for NVMe/WSA884x
  thermal entries and found none — **neither OS puts those two devices on the OS
  thermal-policy bus on this hardware**, so the thermal mapping investigation's open
  question ("is this a known gap upstream too?") is answered: not a reference-design gap,
  just unmanaged on both OSes. See `docs/hardware.md` for the hardware inventory.

---

## 2026-08-17 — Rebase on `next-20260817`, SoundWire deferred probe resolution, trusted TPM2 fix

- **Baseline rebase to `next-20260817`**:
  - Reconciled A16 DTS with upstream merged DTS (1130 lines), carrying local fixups (`regulator-always-on` for WCN 3.3V, `wcn7850-pmu` node, path-based thermal zone cleanup).
  - Maintained 11-patch functional kernel delta (<350 lines): SCMI polling, eDP rate-set reachability, push_idle guard, local HBR3/PCI skip workarounds, HID Zenbook keyboard feature completion, audio q6apm fast-retry, SoundWire auto-enumeration/reprobe, and trusted TPM2 include.
- **SoundWire & Audio bring-up**:
  - Isolated root cause for unattached SoundWire slaves: probe deferrals on dependent resources (e.g. `reset-gpios` through LPASS TLMM) leave slaves un-enumerated if the deferred probe queue isn't re-triggered promptly. Added direct `device_reprobe()` on unattached slaves during controller probe.
  - Added device 0 alert auto-enumeration trigger and bus clash recovery.
  - Added EasyEffects systemd service hook to guarantee clean 4-channel linking on startup.
- **Security / Keys**:
  - Fixed missing `<linux/asn1_decoder.h>` include in `security/keys/trusted-keys/trusted_tpm2.c` for `CONFIG_TRUSTED_KEYS=y`.

---

## 2026-08-16 — Audio UCM2 & routing stabilized, Bluetooth verified, GRUB menu cleaned

- **Audio routing & Quad WSA8845 speaker resolution**:
  - Restored upstream shared `reset-gpios` (`gpio12` Left, `gpio13` Right) and removed conflicting `output-low` pinctrl that clamped speaker amplifiers in reset during boot and triggered startup SoundWire bus clashes.
  - Standardized kernel sound card driver ([`sound/soc/qcom/x1e80100.c`](file:///home/jcasco/kernel-build/zenbook-next/sound/soc/qcom/x1e80100.c)) 4-channel slot mapping to standard quad layout: `[FL FR LB RB]` (WooferLeft, WooferRight, TweeterLeft, TweeterRight), matching PipeWire quad layout `[FL FR RL RR]`.
  - Configured WirePlumber with standard quad mapping and automatic stereo upmixing, ensuring EasyEffects and standard stereo clients route cleanly to both Left and Right speaker pairs simultaneously.
- **Bluetooth**: WCN7850 Bluetooth controller verified on `hci0` over UART14 via native power sequencing.
- **GRUB Bootloader hierarchy**: Reorganized `/etc/grub.d/40_custom` and `/etc/default/grub` to establish clean top-level menu hierarchy (Fedora ARM baseline default, Windows Boot Manager chainloader, UEFI Firmware Settings, and Test DTBs submenu). Configured persistent `saved_entry=zenbook-a16` across both `/boot/grub/grubenv` and `/boot/grub2/grubenv` to survive `grubby` reapplications and reboots.

---

## 2026-08-15 — external report: DPMS-on wake reset is a separate, upstream-fixed cause

GitHub issue #2 (142spp) reports a hard SoC reset on **DPMS on** (display wake),
distinct from the PHY-regulator teardown reset we fixed on the disable/modeset path.
With the panel and DPTX/DPU cleanly suspended, requesting DPMS on reset the machine —
no panic, no pstore, reproducible with `kscreen-doctor --dpms off` then `on`.

Root cause: `dpu_core_perf_crtc_update()` computes a zero aggregate DPU core clock
rate when the CRTC goes offline and passes it to `dev_pm_opp_set_rate()`, which resets
the SoC. Upstream fixed it in `next-20260807` with a guard in
`drivers/gpu/drm/msm/disp/dpu1/dpu_core_perf.c`:

    /* If we're going offline, PM callbacks will disable the clocks instead */
    if (!clk_rate)
        return 0;

Donggeun Lee backported just that hunk and got 13 consecutive clean DPMS off→on cycles.

This is a **second, independent** reset path: our `PUSH_IDLE` guard (2026-08-07) covers
the disable/modeset path; the upstream `dpu_core_perf` guard covers the enable/wake
path. Our `next-20260807` baseline already carries both, so the daily driver is covered.

---

## 2026-08-07 — the display comes up on current linux-next, and the silent reset is solved

**Two bugs, both found by measurement on hardware, and the machine now boots a working
display on `next-20260803` (7.2-rc6).** Before today, no unmodified upstream kernel had ever
lit this panel.

**1. The silent SoC reset was the DP disable path, not the compositor.** Every failing boot
died 1.9–4.3 s after the Wayland session started, which made the compositor look guilty for
weeks. It was not. When eDP link training fails, `msm_dp_display_atomic_enable()` returns
early leaving `->power_on` false, but `msm_dp_display_atomic_disable()` writes
`DP_STATE_CTRL_PUSH_IDLE` anyway — the one step of the teardown that is not gated on that
flag. On this SoC TrustZone answers it by force-stopping the SOCCP and ADSP, and the machine
resets silently ~50 ms later with no oops and no panic. The compositor was simply the first
thing that performed a modeset; `echo 1 > /sys/class/graphics/fb0/blank` reproduces it with
no compositor, no GPU and no login. A one-line guard fixes it, verified by repair.

**2. The eDP PHY on this SoC trains only at HBR3.** Forcing each rate in turn on otherwise
identical kernels: RBR and HBR fail clock recovery outright, HBR2 completes clock recovery
and never completes equalization, and 8.1 Gbps trains on the first attempt every time. The
panel advertises **HBR2 as its maximum**, so a correct kernel selects the one rate that
cannot work and the screen stays black. `phy-qcom-edp.c` is byte-identical at
`next-20260713` and `next-20260803`, so this is long-standing, not a regression. Reported
upstream; our local override is deliberately **not** proposed, because it drives the link
above the sink's advertised maximum.

### ⛔ Retracted

- **"The toolchain is the variable."** A long detour concluded that kernels built with the
  cross compiler reset and natively built ones did not. False. The "surviving" native build
  never brought `msm` up at all — no `card1`, no `eDP-1`, no `Initialized msm` — so it never
  performed a modeset and never reset. It was running on the UEFI framebuffer. Nothing about
  the compiler resets this SoC.
- **"No pure upstream kernel has ever booted this laptop"** and **"the working kernel cannot
  be reproduced, so decompile it."** Both rested on the same bad reading. The working kernel
  was never special; it simply forced HBR3.
- **"It is an rc3 → rc6 regression."** Tested directly: an rc6 kernel built with the rc3
  `drivers/gpu/drm/msm/dp` directory fails identically. The DP rework is exonerated.

### Method note that cost the most time

`grep -c "link training"` returning 0 is **not** evidence that training succeeded — it is
also what you get when the display driver never binds. Confirm the connector exists first.
Likewise, a kernel log from a boot that reset at ~23 s is missing its early lines, because
journald had not flushed them; several boots were scored on absent evidence. Kernel messages
captured over netconsole were what finally settled it.

## 2026-08-04 (evening) — a first upstreamable patch, and two conclusions withdrawn

**The project has a patch worth sending.** `arm,no-completion-irq;` on the `scmi` node —
one line, `git format-patch` format, building clean against `next-20260803` and running on
the machine, with all three cpufreq policies scaling. ⚠️ Earlier the same day these notes
said that property was not upstream. Wrong: it is documented in `arm,scmi.yaml` and read by
`drivers/firmware/arm_scmi/driver.c`. Upstream simply does not set it on glymur, so no driver
or binding change is needed.

**The silent reset runs on a fixed timer.** Three unrelated configurations died at 27, 26 and
26 seconds past first contact. That is a timeout, not a race, and it redirects the search
from init ordering to timers, watchdogs and handshake deadlines.

**Eliminated by single-variable boot test, each against a pure upstream control:** the camera
clock controller, `.use_rpm` on `gcc_glymur_desc`, `qcom,pdc-ranges`, the whole local patch
set, QSEECOM, and the SoCCP remoteproc. QSEECOM had looked compelling — it was allowlisted
for this exact laptop inside the regression window — and it made no difference.

**Five other tests produced no information at all, and are recorded as void rather than
negative.** A reset repoint that swapped a reset out instead of adding one; a dwc3 test where
probe ordering released the clocks before the path under test ran; a ramoops attempt against
a kernel built without the console backend; a module that loaded but could not be shown to
have attached; and a watchdog field that is only populated on other platforms. Each looked
like an answer. ⇒ Two rules came out of it: **prove the variable actually moved** before
scoring an elimination, and **treat a suspiciously fast reboot as a failed probe, not a
death**.

**`com_aux` is not a DP-only bug.** Reading the clock controller directly during a failing
boot eliminated the remaining structural suspects — the USB4 DP0 reset is already deasserted
and untouched by the driver, the power domain is byte-identical to a working instance, and
the parent clock source is shared with a clock that enables fine. With the tertiary USB
controller enabled, the **USB half of the same PHY also fails**. So `phy@88e1000` is
non-functional for both USB3 and DisplayPort, and the report drafted around `com_aux` needs
rebuilding on that basis.

**The eDP link-rate explanation is downgraded to conditional.** Decoding the panel's own
DisplayID gives 2880x1800 at a 709.632 MHz pixel clock, with the EDID declaring 10 bits per
colour. At 8 bpc that fits HBR2 with 1.4 % to spare; at 10 bpc it needs 21.3 Gbps and cannot
fit HBR2 at all. If the driver programs 10 bpc then 8.1 Gbps is *required and correct*, not
"an accident of the rate-set bug" as recorded here previously — and Konrad's board file lists
8.1 deliberately. The bit depth has not been measured, so the earlier explanation stands only
until it is. ⚠️ Both panel modes share one pixel clock, so dropping to 60 Hz would not reduce
the bandwidth requirement.

**A SoCCP claim was made and withdrawn the same night.** These notes briefly said upstream
asks Linux to load a processor that cannot be loaded, because the DT enables a SoCCP
remoteproc while its firmware image exists nowhere — not in linux-firmware, not in our
staging, not in the Windows driver package. That was wrong, and the mistake was reading the
device tree without reading the driver: the resource is marked early-boot, which puts the
remote processor into a detached state and returns before the firmware is ever requested.
Upstream *attaches* to the bootloader-started SoCCP rather than loading it — the same model
this project arrived at independently, implemented properly. ★ The correction inverts the
open question: if upstream attaches, its glink edge should come up too, which would make our
out-of-tree registrar **redundant rather than required** on `next-20260731+`. Untested.

**Why no crash dump has ever been captured.** The kernel was built without the pstore console
backend, and the ramoops node carries no console area — so ramoops only ever wrote on panic
or oops, and a reset with no panic never reaches that path. Every empty pstore recorded on
this project is evidence about the configuration, not about the crash. A kernel with the
console backend enabled is built and staged.

**Still open.** No post-mortem yet. Untested suspects: the rpmhpd retention change, the
tcsrcc rewrite, the new wakeup-source nodes, and the TrustZone changes that do affect the
ADSP, which does load on this machine. ⚠️ And an unfilled control: **a pure upstream
`next-20260713` has never been booted.** The stable rc3 is our own tree, so the comparison
behind the regression report moves two variables at once. The within-tree comparison still
holds, but that control should be run before the report goes out.

## 2026-08-04 — the A16 board file is upstream

Checked our tree against **linux-next `next-20260803`** (7.2-rc6). Upstream drift since the
base of our running kernel (`next-20260713`) is 7,173 files, +351,640 / −87,373.

**Konrad Dybcio's ASUS Zenbook A16 device tree has been merged** —
`e8fbbca94db7 arm64: dts: qcom: glymur: Add Asus Zenbook A16 (UX3607OA)`, reviewed by Abel
Vesa and Dmitry Baryshkov, applied by Bjorn Andersson, with the binding alongside it. Both
prerequisites that had blocked it (`remoteproc_soccp`, `pcie4_port0_ep`) landed by
`next-20260731`, so it builds standalone. The note in these docs that his series was
unmerged was true on 2026-08-02 and is not true now.

**One of our patches turned out to be his, and is now upstream.** The thermal-zone label
additions in `pmh0104-glymur.dtsi` / `pmh0110-glymur.dtsi` are byte-identical to what his
commit carries — same before/after blob hashes. They dropped out of our delta on rebase.

Our patch set rebased onto `next-20260803` cleanly apart from two conflicts: `dp_ctrl.c`
(upstream refactored `msm_dp_ctrl_on_link()` to take `panel` as a parameter; our rate-set
copy was re-spelled, semantics unchanged) and `localversion-next` (kept deleted). The delta
is now 11 files, 4,210 lines.

Over 40 glymur commits landed in this window, including a PDC IRQ mapping fix, USB
controllers marked wakeup-capable, the SoCCP DT node, and the camera clock controller — two
of which were on our own suspect list for an unrelated instability.

**A zap-shader lead reopened, cautiously.** `c22000637636 remoteproc: qcom: pas: add
needs_tzmem flag to trigger shmbridge creation` is new in `next-20260803` and was *not*
present when we tested and closed the zap shader on 2026-08-02. Its rationale — SHM bridge
creation being required to protect remoteproc metadata, previously gated on an `iommu`
property — matches the shape of our `-EINVAL` from `qcom_pas_init_image()`. ⚠️ But it
touches remoteproc only; the GPU zap path goes through `qcom_mdt_load()`, and
`mdt_loader.c` is unchanged. So this is not a fix — it is evidence the mechanism we blamed
is real, and grounds for one retest rather than a reopening.

## 2026-08-02 — verification pass against upstream, and two suspend bugs root-caused

**Repo audit vs upstream.** Four long-standing claims in these docs were checked against
the actual kernel tree and the linux-firmware archive, and were wrong:

| Claimed | Actual |
|---|---|
| No firmware for this machine is redistributable | `linux-firmware` ships glymur ath12k (QCC2072), QCA Bluetooth, ADSP/CDSP, `gen80100_zap.mbn` and CRD audio topology |
| `camcc-glymur.c` does not exist | It exists, builds, and `glymur.dtsi` already has the node |
| No zap shader exists | `gen80100_zap.mbn` is upstream; it was simply not installed |
| SPMI needs work pulled in | Driver match, binding and both bus nodes are all upstream |

Confirmed still true: USB4's host-router binding is an unmerged RFC, and CAMSS has no
support for this SoC generation.

**Camera — first real step.** `camcc` probes for the first time: 94 `cam_cc` clocks,
driver bound to `ade0000.clock-controller`. No code was needed — only
`CONFIG_CLK_GLYMUR_CAMCC=y`. CAMSS remains a driver port, not a device-tree job.

**HDMI — half solved.** Removing `com_aux` from `phy@88e1000` makes the DP PHY
initialise: EDID 0 → 512 bytes, modes 0 → 32, and it removes a compositor hang. The
output is still black because nothing delivers HPD to `af64000`. Konrad Dybcio's
unmodified upstream DTS reproduces the PHY failure identically on this unit, which makes
this a driver issue rather than a device-tree one.

**Suspend — the two resume failures are now characterised.** Both are mitigated, neither
is fixed:

- **xHCI.** Controllers suspend with the HS-PHY not in L2, leaving a stale ring; on
  resume the controller DMAs into an address the SMMU cannot translate and xHCI latches a
  fatal Host System Error. Duration-independent. Attached devices eliminated — two
  controllers with nothing attached fail identically.
- **ath12k.** MHI reaches the device but never reloads AMSS. Duration-sensitive: a 2m25s
  sleep passes, 12 minutes and beyond fail. `remove` + `rescan` recovers it 3/3; a driver
  rebind does not.

Rejected as causes: `glymur_pci_skip=5`, USB autosuspend policy, attached devices,
`d3cold_allowed=0`, and the ath12k regulatory-update timeout.

**GPU zap shader — closed as not fixable from Linux.** The DT node is correct and does
remove the `-ENODEV` fallback, but `qcom_pas_init_image()` then returns `-EINVAL`:
TrustZone rejects the upstream-signed image. Worse, `a8xx_gpu.c` tolerates only
`-ENODEV`, so adding the node costs the entire GPU (`gpu hw init failed: -22`). The
`SECVID_TRUST_CNTL` fallback is correct on this machine.

**Corrections.** Dimmable keyboard backlight works (`asus::kbd_backlight`,
`max_brightness=3`) — the A16 `hid-asus` entry does carry `QUIRK_USE_KBD_BACKLIGHT`.
`qcom-spmi-temp-alarm` is bound on nine PMICs with nine live thermal zones; SPMI was
never the reason the fan PWM is missing, and that cause is now unidentified.

**Docs consolidated** from 65 files into a component reference plus this changelog.

## 2026-07-31 — CPU frequency scaling, fan RPM, thermal actuation

**cpufreq works.** `scmi-cpufreq` had failed `-110` since the start and the cores ran
pinned at boot clock. Root cause: the PDP0/CPUCP firmware answers SCMI protocol 0x13
(Performance) in shared memory but never rings the mailbox doorbell for it, so every perf
transfer waited on an interrupt that never came. Proven by sending the identical message
both ways — `status 0` in polling mode, hangs forever in interrupt mode, with the doorbell
IRQ counter not moving.

The fix is one device-tree property, `arm,no-completion-irq` on the `scmi` node. No kernel
patch. Result: three SCMI performance domains, 355 MHz to 3.61/4.45 GHz,
`scaling_driver = scmi`, `schedutil` under power-profiles-daemon.

**Thermal `cooling-maps` were never broken.** This was listed as an open gap — *"the
cooling devices exist but no zone actuates them."* That was an artefact of a broken check:
both this repo and the on-box verifier counted
`/sys/class/thermal/thermal_zone*/cdev*_type`, an attribute this kernel does not have, so
the check returned 0 whether the maps were bound or not. Measured properly: 41 of 41
`cpu*`/`cpullc*` zones bind `cpufreq-cpu0/6/12`, plus 14 GPU zones on
`devfreq-3d00000.gpu`, with actuation confirmed across the 95 °C passive trip.

⛔ Never write `emul_temp` at or above the critical trip (115000) — the thermal core calls
`hw_protection_shutdown` and powers the machine off on the spot.

This was the **fourth** time this project's own tooling, not the hardware, produced a
false negative — after `modprobe.blacklist=gpucc_glymur`, `efi=noruntime`, and the thermal
guard. The rule that came out of it: *before believing a negative, prove the instrument can
report a positive.*

**Fan RPM readback** via the EC on i2c-9. **Keyboard backlight and Fn keys** working.
`glymur-thermal-guard` **retired** — it never fired once across 62 retained boots, because
it wrote to a `scaling_max_freq` that did not exist while cpufreq was dead.

**Boot-argument audit.** Retired `softlockup_panic=1`, `arm64.nopauth` and
`kvm-arm.mode=protected`. `/boot/grub/grub.cfg` became a generated file with
`/etc/grub.d/40_custom` as its source.

## 2026-07-30 — suspend, RTC, and the move to 7.2

**Suspend works**, on a workaround. Stock, s2idle hard-resets the SoC with no fault of any
kind. Root cause: **PCI config-space access during `dpm_suspend_noirq()` resets this SoC**,
with the read (`pci_save_state()`) and write (`pci_prepare_to_sleep()`) paths independently
lethal and driver noirq callbacks innocent — one PCIe device performing its noirq suspend
is sufficient. This reproduces on the bare upstream A16 device tree, so it is a platform
gap, not a defect in ours. The workaround (`glymur_pci_skip=5`) skips both accesses, which
leaves PCI devices powered through suspend: it sleeps, but saves less power than a correct
implementation, and a firmware revision is needed for a real fix.

**RTC.** `/dev/rtc0` exists and counts. `qcom,uefi-rtc-info` made `rtc-pm8xxx` defer
forever on this build; dropping the property makes it bind. It is read-only, has no wake
alarm, and its counter is free-running rather than a wall clock, so the epoch offset is
supplied from userspace.

**`efi=noruntime` retired.** ⚠️ Do not treat "this firmware does not support EFI variable
services" as settled — two archived `efi_pstore` crash dumps prove variable services
*worked* on this same machine and firmware under 7.1 kernels. The `EFI_UNSUPPORTED` result
is real but specific to the 7.2-rc3 build, and the cause is unresolved.

**The "do not build on 7.2 / linux-next" warning was retired.** It read: *"a regression
somewhere in the 7.2 cycle broke the working glymur chain."* Honest at the time, wrong
about the cause. What actually broke was **our device tree** — a vendor-derived DTB lineage
carrying assumptions the newer tree no longer matched. Rebasing onto Konrad Dybcio's
upstream A16 DTS made 7.2 work, and several things blamed on the kernel turned out to live
in that DT.

## 2026-07-29 — the GPU works, and everything works at the same time

A single merged device tree on which display, its power-down path, Wi-Fi, battery,
Type-C/DP alt-mode, keyboard, audio and the Adreno X2 GPU all work together.

```
GPU0:  deviceName = Adreno (TM) X2-85     driverName = turnip Mesa driver
       [drm] Loaded GMU firmware v5.2.38   gpucc: 25 clocks
```

**The GPU was blocked by one of our own debugging workarounds.** A
`modprobe.blacklist=gpucc_glymur` guard, added long before for the first (then-risky) gpucc
probe, was never removed. Because `gxclkctl` runtime-resumes gpucc at probe, that stale
token cascaded into the Adreno SMMU timing out, adreno failing `-19`, and — since `msm` is
a component framework — the entire DRM device failing to bind. It presented as a black
screen and was "fixed" for months by disabling the GPU nodes.

Two earlier root causes were retired at the same time: *"gpucc is absent from mainline"* was
wrong twice over — `drivers/clk/qcom/gpucc-glymur.c` had been in mainline v7.1 all along,
the a8xx Adreno driver was already compiled into our `msm.ko`, and the firmware was already
on the box. There was almost nothing to reverse-engineer.

**The lesson: audit your own debugging workarounds as ruthlessly as you audit the
hardware.**

Also this day: **audio intermittency fixed** — never the ADSP or the topology, but
`glymur-audio-route.service` racing `wireplumber`; **Bluetooth** brought up by adding a
`qcom,wcn7850-bt` serdev node under `&uart14`; **UCSI + DP alt-mode confirmed on both
USB-C ports**, fixed by deleting one DT property (`usb-role-switch` on host-mode dwc3).

## 2026-07-16 → 2026-07-28 — DTB iteration arc (test64–test72) and supporting findings

**DTB changes, one variable per boot:**
- test64: gpucc probe (baseline for gpucc1/gdsc1).
- test65: lid switch on TLMM 92 (from the WoA DSDT); frees pin 92.
- test66: freed TLMM 94 + 246 (wcn-3p3, wwan) — **regression, never boot it:** unblocked `wcn7850-pmu` and `1c00000.pci`, which then failed on pins 116/150 (still reserved) → Wi-Fi dead, audio worse.
- test67: `dr_mode="otg"` — no-op (`CONFIG_USB_DWC3_HOST=y` forces host).
- test68: deleted `usb-role-switch` from `usb@a600000` — first UCSI/Type-C bring-up; `/sys/class/typec/` populates, PD negotiates, USB-C DP alt-mode on both ports.
- test69: `ramoops@94000000` reserved-memory node for crash capture (address cross-checked against `/proc/iomem`).
- test70: eDP HPD — frees pin 119, muxes `edp0_hot` on `&mdss_dp3`; matches upstream; did not fix the teardown crash.
- test71: dropped `VA DMIC2/3` from `audio-routing` (upstream routes two); correct per upstream; no audio change.
- test72: test71 + `modprobe.blacklist=msm` — control boot; audio still fails ⇒ msm exonerated.

**gdsc genpd teardown:** `gdsc_init()` calls `pm_genpd_init()` but nothing called `pm_genpd_remove()`, so `rmmod` of a qcom clock controller left the global `gpd_list` pointing into freed memory (list corruption on next `modprobe`). Upstream fixed the `gdsc_unregister()` half between v7.1 and v7.2; only the `gdsc_register()` error-path cleanup remains outstanding upstream (leak-on-failure, not a crash). Measured innocent of the audio regression (45 genpd domains, zero errors on both kernels).

**Audio root cause (2026-07-28):** the DSP failures (`CMD timeout [1001021]` GET_SPF_STATE, `[1001002]` GRAPH_START, `DSP returned error[1001006]` APM_CMD_SET_CFG) were deterministic across every kernel/DTB and unaffected by msm, the topology, or the kernel — because `tqftpserv` was missing. The in-kernel `qcom_pd_mapper` replaced `pd-mapper`, but `tqftpserv` has no kernel equivalent: it answers the DSP's file requests over QRTR. Fix: `dnf install tqftpserv` + `systemctl enable --now tqftpserv`. (The `glymur-audio-route.service` / wireplumber race noted on 2026-07-29 is a separate, milder intermittency; the missing daemon was the hard failure.)

**Audio topology provenance:** the in-tree topology descends from the X1E80100-Romulus (Microsoft Surface) topology, hand-modified, and matches no public board file. (2026-07-18 shipped it from the public BSD-3 `linux-msm/audioreach-topology` source — same lineage.)

**Display teardown crash (still open):** eDP power-down hard-resets the SoC; trigger isolated to `qcom_edp_phy_exit()` (both clk-disable and regulator-disable halves independently lethal); no Linux fault captured (pstore empty; reset is external). **EDL/download mode closed:** the SoC reset and self-POSTed rather than entering EDL, so download mode is fused off on retail hardware.

## 2026-07-24 — native eDP

The panel is driven by the real DPU (`fb0 = msmdrmfb`, 2880x1800@120,
`dp_aux_backlight`), not the UEFI `simple-framebuffer`. Link training completes at **HBR3
(8.1 Gbps × 4 lanes)** and the long-standing `-110` failure is gone.

The panel was dark for three stacked reasons, each fully masking the next:

1. A `dispcc` `clocks[]` indexing error in our device tree that orphaned the DP3 link
   clocks and oopsed the kernel.
2. A generic upstream `msm` bug that made the eDP 1.4 `LINK_RATE_SET` path dead code.
3. **5.4 Gbps is simply not a working operating point on this panel** — it trains at HBR3.

The eDP PHY driver needed no changes at all. The earlier "TrustZone XPU wall" theory was a
misdiagnosis, and so was blaming the DP PHY.

⚠️ Still unexplained: the panel advertises 5.4 Gbps as its maximum everywhere it is asked,
and the UEFI firmware trains it at 5.4 Gbps — but Linux cannot, at any drive level or lane
count. 8.1 Gbps, a rate the panel never advertises, trains first try.

**Lid switch** added the same day — TLMM GPIO 92, recovered from the Windows-on-ARM ACPI
DSDT.

## Earlier

- **2026-07-20** — the "MDSS enabled + `msm` loaded kills Wi-Fi" regression was retired; it
  was a load-ordering problem with `ath12k`, not a power-domain/NoC/SMMU interaction.
- **2026-07-19** — keyboard and keyboard backlight brought up via the ASUS vendor HID
  handshake. Independent of the display work.
- **2026-07-18** — audio topology shipped from public BSD-3 source
  (`linux-msm/audioreach-topology`).
