# Full A16/Qualcomm stack on Linux 7.3.11

Apply the 364 files in [series](series), in order, to Linux `v7.3.11`
(`5e357b17c0c27529e0b1b9f1cf9abac3050b4d6f`). They reproduce source tree
`04427d30351a30e2df32e92d1cf4df269d46f2be` (package revision 24; earlier, `0476bf6ae225df6d68bb639d87078a49a789b040` for package revision 23, `87693d829c7ddb50c3ca5d7da99b063c2349801e` for package revision 22, `8b488a460d0ec90ac4cfb56928dcd6c51af85e21` for package revision 21; on `v7.3.10`: `50d05055134bbeafdd479bbf05118eada9a2c0f0` for package revision 20; `ec4b292ae26e787531d43d20f97d873ef609307b` for package revision 19; `a9a6c23fadd5cd0774ab408bf963e9890578adae` on `v7.3.9` for package revision 18; `5bf78faaa54c3785c833558f17edd3a9e832c3ae` on `v7.3.8` for package revision 17; on `v7.3.6`, `a1e121e1823348e59e744b1345b1587b32c497e7` for package revision 16, `0b17d8b9b3707524340fd1c01536a8db15c0e21d` after retiring `0009` and `0064`, `cff377d4de09f5acb809004b7b8fb710e9a0eaa5` for package revision 15, `a25b51b1ceda63f568d36f0dd4847c0787dfcfaa`
for package revision 14 before the November 28 QCE swap and dead-code drops,
`91e3f125093798823e8c2f1945e8a859298cf266` prior to retiring `0012` and adding
`0207`–`0213`, and `c9073bc3daaf012b47e5c0631316308f4a3f3a7c` on `v7.3`).
Use the matching [config, verifier and build helper](../../kernel/stable/README.md).

The stack combines the 111-patch `7.3` baseline (64 A16 baseline patches, 40 Qualcomm
bridge patches, and 10 camera/microphone patches, minus three complete patches already
in `v7.3`) with 32 additional patches (`0112`–`0143`) from in-repo overlays, LKML,
`qcom-next`, and `laptops-kernel/topic/glymur-laptops`.
[port-map.json](port-map.json) maps every patch to its disposition and
records before/after tree identities for each retained patch.

Patches `0144`–`0146` are the November 12 RPMh/RTC fixes. Patches `0147`–`0155` add
eDP rate-set corrections, the pending QCC2072 Bluetooth and M.2 power-sequencing patches,
mainline M.2 Wi-Fi/Bluetooth wiring, and RGB camera MCLK4 at 6 mA. Patches `0156`–`0157`
wire `hm1092` `.set_fmt` on 7.3 and connect the ganged PMH0101 IR emitter and `vreg_bob1_e0` supplies.
Patch `0158` stops the eDP link training fallback from dropping below the bandwidth the panel mode needs.
Patch `0159` gives the X1E80100 lite CSIDs their own clocks, Bryan O'Donoghue's `0160` drops the
unusable CSID2, and the local `0161` replaces `0107`'s CSID0/VFE0 limit with the full X1E80100 tables.
Revision 12 drops legacy `0062` (refreshing `0120`) and adds `0162`–`0169` (Ritesh Kumar's Glymur DP PHY v8 series), `0170` (HDMI HPD pinctrl on `&mdss_dp2`), `0171`–`0197` (27 patches from Michi `@scalpel4k`'s openSUSE `kernel-qcom-laptops` stack covering firmware declarations, `fnlock_default`, `iris`, SCMI `memlat`, `SPEL`, Type-C/DP/USB3/Wi-Fi fixes), `0198` (Glymur DPU `LM_4`–`LM_7` → `DSPP_4`–`DSPP_7`), and `0199`–`0202` (`iris` suspend deadlock, driver-removal work cancel, timeout firmware reload, and firmware-reported output buffer count).
Fast-forwarding the base to `v7.3.6` drops 28 patches already merged in `7.3.1`–`7.3.6` (`0006`, `0008`, `0010`, `0015`, `0018`, `0029`–`0033`, `0037`–`0038`, `0043`, `0081`, `0122`–`0130`, `0133`–`0134`, `0137`–`0138`, `0200`), refreshes five overlapping patches (`0028`, `0078`, `0152`, `0178`, `0184`), retires `0012` (`glymur_pci_skip`), and adds `0203` (A16 DisplayPort/HDMI audio DAI links), `0204`–`0206` (Omarchy `memlat` polling disable, `cluster_cl5` s2idle-only guard, and lid-switch wakeup fix), and `0207`–`0213` (Adreno GMU platform driver and broken QCE crypto disable so `gcc`/`gpucc`/`mc_virt` reach `sync_state()`).
Revision 16 retires GMU v1 (`0207`–`0212`) in favor of upstream v2 (`0217`–`0224`), upgrades Glymur USB-C DP combo PHY v4 (`0162`–`0169`) to v7 (`0230`–`0240`), updates `0158` to eDP link-training retry v2 and `0090` to `schedutil` boost v3 + DT pressure refresh, and adds Iris UBSAN v2 (`0225`), SoundWire clock-stop wait v3 (`0226`), `qmp-combo` runtime-resume deadlock + `s2idle` fix (`0227`), `hid-asus` `s2idle` backlight (`0228`), MHI `oem_pk_hash` guard (`0229`), and DPCD `link_info` reset on plug (`0241`).
Revision 17 (`v7.3.8`) adds the WCD9378 headset stack (`0242`–`0253`), `fd-kms-fix-smmu` v5 (`0254`–`0256`), DP AUX / `msm/dp` fixes (`0258`–`0262`), LPASS NPL / SoundWire fixes (`0263`–`0264`), eDP PHY v8 v2 (`0002`–`0003`), `ath12k` MLO fixes (`0265`–`0277`), and the Type-C HS park-mode quirk (`0278`).
Revision 18 rebases to `v7.3.9` (retiring `0146`, refreshing `0068`) and adds PCIe PHY thermal recalibration + speed-switch wait + `mahua.dtsi` fix (`0279`–`0283`, `0287`), Glymur USB3 QMP PHY PLL bias/PCS (`0284`), DPU SSPP multi-CRTC handover (`0285`–`0286`), 17 upstream stability backports (`0288`–`0304`), ASUS EC exit-standby on probe/resume (`0305`), SoCCP GIO RTC + TAD wake alarm (`0306`–`0307`), and `dwc3-qcom` Type-C root-hub wake on connect (`0308`, #19).
Revision 19 rebases to `v7.3.10` (retiring `0085`, `0113`, `0289`–`0291`, refreshing `0054`, `0059`, `0186`), retires `0058`, and adds LPASS LPI pinctrl and SoundWire system sleep (`0309`–`0314`), SoundWire multi-master broadcast and SSP period fixes for the headset (`0315`–`0316`), USB-C display wake and link recovery (`0317`–`0320`, #22, #20), the `lpass-wsa-macro` `RX1_RX_PATH_CTL` default (`0321`), hardware mic mute with its LED (`0322`–`0323`), GPI ring ordering (`0324`), two `iris` fixes (`0325`–`0326`), and a longer root-hub wake for slow docks (`0327`, #24).
Revision 20 adds the mainline IOMMU flush-queue fix (`0328`) and removes the 128 KiB NVMe request limit (`0329`), with the drive quirks that needs (`0330`–`0331`); with lazy invalidation in the config, NVMe reaches about 6 GB/s on Gen4 x4. It also adds experimental HDR output (`0332`–`0333`, #32), a USB 2 LPM disable for the USB-A port (`0334`), a live headphone compander switch (`0335`) and colour-change fixes for the display (`0336`–`0339`).
Revision 21 rebases to `v7.3.11` (nothing retired or refreshed), updates the Glymur USB-C DP combo PHY series (`0230`–`0239`) from v7 to v9, and adds DSC and FEC for external DisplayPort (`0340`–`0343`, #33), deep sleep while audio plays (`0344`–`0346`, `0348`) and the Wi-Fi 7 EHT-MCS 15 fix (`0347`).

Revision 22 adds the firmware TPM and the clock protection it needs (`0349`–`0352`, #44, #45), two `ath12k` firmware recovery fixes (`0353`, `0360`, #46), a colour depth limit for DP to HDMI converters (`0354`) and DisplayPort link and hotplug fixes (`0355`–`0359`), starts the built-in screen at 24-bit colour (`0361`), stops the battery driver's event loop (`0362`, #49), and updates the colour-change fixes (`0337`, `0339`) to v5.
Revision 23 reworks USB-C display hotplug (`0395`–`0399`, `0402`–`0408`; retires `0262`), restarts outputs that lose their link or miss a quick replug (`0400`, `0401`, `0409`), adds link size and mode checks (`0363`, `0379`–`0383`, `0386`), colour matrix fixes (`0364`–`0365`), `iris`, altmode and speaker fixes (`0366`–`0371`, `0384`) and `ath12k` multi-link switching (`0372`–`0378`), and updates the camera regulator to v11 (`0387`–`0394`, replacing `0104`–`0105`) and the compander fix to v3 (`0385`, replacing `0335`). It also handles a USB-C monitor that is unplugged during sleep (`0410`–`0414`) and registers the firmware clock once it can be read (`0415`–`0416`).
Revision 24 backports 20 mainline fixes (`0417`–`0435`, `0438`) for the GPU, display, SoundWire, USB, video, cameras, firmware services and NVMe, and lets Linux set the firmware clock while keeping the time zone Windows stored (`0436`, `0437`, #15).

The [kernel recipe](../../kernel/stable/README.md) describes all groups.

## Upstream equivalents

These three complete patches are already present in 7.3 final and are omitted:

| Original queue and patch | Fix |
|---|---|
| `rc5-20261013/0006` | GPU CX GDSC voting |
| `qcom-glymur-bridge-20261018/0002` | GENI source-clock selection |
| `camera-microphone-20261022/0009` | CCI halt/reset |

Two retained patches also overlap fixes in final:

- `0028` (original baseline `0029`): retain the large source snapshot except
  its WSA ear-speaker gain hunk, which final already contains.
- `0054` (original baseline `0055`): retain the DMA, SoundWire, GPU, Wi-Fi and
  error-handling changes; omit the duplicate GENI runtime-PM cleanup hunk and
  retain final's `out_pm` label.

The original patch messages, authors and trailers remain intact. Renumbering
does not imply new authorship or an upstream submission. Qualcomm provenance
remains in the [bridge record](../rc/qcom-glymur-bridge/README.md) and
camera provenance in the [overlay record](../rc/camera-microphone/README.md).
Local experiments remain local experiments.

## Acceptance

The complete queue replays without three-way fallback or skipped failures.
Package revision 6 was built from this queue and boots on the A16; stability
acceptance is pending. The source retains RGB/IR wiring, PM8010/HM1092 support, the full X1E80100
CAMSS tables, channel-map clearing and experimental DMIC pin settings.
No firmware is included and no running system is changed.
