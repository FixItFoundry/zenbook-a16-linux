# Firmware for the current A16 baseline

[`iso/glymur-fetch-firmware.sh`](../iso/glymur-fetch-firmware.sh) is the list of
known required firmware requests. It accepts uncompressed, `.xz` or `.zst`
files and preserves Linux firmware paths. Passing this presence check does not
establish successful firmware loading or hardware acceptance.

| Component | Required location |
|---|---|
| Wi-Fi | `ath12k/QCC2072/hw1.0/{board-2.bin,firmware-2.bin}` |
| Bluetooth | `qca/{ornbtfw11.tlv,ornnv11.bin,ornbcscal11.bin}` |
| GPU | `qcom/{gen80100_sqe.fw,gen80100_gmu.bin}` |
| Video (`iris`) | `qcom/glymur/ASUSTeK/UX3607OA/qcvss8480.mbn` (ASUS package, required for hardware decode/encode) |
| ASUS ADSP | `qcom/glymur/ASUSTeK/UX3607OA/{qcadsp8480.mbn,adsp_dtbs.elf}` |
| ASUS CDSP | `qcom/glymur/ASUSTeK/UX3607OA/{qccdsp8480.mbn,cdsp_dtbs.elf}` |
| Audio topology | `qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin`, built from [`tplg/`](tplg/README.md); the `linux-firmware` link of that name points to the reference-board (CRD) file and is rejected, as is a topology built before November 27 (old PCM layout) |

[linux-firmware 1719b915](https://kernel.googlesource.com/pub/scm/linux/kernel/git/firmware/linux-firmware/+/1719b915d60b122a97aaf0ceb3f3386eafc96c53) includes the bare A16 name below. Older distro packages may lack it ([#13](https://github.com/FixItFoundry/zenbook-a16-linux/issues/13)). Run `--check` with Python 3, xz and zstd available before adding an override. It checks the exact PCI and QMI IDs and the presence of board data. It cannot verify radio calibration.
In addition, **BIOS `UX3607OA.314`** removed SMBIOS Type 248 (`BDF_UX3407Q`), so `ath12k` no longer queries `,variant=UX3407Q` and instead looks up the bare name:
`bus=pci,vendor=17cb,device=1112,subsystem-vendor=105b,subsystem-device=e14f,qmi-chip-id=33,qmi-board-id=255`.
An older `,variant=UX3407Q`-only patched `board-2.bin` (such as the original [asus-zenbook-a16-wifi-firmware-patch](https://github.com/misyltoad/asus-zenbook-a16-wifi-firmware-patch) patch) stops matching on BIOS 314 and is rejected by `--check`.

Two options work across **BIOS ≤ 312, BIOS 314, and future BIOS revisions** (and keep upstream `regdb` from the distro `board-2.bin`):

1. **Simplest (`board.bin` fallback, no `board-2.bin` repacking needed):** install the A16 BDF (`bdwlan_qcc2072_1p0_ncm820A.elf` from the ASUS package) **uncompressed** at `/lib/firmware/updates/ath12k/QCC2072/hw1.0/board.bin`. `ath12k` falls back to `board.bin` for the BDF regardless of SMBIOS variant while still loading `regdb` (`bus=pci`) from the stock distro `board-2.bin`.
2. **Or a patched `board-2.bin` with the bare non-variant entry:** add `bus=pci,vendor=17cb,device=1112,subsystem-vendor=105b,subsystem-device=e14f,qmi-chip-id=33,qmi-board-id=255` (without `,variant=UX3407Q`; `ath12k_core_create_fallback_board_name()` automatically falls back to it on BIOS ≤ 312 too) and install the resulting `board-2.bin` **uncompressed** at `/lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin`.

### Update-proof `/lib/firmware/updates/` overrides

Linux's `firmware_loader` searches compression suffixes as the outer loop (uncompressed, then `.zst`, then `.xz`) and
`/lib/firmware/updates/` before `/lib/firmware/` within each pass. Placing A16 board overrides **uncompressed** under
`/lib/firmware/updates/` ensures they win across Fedora (`.xz`), Ubuntu/Debian (`.zst` or raw), and future kernel
updates while leaving RPM/DEB-owned files under `/lib/firmware/` untouched:

- `/lib/firmware/updates/ath12k/QCC2072/hw1.0/board.bin` (recommended fallback) or `/lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin` (with bare non-variant `105b:e14f` entry)
- `/lib/firmware/updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin`

Do **not** compress overrides in `/lib/firmware/updates/` as `.xz` or `.zst`, because an uncompressed or `.zst` distro
file under `/lib/firmware/` will shadow a `.xz` file in `updates/`. Stock upstream files (`firmware-2.bin`, `qca/orn*`,
`qcom/gen80100_*`, and distro `board-2.bin` when using the `board.bin` fallback) stay in `/lib/firmware/` so distro updates continue to apply normally.

### Recovering Wi-Fi after a BIOS 314 or `atheros-firmware` / `linux-firmware` update

If BIOS 314 dropped `variant=UX3407Q` or a package upgrade overwrote `/lib/firmware/ath12k/QCC2072/hw1.0/board-2.bin.xz` and `dmesg` shows
`ath12k_wifi7_pci ... failed to fetch board data for bus=pci,...,qmi-board-id=255`:

1. **Recommended (`board.bin` fallback, works on all BIOS versions):**

   ```sh
   sudo mkdir -p /lib/firmware/updates/ath12k/QCC2072/hw1.0
   sudo install -m 644 bdwlan_qcc2072_1p0_ncm820A.elf /lib/firmware/updates/ath12k/QCC2072/hw1.0/board.bin
   # Remove any stale BIOS-312-only board-2.bin override if present:
   sudo rm -f /lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin*
   ```

2. **Or offline from an updated A16 live USB bundle** (`--install-updates` takes a firmware directory root, not a bare `.bin` file):

   ```sh
   sudo /usr/lib/zenbook-a16/check-firmware --install-updates /path/to/bundle/firmware
   ```

3. **Or from a patched uncompressed `board-2.bin`** containing the bare `qmi-board-id=255` entry (skip any `xz` step):

   ```sh
   sudo mkdir -p /lib/firmware/updates/ath12k/QCC2072/hw1.0
   sudo install -m 644 board-2.bin /lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin
   sudo rm -f /lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin.{xz,zst}
   ```

4. **Verify and reload Wi-Fi** (or reboot if PCI/MHI needs a clean reset):

   ```sh
   sudo /usr/lib/zenbook-a16/check-firmware --check
   sudo modprobe -r ath12k_wifi7 && sudo modprobe ath12k_wifi7
   ```

If `GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin` was also overwritten before an initramfs build, restore it uncompressed
at `/lib/firmware/updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin` and rebuild the initramfs
(`sudo dracut --force --no-hostonly --kver "$(uname -r)"` on Fedora; `sudo update-initramfs -u -k "$(uname -r)"` on
Ubuntu).

The Bluetooth files come from `linux-firmware`. The current queues load them
through the pending QCC2072 series. Kernels built before the November 12 queues
asked for `qca/clnbtfw10.tlv`, the Windows name, which no Linux package ships;
they fall back to ROM firmware and do not use the `orn*` files.

Use distro/upstream `linux-firmware` where it supplies the exact files. Obtain
ASUS board-signed DSP firmware from a verified matching source, including the
[ASUS UX3607OA package](https://www.asus.com/us/supportonly/ux3607oa/helpdesk_download/)
where required. Generic reference-board DSP files are not interchangeable with
ASUS-signed files. Check the license attached to each redistributed file;
upstream availability of some firmware does not establish redistribution rights
for every file in an OEM package.

### Fetching ASUS board firmware without a Windows partition

You can download and extract the ASUS board-specific files (`board.bin`, ADSP,
CDSP, and `iris` video firmware) directly from ASUS's pinned UX3607OA Qualcomm
SoC driver archive (`SOCPackage_forWebSite_Qualcomm_Z_V1.312.4500.0_50616.exe`)
without keeping a Windows partition. The script never executes the `.exe`: it
verifies the archive size and SHA-256, unpacks only the mapped firmware files
with `7z`/`7zz` (`sudo dnf install 7zip` on Fedora; `sudo apt install 7zip` on
Ubuntu/Debian), verifies every extracted file's SHA-256 before writing anything,
and installs the Wi-Fi BDF uncompressed under `updates/ath12k/QCC2072/hw1.0/board.bin`
(archive layout and SHA-256 manifest credited to `zenbook-a16-dkms`, surfaced via
[#26](https://github.com/FixItFoundry/zenbook-a16-linux/issues/26)):

```sh
sudo iso/glymur-fetch-firmware.sh --from-asus
# Or from an already-downloaded local archive:
sudo iso/glymur-fetch-firmware.sh --from-asus /path/to/SOCPackage_forWebSite_Qualcomm_Z_V1.312.4500.0_50616.exe
# Then verify the full set (including distro linux-firmware + built audio topology):
iso/glymur-fetch-firmware.sh --check
```

Copy an existing Linux firmware tree into a staging directory, or check one:

```sh
DEST=/path/to/stage/firmware iso/glymur-fetch-firmware.sh --from-linux /path/to/source
DEST=/path/to/stage/firmware iso/glymur-fetch-firmware.sh --check
```

The check intentionally fails until every known required file is present. It
never renames Windows driver binaries to guessed Linux names. The A16 topology
candidate is built by [`tplg/build-glymur-a16-tplg.sh`](tplg/build-glymur-a16-tplg.sh)
from pinned sources and verified before installation under the model-specific
name. A generic CRD topology is not a tested drop-in replacement.

No standalone Glymur `soccp.mbn` is required by this manifest: the current
kernel attaches to the firmware-loaded SoCCP. See
[`docs/current-build.md`](../docs/current-build.md) for accepted behavior and limits.
