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

Fedora's `atheros-firmware` / `linux-firmware` `board-2.bin` has no A16 board data ([#13](https://github.com/FixItFoundry/zenbook-a16-linux/issues/13)),
and the check below rejects it unless a `board.bin` is present (ath12k's fallback). Add the A16 entry from the ASUS
package (for example with [asus-zenbook-a16-wifi-firmware-patch](https://github.com/misyltoad/asus-zenbook-a16-wifi-firmware-patch))
and leave the resulting `board-2.bin` **uncompressed** under `/lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin`.

### Update-proof `/lib/firmware/updates/` overrides

Linux's `firmware_loader` searches compression suffixes as the outer loop (uncompressed, then `.zst`, then `.xz`) and
`/lib/firmware/updates/` before `/lib/firmware/` within each pass. Placing A16 board overrides **uncompressed** under
`/lib/firmware/updates/` ensures they win across Fedora (`.xz`), Ubuntu/Debian (`.zst` or raw), and future kernel
updates while leaving RPM/DEB-owned files under `/lib/firmware/` untouched:

- `/lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin` (or `board.bin` fallback)
- `/lib/firmware/updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin`

Do **not** compress overrides in `/lib/firmware/updates/` as `.xz` or `.zst`, because an uncompressed or `.zst` distro
file under `/lib/firmware/` will shadow a `.xz` file in `updates/`. Stock upstream files (`firmware-2.bin`, `qca/orn*`,
`qcom/gen80100_*`) stay in `/lib/firmware/` so distro updates continue to apply normally.

### Recovering Wi-Fi after an `atheros-firmware` / `linux-firmware` update

If a package upgrade overwrote `/lib/firmware/ath12k/QCC2072/hw1.0/board-2.bin.xz` and `dmesg` shows
`ath12k_wifi7_pci ... qmi failed to load board data file:-2`:

1. **Offline from the A16 live USB bundle** (`--install-updates` takes a firmware directory root, not a bare `.bin` file):

   ```sh
   sudo /usr/lib/zenbook-a16/check-firmware --install-updates /path/to/bundle/firmware
   ```

2. **Or from a patched uncompressed `board-2.bin`** (built with `asus-zenbook-a16-wifi-firmware-patch` — skip any `xz` step):

   ```sh
   sudo mkdir -p /lib/firmware/updates/ath12k/QCC2072/hw1.0
   sudo install -m 644 board-2.bin /lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin
   sudo rm -f /lib/firmware/updates/ath12k/QCC2072/hw1.0/board-2.bin.{xz,zst}
   ```

3. **Verify and reload Wi-Fi** (or reboot if PCI/MHI needs a clean reset):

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
