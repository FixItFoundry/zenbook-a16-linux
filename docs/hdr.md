# HDR on the built-in OLED (experimental)

HDR is experimental and off unless you turn it on. KWin and Hyprland both need workarounds, and picture quality has not been checked on `pkg20`.

Status, 2026-12-22: the two kernel patches are in `stable` `pkg20` (`0332`–`0333`) and `rc`
`pkg6` (`0213`–`0214`), from **Cyprien Singez**'s #32. HDR has been run on the A16's panel with their local
`7.3.9` build and KDE Plasma (KWin 6.8.4), using the KWin workaround [below](#kde-plasma).
On `pkg20` and `rc pkg6` we switched HDR on and off from Hyprland 0.57.2: the panel got the right
signalling both ways. We have not judged the picture.

Tested: switching HDR on for `eDP-1`, the signalling (BT.2020 RGB in the VSC SDP, PQ
metadata in the infoframe SDP), turning the screen off for 30 s and on again while in HDR
(the same SDPs were sent again), and SDR across two screen-off rounds. Not tested:
changing the metadata of a running stream (`0333`), colour accuracy, and an external HDR
monitor.

The patches come from [`rafi67000/zenbook-a16-dkms`](https://github.com/rafi67000/zenbook-a16-dkms)
(`zenbook-a16-msm` `0012` and `0013`). There, on Ubuntu's `linux-qcom-x1e` 7.3 kernel,
they drive the panel in HDR end to end through GNOME. See its
[HDR write-up](https://github.com/rafi67000/zenbook-a16-dkms/blob/633749e6792075a08bbd89026c952df781ebe179/docs/hdr.md).

## What the kernel adds

Upstream `msm` cannot send HDR to a DP or eDP sink. Compositors offer HDR only on
connectors that have the `Colorspace` and `HDR_OUTPUT_METADATA` properties, and the
DP controller must also send two packets:

- the colorimetry, in a VSC SDP;
- the HDR static metadata, in an infoframe SDP.

The patches add both properties and both packets:

| Patch | What it does |
|---|---|
| `stable` `0332`, `rc` `0213` | Attaches `Colorspace` (BT.2020 RGB, DCI-P3 RGB, opRGB) and `HDR_OUTPUT_METADATA` to every DP and eDP connector. Sends the colorimetry in a revision 5 VSC SDP (`GENERIC0`), and the CTA-861-G static metadata as an infoframe SDP in `GENERIC2`, at the offset Qualcomm's own driver uses. The DPU's peripheral flush latches both. Entering or leaving HDR, or changing the colorimetry, forces a modeset, as on `amdgpu`. |
| `stable` `0333`, `rc` `0214` | Writes new metadata for a running HDR stream with the next frame, without a modeset. On eDP a modeset turns the panel off and on. |

Without a compositor asking for HDR, nothing changes except that the two properties
now exist. The SDR path keeps its packets, flushes and PSR behaviour.

Both are `LOCAL` carries. Xilin Wu's
"[drm/msm/dp: Add static HDR support for DP and eDP](https://patchwork.kernel.org/series/1182019/)"
series (v2, 20 patches) is the upstream route. Drop these two when it lands, or
switch to it once it applies cleanly against this repository's own `msm/dp` changes
(`0158`, `0241`, `0259`–`0262`).

## Limits

- **8 bits per colour, not 10.** The panel's link trains at HBR2 (5.4 Gbps).
  2880×1800 at its 709.632 MHz pixel clock needs 21.3 Gbps at 10 bpc, which HBR2
  cannot carry. Both panel modes share that pixel clock, so 60 Hz does not help
  (see the 10 bpc note in the [changelog](../CHANGELOG.md)). The stream stays at
  8 bpc in HDR, as in `zenbook-a16-dkms`, so smooth gradients may band. 10 bpc
  would need DSC on eDP. Radxa's kernel has a DSC series for `msm/dp`, but this
  repository does not carry it.
- **PSR.** The hardware PSR VSC packet is not sent next to a colorimetry VSC packet.
  PSR is off unless `msm.psr_enabled` is set.
- **External monitors.** USB-C DisplayPort and the HDMI port (through the PS185HDM
  bridge) get the same properties and packets. Neither has been tried with an HDR
  monitor.
- **MST (`rc` only).** On `rc`, only the SST connector gets the properties. MST
  streams keep the default colorimetry.

## KDE Plasma

KWin needs both properties on the connector and an EDID that says the panel does HDR.
The panel (Samsung ATNA60HR07-0) declares PQ and BT.2020 only inside its DisplayID
extension, in an embedded CTA-861 block. `libdisplay-info` before 0.4.0, which KWin
uses, reads them only from a top-level CTA-861 extension. With an older
`libdisplay-info`, KWin does not offer HDR on this panel
([KDE bug 499673](https://bugs.kde.org/show_bug.cgi?id=499673) is the same problem on
other OLED laptops).

1. Boot a kernel built from this queue and confirm the properties exist:

   ```sh
   # drm_info lists every connector property; install it if it's missing
   sudo drm_info | grep -A2 -E '"(Colorspace|HDR_OUTPUT_METADATA)"'
   ```

2. Check what KWin sees:

   ```sh
   kscreen-doctor -o
   ```

   If `eDP-1` is listed as HDR capable, turn it on in **System Settings → Display &
   Monitor**, or run:

   ```sh
   kscreen-doctor output.eDP-1.hdr.enable output.eDP-1.wcg.enable
   ```

3. If KWin does not list HDR, update `libdisplay-info` to 0.4.0 or later if the
   distribution has it. If it doesn't, two workarounds are known; this repository
   ships neither:
   - `KWIN_FORCE_ASSUME_HDR_SUPPORT=1` in `/etc/environment`, or for one user in
     `~/.config/environment.d/kwin-hdr.conf`, then log in again. This community
     workaround makes KWin offer HDR regardless of the EDID, also on monitors that
     cannot do it, so leave HDR off there. KWin then does not know the panel's
     luminance. Its EDID says 1107 nits peak and 497 nits for a full white screen, so
     set the peak brightness to 1100 nits in the display settings, and keep the SDR
     brightness well below that (250 nits leaves 4.4 times headroom).
   - The EDID override in `zenbook-a16-dkms` (`tools/hdr-edid`). It copies the panel's
     own HDR blocks into a top-level CTA-861 extension and loads the result with
     `drm.edid_firmware`.

`libdisplay-info` 0.4.0 cannot simply replace 0.3.0: its soname is `libdisplay-info.so.4`,
and KWin 6.8.4 on Fedora 45 needs `.so.3`. Eight upstream commits (`0dee020`, `788c056`,
`d535192`, `34b3635`, `4713505`, `7324cca`, `73ab82d`, `73ec53d`) apply cleanly to the
0.3.0 tag, only add to its public interface, and make it read PQ, BT.2020 and the
luminance from this panel's EDID. That was checked with the library alone, not with KWin.

KWin tone maps HDR content to the display's peak. GNOME's Mutter does not: in HDR it
sends content up to 10 000 cd/m² and the panel clips it. `zenbook-a16-dkms` carries
Mutter patches for that; this repository does not.

## Hyprland

Hyprland 0.57.2 does not treat the panel as HDR-capable on its own; the `eDP-1` monitor rule needs
`supports_hdr = 1` and `supports_wide_color = 1` along with `cm = "hdr"`.

On 0.57.2, do not leave HDR by removing those settings and reloading. Hyprland then draws SDR but keeps sending PQ
metadata, so the panel is far too bright with wrong colours, and turning the screen off and on does not
help. Set `cm = "srgb"` first with both `supports_*` settings still at `1`, then remove them. If
the screen is already wrong, set `cm = "hdr"` once more and then `cm = "srgb"`. Hyprland commit
`09a0fad89485` (November 30, not in a release yet) should fix this; we have not tested it. `EOTF`, the third byte
after the `|` in `hdr_sdp_bytes` below, should be `00` in SDR and `02` in HDR.

## Checking the signalling

```sh
# One line per change of the SDPs, with the register values:
sudo journalctl -k -b | grep 'SDPs:'

# Colorimetry, HDR SDP bytes and the SDP registers as last programmed:
sudo cat /sys/kernel/debug/dri/*/eDP-1/dp_color
```

Switching HDR on in KWin logged this for the panel (bytes shortened). `MISC 00004021` has
MISC1 bit 6 set, which points the sink to the VSC SDP, and says 8 bpc:

```text
msm-dp-display af6c000.displayport-controller: SDPs: vsc on colorimetry 6, hdr on; SDP_CFG 001a0006 CFG2 1b910004 MISC 00004021 GENERIC2 00 00 87 2d 1d a6 4c 6e 01 1a 02 ...
```

In HDR, `dp_color` should show `colorimetry: 6` (BT.2020 RGB), `vsc_sdp: on`
and `hdr_sdp: on`, with the infoframe bytes starting `00 87 1d 4c`. Expect
`bpc: 8` (see [Limits](#limits)).

## Credits

The kernel patches are from `rafi67000/zenbook-a16-dkms` (GPL-2.0), committed
there as `zenbook-a16-dkms` without a `Signed-off-by:`. Our changes are
limited to adapting them to the `stable` and `rc` queues, as recorded in each patch.
