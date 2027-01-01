# Current build — 2027-01-01

`pkg24` (`stable`, Linux `7.3.11`) and `rc pkg10` (`next-20261211` / `v7.4-rc6`) supersede `pkg23`, which remains the fallback:

| Track | Patches | Replayed source tree | Package release | Test boot |
|---|---:|---|---|---|
| stable | 363 | `34e249c9ccd95a70164fa1cbcdaa6809742dcf3a` | `7.3.11-a16pkg24+` | `2c4f655f` |
| rc | 298 | `e1c89eb387ead827af951f0d9d608f8313e54949` | `7.4.0-rc6-next-20261211-a16pkg10+` | `5cdbc9ac` |

Both were booted on the A16 (BIOS `UX3607OA.314`) from GRUB, with Secure Boot on and a local key. Results marked † are from test builds. For `stable`, the clock test build has the same source as the release, and the display test build lacks only the clock patches. The `rc` display test build also lacks `0299`–`0301`.

- **Boot health:** `tainted=0` and no new kernel warnings. The built-in display at 120 Hz, brightness, speakers, mic, both cameras, H.264 and H.265 hardware video and Wi-Fi work.
- **Sleep:** 3 of 3 suspends on each track, with speakers and mic working after them.
- **Firmware clock †:** set 10 minutes ahead from Linux on `stable`, Windows showed exactly that, with its time zone unchanged. After Windows corrected the time, Linux started with the right time. On the release builds of both tracks, the clock matches network time.
- **USB-C and HDMI displays †:** on both tracks, a monitor on a USB-C hub and on the HDMI port (3440x1440 at 85 Hz) and a 1920x1080 USB-C display at 120 Hz came back after every replug (at least 3 each), with no display underruns.
- **Packages:** in VMs, the RPMs (Fedora 45, upgrade from `pkg23`) and DEBs (Ubuntu 26.10) install and pass the boot file check, and both kernels boot and load the display, clock, camera, video and sound drivers.

Known issues: those of `pkg23` below still apply. On `rc`, DSC and MST now use Qualcomm's code, which is still in review.

Not covered: DSC on a real monitor and an MST hub with `rc pkg10`, the clock on a laptop with no stored time zone, with Windows set to use UTC or over a daylight saving change, sleep with a monitor attached, Wi-Fi 7 multi-link, a monitor that sends constant IRQ_HPD messages, and a long soak.

# Earlier build — 2026-12-31 (`pkg23`)

`pkg23` (`stable`, Linux `7.3.11`) and `rc pkg9` (`next-20261211` / `v7.4-rc6`) replaced `pkg22`:

| Track | Patches | Replayed source tree | Package release | Test boot |
|---|---:|---|---|---|
| stable | 342 | `0476bf6ae225df6d68bb639d87078a49a789b040` | `7.3.11-a16pkg23+` | `35c97bb3` |
| rc | 257 | `4cad833cc034f99812cccbe7a6ccfcf5453b1491` | `7.4.0-rc6-next-20261211-a16pkg9+` | `e54a3cd4` |

Both tracks passed the `scripts/ci.py` replay and hardware-free checks, were built from scratch on the A16 (BIOS `UX3607OA.314`) and booted from GRUB, with Secure Boot on and a local key. On these final builds the hub monitor comes back after each of three suspends, and speakers, mic, cameras and Wi-Fi work. The results marked ‡ are from test builds with the same code. The others are from builds before the last seven patches (`0410`–`0416`, `rc` `0292`–`0298`), and those not marked † also from before the eight display patches ahead of them (`0402`–`0409`, `rc` `0284`–`0291`). They apply to both tracks unless noted:

- **Monitor on a USB-C hub (3440x1440 at 85 Hz over HDMI) †:** six resolutions up to 3840x2160 at 30 Hz work, and the picture comes back after 16 of 16 screen off/on rounds, 5 of 5 HDMI replugs (at full resolution) and 4 of 4 suspends (at 1080p, because the hub had already dropped to it; see below).
- **Monitor unplugged during sleep ‡:** with the hub unplugged while the laptop sleeps, the desktop responds 2.5 s after the wake-up on both tracks. It took about 7 s on `pkg22`. Screen off/on (12 of 12 rounds per track) and recovery of a link broken on purpose (2 of 2 per track) still work.
- **Clock at boot:** the kernel set the system time from the firmware clock on 18 of 18 boots (9 per track). Before, it could not read that clock on 21 of 47 boots. The firmware clock itself is about 20 seconds off here, until network time corrects the system time.
- **Lost link †:** a link broken on purpose comes back in 4 of 4 tries. The driver stops after two restarts, and the next screen off/on works again. On `rc`, 60 quick off/on rounds at full link speed needed four restarts, and all of them worked.
- **USB-C DisplayPort †:** a 1920x1080 display at 120 Hz works from power-on, after replugs and screen off/on, and after the first suspend of a boot, where it stays dark on `pkg22`.
- **HDMI port:** a monitor works up to 5120x2160 at 60 Hz, also after three replugs and screen off/on.
- **Headset:** plugging, unplugging and booting with it plugged in work, with sound and mic.
- **Cameras:** RGB and IR both run at 30 fps.
- **Deep sleep:** `CXSD` reaches 87–91% in a 30 s suspend on the final builds, with the USB-C display turned off and a monitor on the hub. `pkg22` reaches 89–90% in the same setup. Earlier builds of this batch reached 98% with the monitor on the HDMI port.
- **Boot health:** `tainted=0`; built-in display, speakers, mic and Wi-Fi work.
- **Packages:** the `stable` and `rc` RPMs install with `dnf` on Fedora 45 and upgrade from `pkg22` and `rc pkg8`. They keep Fedora's kernel as the default, boot in a virtual machine and uninstall cleanly.

Known issues:

- **Monitor on a USB-C hub drops to 1080p:** the hub tested here (Genesys Logic) sometimes reports half its link speed after the output starts, and higher resolutions disappear. `pkg22` does it too. Replug the HDMI cable at the hub, or restart.
- **Monitor on a USB-C hub shows "no signal" after the hub is unplugged and plugged back in:** the monitor tested here (LG UltraGear+, 3440x1440 at 85 Hz through the hub) can need its input switched by hand. `pkg22` does it too. The link to the hub is fine, and it did not happen at 3440x1440 and 50 Hz.
- **Monitor on a USB-C hub missing after a restart:** with the same hub, a restart while the monitor works leaves it undetected on the next boot, and the boot after that finds it again. `pkg22` does it too.
- **Hub ethernet** drops for a moment whenever a display on the same hub starts or changes mode, also on `pkg22`.
- **Failed boots:** one `rc` and one `stable` test boot reset before writing any log. It did not happen again in the boots after that, and the cause is unknown.
- **Early wake:** a USB-C display that reconnects when its signal stops can wake the laptop a few seconds into a suspend, also on `pkg22`.
- **Display link:** a failed link training can still be logged. The driver recovered each time.
- **`rc`:** `tx_macro` still logs a few `ASoC error (-5)` lines on register `0x800`.

Not covered: a monitor like the one in #22, which sends constant IRQ_HPD messages (the new IRQ_HPD handling needs a test there), Wi-Fi 7 multi-link (`0372`–`0378`), a display that needs DSC, DEB packages, and a long soak.

# Earlier build — 2026-12-29 (`pkg22`)

`pkg22` (`stable`, Linux `7.3.11`) and `rc pkg8` (`next-20261211` / `v7.4-rc6`) replaced `pkg21`:

| Track | Patches | Replayed source tree | Package release | Test boot |
|---|---:|---|---|---|
| stable | 292 | `87693d829c7ddb50c3ca5d7da99b063c2349801e` | `7.3.11-ZenbookA16-20261229-final1-a16pkg22+` | `d19a3b09` |
| rc | 207 | `b5a135d5eb7f3042e57139eda932f9b24310c04f` | `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg8+` | `190ed8ee` |

Both tracks passed the `scripts/ci.py` replay and hardware-free checks, were built from scratch on the A16 (BIOS `UX3607OA.314`) and booted from GRUB, with Secure Boot on and a local key. The HDMI, USB-C display and power-on display results are from the builds just before these, which differ only in the battery fix. The other results are from these builds unless noted:

- **TPM 2.0:** the self-test passes, and random numbers, PCR reads, key creation and sealing and unsealing a secret work, also after two suspends (both tracks).
- **EFI variables:** creating, reading back and deleting a variable works on both tracks. `pkg21` fails with an I/O error after about 3.5 s.
- **Battery driver:** with a USB-C charger connected, USB power reads online and the event loop is gone (about 1,200 interrupts per second before, at most 3 now). Unplugging and reconnecting the charger is seen correctly (tested on both tracks with the same driver).
- **Packages:** the `stable` and `rc` RPMs install with `dnf` on Fedora 45 and upgrade from `pkg21` and `rc pkg7`. They keep Fedora's kernel as the default, boot in a virtual machine and uninstall cleanly.
- **HDMI:** 4K at 60 Hz uses 8-bit colour and 3440x1440 at 85 Hz stays at 10-bit. The picture comes back after turning the port off and on, also with the night light on (both tracks, no display errors). On an earlier `stable` build, near-black and near-white steps were distinct at 4K60.
- **USB-C DisplayPort:** a 1920x1080 display at 120 Hz works on `stable`, with no display errors. Not tested on `rc`.
- **Built-in screen:** 24-bit colour from boot and after suspend.
- **Display connected at power-on:** works on both tracks (`rc` with `0236`). An earlier `rc` build also kept working after unplugging and reconnecting it.
- **Deep sleep:** `CXSD`/`DDR` reach 96.5% idle and 86.5% while audio plays on `stable`, 96.8% and 84.8% on `rc` (one 30 s suspend each).
- **Boot health:** `tainted=0`, no failed units, about 20 s to boot on both; built-in display, speakers, mic and Wi-Fi work before and after suspend. Wi-Fi reconnects about 10 s after waking.

Known issues:

- **Reset during sleep:** an earlier `pkg22` test build reset itself once in more than 40 suspends. The log shows no cause, and nothing was damaged. It did not happen in the 30 suspends after that.
- **Going back to `pkg21` or older** can take about 1 min 45 s to boot; see the [changelog](../CHANGELOG.md) for the command line that avoids it.
- **IMA** still logs `No TPM chip found`, because it starts before the TPM driver loads.
- **Display link:** `stable` can log a failed link training, as on `pkg21`. It did not happen on the final build.
- **`rc`:** `tx_macro` still logs a few `ASoC error (-5)` lines on register `0x800`.

The early wake listed for `pkg21` did not happen in 57 suspends with nobody touching the laptop, at 82–100% battery on AC power.

Not covered: the `ath12k` recovery crash itself (`0353`, `0360`/`0234`, `0242`), TPM disk unlock, BitLocker with the TPM in use from Linux, installing Fedora with working EFI writes, the battery fix on other Snapdragon X laptops, DEB packages, and a long soak.

# Earlier build — 2026-12-28 (`pkg21`)

`pkg21` (`stable`, Linux `7.3.11`) and `rc pkg7` (`next-20261211` / `v7.4-rc6`) replaced `pkg20`:

| Track | Patches | Replayed source tree | Package release | Test boot |
|---|---:|---|---|---|
| stable | 278 | `8b488a460d0ec90ac4cfb56928dcd6c51af85e21` | `7.3.11-ZenbookA16-20261226-final1-a16pkg21+` | `16f67d27` |
| rc | 193 | `599c077b15c7beeca019e251c4d2de8d4d38b3cf` | `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg7+` | `d2773e8b` |

Both tracks were built from a clean checkout on the A16 (BIOS `UX3607OA.314`) and booted from GRUB. Results marked † are from a test build of the same `rc` source (boot `52d65c16`):

- **Boot health:** `tainted=0`, no failed units; GPU, Wi-Fi, Bluetooth and both cameras present.
- **Deep sleep while audio plays:** `CXSD`/`DDR` reach 86.8–92.8% in three suspends on `stable` and 86.9–92.6% in four on `rc`; `pkg20` reads 0. The stream carries on after resume, new sounds start in about 0.2 s, and the mic hears both speakers at an unchanged level. A fourth `stable` suspend woke after 0.8 s (see below).
- **Deep sleep when idle:** 97.6% on `stable` and 97.8% on `rc`, one 30 s suspend each.
- **Built-in display:** no symbol errors before or after suspend; two screen off/on rounds, and HDR on and off from Hyprland (`rc` †).
- **HDMI:** 3440x1440 at 85 Hz and 30 bpp, also after two screen off/on rounds (`rc` †). HDMI audio plays on `stable`; not tested on `rc`.
- **USB-C DisplayPort:** 1920x1080 at 120 Hz (`rc` †), with audio on `stable`.
- **Audio:** 12 of 12 repeated headphone streams start (`rc` †).
- **NVMe (Gen4 x4 SN850X):** peak reads 6.25 GB/s on `stable` and 6.76 on `rc` †; under full CPU load 5.58 and 5.92 GB/s †. No new AER errors. Six 1 s write bursts with rests reach a median of 5.44 GB/s on `stable` and 5.41 on `pkg20`. Back-to-back writes drop to about 1.5–2.8 GB/s on both once the drive's write cache fills (drive 83% full, 62 °C at most, no thermal throttling).
- **Wi-Fi:** 200 of 200 pings on `stable` and 199 of 200 on `rc` † under SSD and CPU load.

Known issues:

- **Early wake:** the embedded controller sometimes wakes the laptop within about a second of suspending, mostly seen on AC power with a nearly full battery. `pkg20` does it too.
- **USB-C display link:** link training failed on one of four plugs on `stable`, and the display was reconnected. The same failure was seen on earlier builds. HDMI logged one failed attempt on plug, but the picture came up.
- **`rc`:** `tx_macro` still logs a few `ASoC error (-5)` lines on register `0x800`.

Not covered: DSC (`0340`–`0343` / `0221`–`0224`) on a monitor that needs it, an access point that disables EHT-MCS 15 (`0347`/`0228`), suspending while recording or with a headset playing, installing these RPMs with `dnf`, DEB packages, HDR picture quality, Gen5 drives, and a long soak.

# Earlier build — 2026-12-22 (`pkg20`)

`pkg20` (`stable`, Linux `7.3.10`) and `rc pkg6` (`next-20261211` / `v7.4-rc6`) replaced `pkg19`:

| Track | Patches | Replayed source tree | Package release | Test boot |
|---|---:|---|---|---|
| stable | 269 | `50d05055134bbeafdd479bbf05118eada9a2c0f0` | `7.3.10-ZenbookA16-20261222-final1-a16pkg20+` | `197c1c83` |
| rc | 184 | `64a70465e7800038c7c725a22eec947d457f90d2` | `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg6+` | `fd241cf1` |

Both tracks passed the full `scripts/ci.py` replay and hardware-free checks, were built on the A16 (BIOS `UX3607OA.314`) and booted from GRUB:

- **NVMe (Gen4 x4 SN850X):** `stable` peaks at 6.26 GB/s read and 5.88 GB/s write, up from 1.59 and 1.58 on `pkg19`; `rc` peaks at 6.81 and 6.15. Under full CPU load reads hold 5.88 (`stable`) and 6.39 GB/s (`rc`). No new AER errors.
- **Boot health:** `tainted=0`, no failed units, no Btrfs errors; `schedutil`; GPU, Wi-Fi, Bluetooth and both cameras present.
- **Deep sleep:** two 25 s `systemctl suspend` cycles each reach `CXSD`/`AOSD`/`DDR` collapse: 97.7–99.8% on `stable`, 98.4–101.7% on `rc` (the counter can read slightly past 100%).
- **Audio:** speaker, headphone, internal mic and headset-mic streams run before and after `s2idle`, and 12 of 12 repeated headphone streams start. Switching the headphone compander during playback now changes the codec registers; before `0335`/`0216` it changed none.
- **Display:** two screen off/on rounds, then HDR on and off from Hyprland with the right signalling. [HDR](hdr.md) is experimental and off by default. Night light on, off and at several temperatures keeps the built-in screen on the same display blocks, with no display errors. The same holds with a 1080p120 USB-C display attached (`stable` boot `0e71f9ae`), also while the built-in screen is turned off and on again. On `rc` the external picture also stays up through a lid close.
- **Headset and lid (`stable` boot `0e71f9ae`, 2026-12-23):** a headset and its mic work, and an external screen stays on with the lid closed, without a suspend.
- **Packages:** the `stable` RPMs install with `dnf` on Fedora 45, keep Fedora's kernel as the default, boot, refuse removal while running and uninstall cleanly.
- **Wi-Fi:** 199 of 200 pings on `stable` and 200 of 200 on `rc` under SSD and CPU load.

Known issue on `rc`: `tx_macro` still logs a few `ASoC error (-5)` lines on register `0x800`. Recording works.

Not covered: Gen5 drives, the two drives `0330`–`0331` are for, a flash drive that uses USB 2 LPM on the USB-A port (`0334`/`0215`), HDR picture quality, external HDR monitors, and a long soak.

# Earlier build — 2026-12-21 (`pkg19`)

`pkg19` (`stable`, Linux `7.3.10`) and `rc pkg5` (`next-20261211` / `v7.4-rc6`) replaced `pkg18`:

| Track | Patches | Replayed source tree | Package release | Test boots |
|---|---:|---|---|---|
| stable | 257 | `ec4b292ae26e787531d43d20f97d873ef609307b` | `7.3.10-ZenbookA16-20261221-final1-a16pkg19+` | `bc6c9626`, `98548cce` |
| rc | 176 | `74f725736de2ebadd8f6f2cf6bfd3f463ae5e6a7` | `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg5+` | `d4780ea2` |

Both tracks passed the full `scripts/ci.py` replay and hardware-free checks, were built on the A16 (BIOS `UX3607OA.314`) and booted from GRUB:

- **Boot health:** `tainted=0`, no failed units, no AER or Btrfs errors; NVMe at `16.0 GT/s`; `schedutil`; GPU, Wi-Fi, Bluetooth and both cameras present. BTF is available on `stable`.
- **Deep sleep:** 25 s `systemctl suspend` cycles reach `CXSD`/`AOSD`/`DDR` collapse again: 95.6–99.6% over six cycles on `stable`, 99.6–100.3% over two on `rc` (the counter can read slightly past 100%). The same test on `pkg18` reads 0.
- **Audio:** speaker, headphone, internal mic and headset-mic streams run before and after `s2idle`.
- **Mic mute:** muting in PipeWire turns off `VA Capture Switch`, records silence and lights the mic-mute LED (`stable`). On `rc` the switch and LED were checked directly.
- **Headset (7.3.9 test builds with the same patches):** plugging in and out switches outputs on its own both ways, also across a lid-close suspend.

Known issue on `rc`: `tx_macro` logs a few `ASoC error (-5)` lines on register `0x800` (cause not traced yet). Recording still works.

Not covered:

- A headset plugged into the final builds, the F10 key itself, and headset buttons.
- The USB-C display fixes (`0317`–`0320`) on our own monitors; their author tested them on 7.3.8 and 7.3.9.
- The longer dock wake (`0327`) with the #24 dock, an MLO Wi-Fi association, and a long soak.

# Earlier build — 2026-12-16 (`pkg18`)

`pkg18` (`stable`, Linux `7.3.9`) and `rc pkg4` (`next-20261211` / `v7.4-rc6`) replaced `pkg17`:

| Track | Patches | Replayed source tree | Package release | Test boots |
|---|---:|---|---|---|
| stable | 244 | `a9a6c23fadd5cd0774ab408bf963e9890578adae` | `7.3.9-ZenbookA16-20261216-final1-a16pkg18+` | `c8b8eea6`, `88eee34f` |
| rc | 157 | `4dc829ab5f4785d3d07e3f12cfb06a7a8361485c` | `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg4+` | `cae7affa`, `0bb47f80` |

Both tracks passed full `scripts/ci.py` replay and hardware-free checks, compiled natively on the A16 with 0 warnings and `0/0` NVMe AER errors (BIOS `UX3607OA.314`), and were booted side-by-side from GRUB:

- **Boot health & EAS (`stable` `c8b8eea6`/`88eee34f`, `rc` `cae7affa`/`0bb47f80`):**
  - `tainted=0`, `0` kernel warnings, no failed units, deferred probes or pending `sync_state()`, no Btrfs or AER errors.
  - Energy-Aware Scheduling active out of the box (`sched_energy_aware=1`, all 3 cpufreq policies on `schedutil`).
  - Both USB-C controllers start in `power/control=auto`, `suspended`, `runtime_usage=0`.
- **PCIe PHY thermal recalibration (`0279`–`0283`, `0287` / `0177`–`0181`, `0186`):**
  - `CONFIG_NVMEM_QCOM_QFPROM=y` and `CONFIG_QCOM_TSENS=y` built in so `pcie5` (root NVMe) probes immediately without deferral.
  - `stable` (`c8b8eea6`): **6 consecutive live recalibrations** (`qcom-pcie 1b40000.pcie: Recalibrated the PHY, link is at 16.0 GT/s PCIe`) during a 1-hour dual-kernel compile (`JOBS=12`), holding `16.0 GT/s` with `0/0` NVMe AER errors.
  - `rc` (`0bb47f80`): live recalibration during the fan load test held `16.0 GT/s` with `0/0` AER errors.
- **USB3 cold-plug on untouched `power/control=auto` (`0284`, `0308` / `0183`, `0191`, #19):**
  - `stable` (`88eee34f`): **4/4 SuperSpeed Plus (10 Gbps)** plugs passed on untouched `auto` PM starting with a cold `reverse`-orientation plug on `a600000.usb` (`815/806/815 MB/s` + `a800000` `reverse` @ 10 Gbps; `POWER_STATE_CONFIG2=0x35353535`); post-unplug `runtime_usage=0` across `a{6,8}00000.usb`, `xhci-hcd.{4,5}.auto`, and `usb{3..6}`, `tainted=0`, `0` warnings.
- **SoCCP GIO RTC & TAD wake alarm (`0306`–`0307` / `0189`–`0190`) + `rc` `pipe_clk` fix (`0192`):**
  - Early-boot `hctosys` set exact UTC (`diff=0 s` on `c8b8eea6`, `+2 s` on `88eee34f`, `+1 s` on `0bb47f80`).
  - `rtcwake -d rtc0 -m freeze` self-woke cleanly on `stable` (`c8b8eea6`: 60 s → 64 s; `88eee34f`: 20 s → 24 s) and `rc` (`0bb47f80`: 20 s → 25 s) with **`0 -> 0` warnings** (`0192` cleared the `gcc_usb3_prim_phy_pipe_clk` double-disable WARN seen on `cae7affa`).
- **EC fans post-suspend (`0305` / `0188`) & lid / closed-lid `s2idle` (`rc` `0182`):**
  - `stable` (`c8b8eea6`): 4m 31s closed-lid `s2idle` (`success 1 -> 2`, clean Wi-Fi reconnect) and post-suspend fans `0/0` → `5880/5100 RPM` with 0 EC errors.
  - `rc` (`cae7affa`, `0bb47f80`): 4/4 lid close/open cycles (`8` IRQs on `msmgpio 92`) and 2m 08s closed-lid `s2idle` (`cae7affa`), plus post-suspend fans `0/0` → `5880/5100 RPM` with 0 EC errors (`0bb47f80`).
- **Audio, cameras, GPU & direct ASUS firmware fetch:**
  - Both tracks (`c8b8eea6`, `0bb47f80`): 4/4 SoundWire amps + WCD9378 `Attached`, 4 built-in PipeWire sinks; `ov02c10` (30.1 fps) + `hm1092` (29.7 fps); Adreno X2-90 / Mesa 26.2.8; `qce_core` / `qcom_spel` / `qcom_iris` loaded.
  - `iso/glymur-fetch-firmware.sh --from-asus`: verified with `/usr/bin/7z` (`394.7 MiB`, all 9 file SHA-256 checksums matched).

Not covered:

- Manual USB3 re-plug and lid-close retest on `rc` `a16pkg4+` (`0191` is code-identical to `stable` `0308`, and lid-close passed on `cae7affa`).
- Hardware cursor planes for DPU SSPP handover (`0285`–`0286` / `0184`–`0185`): Hyprland kept software cursors in the pointer test (0 underruns across 60 moves).
- An MLO Wi-Fi association (single-link test AP) and 3.5 mm headset playback.
- `CXSD`/`AOSD`/`DDR` are still 0 after `s2idle`, a regression that came in with `pkg17`.

# Earlier build — 2026-12-15 (`pkg17`)

`pkg17` replaced `pkg16` (promoted 2026-12-10):

| Track | Patches | Replayed source tree | Package release | Test boot |
|---|---:|---|---|---|
| stable | 215 | `5bf78faaa54c3785c833558f17edd3a9e832c3ae` | `7.3.8-ZenbookA16-20261211-final1-a16pkg17+` | `e2f3fe4b` |
| rc | 142 | `73ffe9765d7941d9b0e2a174c627cfee67a06955` | `7.4.0-rc6-next-20261211-zenbook-a16-a16pkg1+` | `c4894e3d` |

Both packages were built on the A16 with no NVMe AER errors and booted from GRUB. Each one passed these checks with no failures:

- **Boot health:**
  - `tainted=0`; no failed units, deferred probes or pending `sync_state()`; no AER or Btrfs errors.
  - The 256 MiB device tree CMA pool is in use (`cma=` is gone from the command line).
  - Speakers: all SoundWire peripherals attached, and the RX/TX/VA/WSA macros bound.
  - Headset: `Headphone`/`Mic` jacks present.
  - Cameras, `iris`, `qce_core`, LEDs, Bluetooth and Wi-Fi up.
  - eDP link locked (`DPCD 0x202..0x204` = `77 77 01`) with 0 symbol errors and no boot link-training retries.
  - `snps,parkmode-disable-hs-quirk` reached both Type-C controllers (GUCTL1 `0x81011c08`, bit 16 set).
- **Speaker playback:** `pw-play` played a tone, the PCM closed afterwards, and nothing new was logged.
- **DPMS off/on:** the screen was confirmed off and back on each cycle, with the link locked and 0 symbol errors.
  - `stable`: 119 of 120 cycles; the remaining one was interrupted by the idle timer.
  - `rc`: 20 of 20 cycles.
  - No link-training retries on either track. `pkg16` needed them on 13 of 107 cycles.
- **`pm_test`:** freezer, devices and platform each resumed with Wi-Fi back and the eDP link locked.
- **Wi-Fi:** 10 of 10 reconnects with internet, and no new `ath12k` errors.
- **Attended `s2idle`:** woken by a key press, after 3.1 h on `stable` and 5 min on `rc`.
  - The suspend was counted, and the eDP link was locked with 0 errors at +10 s and +30 s.
  - Wi-Fi came back without help within 1 s (#27).
  - The keyboard backlight was restored; no AER errors, taint or warnings.

Not covered:

- An MLO association: the test access point is single-link, so the `ath12k` MLO fixes were only partly exercised.
- Headset playback.
- `CXSD`/`AOSD`/`DDR` are 0 after `s2idle`, a regression from `pkg16`.

# Earlier build — 2026-11-30

The A16 runs Fedora with **`7.3.6-ZenbookA16-20261129-final1-a16pkg15+`**, built
from the 172-patch `v7.3.6` stable queue (`cff377d4de09f5acb809004b7b8fb710e9a0eaa5`)
and promoted to the default GRUB entry (`fedora`, `"Fedora (7.3.6 Stable)"`) on
November 30. The menu holds `Fedora (7.4 RC)` (`fedora-rc`), a `Test DTBs / Fallbacks`
submenu with `pkg14` (`fedora-pkg14`) and `pkg12` (`fedora-pkg12`),
`Windows Boot Manager` (`windows-boot`) and `UEFI Firmware Settings`. On boot
`4fc3a319`: `tainted=0`, `qce_core` bound to `1dfa000.crypto` with no pending
`sync_state()`, audio, Wi-Fi and Bluetooth working.

The previous default, `pkg14` (`7.3.6-ZenbookA16-20261022-final1-a16pkg14+`, 183
patches, `a25b51b1ceda63f568d36f0dd4847c0787dfcfaa`), is kept as the first fallback.

Live verification of `pkg14` on boot `9f167dd9` (`tainted=0`, `failed_units=0`,
`btrfs_err=0`, `nvme_aer=0/0`, clean cmdline without `clk_ignore_unused`,
`pd_ignore_unused`, `glymur_pci_skip=5`, `systemd.mask=sleep.target`, or
`no_console_suspend`):

- **Deep-sleep readiness & `0012` retirement:** `glymur_pci_skip` parameter absent
  (`0012` dropped), `unsynced_count=0` across all `/sys/devices` `state_synced`
  nodes, `3d6c000.gmu` bound via `a6xx_gmu_bind_ops [msm]`, broken QCE `1dfa000`
  disabled, `apss_cpucp_mbox` IRQ delta `0` over 2 s, PCIe4 Wi-Fi `wakeup=disabled`,
  and SoundWire controllers `power/control=on` while awake.
- **Peripherals & audio:** PCIe5 NVMe `Gen.4 x4` (`16GT/s x4`), PCIe4 Wi-Fi
  `Gen.3 x1` (`8GT/s x1`, connected), Bluetooth powered, `eDP-1` active, PipeWire
  `Speaker` + `HDMI0`/`HDMI1`/`HDMI2` sinks present.
- **Closed-lid travel `s2idle` soak (`pkg14` boot `9f167dd9`, 2026-11-27):**
  102 min 45 s (`6,164.5 s`, `19:32:03`–`21:14:48`; 1 initial `-16` early-wake
  retry 3 s after lid close, then a single clean lid-open wake with no `0206`
  double-bounce) achieved **99.69% `AOSD`/`CXSD`/`DDR` collapse** (`6,145.17 s` /
  `6,145.20 s` / `6,145.38 s`, `Count: 43`, `DDR` `0xd4`) and **99.92% `APSS`**
  (`6,159.33 s`), with **0% reported battery drop** (`62.744 Wh` / `100%` before
  and after; note: starting at `100%` off AC keeps `qcom-battmgr` clamped at
  `energy_full`, so an exact steady-state `mW` figure requires a follow-up soak
  starting below ~90% SOC). Post-wake health: `tainted=0`, `failed_units=0`,
  `btrfs_err=0`, NVMe AER `0/0` (`Gen.4 x4`), Wi-Fi `Gen.3 x1` reconnected,
  Bluetooth `Powered: yes`, `unsynced_count=0`, `eDP-1` + PipeWire sinks intact
  (`6ca0000.soundwire` self-recovered a post-wake bus clash).
- **Prior `s2idle` hardware proof (same `0207`–`0213` kernel/DTB/cmdline on `pkg13`
  boot `6c95f197`):** 258 s open-lid `systemctl suspend` achieved **97.7%
  `APSS`/`CXSD`/`AOSD`/`DDR` collapse** (`252.06 s` each, `Count: 3`), with clean
  resume of NVMe, Wi-Fi, Bluetooth, and speakers (`SPEAKER_RESUME_PW=PASS`,
  `tainted=0`).

| Track | Patches | Replayed source tree | Package release | State |
|---|---:|---|---|---|
| stable (`pkg15`) | 172 | `cff377d4de09f5acb809004b7b8fb710e9a0eaa5` | `7.3.6-ZenbookA16-20261129-final1-a16pkg15+` | **Promoted default (`fedora`)** 2026-11-30, boot `4fc3a319`; also verified by an unattended Fedora 45 Live install (boot `bd37e94e`) |
| stable (`pkg14`) | 183 | `a25b51b1ceda63f568d36f0dd4847c0787dfcfaa` | `7.3.6-ZenbookA16-20261022-final1-a16pkg14+` | Fallback (`fedora-pkg14`), verified on boot `9f167dd9` |
| stable (queue) | 181 | `a1e121e1823348e59e744b1345b1587b32c497e7` | `7.3.6-ZenbookA16-20261209-final1-a16pkg16+` | `pkg16` candidate (`0009`/`0064` retired, GMU v2, `glymur-phy-v3` v7, eDP retry v2, `schedutil` boost v3, Iris UBSAN v2, SoundWire clock-stop wait v3, `qmp-combo` deadlock fix, `hid-asus` s2idle backlight, MHI `oem_pk_hash` guard, DPCD `link_info` reset); replay/CI passed, cold battery boot (`0d30f9a3`), 30/30 SoundWire PM cycles, and `cpufreq/boost` verified |
| rc | 140 | `c1ebe3e8887da8362b09c8ca21c783e52db0206f` | `7.4.0-rc4-next-20261127-zenbook-a16+` | Synced with `pkg16` `stable` queue (earlier 133-patch tree `d7d5efecc1c3` booted once on boot `27c9339f`); rebuild & validation in progress |

## Queues — 2026-12-09

- **stable (`pkg16` candidate), 181 patches (`a1e121e18233`):** builds on the `0009`/`0064` SoundWire experiment retirement by swapping GMU `sync_state` v1 (`0207`–`0212`) → upstream v2 (`0217`–`0224`), swapping Glymur USB-C DP combo PHY v4 (`0162`–`0169`) → v7 (`0230`–`0240`), updating `0158` to eDP link-training retry v2, upgrading `0090` (`schedutil` boost) to v3 + DT pressure refresh, and adding Vishnu Reddy's Iris `tss[32]` UBSAN v2 (`0225`), Luke Macken's SoundWire clock-stop wait v3 (`0226`), `qmp-combo` runtime-resume deadlock fix (`0227`, registering pure-software PHY clocks before `devm_pm_runtime_enable()` and holding a runtime PM ref across `com_init`→`com_exit`), `hid-asus` `s2idle` backlight off/restore (`0228`), MHI `oem_pk_hash` NULL-deref guard (`0229`), and DPCD `link_info` reset on plug (`0241`).
- **rc, 140 patches (`c1ebe3e8887d`) on `next-20261127`:** mirrors `stable`'s `pkg16` queue (SoundWire recovery experiment `0006`/`0030` dropped, `0043` upgraded to `schedutil` boost v3, `0078` updated to eDP retry v2, `0081`–`0088` replaced by `glymur-phy-v3` v7 `0139`–`0149`, and `0134`–`0138` + `0150` added). See [`kernel/rc`](../kernel/rc/README.md).

## Queues — 2026-11-28

- **stable, 170 patches:** revision 15's queue without `0009`/`0064` (SoundWire recovery experiment). Revision 15 (172 patches): QCE v13 (`0214`–`0216`) replaces the QCE disable (`0213`), and 13 patches whose code never ran on the A16 are dropped (SCMI `memlat`, the QTEE/TEE-EFI/TPM stack, the Glymur LPASS clock controller, CRD thermal zones, an unused hibernation fragment); `0182` keeps only the SPEL node. See [`kernel/stable`](../kernel/stable/README.md#qce-core-split-and-dead-code-drops-november-28).
- **rc, 133 patches on `next-20261127`:** the same shape as stable, with 43 patches dropped as merged and GMU `sync_state` v2 in place of v1. See [`kernel/rc`](../kernel/rc/README.md).
- `memlat` was never active on the promoted `pkg14` boot either: the earlier `memlat` results below came from loading the modules by hand.

## Revision 13 / 14 (`v7.3.6`, DP/HDMI audio, and full `s2idle` deep sleep) — 2026-11-27

Fast-forwarded `kernel/stable` from `v7.3` (`c03c1a14507d`) to **`v7.3.6`** (`1a0388846138`), retiring 28 patches already upstream in `7.3.1`–`7.3.6` and refreshing five overlapping patches (`0028`, `0078`, `0152`, `0178`, `0184`), then added:

- **`0203` + UCM/WirePlumber updates:** DisplayPort/HDMI audio DAI links (`dp0`/`dp1`/`dp2-dai-link`) wired to upstream `audioreach-topology` `MM3`/`MM4`/`MM7` (`HDMI0`/`HDMI1`/`HDMI2`), with WirePlumber 4-channel upmix scoped to `*Speaker*` (`session.suspend-timeout-seconds = 2`) and 1 s idle suspend on `*HDMI*`.
- **`0204`–`0206` + userspace power/sleep rules (from `omacom/omarchy-pkgs` `#3689`/`#3690`/`#3738`/`#3740`):** `scmi-qcom-memlat-devfreq` `polling_ms = 0`, `cluster_cl5` `min-residency-us = 1000 s` in `glymur.dtsi`, drop `EV_ACT_DEASSERTED` on `switch-lid`, `90-asus-zenbook-a16-power.rules`, and `zenbook-a16-sleep`.
- **`0207`–`0213` (`sync_state` fixes) and cmdline cleanup:** attached platform driver `adreno_gmu` (`0207`–`0212`), disabled broken QCE `crypto@1dfa000` (`0213`), retired `0012` (`glymur_pci_skip`), and dropped `clk_ignore_unused`, `pd_ignore_unused`, and `glymur_pci_skip=5` from `packaging/zenbook-a16-kernel/package.py` `CMDLINE`.
- **Hardware verification on `loazen`:**
  - `pkg13` (`91e3f1250937`, boot `e1814992`): `taint=0`, 0 failed units, `btrfs_errors=0`, NVMe AER `0/0`, `scmi_err=0`, 3 displays active, `HDMI0`/`HDMI2`/`Speaker` PipeWire PASS (`Mic` verified on `71d0f0a1`), `memlat` `polling_interval=0` with `0` `apss_cpucp_mbox` IRQs in 3 s, `cluster_cl5` `Usage=0`/`Rejected=0`, PCIe4 Wi-Fi `wakeup=disabled`, idle USB + SD autosuspend active.
  - Full `s2idle` deep sleep (`pkg13` + signed `msm.ko`/DTB from `0207`–`0213`, `glymur_pci_skip=0`, no `clk_ignore_unused`/`pd_ignore_unused`, boot `6c95f197`): `unsynced_count=0`, 258 s open-lid `systemctl suspend` achieved **97.7% `APSS`/`CXSD`/`AOSD`/`DDR` collapse** (`252.06 s` each, `Count: 3`), with clean resume of PCIe5 NVMe (`Gen.4 x4`, `btrfs_err=0`, `nvme_aer=0/0`), PCIe4 Wi-Fi (`Gen.3 x1`, `wlP4p1s0:connected`), Bluetooth (`Powered: yes`), and speakers (`SPEAKER_RESUME_PW=PASS`, `tainted=0`).
  - Clean `pkg14` (`a25b51b1ceda`, boot `9f167dd9`): built cleanly with Fedora RPMs + bundle, promoted to default GRUB entry (`fedora`), verified `tainted=0`, `failed_count=0`, `unsynced_count=0`, `glymur_pci_skip` absent, `btrfs_err=0`, NVMe AER `0/0`, and clean Wi-Fi/BT/audio/eDP bringup.

## Revision 12 — 2026-11-27

The A16 previously ran Fedora with **`7.3.0-ZenbookA16-20261022-final1-a16pkg12+`**, built
from the 201-patch stable queue (`c9073bc3daaf012b47e5c0631316308f4a3f3a7c`) on
November 27; revision 12 remains installed as the `fedora-pkg12` fallback entry.

Compared to revision 8, revision 12 drops legacy `0062` (refreshes `0120`), adds
Ritesh Kumar's Glymur DP PHY v8 series (`0162`–`0169`), moves HDMI HPD pinctrl
to `&mdss_dp2` (`0170`), carries 27 fixes from Michi (`@scalpel4k`)'s openSUSE
`kernel-qcom-laptops` stack (`0171`–`0197`, including `MODULE_FIRMWARE`
declarations, `hid-asus` `fnlock_default`, Qualcomm `qcom-7.3` `iris` video,
SCMI `memlat`, `SPEL`, Type-C/DP/USB3/Wi-Fi fixes), links Glymur DPU mixers
`LM_4`–`LM_7` to `DSPP_4`–`DSPP_7` (`0198`), and adds four `iris` fixes
(`0199`–`0202`: suspend deadlock, removal work cancel, timeout firmware reload,
and firmware-reported output buffer count). Kconfig enables
`CONFIG_CLK_GLYMUR_VIDEOCC=m`, `CONFIG_QCOM_SCMI_GENERIC_EXT=m`,
`CONFIG_DEVFREQ_GOV_REMOTE=m`, `CONFIG_SCMI_QCOM_MEMLAT_DEVFREQ=m`,
`CONFIG_QCOM_SPEL=m`, `CONFIG_NETCONSOLE_EXTENDED_LOG=y`, and the buddy
hardlockup detector.

Validation on boot `f3bdc616` (`taint=0`, 0 failed units, 0 oops, `btrfs device
stats /` all 0, `0005:00:00.0` and `0005:01:00.0` PCIe AER 0):

- **Three displays from power-on:** `eDP-1` (2880x1800@120), `DP-1` USB-C glasses
  (1920x1080@120), and `HDMI-A-1` (1920x1080@60) came up enabled with
  `dpu_refusals=0` and `phy_poweron_err=0`; Jesse confirmed clean picture on all
  three simultaneously. Verified DPMS off/on cycles: `HDMI-A-1` 10/10 (`bad=0`),
  `DP-1` 10/10 (`bad=0`), `eDP-1` 20/20 (`bad=1`, cycle 2 channel-EQ retry
  recovered cleanly).
- **Hardware video (`iris`):** H264/HEVC/VP9 decode bit-exact with software;
  GStreamer 60x alternating decode `bad=0/60`; 5/5 forced firmware hangs
  recovered with bit-exact follow-up decodes; 20/20 FFmpeg H264 encodes
  (`short=0`, `hung=0`); clean runtime suspend afterwards (`taint=0`, no D-state
  tasks).
- **USB3, peripherals, power:** 2x128 MiB read-only check on a 64 GB USB3 drive
  through a VIA USB-C hub passed (`match=OK`, 54.9 / 88.3 MB/s, 0 real USB
  errors). Wi-Fi (0% loss), Bluetooth (20 devices), upstream `MM1`/`MM2` audio
  playback and mic capture, both cameras (20/20 frames each), Adreno X2-90, EC,
  `memlat` (DDR/LLCC devfreq), and `SPEL` (15.9 W idle / 62.3 W load) all passed.
- **Load/idle soak (24 rounds, `memlat` active, 3 displays connected):** 12
  balanced rounds (2.92/3.63 GHz, peak 91 °C CPU / 42 °C NVMe) and 12 uncapped
  boost rounds (4.72 GHz, peak 95 °C CPU / 41 °C NVMe) completed with 0 resets,
  0/0 PCIe AER, `taint=0`, and 0 Btrfs errors.

Remaining limits and open items:

- **USB-C hub resets under load:** during the 24-round soak, the VIA USB-C hub
  carrying PD pass-through (`usb 6-1`) reset 10 times strictly during load
  (2× balanced, 8× boost, 0× idle), and the glasses HID (`usb 3-1`)
  re-enumerated 3×; PD rail sag vs USB PHY margin under load is untested.
- **Stability not accepted:** 24 clean rounds do not resolve the historical
  unexplained silent resets (~1 in 52 rounds on revision 8), nor an intermittent
  `0005:00:00.0` NVMe PCIe AER storm observed once on revision 11 (did not
  reproduce on revision 12's build, validation, or soak).
- **Not yet tested on revision 12:** physical cable hotplug/unplug cycles, 4K60,
  suspend/resume, native `dnf`/`apt` transactions, and Ubuntu DEB installation.

## Revision 8 — 2026-11-21

The A16 ran Fedora with **`7.3.0-ZenbookA16-20261022-final1-a16pkg8+`**, built
from the 161-patch stable queue on November 21. It added the X1E80100 lite CSID
fixes (`0159`–`0160`) and the full Glymur CAMSS tables (`0161`) to revision 7.
Revision 8 remains installed in `Test DTBs` as the fallback entry.

On the first boot of revision 8, the display (2880x1800 at 120 Hz), Wi-Fi,
Bluetooth and playback came up with no failed units and an untainted kernel.
The camera graph has CSIDs 0–3 and VFEs 0–3. The HM1092 IR sensor streamed
8 frames through each of the four CSID/VFE pairs and the OV02C10 RGB sensor
through LITE1, `cam` captured from both cameras, and IR frame brightness
followed the emitter (0/80/255/0: 26.7/34.3/44.2/28.3 mean). In 20 Hyprland
DPMS off/on cycles, 3 trainings failed channel equalisation and recovered; the
panel ended at 2880x1800 at 120 Hz. The unexplained resets seen on revisions 6
and 7 are not resolved, so stability is not accepted.

Revision 5 was built without the nine display, Bluetooth, M.2 and camera patches
and is superseded. Native `dnf`/`apt` transactions, sleep and RTC behaviour are
not accepted. Hardware-free CI does not establish native ARM64 installation.
The dated records below retain their original identities and limits.

## Revision 7 — 2026-11-15

The A16 runs Fedora with **`7.3.0-ZenbookA16-20261022-final1-a16pkg7+`**, built
from the 158-patch stable queue and staged by hand on November 14. It adds the
HM1092 `.set_fmt`, PMH0101 IR emitter and eDP link fallback patches
(`0156`–`0158`) to revision 6. Revision 6 remains installed as the fallback entry.

On the first boot of revision 7, the display (2880x1800 at 120 Hz), Wi-Fi,
Bluetooth and speakers came up with no failed units and an untainted kernel.
`cam` captured RGB frames, and IR frame brightness followed the emitter
(0/80/255/0: 27.9/33.1/37.4/25.8 mean). In 100 Hyprland DPMS off/on cycles, all
112 stream starts trained at 4 lanes; 12 cycles retried after a channel
equalisation failure (11 once, 1 twice). The unexplained resets seen on
revision 6 are not resolved, so stability is not accepted.

## Historical running build — 2026-10-31

The A16 was running **`7.3.0-7-omarchy`** with the local DSP test boot entry.
Read-only inspection confirmed running ADSP/CDSP, attached SoCCP and no failed
system units. The internal HDMI PHY still logs clock-enable failures; camera
and TPM device nodes are absent. This does not establish stock-install,
LUKS-unlock or full hardware acceptance. See [Omarchy status](omarchy-status.md).

## Current rc5 review overlays — 2026-10-31

The current development build starts with the rc5 camera/microphone tree
`622916bf1849749a5aa3cdbccf5179de4423ae76`, not the 7.3-final port.
The review build applies the [GDSC failed-registration RFC](../archive/patches/standalone/glymur-gdsc-genpd-teardown-UPSTREAM.patch),
then the two AudioReach/Q6DMA channel-map patches (now integrated into [`patches/stable/0114`–`0115`](../patches/stable/series)).
These are local review overlays; the dated build recipes and source queues retain
their original identities. The combined source tree is
`71c7dcd30f6560a4deb98e2dc889927b7b21efe3`.

**GDSC promotion is blocked by same-object reprobe.** The real-kernel QEMU
failure matrix reports 36 errors on the baseline and zero on the patched
52-trial run. Reusing the same domains after successful unregister triggers
kobject initialization warnings on both versions. Retrying after the patched
failed-registration cleanup also triggers those warnings and returned
`-EEXIST` in the observed run. The cleanup fixes the registration leak, but
this does not establish a durable retry path. No physical A16 test was run.

The audio backports reuse `q6dsp_map_channels()` and clear unused explicit TX/RX
map entries. The helper supports 1–6 and 8 channels, maps mono to front-center,
and rejects 7 channels. The rc5 UCM still matches its own MultiMedia2/4 topology
and PCM devices 1/3. Omarchy's Glymur CRD topology uses MultiMedia1/2 and PCM
devices 0/1, so its UCM routing cannot be copied onto this rc5 topology.
The four-channel capture workaround remains until the new kernel passes
physical capture and playback checks. See [upstream credits](../UPSTREAM-CREDITS.md)
for the two audio authors and backport scope.

## Transition targets — 2026-11-03

Stable targets Linux 7.3 final ([`kernel/stable`](../kernel/stable/README.md)); the `rc` development track ([`kernel/rc`](../kernel/rc/README.md)) targets **Linux `v7.4-rc1` `linux-next` (`next-20261103`, `d6bcfc94eb4da6e089c5473970cd96727292fd97`)**.

- **`stable` (`7.3.0-ZenbookA16-20261022-final1+`)**: Replays 155 patches to `bd1327aac6e1431668eaa53f69e5867d3400b4a0`. Built as package revision 6 on November 12. It boots on the A16 with the display and Wi-Fi working; an unexplained reset between two boots is unresolved, so stability is not accepted.
- **`rc` (`7.4.0-rc1-next-20261103-zenbook-a16+`)**: Replays 112 patches to `ed1c21244abbeae943f39c5a4824ea05c1c613ba` on next-20261103. Built as package revision 6 on November 12 and verified off the device; not installed or booted.
- The retired `v7.3-rc5` layered RC recipe (`7.3.0-rc5-ZenbookA16-20261022-a16pkg3+` / `20261031-usb1+`) is archived under [`archive/kernel/rc5-20261031/`](../archive/kernel/rc5-20261031/README.md) and [`archive/patches/rc5-20261031/`](../archive/patches/rc5-20261031/README.md).
The [track policy](kernel-tracks.md) records the two-track packaging architecture and release checks.
The dated Omarchy and Fedora records below retain their separate acceptance scopes.

## Historical Omarchy candidate — 2026-10-21

The **`7.2.8-24-omarchy` candidate**, source tree `d05c4879b3789c74e2a73684683b15deb0be258b`, completed the dated build, package, boot and hardware checks recorded in [Omarchy status](omarchy-status.md#revision-24-evidence--2026-10-21). These results do not validate the different source and boot settings in the current `7.3-7` package.

The Fedora soc2 baseline below and the [rc Qualcomm bridge](../kernel/rc/README.md) are separate kernel tracks. Omarchy results do not establish acceptance of the bridge. The retained `kernel/arch-7.2.10/` package is an earlier backport, not the current shared Omarchy recipe.

## Fedora soc2 baseline — 2026-10-14

**`7.3.0-rc5-ZenbookA16-20261013-rc5-soc2+` is the retained Fedora baseline.** The dated observations below describe that build and boot; they do not describe the newer Omarchy candidate or the laptop’s current boot selection.

## Identity

| Field | Value |
|---|---|
| Base | Linux v7.3-rc5, `72d3fcf802c45d00b300f25b848a93c3a2bd7c7e` |
| Source commit | `80849361fb38a8adc11dd66f1d6856260d98e01b` |
| Source tree | `e3af70b5403334c7d762fdb00b0a7cdfbb5a362c` |
| Source package | [64 patches](../patches/rc/base/README.md), [config and build helper](../archive/kernel/rc5-20261013/README.md) |
| Config SHA256 | `c41128086a5423948700342a853e26698754923827d6151951bbfdca869484c2` |
| Build compiler | GCC 15.2.0, Ubuntu `15.2.0-16ubuntu1` |
| Ordinary boot | `c847468f-0ae1-4278-82ce-8b5bf2414d0e` |
| Host | ASUS UX3607OA / glymur; Fedora 44 aarch64 |
| Root and fan | Btrfs subvolume `a16-audio-test4-20260919` (259); EC fan profile 2 |

The complete series replays to the tested tree. The prior 59 patches are unchanged;
patches 60–64 preserve the five soc2 source commits. The [October 12](build-20261012.md)
and [October 2](build-20261002.md) records remain historical.

## Validation

| Scope | Result |
|---|---|
| Ordinary boot | Release, root, DT and ordinary entry match; recovery cache flags are absent. |
| Installed artifacts | 8,487 file hashes, 233 candidate/fallback boot files and nine boot configuration files match; 201 loaded modules match their installed metadata. |
| Btrfs | Original incorrect-extent-count error absent; all five device counters zero. The affected free-space group has the expected two extents. |
| Current health | No failed units; kernel taint and sampled PCIe AER counters zero. Kernel journal unchanged between captures through 22 minutes uptime. |
| Wi-Fi and power | 20/20 gateway replies, zero loss; USB-PD online, battery reports Not charging. |
| Audio | Four SoundWire devices attached; both controllers runtime active with DT keep-active opt-ins. User accepted the retained RC3-era workaround mechanism; no fresh listening test. |
| Prior recovery boot, same binaries | Read-only 615.68 GiB scrub completed in 23 minutes with zero errors; one CPU worker for 30.02 seconds and 600 Vulkan frames passed, peaking at 45.9 C. |
| Prior physical checks | User confirmed display, keyboard and touchpad on the recovery boot, and four speakers on the first soc2 boot. USB0 previously passed SuperSpeed Ethernet and 20 gateway replies; one hub reset remains unexplained. |
| Build and source tests | Full soc2 build passed; 21 warnings, none in changed files. Eleven native source-test suites passed; these were not rerun on the ordinary boot. |

The Btrfs error predates soc2. A one-time free-space-cache rebuild cleared the
observed inconsistency across an ordinary reboot; this is not a soc2 kernel fix.
The original cause is unproven; no offline structural check or backup verification was performed.

## Remaining limits

- USB1 SuperSpeed still fails with `-71`; only a USB2 hub appears. Both-orientation carrier and sustained traffic remain unaccepted.
- Bluetooth pairing and traffic remain unvalidated on revision 6. Builds before the November 12 queues reported missing `qca/clnbtfw10.tlv` and ran on ROM firmware.
- Suspend/hibernate, efficient audio PM, battery life, repeated cold-boot/idle/playback checks and long-duration stability remain open. Historical resets and RPMh timeouts are unresolved.
- Physical fan response, external displays/HDMI/USB4, camera capture, microphones and other audio routes remain unaccepted.

## Boot and rollback

The tested ordinary entry is `zenbook-a16-rc5-soc2-fan2-20261014`. The saved
GRUB default remains `zenbook-a16-rc5-audiopm1-fan2-20261008`; no next boot is
armed, and previous kernels, EFI order and Windows entry are preserved.

Firmware reads boot files from the Btrfs top level while Linux mounts the audio-test4
subvolume. Verify all boot surfaces when installing; changing the running root's
`/boot` alone is insufficient. Kernel rollback does not undo filesystem metadata.

The tested command line retains `clk_ignore_unused`, `pd_ignore_unused`,
`cma=128M`, `glymur_pci_skip=5`, `selinux=0`, fan profile 2 and the
`i2c_qcom_cci,qcom_camss,ov02c10` blacklist. These are part of the tested setup.
This historical publication did not rebuild, install or select a boot entry.
The 2026-10-31 review builds above are separate artifacts.
