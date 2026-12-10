# Linux 7.4 RC (`next-20261127`) Development Track (`kernel/rc`)

Upstream development and LKML validation track for the **ASUS Zenbook A16 (`UX3607OA` / `glymur`)**, carried on **Linux `v7.4-rc4`'s `linux-next` tag `next-20261127`** (`e5aad2bdbbee783611d32599f89cea3f12f9593d`). It has the same shape as [`kernel/stable`](../stable/README.md): every stable patch is either carried here or recorded as merged upstream.

| Identity | Value |
|---|---|
| Upstream `linux-next` base | `next-20261127`, commit `e5aad2bdbbee783611d32599f89cea3f12f9593d` |
| Underlying mainline RC | `v7.4-rc4`, commit `b6a9fa34ce4187cb69d3c588a4bbffc31ce5db8f` |
| Ordered residual queue | [140 patches](../../patches/rc/README.md) ([`port-map.json`](../../patches/rc/port-map.json)) |
| Patched source tree | `c1ebe3e8887da8362b09c8ca21c783e52db0206f` |
| Recorded release | `7.4.0-rc4-next-20261127-zenbook-a16+` |
| Prior release | `7.4.0-rc1-next-20261103-zenbook-a16+` (`ae9780ba94c7`, package revision 6) |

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
JOBS=4 PACKAGE_REVISION=1 \
  ./kernel/rc/build.sh /path/to/linux-git /path/to/rc-output

# Ubuntu/Debian packages instead:
JOBS=4 PACKAGE_REVISION=1 BUILD_RPM=0 BUILD_DEB=1 \
  ./kernel/rc/build.sh /path/to/linux-git /path/to/rc-deb-output
```

The retired `v7.3-rc5` layered RC recipe is archived under [`../../archive/kernel/rc5-20261031/`](../../archive/kernel/rc5-20261031/README.md). Earlier rc revisions are described in the [changelog](../../CHANGELOG.md).
