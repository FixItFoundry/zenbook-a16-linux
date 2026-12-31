# RC / Upstream Development Patch Stack (`patches/rc`)

Apply the 250 patches in [series](series), in order, to Linux `next-20261211`
(`b9e6e52465c9671bf006314041a9f8fd5277f9b1`, built on mainline `v7.4-rc6`). They reproduce source tree
`82859e5b4193b8faf32738a3cfa625ca9ac0cc32` and reverse cleanly back to base tree
`d71d6950a4e02ebfdb5edc1216d3c701b10932ef`. Use the matching
[config, verifier, and build helper](../../kernel/rc/README.md).

## Disposition vs. the Stable Queue (`patches/stable`)

[port-map.json](port-map.json) records how each rc patch relates to
[`patches/stable`](../stable/README.md). The table below is from the November 28 port onto `next-20261127`; the `pkg17` (`0150`–`0176`), `pkg18` (`0177`–`0192`, retiring `0067`), `pkg19` (`0193`–`0212`, retiring `0026`) additions mirror the matching stable patches plus `rc`-only `0182` (PDC extended SPI lid fix), `0192` (`qmp_combo` `pipe_clk` suspend-WARN fix) and `0203`–`0205` (SDCA/`wcd9378` jack fixes `next-20261211` needs for the headset), `pkg20` (`0213`–`0220`) `pkg21` (`0221`–`0229`) and `pkg22` (`0230`–`0235`, `0237`–`0243`, plus `rc`-only `0236` for a display connected at power-on) and `pkg23` (`0244`–`0291`, plus `rc`-only `0283` for a headset plugged in at boot; retires `0047`, `0048`, `0159`, `0216` and `0236`), and are listed in [`CHANGELOG.md`](../../CHANGELOG.md):

| Category | Count | Summary |
|---|---:|---|
| `ported` | 105 | Applied from `patches/stable/` onto `next-20261127` without changes (including GMU v2, QCE v13, `glymur-phy-v3` v7 `0139`–`0148`, `schedutil` boost v3, Iris UBSAN v2, SoundWire clock-stop wait v3, MHI `oem_pk_hash` guard, and DPCD `link_info` reset). |
| `adapted` | 33 | Reworked for `next-20261127` context and API changes; each commit message notes what changed. |
| `dropped_merged` | 43 | Already in `next-20261127`, or superseded there by a reworked upstream version. |
| `added_rc_only` | 2 | `0132` (Adreno X2-85 CLX revert) and `0133` (drop `localversion-next`). |

Stable `0156` (`hm1092` `.set_fmt`) is carried with a `client_info` wrapper even
though next's core has the `48d8b2418f55` fallback.

## Replay Without Modifying a Checkout

```sh
python3 kernel/rc/replay.py /path/to/linux.git
python3 scripts/ci.py --replay-only --track rc --linux-git /path/to/linux.git
```

The retired `v7.3-rc5` layered stack (`base`, `qcom-glymur-bridge`, `camera-microphone`, and `glymur-usb3`) is preserved under [`../../archive/patches/rc5-20261031/`](../../archive/patches/rc5-20261031/README.md).
