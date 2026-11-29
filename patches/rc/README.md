# RC / Upstream Development Patch Stack (`patches/rc`)

Apply the 133 patches in [series](series), in order, to Linux `next-20261127`
(`e5aad2bdbbee783611d32599f89cea3f12f9593d`, built on mainline `v7.4-rc4`
`b6a9fa34ce4187cb69d3c588a4bbffc31ce5db8f`). They reproduce source tree
`d7d5efecc1c385c1dd09acbb51c8dee9f23a7121` and reverse cleanly back to base tree
`960d008d5e3359e5e829cedbcf10f9c07e3d3341`. Use the matching
[config, verifier, and build helper](../../kernel/rc/README.md).

## Disposition vs. the Linux 7.3.6 Stable Queue (`patches/stable`)

[port-map.json](port-map.json) records the disposition of all 172 patches in
[`patches/stable`](../stable/README.md) plus the rc-only patches:

| Category | Count | Summary |
|---|---:|---|
| `ported` | 93 | Applied from `patches/stable/` onto `next-20261127` without changes (QCE v13 as posted). |
| `adapted` | 30 | Reworked for `next-20261127` context and API changes; each commit message has a `[Ported to next-20261127: ...]` note (`0004`, `0009`, `0011`, `0016`, `0017`, `0019`, `0022`, `0026`, `0028`, `0054`, `0056`, `0059`, `0061`, `0063`, `0078`, `0089`, `0104`–`0108`, `0111`, `0151`, `0154`, `0157`, `0165`, `0178`, `0187`, `0188`, `0196` in stable numbering). |
| `dropped_merged` | 43 | Already in `next-20261127`, or superseded there by a reworked upstream version. |
| `replaced` | 6 | Stable `0207`–`0212` (GMU `sync_state` v1 RFT and fixup), replaced by v2. |
| `added_rc_only` | 10 | `0123`–`0130` (GMU `sync_state` v2), `0132` (Adreno X2-85 CLX revert), `0133` (drop `localversion-next`). |

Stable `0156` (`hm1092` `.set_fmt`) is carried with a `client_info` wrapper even
though next's core has the `48d8b2418f55` fallback.

## Replay Without Modifying a Checkout

```sh
python3 kernel/rc/replay.py /path/to/linux.git
python3 scripts/ci.py --replay-only --track rc --linux-git /path/to/linux.git
```

The retired `v7.3-rc5` layered stack (`base`, `qcom-glymur-bridge`, `camera-microphone`, and `glymur-usb3`) is preserved under [`../../archive/patches/rc5-20261031/`](../../archive/patches/rc5-20261031/README.md).
