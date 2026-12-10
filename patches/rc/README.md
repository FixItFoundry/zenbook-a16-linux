# RC / Upstream Development Patch Stack (`patches/rc`)

Apply the 140 patches in [series](series), in order, to Linux `next-20261127`
(`e5aad2bdbbee783611d32599f89cea3f12f9593d`, built on mainline `v7.4-rc4`
`b6a9fa34ce4187cb69d3c588a4bbffc31ce5db8f`). They reproduce source tree
`c1ebe3e8887da8362b09c8ca21c783e52db0206f` and reverse cleanly back to base tree
`960d008d5e3359e5e829cedbcf10f9c07e3d3341`. Use the matching
[config, verifier, and build helper](../../kernel/rc/README.md).

## Disposition vs. the Linux 7.3.6 Stable Queue (`patches/stable`)

[port-map.json](port-map.json) records the disposition of all 181 patches in
[`patches/stable`](../stable/README.md) plus the rc-only patches:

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
