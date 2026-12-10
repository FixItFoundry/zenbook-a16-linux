# A16 local customizations (userspace)

> **2026-11-27 current setup:** Active UX3607OA userspace files are now staged automatically by [`packaging/zenbook-a16-hooks/install-hooks.sh`](packaging/zenbook-a16-hooks/install-hooks.sh) and model-gated by [`activate-hardware.sh`](packaging/zenbook-a16-hooks/activate-hardware.sh): upstream `MM1`/`MM2`/`MM3`/`MM4`/`MM7` UCM2 (`HiFi.conf` with `Speaker`, `Mic`, `HDMI0`/`1`/`2`), scoped WirePlumber rules (`51-glymur-ucm.conf`, 2 s Speaker / 1 s HDMI idle suspend), `libcamera` IPA black-level tuning (`ov02c10.yaml`, `hm1092.yaml`, `99-glymur-leds.rules`), and DMI-gated power/deep-sleep rules (`90-asus-zenbook-a16-power.rules`, `zenbook-a16-sleep`). Legacy `glymur-audio-route`, `a16-wifi-pci`, and `glymur-resume-guard` hooks are retired. On 2026-11-30 the files nothing installs any more were deleted from `tweaks/` (they remain in Git history): `a16-wifi-pci`, `glymur-resume-guard`, `99-glymur-suspend.conf`, `99-glymur-usb-autosuspend.rules`, the `98-glymur-soundwire-early`/`99-glymur-adsp`/`99-glymur-cdsp` dracut snippets (the packaged `90zenbook-a16` dracut module now carries the DSP firmware, topology and audio modules), and the old `GLYMUR-A16`/`glymur.conf`/`*FeBe.conf` UCM aliases. The sections below retain the 2026-07-18–11-14 bringup history.

Everything below was pulled from the running A16 (`loazen`, kernel `7.1.0-glymur-clean+`)
on 2026-07-18 and is baked into every distro image by `iso/build-all.sh` via two overlays:

- `a16-fw.tar.gz`  — firmware + regdomain (kernel-facing)
- `a16-tweaks.tar.gz` — userspace (audio routing, keyboard backlight, battery autoload)

The kernel/DTB/module side (clean kernel, `soccp_glink`, `test55.dtb`) is documented elsewhere.
This file is the **userspace** manifest — the parts that make hardware actually usable after boot.

---

## 1. Firmware (a16-fw.tar.gz)

| Path | Purpose |
|---|---|
| `/lib/firmware/ath12k/QCC2072/hw1.0/{amss,m3,board,aux_ucode,regdb}.bin` | Wi‑Fi 7 (Qualcomm QCC2072). The images previously shipped `bdwlan.elf`/`wlanfw20.mbn` from staging, which the `ath12k_wifi7` driver does **not** request — it wants `amss.bin` (hence the `-2` load failure). These are the correct, uncompressed files. |
| `/lib/firmware/qcom/glymur/GLYMUR-A16-tplg.bin` | AudioReach topology. Without it the sound card can't instantiate (`snd-x1e80100 ... failed to instantiate card -2`). Derived from the x1e80100 Romulus tplg. |
| `/lib/firmware/qcom/glymur/…` (adsp/cdsp mbn, ASUSTeK subtree) | ADSP/CDSP co‑processor images. |
| `/lib/firmware/regulatory.db(.p7s)` | cfg80211 regulatory database (needed for the regdomain to apply). |

### Wi‑Fi regdomain tweak (the "early wifi tweak")
`/etc/modprobe.d/wifi-regdom.conf` and `/etc/modprobe.d/cfg80211-regdom.conf` both contain:

```
options cfg80211 ieee80211_regdom=US
```

Rationale: dmesg shows `ath12k … Timeout while waiting for regulatory update` — the card's
regulatory handshake times out. Forcing a static regdomain (US) lets the interface come up and
associate anyway. **Change `US` to your country code if not in the US.**

---

## 2. Audio userspace (a16-tweaks.tar.gz)

The tplg makes the card *exist*; these make it *play* correctly.

### 2a. ALSA UCM2 profile — `/usr/share/alsa/ucm2/Qualcomm/glymur/`
Only `HiFi.conf` remains in the repo; the packages install it as
`/usr/share/alsa/ucm2/Qualcomm/zenbook-a16/HiFi.conf` with their own `conf.d/glymur/` entry.
The original `glymur.conf`, `GLYMUR-A16.conf`, `SpeakerFeBe.conf` and `MicFeBe.conf` aliases
were deleted on 2026-11-30.

### 2b. WirePlumber — `/etc/wireplumber/wireplumber.conf.d/51-glymur-ucm.conf`
Forces the platform-sound sink to **4 channels [FL FR RL RR] with upmix** (method `psd`).
The A16 chassis is a 4.0 layout — tweeters are FL/FR, **woofers are RL/RR**. Plain stereo only
drives the tweeters (tinny, no bass); the 4‑ch upmix fires the woofers. Also disables ACP and
suspend timeout so the route survives idle.

### 2c. Route script — `/usr/local/bin/glymur-audio-route.sh` + `glymur-audio-route.service`
Oneshot at boot. Waits for the `GLYMUR` card, then sets the AudioReach FE→BE mixer path,
both WSA + WSA2 macros (RX0 woofer digital vol 81, RX1 tweeter 77, comps on), all four
WSA8845 amps (COMP/BOOST/DAC/PBR on, PA Volume 6 = max), and the VA DMIC capture path.
This is the difference between "card present" and "sound comes out."

### 2d. Saved mixer state — `/var/lib/alsa/asound.state` *(RETIRED 2026-12-09)*
Retired and removed from `tweaks/` (stale July `MultiMedia2` mixer state; UCM now handles
`MultiMedia1` routing cleanly). Also removed the unused `wsa-mix-boost.service` unit.

### 2e. `/etc/modprobe.d/lpass-cap.conf.off` (DISABLED — reference only)
Blacklists the LPASS macros. Kept as `.off` (inactive) from earlier debugging; do **not**
enable unless intentionally disabling on‑SoC audio.

---

## 3. ⛔ Keyboard backlight hidraw hack — RETIRED 2026-07-31. Do not reinstall.

Superseded by the kernel LED. `hid-asus` now registers a real
`/sys/class/leds/asus::kbd_backlight` (4 levels) — see
`patches/glymur-hid-asus-a16-7.2.patch` and `docs/keyboard-and-brightness-status.md`.

**Why it had to go, not just become redundant:** the sleep hook re-ran the script after
*every* resume and forced a fixed level over raw HID, while `asus_resume()` in hid-asus
restores the LED's own state on the same wake. Two writers, no defined order, and the sysfs
LED value ends up disagreeing with the hardware. Leaving it installed would have produced
exactly the kind of "why is the backlight wrong after suspend" ghost this project keeps
chasing.

Disabled and moved aside on the machine (`*.retired-2026-07-31`); files kept in
[`tweaks/retired/`](tweaks/retired/).

What it used to be, for the record:

- `/usr/local/bin/asus-kbd-init.py` — found the ASUS keyboard hidraw (VID:PID `0B05:4B42`),
  sent the `ASUS Tech.Inc.` init handshake + a backlight FEATURE report to stop the default
  breathing animation and set a steady level. Keys always worked; this was backlight only.
- `asus-kbd-init.service` — ran it once at boot.
- `/usr/lib/systemd/system-sleep/asus-kbd-init` — re-ran it after resume.

---

## 4. Battery / charging autoload (a16-tweaks.tar.gz)

`/etc/modules-load.d/battery-baseline.conf`:
```
soccp_glink
ps883x
```
- `soccp_glink` — custom out‑of‑tree‑origin module (now in‑tree in the clean kernel): brings up
  the SOCCP GLINK edge → `pmic_glink` → `qcom-battmgr`, which is what surfaces battery %.
- `ps883x` — Parade ps8830 USB‑C retimer (USB‑PD charging).

Both modules ship in the image (`/lib/modules/7.1.0-glymur-clean+`); this file just autoloads them.

---

## 5. NetworkManager *(RETIRED 2026-12-09)*
`/etc/NetworkManager/conf.d/default-wifi-powersave-on.conf` (`wifi.powersave = 3`) was unused
by the installers and removed from `tweaks/`.

---

## Known-not-working (unchanged by these tweaks)

⚠️ This list was written 2026-07-18 and several entries are now **retired**. Corrected
2026-07-31; where this disagrees with `docs/hardware-status.md`, that file wins.

- **Thermal `cooling-maps`** — the DT zones had only a `critical` trip (~115 °C). A passive
  trip at 95 °C plus cooling-maps on all 41 cpu/cpullc zones is **staged but not yet
  boot-tested** (`glymur-a16-merged-gpu-coolmaps.dtb`, GRUB entry "Thermal cooling-maps
  test"). Until it passes, the CPU is backstopped only by the critical trips and the
  EC-autonomous fan.
- ~~**CPU freq scaling**~~ — **works** since 2026-07-31; the old note here about "SCMI
  regular messaging" was describing a machine where `scmi-cpufreq` probed `-110` and there
  were no policies at all. Fixed by one DT property, `arm,no-completion-irq`.
- ~~**UCSI/PD PPM**~~ — **fixed 2026-07-29** by deleting one DT property. `typec/port0` and
  `port1` are present and DP alt-mode negotiates on both. Charger detection works over
  USB-C PD (read `qcom-battmgr-usb`, **not** `qcom-battmgr-ac`, which is a Mains rail this
  laptop does not have).
- ~~**GPU/display — software rendering**~~ — **wrong since 2026-07-29.** Native eDP at
  2880x1800@120 over the real DPU, and the Adreno X2 renders under Mesa turnip.
- **Camera** — no sensor driver or CCI/CSI wiring; there is no `/dev/video*` at all.
- **Headphone jack, DP audio** — need codec/DRM work.

## How to re-capture (if the install changes)
Re-run the pull from a working A16 (`ssh <user>@<your-A16>`): tar `/lib/firmware/{ath12k,qcom/glymur}`
+ regdb into `a16-fw.tar.gz`, and the files in sections 2–5 into `a16-tweaks.tar.gz`, drop both in
`~/glymur-build/`, and `iso/build-all.sh` picks them up automatically via `addfw()`.

## 6. ⛔ Thermal guard — REMOVED 2026-07-31. Do not reinstall.
`/usr/local/bin/glymur-thermal-guard.sh` + `glymur-thermal-guard.service` are **gone** from
the machine. Both files, and the full rationale, are kept in
[`tweaks/retired/`](tweaks/retired/).

**What it was:** a userspace daemon polling the hottest of all 102 thermal zones every 2 s and
stepping `scaling_max_freq` down in tiers (perf 2.8 → 2.0 → 1.1 GHz, eff 2.2 → 1.5 → 0.9 GHz)
past ~86/94 C, releasing below ~76 C. Written when the DT thermal zones exposed only a
`critical` trip (~115 C hard shutdown), there were no `cooling-maps`, and the fan was not
controllable from Linux.

**⚠️ CORRECTION — this section used to claim it was validated.** It said: *"Validated: full
18-core load held ~70 C steady (93 C peak) with no shutdown; without it the machine crashed
every ~10-20 min."* **That attribution is wrong, and provably so.**

The guard wrote to `/sys/devices/system/cpu/cpufreq/policy*/scaling_max_freq`, which **did not
exist** for its entire life, because `scmi-cpufreq` was failing to probe with `-110` and there
were no cpufreq policies. It could not clamp anything. Measured 2026-07-31 against a
**persistent journal covering 62 retained boots**: 33,048 log lines from the unit, every one of
them `/bin/sh: ... No such file or directory` followed by `Failed with result 'exit-code'`, and
**zero** level-change events in its entire recorded history. It never throttled once.

So whatever stopped the thermal shutdowns, it was not this. The plausible candidates are the
EC/BIOS-autonomous fan (which does spin up without Linux) and the many DT and kernel changes
over the same period — but the honest position is that **the cause is unknown and was never
isolated.** This is the third time on this project that one of our own workarounds was credited
with a fix it could not have produced; see also `modprobe.blacklist=gpucc_glymur` and
`efi=noruntime`.

**Why it was removed rather than kept:** the `arm,no-completion-irq` fix on 2026-07-31 brought
cpufreq up, so `scaling_max_freq` finally existed and the guard became genuinely capable of
throttling for the first time — with a crude trigger (max over every sensor on the SoC) that
would now compete with the real governor (`schedutil`). Rather than let an unevaluated bandaid
start acting, it was retired.

**The real fix, now unblocked:** DT `cooling-maps` binding the `cpufreq-cooling` devices —
which the kernel creates by itself as of the cpufreq fix — to *passive* trips, plus wiring the
fan as an active cooling device. See `docs/power-and-thermal.md` and `docs/ROADMAP.md`.

---

## 7. ADSP firmware in the initramfs (audio at boot) — `tweaks/etc/dracut.conf.d/`

`/etc/dracut.conf.d/99-glymur-adsp.conf`

**Why:** `qcom_q6v5_pas` ships in the initramfs and probes at ~t+1.5s, but the ADSP
firmware lives on the root filesystem, which is not mounted until ~t+2.5s.
`request_firmware()` fails `-2` and **remoteproc never retries**, so the ADSP stays
`offline` for the whole session. Because the `q6prmcc` clock provider lives *inside* the
ADSP, the lpass-lpi pinctrl never gets its `core` clock and the entire audio stack (2×
soundwire, 3× codec, the sound card) is stuck in deferred probe. Six failures, one cause.

`install_items+=` ships the firmware inside the initramfs so it is present when the
driver asks. Costs ~9 MB (49 MB → 58 MB).

**Do not "fix" this with `omit_drivers+=" qcom_q6v5_pas "`.** That also gets the ADSP up,
but delays it to t+5.3s and card registration to t+11.4s — ~0.8s before PipeWire starts.
PipeWire then hits `EINVAL` opening `hw:0,0`/`0,1`/`0,2`, WirePlumber does not retry, and
the **speakers are missing at boot while the microphone works** (`hw:0,3` opens fine).
Full analysis: `docs/audio-adsp-boot-ordering.md`.

30-second triage if audio is dead:

```sh
cat /sys/class/remoteproc/remoteproc0/state    # 'offline' + firmware present == this bug
```

### 7b. `glymur-audio-wait` — PROVISIONAL canary, not a permanent fix

`tweaks/usr/lib/systemd/user/glymur-audio-wait.service` + `tweaks/usr/local/bin/glymur-audio-wait`

Waits for the ALSA sink after WirePlumber starts and restarts WirePlumber if it never
appears. Written to paper over the `omit_drivers` regression above. With the
firmware-in-initramfs fix it should be **unnecessary** — it is kept only as a canary:

```sh
journalctl --user -b -u glymur-audio-wait
#   "sink present (attempt 1)"        -> real fix works; DELETE this unit
#   "restarting wireplumber (try N)"  -> race still happening; investigate
```

## 8. Suspend mode forced to s2idle — `tweaks/etc/tmpfiles.d/`

`/etc/tmpfiles.d/glymur-s2idle.conf` → `w /sys/power/mem_sleep - - - - s2idle`

**Why:** this kernel advertises `deep`, but only `s2idle` is validated on this platform. Note
`cat /sys/power/mem_sleep` shows `[s2idle] deep` — **the brackets mark the active mode**, so that
output means s2idle is selected, not deep.

⚠️ Selecting s2idle alone is insufficient. The November 11–12 attended trials used
the PCI noirq workaround, Wi-Fi removal/rescan and dock-specific USB settings;
see [the tested procedure and limits](docs/hardware.md#attended-s2idle-workaround-november-1112-2026).
The optional `a16-wifi-pci` hook was retired once native ath12k resume worked
(`pkg14`) and deleted on 2026-11-30; it remains in Git history.

⚠️ **Crash evidence is not collectable on this box — but not for the reason stated here
before.** This used to blame mandatory `efi=noruntime`. Corrected 2026-07-30: the flag was
retired, and efivars are unreachable on this firmware with *or* without it. EFI runtime
services do come up; this INSYDE firmware simply reports the **variable** subset as
unsupported (`GetVariable` → `EFI_UNSUPPORTED`, `0x8000000000000003`), so


⚠️ **Correction (2026-07-30, later the same day):** do not treat "this firmware does not support EFI variable services" as settled. Two archived `efi_pstore` crash dumps prove variable services **worked** on this same machine and firmware under 7.1 kernels. The `EFI_UNSUPPORTED` result above is real but is specific to our 7.2-rc3 build, and the cause is **unresolved**. See [`docs/hardware.md`](docs/hardware.md). *(Update 2026-12-02: on 7.3.6 `pkg15`, efivarfs **reads** work via `qcom_qseecom` `uefisecapp`, while runtime **writes** fail with `-EIO` / `EFI_DEVICE_ERROR`.)*
`fsopen("efivarfs")` fails `EOPNOTSUPP` and efivars-backed pstore was never there to be
disabled. `/sys/fs/pstore` is empty after every
panic regardless. Debugging suspend further needs `/sys/power/pm_test` stage bisection
(`CONFIG_PM_DEBUG=y`, available) or a ramoops region added to the DTB. Also worth checking
whether `CONFIG_EFIVAR_FS` is enabled at all.

## 9. RTC epoch offset — `tweaks/usr/local/bin/glymur-rtc-{save,restore}`

The glymur PMIC RTC (`pmk8850`, `rtc-pm8xxx`) is a **free-running counter, not a wall
clock**. Real time is `counter + offset`, and the firmware keeps that offset in a UEFI
variable — which is exactly what upstream's `qcom,uefi-rtc-info` property tells the driver
to go read.

We cannot read it, and the reason is specific: EFI runtime services themselves **do** come up (`Remapping and enabling EFI services.`
at boot). What this INSYDE firmware does not support is the **variable** subset:
`GetVariable` returns `EFI_UNSUPPORTED` (status `0x8000000000000003`, logged as
`integrity: Couldn't get size: 0x8000000000000003` / `MODSIGN: Couldn't get UEFI db list`).
So `efivar_is_available()` is false and `fsopen("efivarfs")` fails `EOPNOTSUPP`. Not a
kernel config gap: `CONFIG_EFIVAR_FS=y` and efivarfs is registered in `/proc/filesystems`.

**This holds with or without `efi=noruntime`** — verified 2026-07-30 by booting a variant
with the property restored and the flag dropped. With the
property set the driver returns `-EPROBE_DEFER` forever, so our device tree deletes it. The
RTC then binds, but starts at ~1970.

The local fallback stores an offset derived from NTP-synchronized time. The offset
remains usable while the PM8xxx counter continues across boots:

```
counter C = 4941867   now N = 1785382601   offset = N - C = 1780440734
```

Both scripts select the `rtc-pm8xxx` device by name, since GLINK can occupy `rtc0`.
They skip the operation if the PM8xxx counter is unavailable.

- **`glymur-rtc-save`** → writes the offset to `/var/lib/glymur/rtc-offset` only when
  systemd's `NTPSynchronized` property returns `b true` through `busctl`. Query failures
  leave the saved offset untouched. The timer (`OnBootSec=3min`, `OnUnitActiveSec=1h`)
  captures the offset after NTP synchronization and recalibrates after a counter reset.
- **`glymur-rtc-restore`** → early oneshot (`DefaultDependencies=no`, `After=local-fs.target`,
  `Before=sysinit.target`) that sets the clock to `counter + offset`. It **only ever moves the
  clock forward** and leaves the clock alone when it is already at or ahead of the
  saved-counter estimate:
  `clock already at/ahead of RTC estimate -- leaving it alone`.

**Power-loss limit:** if the RTC counter resets, the saved offset can restore stale
time until NTP synchronizes and the save timer recalibrates it. Warm-boot restoration
before NTP was verified on the A16; retention after complete battery depletion and
long-term drift remain unvalidated.

Install:
```
sudo install -m 0755 tweaks/usr/local/bin/glymur-rtc-{save,restore} /usr/local/bin/
sudo install -m 0644 tweaks/etc/systemd/system/glymur-rtc-{restore.service,save.service,save.timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo /usr/local/bin/glymur-rtc-save          # seed it while NTP is synced
sudo systemctl enable --now glymur-rtc-save.timer
sudo systemctl enable glymur-rtc-restore.service
```

⚠️ **This does not give you a scheduled wake alarm.** `qcom,no-alarm` is upstream's and stays, so
the PM8xxx RTC has no `wakealarm` file. Hibernate remains masked because it is untested,
not because an RTC wake alarm is required. The RTC also remains **read-only** — `hwclock --systohc` fails with `ENODEV`, and `rtcsync` in
`/etc/chrony.conf` will silently never succeed.

Without this tweak the machine still recovers: chronyd is configured `makestep 1.0 3`, so it
*steps* the ~1970 offset rather than slewing it. But there is a window early in boot where the
clock reads 1970 and TLS validation would fail, which is what this closes.

---

## 10. Camera `libcamera` `simple` IPA black levels — `tweaks/etc/libcamera/ipa/simple/{ov02c10,hm1092}.yaml`

Neither `ov02c10` nor `hm1092` implements `V4L2_CID_BLACK_LEVEL` or has a tuning entry in
upstream `libcamera`'s `src/ipa/simple/data/`, so `libcamera`'s software ISP falls back to
`uncalibrated.yaml` (`blackLevel` unset → `0`), mapping the sensors' 10-bit optical black
pedestals (`64` on OV02C10, `32` on HM1092) into lifted gray shadows (`~38/255` in dark-room
RGB output) and causing AGC to underexpose highlights.

`libcamera` searches `/etc/libcamera/ipa` before `/usr/share/libcamera/ipa`. `install-hooks.sh`
stages both tuning files under `/usr/share/zenbook-a16/libcamera/ipa/simple/`, and
`activate-hardware.sh` links them into `/etc/libcamera/ipa/simple/` only when the DT
`compatible` string matches `asus,zenbook-a16-ux3607oa`:

- `ov02c10.yaml` — `BlackLevel: { blackLevel: 4096 }` (`64 << 6`), `Awb`, `Adjust`, `Agc`.
- `hm1092.yaml` — `BlackLevel: { blackLevel: 2048 }` (`32 << 6`), `Adjust`, `Agc` (monochrome NIR; no `Awb`).

`99-glymur-leds.rules` (staged into `/usr/share/zenbook-a16/` and linked into `/etc/udev/rules.d/`
on UX3607OA) also ensures `/sys/class/leds/ir:flash*/brightness` starts at `0` with `video` group
write access for unprivileged lock-screen face authentication, and initializes `ov02c10`
`digital_gain=1408` (`~1.38x`) on subdev probe for low-light RGB headroom under `IPASoft`.
