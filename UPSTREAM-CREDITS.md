# Upstream credits

This project stands on work done by upstream Linux and Qualcomm developers bringing up the
Snapdragon X2 Elite ("Glymur") platform. Anything here that originates upstream is credited
with its author and source patch.

If you're one of the people below and want an entry corrected, removed, or reworded, open an
issue — we'll fix it immediately.

## Adopted into this tree

The [rc5 audio channel-map overlay](patches/audio-channel-maps-20261031/series)
backports Zhangfei Gao's [v3 multichannel helper replacement](https://lore.kernel.org/r/20261028024720.981971-1-zhangfei.gao@oss.qualcomm.com)
and the two explicit-map clears from Fabian Renn-Giles's
[stale-map fix](https://lore.kernel.org/r/20261028100708.6808-1-fabian@fielding.dev).
It adapts rc5 context and drops the superseded helper hunk from Fabian's patch.
Original authorship is retained; these are not new submissions by this project.

The [7.3 final source port](patches/stable/README.md) carries the full
155-patch A16/Qualcomm/camera/LKML stack on `v7.3` (`c03c1a14507dfaf8b856c2608f9ac216021fc222`),
omitting three complete upstream equivalents (`0001`–`0111`) and integrating 32
new fixes (`0112`–`0143`) from in-repo overlays, LKML, `qcom-next`, and
`laptops-kernel/topic/glymur-laptops` (with three context adaptations for upstream
overlap), plus the November 12 RPMh/RTC fixes (`0144`–`0146`) and nine carried-forward patches (`0147`–`0155`). Its [patch map](patches/stable/port-map.json) preserves original
provenance and authorship trailers on every patch.

## January 1, 2027 — `pkg24` (`stable` `0417`–`0438`, `rc` `0299`–`0341`): firmware clock, mainline fixes, and Qualcomm's MST and DSC on `rc`

- **Setting the firmware clock (`stable` `0436`–`0437`, `rc` `0340`–`0341`)**: **scalpel4k**, from #15. Carried as posted.
- **Mainline fixes (`stable` `0417`–`0435`, `0438`)**: **Michael Burch** (`0417`), **Jiwoo Kim** (`0418`, `0419`), **Julius Bairaktaris** (`0420`), **Matthew Brost** (`0421`), **Christopher Obbard** (`0422`, `rc` `0299`), **Chia-Lin Kao** (`0423`, `rc` `0300`), **Joonhoe Kim** (`0424`), **Vishnu Reddy** (`0425`), **Wangao Wang** (`0426`), **Jorge Ramirez-Ortiz** (`0427`), **Loic Poulain** (`0428`), **Jizhou Tong** (`0429`), **David Heidelberg** (`0430`), **Krzysztof Kozlowski** (`0431`–`0434`), **Diangang Li** (`0435`, `rc` `0301`) and **Riccardo Mereu** (`0438`). Each patch names its mainline commit.
- **Multi-stream (MST) displays (`rc` `0302`–`0322`)**: **Yongxing Mou**, **Abhinav Kumar** (`0303`, `0313`, `0315`–`0317`) and **Joonhoe Kim** (`0321`), LKML `20261208-msm-dp-mst-v10-0-22c4606f51ac@oss.qualcomm.com` (10–25 and 27–31 of 31). `0309`–`0314`, `0316`, `0318` and `0321` are adapted to our hotplug patches.
- **DSC and FEC for SST and MST (`rc` `0323`–`0337`)**: **Balaji Kalkonda** and **Kuogee Hsieh** (`0323`–`0325`), LKML `20261231-dp-dsc-v2-on-mst-v10-v3-0-3fb43c2cd6d8@oss.qualcomm.com`. `0326`, `0327`, `0329`, `0333`, `0336` and `0337` are adapted. They replace **Jim Martin**'s `rc` `0223` and `0224` from `pkg21`; `stable` still carries his patches (`0341`–`0343`), and `rc` keeps his `0222`.
- `0338` (our mode limits for compressed modes) and `0339` (boot crash on the built-in panel, reported upstream in `20270101202610.29834-1-jesse.casco@gmail.com`) are our own.

## December 31, 2026 — `pkg23` (`stable` `0363`–`0416`, `rc` `0244`–`0298`): USB-C display hotplug, camera regulator, Wi-Fi 7 multi-link

- **IRQ_HPD events from USB-C (`stable` `0402`–`0408`, `rc` `0284`–`0290`)**: **Dmitry Baryshkov**, LKML `20261024-hpd-irq-events-v8-0-6ee949e7a384@oss.qualcomm.com` (1–5, 7 and 8 of 9). Adapted; 6 is already covered by a check we carry, and 9 is for a Huawei laptop.
- **DisplayPort hotplug, second part (`stable` `0395`–`0399`, `rc` `0276`–`0280`)**: **Gianfranco Mariotti**, LKML `20261225232936.23323-1-gianfranco.mariotti94@gmail.com` (1, 2, 3, 5 and 6 of 6). Adapted to both tracks.
- **Link never smaller than the mode (`stable` `0363`, `rc` `0244`)**: **Cyprien Singez**, #20.
- **Display mode limits (`stable` `0379`–`0383`, `0386`, `rc` `0260`–`0264`, `0266`)**: **Mahadevan P** and **Jessica Zhang**, LKML `20261229-lm_fixes_final-v5-0-a8f2cdba78cd@oss.qualcomm.com`. `0386` is adapted.
- **Colour matrix fixes (`stable` `0364`–`0365`, `rc` `0245`–`0246`)**: **Jialin Yang**, LKML `20261229-dpu-ctm-pcc-fix-v1-0-87a29ea6a672@gmail.com`.
- **PM8010 camera regulator, v11 (`stable` `0387`–`0394`, `rc` `0268`–`0275`)**: **Konrad Dybcio**, **Jishnu Prakash**, **Dhruvin Rajpura** and **Kamal Wadhwa**, LKML `20261230-pm8010_i2c_support-v11-0-39427d57d98d@oss.qualcomm.com`. `0391` and `0393` are adapted.
- **`ath12k` multi-link switching (`stable` `0372`–`0378`, `rc` `0253`–`0259`)**: **Miaoqing Pan**, LKML `20261225043704.3915154-1-miaoqing.pan@oss.qualcomm.com`. `0376`, `0378` and `rc` `0257` are adapted.
- **`iris` error handling (`stable` `0366`–`0370`, `rc` `0247`–`0251`)**: **Gourav Kumar**, LKML `20261222-iris-core-open-error-fixes-v2-0-b07d9f17564c@oss.qualcomm.com`.
- **USB-C port state locking (`stable` `0371`, `rc` `0252`)**: **Liviu Nicoara**, LKML `20261224234720.26254-1-lnicoara@thinkoid.org`.
- **Speaker amplifier runtime PM (`stable` `0384`, `rc` `0265`)**: **Brian Norris**, LKML `20261221033806.102-2-m202672221@hust.edu.cn`.
- **Headphone compander switch, v3 (`stable` `0385`, `rc` `0267`)**: **Roman Stingler**, LKML `20261229190520.45686-1-roman.stingler@gmail.com`.
- **Headset plugged in at boot (`rc` `0283`; `stable` has it as `0244`)**: **Bill Burton**.
- **USB-C monitor unplugged during sleep (`stable` `0410`–`0413`, `rc` `0292`–`0295`)**: **scalpel4k**, #15. `0412`, `0413`, `rc` `0294` and `0295` are adapted to the newer hotplug code here.
- **Firmware clock as `rtc0` (`stable` `0416`, `rc` `0298`)**: **scalpel4k**, #15. Adapted: without `allow-set-time`, so that Linux does not change the clock that Windows reads.
- **Time limit for a missing monitor's sink count, and clock registration (`stable` `0414`, `0415`, `rc` `0296`, `0297`)**: local fixes.
- **Display restarts after sleep, a quick replug or a lost link (`stable` `0400`, `0401`, `0409`, `rc` `0281`, `0282`, `0291`)**: local fixes.

## December 29, 2026 — `pkg22` (`stable` `0349`–`0362`, `rc` `0230`–`0243`): TPM 2.0, Wi-Fi recovery, display and battery fixes

- **Firmware TPM (`stable` `0349`–`0351`, `rc` `0230`–`0232`)**: **Xilin Wu**, `strongtz/linux-radxa-qcom`. Ported to the A16 by **rafi67000** (#45).
- **TPM clock protection (`stable` `0352`, `rc` `0233`)**: **Burke Cates**, [`burk3/glymur-flake`](https://github.com/burk3/glymur-flake/blob/main/dts/gcc-protected-oob-qup.dts). Submitted by **rafi67000** (#45).
- **`ath12k` firmware recovery fixes (`stable` `0353`, `0360`, `rc` `0234`, `0242`)**: **Christopher Griffin**, LKML `20261226-b4-ath12k-peer-table-recovery-v1-1-a4594ae44415@gmail.com` and `20261226-b4-ath12k-set-key-null-ar-v1-1-70b1d97c5a06@gmail.com`.
- **DP to HDMI colour depth limit (`stable` `0354`, `rc` `0235`)**: **Luma**, [`SimplyLuma/luma#1015`](https://github.com/SimplyLuma/luma/pull/1015).
- **DisplayPort link and hotplug fixes (`stable` `0355`–`0359`, `rc` `0237`–`0241`)**: **Gianfranco Mariotti**, LKML `20261225232445.23102-1-gianfranco.mariotti94@gmail.com` (1, 3, 4 and 5 of 5) and `20261225232936.23323-1-gianfranco.mariotti94@gmail.com` (4 of 6). `0356`, `0357` and `0359` are adapted to both tracks; `0357` tracks one stream on `stable`, which has no MST.
- **Built-in screen colour depth after boot (`stable` `0361`; in the `rc` base)**: **Loïc Minier**, mainline `d67a92da1ccf`.
- **Battery driver event loop (`stable` `0362`, `rc` `0243`)**: local fix; reported by **esboych** (#49).
- **Colour changes on the display, v5 (`stable` `0337`, `0339`, `rc` `0218`, `0220`)**: **Beat M. Liechti** and **Tyler Baker**, LKML `20261224-dpu-no-resource-swap-v3-v5-0-986dfb46f037@softbase.tech`. `0339`/`0220` replaces **Birk Skyum**'s DSPP ownership fix from `pkg20`.

## December 26–28, 2026 — `pkg21` (`stable` `v7.3.11` `0340`–`0348`, `rc` `0221`–`0229`): deep sleep while audio plays, DSC and Wi-Fi 7

- **DSC and FEC for external DisplayPort (`stable` `0341`–`0343`, `rc` `0222`–`0224`)**: **Jim Martin**, `omacom/omarchy-pkgs` (`2416`, `2420`, `2423`). Adapted to both tracks.
- **Clearing leftover DSC blocks (`stable` `0340`, `rc` `0221`)**: **Dmitry Baryshkov**, LKML `20261003-fd-kms-fix-smmu-v4-8-2a44d4d8ac77@oss.qualcomm.com`, through `omacom/omarchy-pkgs` (`2414`).
- **Audio streams over system sleep (`stable` `0344`–`0346`, `rc` `0225`–`0227`)**: **Stuart Foy** (`@blackalice`), `omacom/omarchy-pkgs` commit `2798dab6`. Adapted to both tracks.
- **EHT-MCS 15 in station mode (`stable` `0347`, `rc` `0228`)**: **David Heinemeier Hansson**, `omacom/omarchy-pkgs` commit `d0ed8017` (#6628).
- **Glymur USB-C DP PHY v9 (`stable` `0230`–`0239`, `rc` `0139`–`0148`)**: **Ritesh Kumar**, LKML `20261217-glymur-phy-v3-v9-0-d3562462dfc1@oss.qualcomm.com`.
- **USB4 router firmware check (`iso/`)**: **SpaceshipCreative**, #38.
- `stable` `0348` / `rc` `0229` (SoundWire sleep with a stopped stream) is our own.

## December 22, 2026 — `pkg20` (`stable` `v7.3.10` `0328`–`0339`, `rc` `0213`–`0220`): NVMe speed, HDR, USB-A and display fixes

- **IOMMU flush-queue fix (`stable` `0328`)**: **Marek Szyprowski**, mainline `a0aa8306adbb`.
- **NVMe request size limit (`stable` `0329`)**: **Christoph Hellwig**, mainline `2e8e30b3cf9f`.
- **NVMe drive quirks (`stable` `0330`–`0331`)**: **Luke Macken** (UMIS AM6B0, mainline `ddd654815416`) and **Omar Alzand** (Micron 2200, mainline `13af0fe8022a`).
- **HDR output (`stable` `0332`–`0333`, `rc` `0213`–`0214`)**: **Cyprien Singez** (`@OxYz0n3`) ported, tested and documented it in #32. The patches come from **`@rafi67000`**'s [`zenbook-a16-dkms`](https://github.com/rafi67000/zenbook-a16-dkms) (GPL-2.0, `packages/zenbook-a16-msm/patches/0012` and `0013` at `633749e`), committed there as `zenbook-a16-dkms` without a `Signed-off-by:`. Upstream, **Xilin Wu**'s [static HDR series](https://patchwork.kernel.org/series/1182019/) covers the same ground.
- **USB-A drive dropouts (`stable` `0334`, `rc` `0215`)**: **SpaceshipCreative**, `omacom/omarchy-pkgs#6341`, found and tested on the A16. Carried as posted, with a `Link:` added.
- **Headphone compander switch (`stable` `0335`, `rc` `0216`)**: **Roman Stingler**, LKML `20261220191437.165424-1-roman.stingler@gmail.com`; tested on two A16s (also by **Volodymyr Patuta**). Carried as posted.
- **Colour changes on the display (`stable` `0336`–`0338`, `rc` `0217`–`0219`)**: **Beat M. Liechti**, LKML `20261219-dpu-no-resource-swap-v3-v4-0-bc2ca86ca387@softbase.tech`. `0338`/`0219` keeps a loop variable that our HDR patch uses; the rest is as posted.
- **DSPP ownership (`stable` `0339`, `rc` `0220`)**: **Birk Skyum**, `omacom/omarchy-pkgs` commit `9f076f9d` (`3109`). Carried as posted.
- The Omarchy team's `omacom/omarchy#23193` and `omacom/omarchy-pkgs#6001` pointed us to the cause.

## December 19–21, 2026 — `pkg19` (`stable` `v7.3.10` `0309`–`0327`, `rc` `0193`–`0212`): audio system sleep, headset, USB-C displays, mic mute and BTF

- **LPASS LPI pinctrl and SoundWire system sleep (`stable` `0309`–`0314`, `rc` `0193`–`0196`)**: **Gopi Chandra Sekhar Reddy Kanala**, LKML `lpass-lpi-system-sleep` v2 (`20261118-lpass-lpi-system-sleep-v2-0-a6ec7f2ba424@oss.qualcomm.com`, applied by Bartosz Golaszewski) and `qcom-swr-system-sleep` v4 (`20261213-qcom-swr-system-sleep-v4-1-1f94cd0d842d@oss.qualcomm.com`). `0313` keeps our wake-IRQ tracking under the new lock. **Michi (`@scalpel4k`)** pointed us to the series on #15.
- **SoundWire multi-master broadcast fan-out and SSP period (`stable` `0315`–`0316`, `rc` `0197`–`0198`)**: **Srinivas Kandagatla** (`245667c74cdd`, `729786aca446` in his Glymur tree). These make the 3.5 mm headset work.
- **SDCA/`wcd9378` jack fixes on `rc` (`0203`–`0205`)**: **Srinivas Kandagatla** (`0203`) and **Bill Burton** (`0204`–`0205`), ported from `stable`.
- **USB-C display wake and link recovery (`stable` `0317`–`0320`, `rc` `0199`–`0202`)** and **hardware mic mute with its LED (`stable` `0322`–`0323`, `rc` `0207`–`0208`)**: **Cyprien Singez** (`@OxYz0n3`), from #31 and #29, including the root-cause work on #22 and #20. **BTF in the stable config** is also theirs (#30).
- **UCM `Headphones`/`Headset` devices**: adapted from **Roman Stingler**'s `omacom/omarchy-pkgs#4650`, with the compander note from `omacom/omarchy-pkgs#4546`.
- **GPI ring ordering (`stable` `0324`, `rc` `0209`)**: **Tyler Baker**.
- **`iris` OPP power-domain and DCI-P3 fixes (`stable` `0325`–`0326`, `rc` `0210`–`0211`)**: **Lorenzo Golluscio** (`20261213-iris-pm-irq-fixes-v1`, reviewed by **Bryan O'Donoghue**).
- **Longer root-hub wake on connect (`stable` `0327`, `rc` `0212`)**: local, sized from **William Mantly**'s dock timing on #24.

## December 15–16, 2026 — `pkg18` (`stable` `v7.3.9` `0279`–`0308`, `rc` `0177`–`0192`): EAS, ASUS firmware fetch, PCIe recalibration, EC fans, SoCCP RTC, and Type-C root-hub wake

- **PCIe PHY temperature-drift recalibration (`stable` `0279`–`0282`, `rc` `0177`–`0180`)**: **Manivannan Sadhasivam**, upstream LKML `[PATCH 0/4] PCI: qcom: Recalibrate the PHY on temperature drift` (`20261125-glymur-thermal-fix-v1-0-b93a9feae156@oss.qualcomm.com`, flagged by **`@rusnikola`** on [#13](https://github.com/FixItFoundry/zenbook-a16-linux/issues/13)). Carried verbatim on `stable`; `rc` `0179` adapts one context line in `qcom_pcie_suspend()` (`dw_pcie_suspend_noirq(pcie->pci, force)`). Built `CONFIG_NVMEM_QCOM_QFPROM=y` and `CONFIG_QCOM_TSENS=y` into both kernel configs so `pcie5` (root NVMe) does not defer waiting for `thermal_aoss_6` in initramfs.
- **PCIe recalibration speed-switch wait (`stable` `0283`, `rc` `0181`)**: **Toshit Chawda**, waiting for the Gen5/Gen4 speed-switch completion during PHY recalibration (`0283` / `0181`). Paired with local `mahua.dtsi` fix (`0287` / `0186`, **Jesse Casco**) dropping the deleted `thermal_aoss_6` phandle on Mahua boards.
- **Glymur PDC extended SPI mapping fix (`rc` `0182`)**: **Troels Vognbjerg**, fixing PDC extended SPI mapping on `v7.4-rc6` so lid switch IRQs (`msmgpio 92`) and closed-lid `s2idle` work on `rc`.
- **Glymur USB3 QMP combo PHY PLL bias & PCS tuning (`stable` `0284`, `rc` `0183`)**: **Tapas Rana**.
- **DPU SSPP multi-CRTC handover fixes (`stable` `0285`–`0286`, `rc` `0184`–`0185`)**: **Burke Cates** (`burk3/glymur-flake`).
- **17 upstream stability backports on `stable` (`0288`–`0304`, plus `rc` `0187` APR RX flush)**: **Abel Vesa** (`0288`), **Lee Jones** (`0289`, `0297`, `0301`), **Lorenzo Golluscio** (`0290`, `0299` / `rc` `0187`), **Tvrtko Ursulin** (`0291`), **Weibin Liu** (`0292`), **Alexandru Andrieș** (`0293`–`0294`), **Tobias Heider** (`0295`), **Vishnu Reddy** (`0296`), **Yige Jiang** (`0298`), **Michael McAllister** (`0300`), **Fabricio Akio** (`0302`), **Anup Vishwakarma** (`0303`), and **Shirong Zhao** (`0304`), carried with original `From:` and `Signed-off-by:` trailers intact.
- **ASUS Glymur EC exit standby on probe/resume (`stable` `0305`, `rc` `0188`)**: **Roman Stingler** (via `omacom/omarchy-pkgs#5705`), keeping fans active after `s2idle`.
- **SoCCP GIO RTC read & TAD wake alarm (`stable` `0306`–`0307`, `rc` `0189`–`0190`)**: **Burke Cates** (`burk3/glymur-flake`), replacing the earlier read-only RTC shim (`0146` / `0067`) and enabling early-boot RTC reads and `rtcwake` on BIOS `UX3607OA.314`.
- **`dwc3-qcom` Type-C root-hub wake on connect (`stable` `0308`, `rc` `0191`) & `rc` `qmp_combo` `pipe_clk` suspend-WARN fix (`rc` `0192`)**: local fixes by **Jesse Casco** resolving cold reverse-orientation USB3 plugs under runtime PM `auto` ([#19](https://github.com/FixItFoundry/zenbook-a16-linux/issues/19)) and a `next-20261211` `DP_ONLY` `pipe_clk` double-disable WARN.
- **Direct ASUS UX3607OA firmware archive download & SHA-256 manifest (`iso/glymur-fetch-firmware.sh --from-asus`)**: **`zenbook-a16-dkms`** (mirrored and surfaced by **`@rafi67000`** via [#26](https://github.com/FixItFoundry/zenbook-a16-linux/issues/26), `tools/fetch-windows-packages` and `tools/import-windows-firmware`), for identifying the unsigned `dlcdnets.asus.com` URL, internal archive paths, and per-file SHA-256 pins for `SOCPackage_forWebSite_Qualcomm_Z_V1.312.4500.0_50616.exe` so users no longer need an existing Windows partition to extract board-specific Wi-Fi, ADSP, CDSP, and `iris` firmware. Adapted into `iso/glymur-fetch-firmware.sh` (`--from-asus`), keeping upstream `linux-firmware` Bluetooth/Wi-Fi/GPU files and update-proof uncompressed `/lib/firmware/updates/` layout.
- **Energy-Aware Scheduling (`schedutil` default in `kernel/{stable,rc}/config` & `glymur-{balanced,powersave}` TuneD profiles)**: prompted by **`zenbook-a16-dkms`**'s SPEL-measured EAS analysis (surfaced via [#26](https://github.com/FixItFoundry/zenbook-a16-linux/issues/26)), which showed that keeping the default cpufreq governor on `ondemand` leaves Linux EAS inactive even when `CONFIG_ENERGY_MODEL=y` and SCMI cluster energy models are registered.

## December 15, 2026 — `ath12k` MLO fixes and HS park mode (`pkg17`: `stable` `0265`–`0278`, `rc` `0163`–`0176`)

- **`cfg80211`/`ath12k` multi-link fixes (`stable` `0265`–`0277`, `rc` `0163`–`0175`)**: **Birk Skyum** via `omacom/omarchy-pkgs` (#5494). Carried as posted, with a `Link:` added. `0270`/`0168` (per-link TX power) needed a context change in `ath12k_mac_vdev_start_restart()`, and `rc` `0170` (link-peer NSS) one in `ath12k_wifi7_dp_tx_update_txcompl()`.
- **A16 HS park-mode quirk (`stable` `0278`, `rc` `0176`)**: our own board-DT change, based on **William Mantly**'s A/B measurements on #24.

## December 11, 2026 — Speaker tuning (`60-zenbook-a16-speakers.conf`) & community references

- **Dolby DAX3 (`16D41043` music profile) + measured per-driver speaker PipeWire filter-chain (`tweaks/etc/pipewire/pipewire.conf.d/60-zenbook-a16-speakers.conf`)**: **William Mantly (`@wmantly`)**, MIT-licensed ([`github.com/wmantly/asus-zenbook-a16`](https://github.com/wmantly/asus-zenbook-a16), `config/audio/90-tuning.conf`, commit `4366f8e`, contributed via [#18](https://github.com/FixItFoundry/zenbook-a16-linux/issues/18)). Adapted from his user-level service into a model-gated system-wide PipeWire drop-in (`filter.smart = true`, `flags = [ nofail ]`, keeping `51-glymur-ucm.conf`'s 2 s suspend timeout for `s2idle` and the stock `81`/`77` WSA digital volume cap without `wsa-unlimit`).
- **Community NixOS flakes & camera calibration (referenced via [#21](https://github.com/FixItFoundry/zenbook-a16-linux/issues/21))**: **Burke Cates** ([`github.com/burk3/glymur-flake`](https://github.com/burk3/glymur-flake), `libcamera-a16` 0.8.0 patch stack and CC0-1.0 OV02C10 ColorChecker/LSC calibration) and **Dmitry Alekhine (`@dmfrpro`)** ([`github.com/dmfrpro/glymur-hardware`](https://github.com/dmfrpro/glymur-hardware)).
- **VA-API Iris backend (referenced via [#23](https://github.com/FixItFoundry/zenbook-a16-linux/issues/23))**: **Radxa / Xilin Wu** ([`github.com/radxa-pkg/qcom-va-driver`](https://github.com/radxa-pkg/qcom-va-driver), MIT-licensed userspace backend; all five companion Iris HFI Gen2 kernel patches are already included via `0178`).

## November 28, 2026 — QCE core split (`0214`–`0216`) and the `next-20261127` rc track

- **QCE core/crypto split (`0214`–`0216`)**: **Bartosz Golaszewski**, LKML `[PATCH v12 0/2] crypto: qce - fixes for the BROKEN label` and `[PATCH v13] crypto: qce - split the crypto driver into core and crypto parts` (`20261127-qce-fix-self-tests-v13-1-80b601792901@oss.qualcomm.com`); v13 context adapted for Linux `7.3.6`. Replaces **Birk Skyum**'s crypto-disable workaround (`0213`, retired).
- **rc track**: **Akhil P Oommen**'s GMU `sync_state` v2 series as posted for linux-next (`20261030-gmu-sync-state-fix-v2-0-89d3082d97af@oss.qualcomm.com`), and **Abel Vesa**'s Adreno X2-85 CLX revert re-done on `next-20261127`.
- Dropped from stable because they never ran on the A16 (credited above where they were added): Michi's `qcom-7.3` `memlat` backport (`0180`) and the Omarchy `memlat` polling change (`0204`), the QTEE kernel-client / TEE-EFI / TPM stack (`0092`–`0099`), the Glymur LPASS clock controller (`0070`), and the CRD EC thermal zones (`0091`).

## November 27, 2026 — Linux 7.3.6 fast-forward, DP/HDMI audio, and full `s2idle` deep sleep (`0203`–`0213`)

- **Adreno GMU driver & `sync_state` fixes (`0207`–`0212`)**: **Akhil P Oommen** (`0207`–`0211`, reviewed by **Dmitry Baryshkov**, upstream LKML series `[v2 0/8] drm/msm: Attach a driver to the GMU`), ported and followed up by **Brandon Williams** (`0211`–`0212`) via `omacom/omarchy-pkgs` (`2170`–`2174`, `2178`); context adapted for Linux `7.3.6`.
- **Disable broken QCE crypto engine for interconnect `sync_state` (`0213`)**: **Birk Skyum** via `omacom/omarchy-pkgs` (`2210`); `hamoa.dtsi` context adapted for Linux `7.3.6`.
- **SCMI `memlat` polling disable, `cluster_cl5` s2idle guard, lid wakeup fix, and userspace power/sleep rules (`0204`–`0206`, `tweaks/etc/udev/rules.d/90-asus-zenbook-a16-power.rules`, `tweaks/usr/lib/systemd/system-sleep/zenbook-a16-sleep`)**: **David Heinemeier Hansson (Omarchy)** via [`omacom/omarchy-pkgs#3689`](https://github.com/omacom/omarchy-pkgs/pull/3689), [`#3690`](https://github.com/omacom/omarchy-pkgs/pull/3690), [`#3738`](https://github.com/omacom/omarchy-pkgs/pull/3738), and [`#3740`](https://github.com/omacom/omarchy-pkgs/pull/3740). Kernel patches retain original authorship; `zenbook-a16-sleep` adds a cross-distro `rfkill` path lookup for Fedora/Ubuntu.
- **DisplayPort/HDMI audio DAI links (`0203`)**: local board DTS patch by Jesse Casco matching upstream `linux-msm/audioreach-topology` (`31eaaac0`, **Srinivas Kandagatla**) and aligned with the DP audio bindings discussed in [`omacom/omarchy-pkgs#3579`](https://github.com/omacom/omarchy-pkgs/pull/3579) (**Roman Stingler**) and Srinivas Kandagatla's upstream A16 audio series (`20261127155520.358909-7-srinivas.kandagatla@oss.qualcomm.com`).

## November 27, 2026 — External displays, openSUSE carry-overs, and `iris` video (`0162`–`0202`)

- **Glymur DP PHY v8 series (`0162`–`0169`, `FROMLIST`)**: **Ritesh Kumar**, v4 series (`phy: qualcomm: qmp-combo` Glymur v8 DP PHY PLL/PCS programming).
- **openSUSE `kernel-qcom-laptops` carry-overs (`0171`–`0197`)**:
  - **Michi (`@scalpel4k`)**: `MODULE_FIRMWARE` declarations (`0171`–`0174`), `hid-asus` `fnlock_default` (`0175`), `qcom-7.3` (`ee11c5b10`) backports of `iris` (`0178`–`0179`), SCMI `memlat` (`0180`), `SPEL` (`0181`), and Glymur CPUCP/SPEL DT nodes (`0182`), `pmic_glink_altmode` PAN_EN v1 orientation decoding (`0184`), external DP PHY suspend off (`0185`), `ucsi_glink` `UCSI_NO_MODE_SET` quirk (`0186`), QMP combo DP-only/USB3+DP mode switching (`0187`–`0188`), `aux-hpd` boot-time replay (`0189`), and `ath12k` resume stall/PCI re-enumeration workarounds (`0190`, `0197`).
  - **Saurabh Anand** (`0176`), **Yongxing Mou** (`0177`), **Konrad Dybcio** (`0183`), **Filippo Falezza** (`0191`), **Joonhoe Kim** (`0192`), **Tapas Rana** (`0193`, `0195`), **Prashanth K** (`0194`), **Krishna Kurapati** (`0196`): carried with original `From:`, `Link:`, and `Signed-off-by:` trailers intact.
- **`iris` video fixes (`0199`–`0200`, `0202`)**: **Wangao Wang** (`0199`, `iris_pm_suspend` deadlock fix), **Hungyu Lin** (`0200`, cancel `sys_error_handler` on removal), and **Vishnu Reddy** (`0202`, use firmware-reported output buffer count).
- Local A16 patches (`0170`, `0198`, `0201`) are by Jesse Casco.

## November 10, 2026 — QCC2072 and M.2 Bluetooth support

- Stable `0150` / rc `0107`: **Rahul Samana**, QCC2072 DT binding, [v2 1/6](https://lore.kernel.org/all/20260727-rb3-industrial-bt-uart-v2-1-2d100f30e202@oss.qualcomm.com/).
- Stable `0151` / rc `0108`: **Vivek Sahu**, QCC2072 UART driver support, [v2 2/6](https://lore.kernel.org/all/20260727-rb3-industrial-bt-uart-v2-2-2d100f30e202@oss.qualcomm.com/).
- Stable `0152` / rc `0109`: **Krishna Chaitanya Chundru**, QCC2072 M.2 power sequencing, [v2 3/6](https://lore.kernel.org/all/20260727-rb3-industrial-bt-uart-v2-3-2d100f30e202@oss.qualcomm.com/).
- Stable `0153` / rc `0110`: **Manivannan Sadhasivam**, M.2 Bluetooth power sequencing, [monza-wireless v9 1/8](https://lore.kernel.org/all/20261123-monza-wireless-v9-1-450d7d764aea@oss.qualcomm.com/), with the QCC2072 case-group context adaptation noted in the patch.

These four patches are carried as `FROMLIST`. The accompanying eDP corrections,
A16 M.2 wiring restoration and RGB camera clock-drive fix are by Jesse Casco.

## November 3, 2026 — Linux 7.3 final rebase (`0112`–`0143`)

| Patch | Author | Subject | Upstream / LKML Provenance |
|---|---|---|---|
| [`0112`](patches/stable/0112-clk-qcom-gdsc-unwind-domains-when-registration-fails.patch) | **Jesse Casco** | `[RFC PATCH] clk: qcom: gdsc: unwind domains when registration fails` | Local authored RFC (`archive/patches/standalone/glymur-gdsc-genpd-teardown-UPSTREAM.patch`), extending Herman van Hazendonk's `20260602140934.796697-4-github.com@herrie.org` |
| [`0113`](patches/stable/0113-pmdomain-core-clear-states-after-freeing-them.patch) | **Anfernee Cao** | `[PATCH] pmdomain: core: clear states after freeing them` | `179259111932.19580.13027750156272888992@gmail.com` |
| [`0114`](patches/stable/0114-ASoC-qcom-audioreach-support-multichannel-PCM-formats.patch) | **Zhangfei Gao** | `[PATCH] ASoC: qcom: audioreach: support multichannel PCM formats` | `20261028024720.981971-1-zhangfei.gao@oss.qualcomm.com` |
| [`0115`](patches/stable/0115-ASoC-qcom-qdsp6-clear-stale-channel_map-entries.patch) | **Fabian Renn-Giles** | `[PATCH] ASoC: qcom: qdsp6: clear stale channel_map entries` | `20261028100708.6808-1-fabian@fielding.dev` |
| [`0116`](patches/stable/0116-phy-qualcomm-m31-eusb2-Add-register-XCFGI_159_152-for-SE0-recovery.patch) | **Peter Chen** / **Elson Serrao** | `[PATCH v2 1/1] phy: qualcomm: m31-eusb2: Add register XCFGI_159_152 for SE0 recovery` | `20261015221849.4027591-2-quic_eserrao@quicinc.com` (Tested-by Christian Cortner on Zenbook A16 UX3607OA) |
| [`0117`](patches/stable/0117-arm64-dts-qcom-glymur-Set-snps-resume-hs-terminations-for-USB-controllers.patch) | **Peter Chen** | `[PATCH v2 1/4] arm64: dts: qcom: glymur: Set snps,resume-hs-terminations for USB controllers` | `20261015080909.2610018-2-peter.chen@oss.qualcomm.com` |
| [`0118`](patches/stable/0118-arm64-dts-qcom-glymur-Refrain-from-overclocking-the-USB2-controller.patch) | **Konrad Dybcio** | `arm64: dts: qcom: glymur: Refrain from overclocking the USB2 controller` | `20261028-topic-usb2_glymur_clk-v1-1-34f1b4c245a7@oss.qualcomm.com` (`29a70f3d2326`) |
| [`0119`](patches/stable/0119-phy-qcom-qmp-usb-Add-PM-suspend-resume-callbacks.patch) | **Prashanth K** | `FROMLIST: phy: qcom: qmp-usb: Add PM suspend/resume callbacks` | `20261022104321.306679-1-prashanth.k@oss.qualcomm.com` (`453569726aae`) |
| [`0120`](patches/stable/0120-phy-qcom-qmp-combo-Add-PM-suspend-resume-callbacks.patch) | **Prashanth K** | `FROMLIST: phy: qcom: qmp-combo: Add PM suspend/resume callbacks` | `20261022104321.306679-2-prashanth.k@oss.qualcomm.com` (`0d348e9f0a31`, context adapted) |
| [`0121`](patches/stable/0121-soc-qcom-apr-Publish-GPR-callback-before-client-probe.patch) | **Srinivas Kandagatla** | `FROMLIST: soc: qcom: apr: Publish GPR callback before client probe` | `laptops-kernel/topic/glymur-laptops` (`b75408b2f242`) |
| [`0122`](patches/stable/0122-ASoC-qcom-q6apm-Guard-callbacks-until-probe-data-is-ready.patch) | **Srinivas Kandagatla** | `FROMLIST: ASoC: qcom: q6apm: Guard callbacks until probe data is ready` | `laptops-kernel/topic/glymur-laptops` (`d023cbd2af85`) |
| [`0123`](patches/stable/0123-ASoC-qcom-q6apm-clear-g_apm-on-driver-removal.patch) | **Srinivas Kandagatla** | `ASoC: qcom: q6apm: clear g_apm on driver removal` | `laptops-kernel/topic/glymur-laptops` (`be2172758f26`) |
| [`0124`](patches/stable/0124-ASoC-qcom-q6apm-Fix-unmap-regions-response-handling.patch) | **Srinivas Kandagatla** | `ASoC: qcom: q6apm: Fix unmap regions response handling` | `laptops-kernel/topic/glymur-laptops` (`4b832a2af52e`) |
| [`0125`](patches/stable/0125-ASoC-qcom-q6apm-Clear-the-right-handle-on-pos-buffer-unmap.patch) | **Srinivas Kandagatla** | `ASoC: qcom: q6apm: Clear the right handle on pos buffer unmap` | `laptops-kernel/topic/glymur-laptops` (`43c69604271f`) |
| [`0126`](patches/stable/0126-ASoC-qcom-q6apm-Unmap-DSP-buffers-before-removing-the-topology.patch) | **Srinivas Kandagatla** | `ASoC: qcom: q6apm: Unmap DSP buffers before removing the topology` | `laptops-kernel/topic/glymur-laptops` (`a51c5dd7f7fc`) |
| [`0127`](patches/stable/0127-ASoC-qcom-q6apm-reset-the-hw-pointer-with-the-fragment-queue.patch) | **Srinivas Kandagatla** | `ASoC: qcom: q6apm: reset the hw pointer with the fragment queue` | `laptops-kernel/topic/glymur-laptops` (`0337b8129cf3`) |
| [`0128`](patches/stable/0128-ASoC-qcom-q6apm-dai-wrap-the-position-of-a-full-ring-to-0.patch) | **Srinivas Kandagatla** | `ASoC: qcom: q6apm-dai: wrap the position of a full ring to 0` | `laptops-kernel/topic/glymur-laptops` (`0ea3e0b196f8`) |
| [`0129`](patches/stable/0129-ASoC-qcom-audioreach-fix-module-cfg-blob-size-handling.patch) | **Srinivas Kandagatla** | `ASoC: qcom: audioreach: fix module cfg blob size handling` | `laptops-kernel/topic/glymur-laptops` (`e21fb64a8c47`) |
| [`0130`](patches/stable/0130-ASoC-qcom-qdsp6-q6afe-fix-clk-vote-response-type-mismatch.patch) | **Srinivas Kandagatla** | `ASoC: qcom: qdsp6: q6afe: fix clk vote response type mismatch` | `laptops-kernel/topic/glymur-laptops` (`f3c7bee984ab`) |
| [`0131`](patches/stable/0131-ASoC-qcom-sm8250-Limit-RX-digital-gain-to-0-dB.patch) | **Oleg Keri** | `ASoC: qcom: sm8250: Limit RX digital gain to 0 dB` | `20261009085811.27383-1-okerixx@gmail.com` (`55df18877473`) |
| [`0132`](patches/stable/0132-soundwire-qcom-disable-the-interrupt-before-gating-the-clock.patch) | **Oleg Keri** | `[PATCH v2] soundwire: qcom: disable the interrupt before gating the clock` | `20261009082639.22662-1-okerixx@gmail.com` (`6c067677192f`, context adapted) |
| [`0133`](patches/stable/0133-clk-qcom-Fix-camera-rivian-PLL-configuration-settings.patch) | **Jagadeesh Kona** | `clk: qcom: Fix camera rivian PLL configuration settings` | `qcom-next` (`6666c03f2346`) |
| [`0134`](patches/stable/0134-clk-qcom-gcc-glymur-Use-clk_regmap_phy_mux_ops-for-GCC-UFS-muxes.patch) | **Jagadeesh Kona** | `clk: qcom: gcc-glymur: Use clk_regmap_phy_mux_ops for GCC UFS muxes` | `qcom-next` (`20b77a88fc6f`) |
| [`0135`](patches/stable/0135-iommu-arm-smmu-Work-around-Qualcomm-SMMU-500-TLBIVAL-granule-issue.patch) | **Prakash Gupta** / **Sibi Sankar** | `WORKAROUND: iommu/arm-smmu: Work around Qualcomm SMMU-500 TLBIVAL granule issue` | `laptops-kernel/topic/glymur-laptops` (`7848b6fc30f4`) |
| [`0136`](patches/stable/0136-mmc-sdhci-msm-Remove-brownout-risk.patch) | **Konrad Dybcio** | `mmc: sdhci-msm: Remove brownout risk` | `qcom-next` (`b0a3511a02ba`) |
| [`0137`](patches/stable/0137-power-supply-qcom_battmgr-Notify-charger-supplies-of-online-changes.patch) | **Bjorn Andersson** | `power: supply: qcom_battmgr: Notify charger supplies of online changes` | `qcom-next` (`87fd20da8caa`) |
| [`0138`](patches/stable/0138-power-supply-qcom_battmgr-report-full-batteries.patch) | **Bjorn Andersson** | `power: supply: qcom_battmgr: report full batteries` | `20261008-battmgr-full-v1-1-4f5485a9c421@oss.qualcomm.com` (`6c8098e04ee4`, context adapted) |
| [`0139`](patches/stable/0139-wifi-ath12k-keep-ML-mgmt-tx-on-active-link.patch) | **Hangtian Zhu** | `FROMLIST: wifi: ath12k: keep ML mgmt tx on active link` | `20261020063719.3486519-1-hangtian.zhu@oss.qualcomm.com` (`cdf7a2675e70`) |
| [`0140`](patches/stable/0140-PM-sleep-Do-not-mark-devices-without-PM-callbacks-active-on-resume.patch) | **Abel Vesa** | `[PATCH 1/2] PM: sleep: Do not mark devices without PM callbacks active on resume` | `20261029-pm-sleep-hibernation-fixes-v1-1-a2fd76bd9066@oss.qualcomm.com` |
| [`0141`](patches/stable/0141-PM-sleep-Do-not-arm-wakeup-IRQs-for-hibernation-freeze-and-quiesce.patch) | **Abel Vesa** | `[PATCH 2/2] PM: sleep: Do not arm wakeup IRQs for hibernation freeze and quiesce` | `20261029-pm-sleep-hibernation-fixes-v1-2-a2fd76bd9066@oss.qualcomm.com` |
| [`0142`](patches/stable/0142-drm-msm-a6xx-Reset-the-GMU-state-when-restoring-from-hibernation.patch) | **Abel Vesa** | `[PATCH RFC] drm/msm/a6xx: Reset the GMU state when restoring from hibernation` | `20261030-drm-msm-a6xx-hibernation-gmu-reset-v1-1-820bc7859df5@oss.qualcomm.com` |
| [`0143`](patches/stable/0143-phy-qcom-qmp-combo-Update-Glymur-USB3-settings.patch) | **Konrad Dybcio** | `[PATCH] phy: qcom: qmp-combo: Update Glymur USB3 settings` | `76e97352-3a54-40de-8ef0-eef0ca27ca73@oss.qualcomm.com` / `20261102-topic-glymur_usb3_phy-v1-1-bf53bc466cf6@oss.qualcomm.com` (`8c9d1255de7c`) |

The [2026-09-19 RC3 integration](patches/rc3-20260919/README.md) preserves author,
review and source-link trailers in each exported patch. Its ordered commit list
is [recorded separately](patches/rc3-20260919/commits.txt); local compatibility
and experimental patches are not represented as new upstream work.

| What | Author | Patch | Status |
|---|---|---|---|
| Zenbook A16 keyboard support (I2C-HID quirks, key mapping) | **Konrad Dybcio** | `HID: asus: support the Zenbook A16 (UX3607OA) keyboard`, 2026-07-24, `20260724-topic-asus_keyboard-v1-1-a746ff8f77b2@oss.qualcomm.com` | Adopted 2026-07-27. One mapping (`0x5f`) drifted from a leftover local value; corrected 2026-07-31 to match Konrad's. Extended locally for native DT backlight ownership and feature report padding; competing EC v3 LED registration omitted to avoid duplicate link. |
| eDP HPD pin muxing (GPIO119 → `edp0_hot`) | **Konrad Dybcio** | `arm64: dts: qcom: glymur: Add Asus Zenbook A16 (UX3607OA)`, 2026-07-21, `20260721-topic-a16_submission-v1-2-8ea213130d05@oss.qualcomm.com` | Idea reproduced on our DTB (separate lineage from his file). |
| eDP v8 PHY power-on sequence fix | **Bjorn Andersson** | `phy: qcom: edp: Update v8 programming sequence`, v1 2026-06-22 (`20260622-glymur-edp-phy-v1-0-814b45089ac9@oss.qualcomm.com`), v2 2026-12-07 (`20261207-glymur-edp-phy-v2-0-8248f71f56d2@oss.qualcomm.com`), unmerged | v1 adopted verbatim 2026-08-19 (`patches/0014`, `0015`): fixes the HBR3-only training bug and retires our local force-HBR3 hack; panel trains natively at HBR2. v2 adopted verbatim for `pkg17` (`stable`/`rc` `0002`–`0003`): adds the `LN0`/`LN1_DRV_LVL` swing programming (folded in from Gopikrishna Garmidi's fix) that v1 lacked, and retires Burke Cates's UEFI end-of-power-on values patch (`stable 0257` / `rc 0154`), which he found made no difference on v2. |
| Zenbook A16 device tree (base board file) | **Konrad Dybcio**, reviewed by **Dmitry Baryshkov** and **Abel Vesa** | `arm64: dts: qcom: glymur: Add Asus Zenbook A16 (UX3607OA)`, 2026-07-21, `20260721-topic-a16_submission-v1-2-8ea213130d05@oss.qualcomm.com`, unmerged | Adopted 2026-07-29 as the base of our merged DTS. Carried essentially intact; our deltas are additive and commented in-place. |
| ASUS Zenbook A16 Embedded Controller (EC) driver, dt-bindings, and board DTS | **Konrad Dybcio** | `platform: arm64: Add a driver for the EC found on ASUS Glymur machines`, 2026-09-23, `20260923-topic-asus._5Fec-v3-0-2bf3bb9da879@oss.qualcomm.com` | Promoted from test kernels 2026-09-30 (`patches/rc3-ec-v3-hid-20260923/`). Carried with local patch preserving keyboard backlight control under `hid-asus`. |

## October 14 soc2 baseline

The [64-patch export](patches/rc5-20261013/README.md) retains the first 59 patches
unchanged. Patches 60–64 preserve the local commits attributed to Local Build
and Codex; earlier upstream authorship and trailers remain intact.

## October 12 working audio baseline

The [59-patch RC5 export](patches/rc5-20261008/README.md) retains the earlier
28 patches, an aggregate local checkpoint, backports, local repairs and the
board-specific audio keep-active workaround. The following backports retain
their original authors and source trailers. They are carried in the tested
integration form; verbatim equivalence to each original posting has not been
independently established. Local compatibility changes remain visible in the
exports. Patch 29 is an aggregate checkpoint, and patches 45 and 51–59 are
local work, not new work attributed to the upstream authors below.

| Author | Exported patch subject | Source message ID |
|---|---|---|
| Akhil P Oommen | [drm/msm/a6xx: Fix secondary rail vote in ARC votes](patches/rc5-20261008/0030-drm-msm-a6xx-Fix-secondary-rail-vote-in-ARC-votes.patch) | `20260923-hawi-gpu-v1-2-0c3c79a1a470@oss.qualcomm.com` |
| Akhil P Oommen | [drm/msm/a6xx: Fix RPMH dependency votes](patches/rc5-20261008/0031-drm-msm-a6xx-Fix-RPMH-dependency-votes.patch) | `20260923-hawi-gpu-v1-3-0c3c79a1a470@oss.qualcomm.com` |
| Akhil P Oommen | [drm/msm/a6xx: Honor perfmode_bw threshold on A8x](patches/rc5-20261008/0032-drm-msm-a6xx-Honor-perfmode_bw-threshold-on-A8x.patch) | `20260923-hawi-gpu-v1-1-0c3c79a1a470@oss.qualcomm.com` |
| Christopher Obbard | [PCI: qcom: Only check bridge nodes for PERST# GPIOs](patches/rc5-20261008/0033-PCI-qcom-Only-check-bridge-nodes-for-PERST-GPIOs.patch) | `20260829-wip-obbardc-drivers-pcie-qcom-rb3gen2-usb-fix-v1-1-337821131a99@oss.qualcomm.com` |
| Baochen Qiang | [wifi: ath12k: signal regd update completion when reg event is dropped](patches/rc5-20261008/0034-wifi-ath12k-signal-regd-update-completion-when-reg-event-is-dropped.patch) | `20260729-ath12k-regd-wait-timeout-v1-1-504aa6e7e93c@oss.qualcomm.com` |
| Baochen Qiang | [wifi: ath12k: use per-radio ab in ath12k_mac_hw_register()](patches/rc5-20261008/0035-wifi-ath12k-use-per-radio-ab-in-ath12k_mac_hw_register.patch) | `20260729-ath12k-regd-wait-timeout-v1-2-504aa6e7e93c@oss.qualcomm.com` |
| Baochen Qiang | [wifi: ath12k: protect new_alpha2 access with base_lock](patches/rc5-20261008/0036-wifi-ath12k-protect-new_alpha2-access-with-base_lock.patch) | `20260729-ath12k-regd-wait-timeout-v1-3-504aa6e7e93c@oss.qualcomm.com` |
| Baochen Qiang | [wifi: ath12k: skip setting country code during registration when unchanged](patches/rc5-20261008/0037-wifi-ath12k-skip-setting-country-code-during-registration-when-unchanged.patch) | `20260729-ath12k-regd-wait-timeout-v1-4-504aa6e7e93c@oss.qualcomm.com` |
| Aaradhana Sahu | [wifi: ath12k: Free allocated CE IRQs on request_irq() failure](patches/rc5-20261008/0038-wifi-ath12k-Free-allocated-CE-IRQs-on-request_irq-failure.patch) | `20260819110215.2485514-2-aaradhana.sahu@oss.qualcomm.com` |
| Aaradhana Sahu | [wifi: ath12k: Free allocated external IRQs on request_irq() failure](patches/rc5-20261008/0039-wifi-ath12k-Free-allocated-external-IRQs-on-request_irq-failure.patch) | `20260819110215.2485514-3-aaradhana.sahu@oss.qualcomm.com` |
| Linkai Gong | [wifi: ath12k: clear dangling channel pointers on error paths](patches/rc5-20261008/0040-wifi-ath12k-clear-dangling-channel-pointers-on-error-paths.patch) | `20260811020523.387433-1-gonglinkai@kylinos.cn` |
| Baochen Qiang | [wifi: ath12k: use per-device max QMI chunk size](patches/rc5-20261008/0041-wifi-ath12k-use-per-device-max-QMI-chunk-size.patch) | `20260730-ath12k-align-qmi-memory-v1-1-0fef98dda614@oss.qualcomm.com` |
| Baochen Qiang | [wifi: ath12k: clear chunk paddr and size in ath12k_qmi_free_target_mem_chunk()](patches/rc5-20261008/0042-wifi-ath12k-clear-chunk-paddr-and-size-in-ath12k_qmi_free_target_mem_chunk.patch) | `20260730-ath12k-align-qmi-memory-v1-2-0fef98dda614@oss.qualcomm.com` |
| Baochen Qiang | [wifi: ath12k: align QMI target memory to 64 KB](patches/rc5-20261008/0043-wifi-ath12k-align-QMI-target-memory-to-64-KB.patch) | `20260730-ath12k-align-qmi-memory-v1-3-0fef98dda614@oss.qualcomm.com` |
| Konrad Dybcio | [soc: qcom: pmic_glink: Avoid losing early rpmsg probe](patches/rc5-20261008/0044-soc-qcom-pmic_glink-Avoid-losing-early-rpmsg-probe.patch) | `20260720-topic-pmic_glink_defer-v1-1-94c0f233f2f7@oss.qualcomm.com` |
| Akhil P Oommen | [drm/msm/a6xx: Factor out RPMh arc-vote helpers](patches/rc5-20261008/0046-drm-msm-a6xx-Factor-out-RPMh-arc-vote-helpers.patch) | `20260923-hawi-gpu-v1-4-0c3c79a1a470@oss.qualcomm.com` |
| Akhil P Oommen | [drm/msm/a6xx: Add BX rail support to GMU dependency votes](patches/rc5-20261008/0047-drm-msm-a6xx-Add-BX-rail-support-to-GMU-dependency-votes.patch) | `20260923-hawi-gpu-v1-5-0c3c79a1a470@oss.qualcomm.com` |
| Akhil P Oommen | [drm/msm/a6xx: Clamp MX dependency vote](patches/rc5-20261008/0048-drm-msm-a6xx-Clamp-MX-dependency-vote.patch) | `20260923-hawi-gpu-v1-6-0c3c79a1a470@oss.qualcomm.com` |
| Qiang Yu | [PCI: qcom: Block accesses to downstream devices on link down](patches/rc5-20261008/0049-PCI-qcom-Block-accesses-to-downstream-devices-on-link-down.patch) | `20260819-ecam_blocker-v2-1-e7a8fdc1c5cb@oss.qualcomm.com` |
| Mrinmay Sarkar | [PCI: qcom: Skip system suspend/resume for firmware-managed PCIe](patches/rc5-20261008/0050-PCI-qcom-Skip-system-suspend-resume-for-firmware-managed-PCIe.patch) | `20260831-skip_suspend-v1-1-ba2d877e22b1@oss.qualcomm.com` |

## Referenced, not yet adopted

| What | Author | Patch | Notes |
|---|---|---|---|
| `INT2_GDSC` on MDSS | — | posted 2026-07-20, `20260720-msm_gdsc2-v1-0-4687866d6cb0@oss.qualcomm.com` | Candidate for our display-teardown crash. |
| Glymur DP PHY PLL programming | — | posted 2026-07-21, `20260721-glymur-phy-conf-v1-1-7c8909552c5e@oss.qualcomm.com` | USB-C combo PHY, not eDP. |
| Glymur display support (MDSS/DPU/DP) | **Abel Vesa** | `drm/msm: Add display support for Glymur platform`, Sep–Oct 2025 | Already in our v7.1 tree. |
| Glymur eDP/DP PHY v8 support (base) | **Abel Vesa**, applied by **Vinod Koul** | `phy: qcom: edp: Add support for Glymur platform` (v6), Dec 2025/Jan 2026 | Already in our v7.1 tree. |
| Zenbook A14 (x1e/x1p) reference | **Alex Vinarskis** | `github.com/alexVinarskis/linux-x1e80100-zenbook-a14` | Closest working reference for eDP + suspend on this SoC family. |
| A16 DT reviews | **Dmitry Baryshkov**, **Abel Vesa** | — | Reviewed-by on Konrad's A16 series. |

## Our own contributions, for contrast

- `drm/msm/dp: skip PUSH_IDLE when the link was never enabled` — merged upstream into mainline Linux (commit `e249a6e2a130c08bb4d8b0a55cbe29754307e5c9`), included in Linux 7.3 and backported to 6.18.54 / 7.2.8. Retired from out-of-tree patch queue on v7.3-rc4 upgrade.
- `clk: qcom: gdsc: unwind domains when registration fails` — local review draft in `archive/patches/standalone/glymur-gdsc-genpd-teardown-UPSTREAM.patch`. Successful-unregister cleanup was already contributed upstream by Herman van Hazendonk; this draft only fixes failed registration.
- eDP link training running natively at HBR2 (retiring the forced-HBR3 hack) and the `LINK_RATE_SET` plumbing fix; ongoing LKML discussion carries our Tested-by flag.
- Zenbook keyboard standalone backlight and feature completion in `hid-asus` (`QUIRK_USE_KBD_BACKLIGHT`, `QUIRK_PAD_FEATURE_REPORTS`, `QUIRK_FN_LOCK_DEFAULT_OFF`), plus deduplication omitting the competing EC v3 backlight registration.
- `wsa884x` pm_runtime fix (`patches/0017`).
- ADSP boot ordering, lid switch, UCSI `usb-role-switch` fix, USB-C DP alt-mode.

## Policy

1. Credit the author by name in the table above.
2. Record the patch subject and message-id.
3. State whether taken verbatim or adapted.
4. Never present adopted work as our own.

Raw patches we've adopted or are evaluating live in `upstream/patches/`, in original mbox
form with authorship headers intact.
