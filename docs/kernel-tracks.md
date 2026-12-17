# Stable and RC Kernel Tracks

Updated 2026-12-16. With Qualcomm actively developing Snapdragon X2 (`glymur`) laptop support upstream (`qcom-next`, `laptops-kernel/topic/glymur-laptops`, and LKML) and the `stable` track now feature-complete on `v7.3.9`, this repository serves two connected roles on a weekly maintenance cadence:

1. **Packaging & Delivery Layer**: Turn validated kernel trees, board DTBs, early-DSP initramfs hooks, audio UCM2/WirePlumber routing, DMI-gated power/sleep rules, and owner-extracted firmware into safe, side-by-side installable packages (`RPM`, `DEB`, and portable bundles) for people running Linux on the **ASUS Zenbook A16 UX3607OA**.
2. **Two-Track Upstream Contributor & Testing Bridge**: Maintain the **`stable` release track** (aligned with Linux `7.3.9` and the `linux-omarchy` 7.3 series) alongside an **`rc` development track** for testing LKML series, `qcom-next` / `linux-next` snapshots, and authoring upstream fixes (`Author:` / `Tested-by:` / `Reviewed-by:`), dropping local patches as mainline absorbs them.

## Track Layout

| Track | Recipe Directory | Patch Queue | Upstream Base | Replayed Source Tree | Role |
|---|---|---|---|---|---|
| **`stable`** | [`kernel/stable/`](../kernel/stable/README.md) | [`patches/stable/`](../patches/stable/README.md) (246 patches) | `v7.3.9` (`d88db0afbbce4f1e9d73fcd16ec4ed872b6a5bc5`) | `9d32eba137fd335c5e4701cf65d004b4e4712863` | Primary release and packaging target for Fedora, Ubuntu/Debian, and `linux-omarchy` 7.3 parity (`pkg18`). |
| **`rc`** | [`kernel/rc/`](../kernel/rc/README.md) | [`patches/rc/`](../patches/rc/README.md) (159 patches) | `next-20261211` (`b9e6e52465c9671bf006314041a9f8fd5277f9b1`, `v7.4-rc6`) | `1f8a7b0ab584b06255b7404e7dfc421c90a00665` | Opt-in development, LKML patch validation, and upstream rebase staging (`7.4.0-rc6-next-20261211-zenbook-a16+`; synced with `stable` `pkg18`, `PACKAGE_REVISION=4`). |

Historical bringup recipes (`rc3-*`, `rc5-20261002`, `rc5-20261008`, `rc5-20261013`, `rc5-20261031`) and standalone diagnostic patches are archived under [`archive/`](../archive/README.md).

## Patch Lifecycle: From `rc` to `stable` to Mainline

1. **Stage & Test on `rc` / LKML**: New hardware fixes (authored locally or pulled from `lore.kernel.org/linux-arm-msm/`, `qcom-next`, or `laptops-kernel/topic/glymur-laptops`) are validated with original `From:`, `Date:`, `Signed-off-by:`, and `Link:` trailers intact.
2. **Promote to `stable` (`kernel/stable` + `patches/stable`)**: Once a patch series replays cleanly, compiles without regressions, and passes CI/hardware checks, it is cherry-picked into `patches/stable` (Linux `7.3` final). Omarchy also runs a `7.3` release kernel, so a `stable` patch usually applies there, but `linux-omarchy` is one kernel for many machines and carries a different A16 set ([comparison](omarchy-status.md)). A shared-driver patch needs a board gate or testing on other machines before it is proposed there.
3. **Retire When Merged Upstream**: During each rebase onto a newer `7.3.y` stable tag or `rc` / `linux-next` snapshot, [`patches/stable/port-map.json`](../patches/stable/port-map.json) records upstream equivalents and drops redundant local patches.

## Verification and Promotion Gates

1. **Deterministic Source Replay**:
   ```sh
   python3 scripts/ci.py --replay-only --track both --linux-git /path/to/linux.git
   ```
   Verifies every SHA256 checksum in `kernel/stable/SHA256SUMS` and `kernel/rc/SHA256SUMS`, replays all patches in a temporary Git index without modifying the checkout, and confirms reverse application back to the recorded upstream base.
2. **Hardware-Free CI & Package Contract Suite**:
   ```sh
   ./scripts/ci-vm.sh --linux-git /path/to/linux.git
   ```
   Runs all 9 unit test suites (125 tests across installer safety, Arch/Fedora/Ubuntu package staging, post-install hooks, boot verification, build resume, and diagnostics) inside a disposable Linux KVM guest.
3. **Full ARM64 Kernel, DTB & Package Build**:
   ```sh
   JOBS=4 PACKAGE_REVISION=18 ./kernel/stable/build.sh /path/to/linux.git /path/to/output
   ```
   Verifies `CONFIG_LOCALVERSION`, required Kconfig symbols (`kernel/stable/required.config`), `qcom,keep-runtime-active;` in the compiled `glymur-asus-zenbook-a16-ux3607oa.dtb`, external-module build headers, portable bundle metadata, and `aarch64` RPM/DEB packages.
4. **Hardware & Rollback Acceptance**:
   Every package revision uses a distinct `-a16pkgN+` release identity and preserves the previously booted kernel and Windows boot manager entry for rollback.
