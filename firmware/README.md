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

Fedora's `linux-firmware` `board-2.bin` has no A16 board data ([#13](https://github.com/FixItFoundry/zenbook-a16-linux/issues/13)),
and the check below rejects it unless a `board.bin` is present (ath12k's fallback). Add the A16 entry from the ASUS
package (for example with [asus-zenbook-a16-wifi-firmware-patch](https://github.com/misyltoad/asus-zenbook-a16-wifi-firmware-patch)),
then recompress with `xz --threads=1 --check=crc32 --lzma2=dict=512KiB`.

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
