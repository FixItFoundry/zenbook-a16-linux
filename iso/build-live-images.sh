#!/usr/bin/env bash
# Build Fedora/Ubuntu live media or a raw flashable Fedora disk image.
# Live: p1 FAT ESP + p2 ext4 GLYMURLIVE with LiveOS/squashfs.img (RAM overlay).
# Raw (fedora-raw): patches an official Fedora-*-Disk-*.aarch64.raw[.xz] image
# with the A16 kernel, firmware, tweaks, hooks and GPT root auto-grow.
# Run as root: sudo -E bash build-live-images.sh [fedora|fedora-raw|ubuntu|--all] (default: fedora)
set -Eeuo pipefail

STAGE="${STAGE:-$HOME/glymur-images}"
if [[ -z "${KREL:-}" && -f "$STAGE/usr/share/doc/linux-zenbook-a16/kernel-release" ]]; then
  KREL=$(<"$STAGE/usr/share/doc/linux-zenbook-a16/kernel-release")
fi
KREL="${KREL:-7.3.0-ZenbookA16-20261022-final1-a16pkg8+}"
OUT="${OUT:-$STAGE/out-live}"

VM="${VM:-$STAGE/vmlinuz-$KREL}"
LIVEINITRD="${LIVEINITRD:-$STAGE/initramfs-live-$KREL.img}"
DTB="${DTB:-$STAGE/$KREL.dtb}"
MODS="${MODS:-$STAGE/modules}"
FW="${FW:-$STAGE/firmware}"
SB="${SB:-$STAGE/systemd-bootaa64.efi}"
REPO="${REPO:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"

# zstd decompresses far faster than xz, which is what matters when the root is
# read live off a stick. -Xcompression-level 15 is a good size/speed tradeoff.
COMP="${COMP:--comp zstd -Xcompression-level 15}"
LABEL=GLYMURLIVE
ST="$STAGE/LIVE-STATUS.txt"

say(){ echo "[$(date '+%m-%d %H:%M:%S')] $*"; echo "[$(date '+%m-%d %H:%M:%S')] $*" >> "$ST"; }

find_fedora_raw_input(){
  local matches=()
  shopt -s nullglob
  matches=("$STAGE"/Fedora-*-Disk-*aarch64*.raw.xz "$STAGE"/Fedora-*-Disk-*aarch64*.raw)
  shopt -u nullglob
  [[ ${#matches[@]} -gt 0 ]] || return 1
  printf '%s\n' "${matches[@]}" | sort -V | tail -1
}

preflight(){
  mkdir -p "$STAGE" "$OUT"
  local bad=0 need_live=0 need_raw=0 t distro checked_hooks=" "
  for t in "${targets[@]}"; do
    case "$t" in
      fedora|ubuntu) need_live=1 ;;
      fedora-raw)    need_raw=1 ;;
    esac
    distro="$t"
    [[ "$distro" == fedora-raw ]] && distro=fedora
    if [[ "$checked_hooks" != *" $distro "* ]]; then
      bash "$REPO/packaging/zenbook-a16-hooks/install-hooks.sh" --root "$STAGE" --distro "$distro" --check || bad=1
      checked_hooks+="$distro "
    fi
  done
  if (( need_live )); then
    local support_root
    support_root=$(mktemp -d) || return 1
    bash "$REPO/packaging/zenbook-a16-hooks/install-hooks.sh" --root "$support_root" --distro fedora || bad=1
    python3 "$REPO/packaging/zenbook-a16-hooks/boot-verify.py" --validate-kernel \
      --root "$support_root" --initramfs-image "$LIVEINITRD" \
      --modules-dir "$MODS/$KREL" --kernel-release "$KREL" --kernel-image "$VM" --dtb-image "$DTB" || bad=1
    rm -rf "$support_root" || bad=1
  else
    python3 "$REPO/packaging/zenbook-a16-hooks/boot-verify.py" --validate-kernel \
      --modules-dir "$MODS/$KREL" --kernel-release "$KREL" --kernel-image "$VM" --dtb-image "$DTB" || bad=1
  fi
  [[ "$(uname -m)" == aarch64 ]] || { say "build on native aarch64 Linux"; bad=1; }
  [ -f "$VM" ]         || { say "MISSING kernel: $VM"; bad=1; }
  [ -f "$DTB" ]        || { say "MISSING dtb: $DTB"; bad=1; }
  [ -d "$MODS/$KREL" ] || { say "MISSING modules: $MODS/$KREL"; bad=1; }
  DEST="$FW" bash "$REPO/iso/glymur-fetch-firmware.sh" --check || bad=1
  if (( need_live )); then
    [ -f "$LIVEINITRD" ] || { say "MISSING live initramfs: $LIVEINITRD"; bad=1; }
    [ -f "$SB" ]         || { say "MISSING systemd-bootaa64.efi: $SB"; bad=1; }
    # A host-only image can omit filesystems needed on the target; check btrfs as a canary.
    if [ -f "$LIVEINITRD" ]; then
      if command -v lsinitrd >/dev/null; then
        local ls_out; ls_out=$(lsinitrd "$LIVEINITRD") || { say "cannot read live initramfs"; bad=1; }
        grep -q 'btrfs\.ko'   <<<"$ls_out" || { say "LIVE INITRAMFS looks HOSTONLY (no btrfs.ko) -- see iso/README.md"; bad=1; }
        grep -q 'dmsquash'    <<<"$ls_out" || { say "LIVE INITRAMFS lacks dmsquash-live -- it cannot find LiveOS/squashfs.img"; bad=1; }
      else
        say "MISSING TOOL: lsinitrd -- cannot verify live initramfs"; bad=1
      fi
    fi
  fi

  local c
  for c in losetup blkid python3 dtc fdtget mountpoint mount umount chroot; do
    command -v "$c" >/dev/null || { say "MISSING TOOL: $c"; bad=1; }
  done
  if (( need_live )); then
    for c in mksquashfs parted mkfs.vfat mkfs.ext4; do
      command -v "$c" >/dev/null || { say "MISSING TOOL: $c"; bad=1; }
    done
  fi
  if (( need_raw )); then
    for c in xz zstd sfdisk udevadm dnf cmp; do
      command -v "$c" >/dev/null || { say "MISSING TOOL: $c"; bad=1; }
    done
    find_fedora_raw_input >/dev/null || {
      say "MISSING Fedora disk image: place Fedora-*-Disk-*aarch64*.raw.xz (or .raw) in $STAGE"
      bad=1
    }
    if [[ -d "$STAGE/rpms" ]]; then
      shopt -s nullglob
      local pre_rpms=("$STAGE/rpms"/*.rpm)
      shopt -u nullglob
      if (( ${#pre_rpms[@]} > 0 && ${#pre_rpms[@]} != 3 )); then
        say "FEDORA-RAW: $STAGE/rpms must contain 0 or exactly 3 current A16 RPMs (found ${#pre_rpms[@]})"
        bad=1
      fi
    fi
  fi
  if [[ " ${targets[*]} " == *" ubuntu "* ]]; then
    for c in bsdtar unsquashfs; do
      command -v "$c" >/dev/null || { say "MISSING TOOL: $c"; bad=1; }
    done
  fi
  if [[ " ${targets[*]} " == *" fedora "* && ! -x "$STAGE/fed_sqroot/usr/bin/fdtget" ]]; then
    command -v dnf >/dev/null || { say "MISSING TOOL: dnf (adds dtc to the Fedora live rootfs)"; bad=1; }
  fi
  [ "$(id -u)" -eq 0 ] || { say "must run as root"; bad=1; }
  return $bad
}

addmods(){
  local destination="$1/lib/modules/$KREL"
  [[ ! -L "$destination" ]] || { say "module destination is a symlink: $destination"; return 1; }
  mkdir -p "$destination"
  cp -a "$MODS/$KREL/." "$destination/"
  rm -rf "$destination/build" "$destination/source"
}
addfw(){
  local root=$1 dest_fw="$1/lib/firmware" sub src_file rel stem cand
  mkdir -p "$dest_fw"
  for sub in ath12k qca qcom audio; do
    [[ -d "$FW/$sub" ]] || continue
    while IFS= read -r -d '' src_file; do
      rel=${src_file#"$FW/"}
      case "$rel" in
        ath12k/QCC2072/hw1.0/board-2.bin|ath12k/QCC2072/hw1.0/board-2.bin.*|\
        ath12k/QCC2072/hw1.0/board.bin|ath12k/QCC2072/hw1.0/board.bin.*|\
        qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin|\
        qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin.*)
          continue
          ;;
        qcom/glymur/ASUSTeK/UX3607OA/*|qcom/vpu/*|audio/*)
          ;;
        *)
          stem=${rel%.xz}
          stem=${stem%.zst}
          if [[ (-f "$dest_fw/$stem" && -s "$dest_fw/$stem") || \
                (-f "$dest_fw/$stem.zst" && -s "$dest_fw/$stem.zst") || \
                (-f "$dest_fw/$stem.xz" && -s "$dest_fw/$stem.xz") ]]; then
            continue
          fi
          ;;
      esac
      mkdir -p "$(dirname "$dest_fw/$rel")"
      cp -a "$src_file" "$dest_fw/$rel"
    done < <(find "$FW/$sub" \( -type f -o -type l \) -print0)
  done
  DEST="$dest_fw" bash "$REPO/iso/glymur-fetch-firmware.sh" --install-updates "$FW"
  if [[ ! -f "$dest_fw/updates/ath12k/QCC2072/hw1.0/board-2.bin" || ! -s "$dest_fw/updates/ath12k/QCC2072/hw1.0/board-2.bin" ]] &&
     [[ ! (-f "$dest_fw/ath12k/QCC2072/hw1.0/board-2.bin" && -s "$dest_fw/ath12k/QCC2072/hw1.0/board-2.bin") && \
        ! (-f "$dest_fw/ath12k/QCC2072/hw1.0/board-2.bin.zst" && -s "$dest_fw/ath12k/QCC2072/hw1.0/board-2.bin.zst") && \
        ! (-f "$dest_fw/ath12k/QCC2072/hw1.0/board-2.bin.xz" && -s "$dest_fw/ath12k/QCC2072/hw1.0/board-2.bin.xz") ]]; then
    for cand in \
      "$FW/ath12k/QCC2072/hw1.0/board-2.bin" "$FW/ath12k/QCC2072/hw1.0/board-2.bin.zst" "$FW/ath12k/QCC2072/hw1.0/board-2.bin.xz" \
      "$FW/updates/ath12k/QCC2072/hw1.0/board-2.bin" "$FW/updates/ath12k/QCC2072/hw1.0/board-2.bin.zst" "$FW/updates/ath12k/QCC2072/hw1.0/board-2.bin.xz"; do
      if [[ -f "$cand" && -s "$cand" ]]; then
        mkdir -p "$dest_fw/ath12k/QCC2072/hw1.0"
        cp -a "$cand" "$dest_fw/ath12k/QCC2072/hw1.0/"
        break
      fi
    done
  fi
}

stage_bundle_rootfs(){
  local rd="$1"
  local bdir="$rd/usr/share/zenbook-a16/bundle"
  mkdir -p "$bdir"
  install -m755 "$REPO/iso/glymur-fetch-firmware.sh" "$bdir/glymur-fetch-firmware.sh"
  [[ ! -L "$bdir/modules/$KREL" ]] || return 1
  [ -f "$VM" ] && cp -p "$VM" "$bdir/vmlinuz-$KREL"
  local dtb_dest="$bdir/glymur-asus-zenbook-a16-ux3607oa.dtb"
  [ -f "$DTB" ] && cp -p "$DTB" "$dtb_dest"
  ln -sf "glymur-asus-zenbook-a16-ux3607oa.dtb" "$bdir/$KREL.dtb"
  if [ -d "$MODS/$KREL" ]; then
    mkdir -p "$bdir/modules"
    mkdir -p "$bdir/modules/$KREL"
    cp -a "$MODS/$KREL/." "$bdir/modules/$KREL/"
    mkdir -p "$bdir/lib/modules"
    [[ ! -d "$bdir/lib/modules/$KREL" || -L "$bdir/lib/modules/$KREL" ]] || return 1
    ln -sfn "../../modules/$KREL" "$bdir/lib/modules/$KREL"
  fi
  mkdir -p "$bdir/usr/share/doc/linux-zenbook-a16"
  printf '%s\n' "$KREL" > "$bdir/usr/share/doc/linux-zenbook-a16/kernel-release"
  rm -rf "$bdir/firmware"
  if [ -d "$FW" ]; then
    mkdir -p "$bdir/firmware"
    cp -a "$FW/." "$bdir/firmware/"
  fi
  if [ -d "$REPO/tweaks" ]; then
    mkdir -p "$bdir/tweaks"
    cp -a "$REPO/tweaks"/* "$bdir/tweaks/"
  fi
  if [ -d "$REPO/packaging/zenbook-a16-hooks" ]; then
    mkdir -p "$bdir/packaging/zenbook-a16-hooks"
    cp -a "$REPO/packaging/zenbook-a16-hooks"/* "$bdir/packaging/zenbook-a16-hooks/"
  fi
  rm -rf "$bdir/packaging/omarchy-a16-support"
  rm -rf "$bdir/rpms"
  if [ -d "$STAGE/rpms" ]; then
    mkdir -p "$bdir/rpms"
    cp -a "$STAGE/rpms"/* "$bdir/rpms/"
  fi
  rm -rf "$bdir/debs"
  if [ -d "$STAGE/debs" ]; then
    mkdir -p "$bdir/debs"
    cp -a "$STAGE/debs"/* "$bdir/debs/"
  fi
}

add_installer(){
  local rd="$1"
  mkdir -p "$rd/usr/local/bin" "$rd/usr/share/applications"
  cp -a "$REPO/iso/zenbook-install-to-disk.sh" "$rd/usr/local/bin/zenbook-install-to-disk"
  chmod 755 "$rd/usr/local/bin/zenbook-install-to-disk"

  cat > "$rd/usr/share/applications/zenbook-install.desktop" <<'EOF'
[Desktop Entry]
Name=Install Zenbook A16 Kernel to Disk
Comment=Install custom 7.3 kernel, DTB, firmware, and hooks onto disk after distro installer
Exec=sudo /usr/local/bin/zenbook-install-to-disk
Icon=system-software-install
Terminal=true
Type=Application
Categories=System;
EOF
  chmod 644 "$rd/usr/share/applications/zenbook-install.desktop"
  for u in liveuser root; do
    if [ -d "$rd/home/$u/Desktop" ]; then
      cp -a "$rd/usr/share/applications/zenbook-install.desktop" "$rd/home/$u/Desktop/"
      chmod 755 "$rd/home/$u/Desktop/zenbook-install.desktop"
    fi
  done
}
add_power_tweaks(){
  local rd="$1" src="$REPO/tweaks"
  # Drop defaults from previously staged live rootfs trees, retaining repository experiments.
  rm -f "$rd/etc/systemd/logind.conf.d/99-glymur-suspend.conf" "$rd/usr/lib/systemd/system-sleep/glymur-resume-guard"
  install -Dm644 "$src/etc/modules-load.d/battery-baseline.conf" "$rd/etc/modules-load.d/battery-baseline.conf" || return 1
  install -Dm644 "$src/etc/tmpfiles.d/glymur-s2idle.conf" "$rd/etc/tmpfiles.d/glymur-s2idle.conf" || return 1
  install -Dm755 "$src/usr/local/bin/glymur-cpu-profile.sh" "$rd/usr/local/bin/glymur-cpu-profile.sh" || return 1
  mkdir -p "$rd/etc/tuned/profiles"
  cp -a "$src/etc/tuned/profiles/glymur-balanced" "$src/etc/tuned/profiles/glymur-performance" "$src/etc/tuned/profiles/glymur-powersave" "$rd/etc/tuned/profiles/" || return 1
}

check_live_tools(){
  local tool
  for tool in bash python3 dtc fdtget findmnt chroot mountpoint; do
    chroot "$1" /bin/sh -c 'command -v "$1" >/dev/null' sh "$tool" || {
      say "live rootfs requires native tool: $tool"
      return 1
    }
  done
}

# $1 = rootfs dir, $2 = output name
mklive(){
  # NB: separate `local` statements. Bash expands every word on a `local` line
  # before performing any of the assignments, so referring to $NAME on the same
  # line as NAME="$2" is an unbound variable under `set -u`.
  local RD="$1" NAME="$2"
  local SQ="$STAGE/$NAME.squashfs" IMG="$STAGE/$NAME.img"
  local SQMB IMGMB LOOP="" MNT=""
  local LIVEOPTS GLYMUROPTS POLICYOPTS
  trap 'if [[ -n "${MNT:-}" ]]; then
          mountpoint -q "$MNT" && umount "$MNT" || true
          rmdir "$MNT" 2>/dev/null || true
        fi
        [[ -z "${LOOP:-}" ]] || losetup -d "$LOOP" || true' EXIT

  # The rootfs still carries the source distro's /etc/fstab (and friends),
  # which reference partitions that do not exist on a live stick. Left in
  # place, systemd-remount-fs fails at boot ("Remount Root and Kernel File
  # Systems") because it tries to remount / per an fstab entry for a device
  # that is not there. A live root comes from the overlay, so the file should
  # be empty -- this is what distro live images ship.
  say "$NAME: neutralising fstab/crypttab/resume for live boot"
  printf '# live image: root comes from the dmsquash-live overlay\n' > "$RD/etc/fstab"
  : > "$RD/etc/crypttab"
  rm -f "$RD/etc/dracut.conf.d/"*resume*
  # a stale machine-id makes every live stick share an identity; let it regenerate
  : > "$RD/etc/machine-id"

  say "$NAME: squashing rootfs (zstd)"
  rm -f "$SQ"
  mksquashfs "$RD" "$SQ" $COMP -noappend -no-progress >/dev/null || { say "$NAME: FAIL mksquashfs"; return 1; }
  SQMB=$(( $(stat -c %s "$SQ") / 1048576 ))
  say "$NAME: squashfs = ${SQMB} MiB"

  # Size the image to its content: squashfs + ESP + slack. This is the whole
  # point -- a 14 GB image takes 14 GB of dd time no matter what is in it.
  # The extra 400 MiB keeps GLYMURLIVE above KDE's low-space warning (200 MiB and 5%).
  IMGMB=$(( SQMB + 1300 ))
  say "$NAME: creating ${IMGMB} MiB image (was 14336 MiB with the raw builder)"
  rm -f "$IMG"; truncate -s "${IMGMB}M" "$IMG"
  parted -s "$IMG" mklabel gpt \
      mkpart ESP fat32 1MiB 701MiB set 1 esp on \
      mkpart live ext4 701MiB 100%
  LOOP=$(losetup --find --show --partscan "$IMG") || { say "$NAME: FAIL losetup"; return 1; }
  mkfs.vfat -F32 -n LIVEESP "${LOOP}p1" >/dev/null
  mkfs.ext4 -F -m 0 -L "$LABEL" "${LOOP}p2" >/dev/null

  MNT=$(mktemp -d)
  mount "${LOOP}p2" "$MNT" || { say "$NAME: FAIL mount p2"; losetup -d "$LOOP"; return 1; }
  mkdir -p "$MNT/LiveOS"
  cp "$SQ" "$MNT/LiveOS/squashfs.img"
  umount "$MNT"

  mount "${LOOP}p1" "$MNT" || { say "$NAME: FAIL mount p1"; losetup -d "$LOOP"; return 1; }
  mkdir -p "$MNT/EFI/BOOT" "$MNT/EFI/systemd" "$MNT/loader/entries" "$MNT/dtbs/glymur"
  cp "$SB" "$MNT/EFI/BOOT/BOOTAA64.EFI"
  cp "$SB" "$MNT/EFI/systemd/systemd-bootaa64.efi"
  cp "$VM"         "$MNT/vmlinuz-$KREL"
  cp "$LIVEINITRD" "$MNT/initramfs-$KREL.img"
  cp "$DTB"        "$MNT/dtbs/glymur/$KREL.dtb"
  printf 'default glymur-live.conf\ntimeout 10\n' > "$MNT/loader/loader.conf"

  # rd.live.image tells dracut's dmsquash-live to look for LiveOS/squashfs.img
  # on the labelled device; overlayfs=1 puts the writable layer in RAM so the
  # stick is never written to after boot.
  # Cmdline parity with the kernel entry that actually works on this laptop,
  # plus the live bits. ignore_loglevel and panic=10 were missing in the first
  # cut: without ignore_loglevel the kernel stops printing to tty0 at default
  # loglevel, so a failure shows nothing but the last permitted lines (systemd
  # BPF audit records), and without panic=10 a panic hangs instead of rebooting.
  # inst.noefi: Anaconda skips efibootmgr, whose writes fail with EIO on the A16; the firmware
  # and shim's fallback loader register the installed disk at first boot instead.
  LIVEOPTS="root=live:LABEL=$LABEL rd.live.image rd.live.overlay.overlayfs=1 inst.noefi"
  POLICYOPTS=$(python3 -c 'import json,sys; print(" ".join(json.load(open(sys.argv[1]))["cmdline"]))' "$MODS/$KREL/zenbook-a16-boot.json")
  GLYMUROPTS="rw $POLICYOPTS console=tty0 ignore_loglevel rd.timeout=60 panic=10 systemd.mask=dev-tpm0.device systemd.mask=dev-tpmrm0.device"

  cat > "$MNT/loader/entries/glymur-live.conf" <<EOF
title      $NAME live (Zenbook A16)
version    $KREL
linux      /vmlinuz-$KREL
initrd     /initramfs-$KREL.img
devicetree /dtbs/glymur/$KREL.dtb
options    $LIVEOPTS $GLYMUROPTS
EOF

  # Second entry: drops to a dracut shell on failure instead of hanging, and
  # prints what the initramfs is doing. Pick this at the systemd-boot menu when
  # a boot dies with nothing useful on screen.
  cat > "$MNT/loader/entries/glymur-live-debug.conf" <<EOF
title      $NAME live DEBUG (dracut shell on failure)
version    $KREL
linux      /vmlinuz-$KREL
initrd     /initramfs-$KREL.img
devicetree /dtbs/glymur/$KREL.dtb
options    $LIVEOPTS $GLYMUROPTS rd.shell rd.debug systemd.log_level=debug
EOF

  sync; umount "$MNT"; losetup -d "$LOOP"; rmdir "$MNT"
  MNT=""; LOOP=""
  rm -f "$SQ"
  mv -f "$IMG" "$OUT/"
  say "$NAME: DONE -> $OUT/$NAME.img ($(du -h "$OUT/$NAME.img" | cut -f1)) -- dd writes only this much"
}

# --------------------------------------------------------------------------
# LiveOS/squashfs.img is EROFS on Fedora 43-45; mounting reads it and older squashfs alike.
extract_fedora()(
  set -e
  m=$(mktemp -d)
  trap 'for d in root img iso; do mountpoint -q "$m/$d" && umount "$m/$d"; done; rmdir "$m"/* "$m"' EXIT
  mkdir "$m/iso" "$m/img" "$m/root"
  mount -o loop,ro "$1" "$m/iso"
  mount -o loop,ro "$m/iso/LiveOS/squashfs.img" "$m/img"
  top=$m/img
  if [ -f "$top/LiveOS/rootfs.img" ]; then
    mount -o loop,ro "$top/LiveOS/rootfs.img" "$m/root"
    top=$m/root
  fi
  # A partial copy must not look like a finished rootfs on the next run.
  rm -rf "$2.partial" "$2"
  cp -a "$top" "$2.partial"
  mv "$2.partial" "$2"
)

build_fedora(){
  say "FEDORA live: === START ==="
  say "FEDORA: live boot media with bundled disk installer (see iso/README.md)"
  local SQD="$STAGE/fed_sqroot" ISO
  ISO=$(ls "$STAGE"/Fedora-*aarch64*.iso 2>/dev/null | tail -1) || true
  if [ -n "$ISO" ]; then
    # Extract fresh every build: a reused rootfs keeps files that earlier builds added and this one no longer does.
    rm -rf "$SQD"
    say "FEDORA: extracting $(basename "$ISO")"
    extract_fedora "$ISO" "$SQD"  # no "||": it would disable set -e inside and keep a partial copy
  elif [ -d "$SQD/usr/bin" ]; then
    say "FEDORA: no ISO in $STAGE; reusing extracted rootfs at $SQD (it may hold files from earlier builds)"
  else
    say "FEDORA: FAIL no Fedora-*aarch64*.iso in $STAGE and no extracted rootfs at $SQD"; return 1
  fi
  # Fedora live images lack dtc and fdtget, which the installer's boot check runs.
  [ -x "$SQD/usr/bin/fdtget" ] || dnf -y --installroot="$SQD" --use-host-config \
    --releasever="$(sed -n 's/^VERSION_ID=//p' "$SQD/etc/os-release" | tr -d '"')" install dtc
  check_live_tools "$SQD"
  addmods "$SQD"
  addfw "$SQD"
  add_power_tweaks "$SQD"
  bash "$REPO/packaging/zenbook-a16-hooks/install-hooks.sh" --root "$SQD" --distro fedora
  stage_bundle_rootfs "$SQD"
  add_installer "$SQD"
  # KDE's Anaconda web UI (slitherer, Qt WebEngine) draws garbled on the A16 GPU; it takes the
  # user session environment, so render it in software there (live media only).
  mkdir -p "$SQD/etc/environment.d"
  printf 'QTWEBENGINE_CHROMIUM_FLAGS=--disable-gpu\n' > "$SQD/etc/environment.d/90-zenbook-a16-live.conf"
  # Anaconda's modules take %post only from this kickstart (post-scripts/ reaches only the UI), and run it
  # after the payload and bootloader; a failure stops Anaconda instead of leaving a stock-kernel-only disk.
  local ks="$SQD/usr/share/anaconda/interactive-defaults.ks"
  [ -f "$ks" ] || { say "FEDORA: FAIL $ks is missing; this Anaconda cannot run the A16 install step"; return 1; }
  grep -q 'zenbook-install-to-disk' "$ks" || cat >> "$ks" <<'EOF'

%post --nochroot --erroronfail
set -o pipefail
target=${ANA_INSTALL_PATH:-/mnt/sysroot}
/usr/local/bin/zenbook-install-to-disk "$target" 2>&1 | tee "$target/var/log/zenbook-a16-install.log"
%end
EOF
  mklive "$SQD" "fedora-glymur-kde-live"
}

# Global cleanup state so EXIT/INT/TERM traps never touch out-of-scope local variables.
_RAW_MNT=""
_RAW_LOOP=""
_RAW_MOUNTS=()
_RAW_ROOT_UUID=""
_RAW_OUTIMG_TMP=""

# Best-effort teardown for error/signal traps.
cleanup_raw(){
  local i
  for ((i=${#_RAW_MOUNTS[@]}-1; i>=0; i--)); do
    mountpoint -q "${_RAW_MOUNTS[i]}" 2>/dev/null && umount "${_RAW_MOUNTS[i]}" || true
  done
  _RAW_MOUNTS=()
  if [[ -n "${_RAW_MNT:-}" ]]; then
    mountpoint -q "$_RAW_MNT" 2>/dev/null && umount "$_RAW_MNT" || true
    rmdir "$_RAW_MNT" 2>/dev/null || true
    _RAW_MNT=""
  fi
  if [[ -n "${_RAW_LOOP:-}" ]]; then
    losetup -d "$_RAW_LOOP" 2>/dev/null || true
    _RAW_LOOP=""
  fi
  [[ -z "${_RAW_OUTIMG_TMP:-}" ]] || rm -f "$_RAW_OUTIMG_TMP" || true
}

# Strict teardown for normal completion: never compress a busy/dirty filesystem.
teardown_raw_strict(){
  local i
  for ((i=${#_RAW_MOUNTS[@]}-1; i>=0; i--)); do
    if mountpoint -q "${_RAW_MOUNTS[i]}"; then
      umount "${_RAW_MOUNTS[i]}"
    fi
  done
  _RAW_MOUNTS=()
  if [[ -n "${_RAW_MNT:-}" ]]; then
    if mountpoint -q "$_RAW_MNT"; then
      umount "$_RAW_MNT"
    fi
    rmdir "$_RAW_MNT"
    _RAW_MNT=""
  fi
  if [[ -n "${_RAW_LOOP:-}" ]]; then
    losetup -d "$_RAW_LOOP"
    _RAW_LOOP=""
  fi
}

# Convert official Fedora MBR disk images to GPT in place (preserving exact sector
# boundaries) and tag the root partition with the ARM64 root GUID so systemd-repart
# auto-expands on first boot (systemd-repart skips non-GPT disks with exit 77).
convert_raw_to_gpt(){
  local img="$1" dump gpt_action
  dump=$(sfdisk -d "$img")
  gpt_action=$(python3 - "$img" "$dump" <<'PY_GPT'
import os, re, sys

img = sys.argv[1]
text = sys.argv[2]
label_m = re.search(r'^label:\s*(\S+)', text, re.M)
sector_m = re.search(r'^sector-size:\s*(\d+)', text, re.M)
if not label_m:
    sys.exit("sfdisk dump missing disk label")
label = label_m.group(1)
sector_size = int(sector_m.group(1)) if sector_m else 512
parts = []
for line in text.splitlines():
    m = re.match(r'^\S+\s*:\s*start=\s*(\d+),\s*size=\s*(\d+),\s*type=([^,\s]+)', line)
    if m:
        parts.append((int(m.group(1)), int(m.group(2)), m.group(3)))
if len(parts) < 3:
    sys.exit(f"expected at least 3 partitions in Fedora disk image, found {len(parts)}")

esp_guid = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
xbootldr_guid = "BC13C2FF-59E6-4262-A352-B275FD6F7172"
linux_guid = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"
root_arm64_guid = "B921B045-1DF0-41C3-AF44-4C6F280D3FAE"

if label == "gpt":
    if parts[-1][2].upper() == root_arm64_guid:
        print("NOOP")
    else:
        print(f"RETAG {len(parts)} {root_arm64_guid}")
    sys.exit(0)

if label != "dos":
    sys.exit(f"unsupported partition table label: {label}")
if any(ptype.lower() in ("5", "f", "85") for _, _, ptype in parts):
    sys.exit("MBR extended partitions are unsupported for in-place GPT conversion")
min_start = min(start for start, _, _ in parts)
if min_start < 2048:
    sys.exit(f"partition starts at sector {min_start}; need >= 2048 for GPT header")
last_end = max(start + size for start, size, _ in parts)
total_sectors = os.path.getsize(img) // sector_size
if total_sectors - last_end < 64:
    # Append 4 MiB so backup GPT header never overlaps the last partition.
    with open(img, "r+b") as fh:
        fh.truncate(os.path.getsize(img) + 4 * 1024 * 1024)

out = ["label: gpt", "unit: sectors"]
for idx, (start, size, ptype) in enumerate(parts):
    if idx == 0:
        guid = esp_guid
    elif idx == len(parts) - 1:
        guid = root_arm64_guid
    elif ptype.lower() == "ea":
        guid = xbootldr_guid
    else:
        guid = linux_guid
    out.append(f"start={start}, size={size}, type={guid}")
print("\n".join(out))
PY_GPT
  )
  case "$gpt_action" in
    NOOP)
      return 0
      ;;
    RETAG\ *)
      local part_num guid
      read -r _ part_num guid <<<"$gpt_action"
      sfdisk --no-reread --part-type "$img" "$part_num" "$guid" >/dev/null
      ;;
    *)
      printf '%s\n' "$gpt_action" | sfdisk --no-reread "$img" >/dev/null
      ;;
  esac
}

# Mount root and all fstab filesystems belonging to the loop device.
mount_raw_fedora_tree(){
  local loop="$1" mnt="$2"
  local parts=() p root_part="" root_fstype="" root_opts="" i=0
  local mp fstype opts dev uuid
  _RAW_ROOT_UUID=""
  shopt -s nullglob
  parts=("${loop}"p*)
  shopt -u nullglob
  [[ ${#parts[@]} -ge 3 ]] || { say "FEDORA-RAW: expected >=3 partitions on $loop"; return 1; }

  # Locate root partition by finding etc/fstab (top-level or btrfs subvol=root).
  for ((i=${#parts[@]}-1; i>=0; i--)); do
    p="${parts[i]}"
    root_fstype=$(blkid -p -s TYPE -o value "$p" 2>/dev/null || true)
    [[ "$root_fstype" == btrfs || "$root_fstype" == ext4 ]] || continue
    if mount -o ro "$p" "$mnt" 2>/dev/null; then
      if [[ -f "$mnt/etc/fstab" ]]; then
        root_part="$p"
        umount "$mnt"
        break
      elif [[ "$root_fstype" == btrfs && -f "$mnt/root/etc/fstab" ]]; then
        root_part="$p"
        root_opts="subvol=root,compress=zstd:1"
        umount "$mnt"
        break
      fi
      umount "$mnt"
    fi
  done
  [[ -n "$root_part" ]] || { say "FEDORA-RAW: could not locate root partition with /etc/fstab on $loop"; return 1; }
  _RAW_ROOT_UUID=$(blkid -p -s UUID -o value "$root_part" 2>/dev/null || true)
  [[ -n "$_RAW_ROOT_UUID" ]] || { say "FEDORA-RAW: root partition $root_part has no UUID"; return 1; }

  if [[ -n "$root_opts" ]]; then
    mount -o "$root_opts" "$root_part" "$mnt"
  else
    mount "$root_part" "$mnt"
  fi
  _RAW_MOUNTS+=("$mnt")

  local uuid_map=""
  for p in "${parts[@]}"; do
    uuid=$(blkid -p -s UUID -o value "$p" 2>/dev/null || true)
    [[ -n "$uuid" ]] && uuid_map+="${uuid}=${p}"$'\n'
  done

  while IFS='|' read -r mp fstype opts dev; do
    [[ -n "$mp" ]] || continue
    mkdir -p "$mnt$mp"
    mount -t "$fstype" -o "$opts" "$dev" "$mnt$mp"
    _RAW_MOUNTS+=("$mnt$mp")
  done < <(python3 - "$mnt/etc/fstab" "$uuid_map" <<'PY_FSTAB'
import sys
from pathlib import Path

fstab = Path(sys.argv[1]).read_text().splitlines()
uuids = {}
for line in sys.argv[2].splitlines():
    if "=" in line:
        k, v = line.split("=", 1)
        uuids[k] = v

entries = []
for raw in fstab:
    line = raw.strip()
    if not line or line.startswith("#"):
        continue
    fields = line.split()
    if len(fields) < 4:
        continue
    spec, mp, fstype, opts = fields[:4]
    if fstype == "swap" or not mp.startswith("/"):
        continue
    norm_mp = "/" + mp.strip("/")
    if norm_mp == "/" or not spec.startswith("UUID="):
        continue
    uuid = spec.split("=", 1)[1].strip('"\'')
    dev = uuids.get(uuid)
    if not dev:
        continue
    clean_opts = [o for o in opts.split(",") if o and not o.startswith("x-systemd.") and o != "nofail"]
    if not clean_opts:
        clean_opts = ["defaults"]
    entries.append((norm_mp.count("/"), norm_mp, fstype, ",".join(clean_opts), dev))

for _, mp, fstype, opts, dev in sorted(entries):
    print(f"{mp}|{fstype}|{opts}|{dev}")
PY_FSTAB
  )

  mountpoint -q "$mnt/boot"     || { say "FEDORA-RAW: /boot was not mounted from fstab"; return 1; }
  mountpoint -q "$mnt/boot/efi" || { say "FEDORA-RAW: /boot/efi was not mounted from fstab"; return 1; }
}

# Ensure /etc/kernel/cmdline exists and references this image's root UUID (not host /proc/cmdline).
ensure_raw_fedora_cmdline(){
  local mnt="$1" root_uuid="$2"
  python3 - "$mnt" "$root_uuid" <<'PY_CMDLINE'
from pathlib import Path
import shlex
import sys

mnt = Path(sys.argv[1])
root_uuid = sys.argv[2]
cmdline_path = mnt / "etc/kernel/cmdline"
expected_root = f"root=UUID={root_uuid}"

candidate = ""
if cmdline_path.is_file():
    candidate = " ".join(cmdline_path.read_text().split())

if not candidate:
    entries_dir = mnt / "boot/loader/entries"
    if entries_dir.is_dir():
        for entry in sorted(entries_dir.glob("*.conf")):
            if entry.stem.endswith("-0-rescue"):
                continue
            for line in entry.read_text().splitlines():
                if line.startswith("options "):
                    candidate = " ".join(line[8:].split())
                    break
            if candidate:
                break

if not candidate:
    sys.exit("target image has neither /etc/kernel/cmdline nor a stock BLS options line")
if any(ch in candidate for ch in "$;{}()"):
    sys.exit(f"non-literal target kernel cmdline rejected: {candidate}")
tokens = shlex.split(candidate)
roots = [t for t in tokens if t.startswith("root=")]
if roots != [expected_root]:
    sys.exit(f"target /etc/kernel/cmdline root mismatch: expected {expected_root}, got {roots}")

cmdline_path.parent.mkdir(parents=True, exist_ok=True)
cmdline_path.write_text(candidate + "\n")
PY_CMDLINE
}

discover_raw_fedora_rpms_in_chroot(){
  raw_chroot_rpms=()
  local mnt="$1" chroot_dir="$2"
  local support="" payload="" meta="" file rel name normalized_release payload_name
  normalized_release=$(printf '%s' "$KREL" | tr '[:upper:]' '[:lower:]' | sed 's/[^a-z0-9+.-]/-/g')
  payload_name="kernel-zenbook-a16-$normalized_release"
  shopt -s nullglob
  local host_rpms=("$mnt$chroot_dir"/*.rpm)
  shopt -u nullglob
  [[ ${#host_rpms[@]} -eq 3 ]] || { say "FEDORA-RAW: $STAGE/rpms must contain exactly the 3 current A16 RPMs"; return 1; }
  for file in "${host_rpms[@]}"; do
    rel="$chroot_dir/$(basename "$file")"
    name=$(chroot "$mnt" rpm -qp --queryformat '%{NAME}\n' "$rel")
    case "$name" in
      zenbook-a16-support) [[ -z "$support" ]] || return 1; support="$rel" ;;
      zenbook-a16-kernel|zenbook-a16-kernel-rc)  [[ -z "$meta" ]]    || return 1; meta="$rel" ;;
      "$payload_name")     [[ -z "$payload" ]] || return 1; payload="$rel" ;;
      *) say "FEDORA-RAW: unexpected RPM $name in $STAGE/rpms"; return 1 ;;
    esac
  done
  [[ -n "$support" && -n "$payload" && -n "$meta" ]] || { say "FEDORA-RAW: incomplete A16 RPM set in $STAGE/rpms"; return 1; }
  raw_chroot_rpms=("$support" "$payload" "$meta")
}

check_raw_fedora_tools(){
  local mnt="$1" tool
  for tool in bash python3 dtc fdtget findmnt grubby grub2-set-default dracut lsinitrd kernel-install depmod xz zstd btrfs rpm; do
    chroot "$mnt" /bin/sh -c 'command -v "$1" >/dev/null' sh "$tool" || {
      say "FEDORA-RAW: target rootfs missing required tool: $tool"
      return 1
    }
  done
}

# $1 = input Fedora-*-Disk-*.aarch64.raw[.xz], $2 = output base name
patch_fedora_raw(){
  local DISK_IN="$1" NAME="$2"
  local IMG="$STAGE/$NAME.img" OUTIMG="$OUT/$NAME.img.zst"
  local m="" orig_mid="" orig_mid_existed=0 bls_token="" root_avail_mb=0 boot_avail_mb=0
  local missing=() raw_chroot_rpms=() entries=() entry_id=""
  _RAW_MNT=""
  _RAW_LOOP=""
  _RAW_MOUNTS=()
  _RAW_ROOT_UUID=""
  _RAW_OUTIMG_TMP="$OUTIMG.tmp"
  trap cleanup_raw EXIT
  trap 'cleanup_raw; exit 130' INT
  trap 'cleanup_raw; exit 143' TERM

  rm -f "$IMG" "$_RAW_OUTIMG_TMP"
  if [[ "$DISK_IN" == *.xz ]]; then
    say "$NAME: decompressing $(basename "$DISK_IN")"
    xz -dc -T0 "$DISK_IN" > "$IMG"
  else
    say "$NAME: copying $(basename "$DISK_IN")"
    cp --sparse=auto "$DISK_IN" "$IMG"
  fi

  say "$NAME: ensuring GPT layout with ARM64 root GUID for first-boot auto-grow"
  convert_raw_to_gpt "$IMG"

  _RAW_LOOP=$(losetup --find --show --partscan "$IMG") || { say "$NAME: FAIL losetup"; return 1; }
  udevadm settle
  local tries=0
  while [[ ! (-b "${_RAW_LOOP}p1" && -b "${_RAW_LOOP}p2" && -b "${_RAW_LOOP}p3") && $tries -lt 25 ]]; do
    sleep 0.2
    tries=$((tries + 1))
  done
  [[ -b "${_RAW_LOOP}p1" && -b "${_RAW_LOOP}p2" && -b "${_RAW_LOOP}p3" ]] || {
    say "$NAME: FAIL loop partition nodes did not appear for $_RAW_LOOP"
    return 1
  }

  _RAW_MNT=$(mktemp -d)
  mount_raw_fedora_tree "$_RAW_LOOP" "$_RAW_MNT"

  root_avail_mb=$(df -BM --output=avail "$_RAW_MNT" | tail -1 | tr -dc '0-9')
  boot_avail_mb=$(df -BM --output=avail "$_RAW_MNT/boot" | tail -1 | tr -dc '0-9')
  [[ "${root_avail_mb:-0}" -ge 3072 ]] || { say "$NAME: FAIL insufficient free space on / (${root_avail_mb} MiB < 3072 MiB)"; return 1; }
  [[ "${boot_avail_mb:-0}" -ge 400 ]]  || { say "$NAME: FAIL insufficient free space on /boot (${boot_avail_mb} MiB < 400 MiB)"; return 1; }

  [[ -s "$_RAW_MNT/boot/efi/EFI/BOOT/BOOTAA64.EFI" && -s "$_RAW_MNT/boot/efi/EFI/fedora/grub.cfg" ]] || {
    say "$NAME: FAIL Fedora disk image lacks expected EFI boot files"
    return 1
  }
  mkdir -p "$_RAW_MNT/boot/grub2" "$_RAW_MNT/boot/loader/entries" "$_RAW_MNT/etc/repart.d"
  if [[ ! -s "$_RAW_MNT/etc/repart.d/50-root.conf" ]]; then
    printf '[Partition]\nType=root\nGrowFileSystem=yes\n' > "$_RAW_MNT/etc/repart.d/50-root.conf"
  elif ! grep -q '^GrowFileSystem=' "$_RAW_MNT/etc/repart.d/50-root.conf"; then
    [[ -z "$(tail -c 1 "$_RAW_MNT/etc/repart.d/50-root.conf" 2>/dev/null)" ]] || printf '\n' >> "$_RAW_MNT/etc/repart.d/50-root.conf"
    printf 'GrowFileSystem=yes\n' >> "$_RAW_MNT/etc/repart.d/50-root.conf"
  fi

  ensure_raw_fedora_cmdline "$_RAW_MNT" "$_RAW_ROOT_UUID"

  for m in /dev /dev/pts /proc /sys; do
    if [[ -d "$m" ]]; then
      mkdir -p "$_RAW_MNT$m"
      mount --bind "$m" "$_RAW_MNT$m"
      _RAW_MOUNTS+=("$_RAW_MNT$m")
    fi
  done
  # Never bind host /run (exposes host systemd/D-Bus to chroot scriptlets).
  mkdir -p "$_RAW_MNT/run"
  mount -t tmpfs tmpfs "$_RAW_MNT/run"
  _RAW_MOUNTS+=("$_RAW_MNT/run")

  chroot "$_RAW_MNT" /bin/sh -c 'command -v fdtget >/dev/null' || missing+=(dtc)
  chroot "$_RAW_MNT" /bin/sh -c 'command -v grubby >/dev/null' || missing+=(grubby)
  chroot "$_RAW_MNT" /bin/sh -c 'command -v xz >/dev/null'     || missing+=(xz)
  chroot "$_RAW_MNT" /bin/sh -c 'command -v zstd >/dev/null'   || missing+=(zstd)
  if (( ${#missing[@]} > 0 )); then
    local relver repos="fedora,updates" repo_id gpgkey="" dnf_gpg_opts=()
    relver=$(sed -n 's/^VERSION_ID=//p' "$_RAW_MNT/etc/os-release" | tr -d '"')
    [[ -n "$relver" ]] || { say "$NAME: FAIL cannot determine VERSION_ID from target /etc/os-release"; return 1; }
    if grep -qi 'rawhide' "$_RAW_MNT/etc/os-release" || \
       grep -Eq '^[[:space:]]*enabled=1' "$_RAW_MNT/etc/yum.repos.d/fedora-rawhide.repo" "$_RAW_MNT/usr/share/dnf5/repos.d/fedora-rawhide.repo" 2>/dev/null; then
      repos="rawhide"
    fi
    for gpgkey in \
      "$_RAW_MNT/etc/pki/rpm-gpg/RPM-GPG-KEY-fedora-${relver}-aarch64" \
      "$_RAW_MNT/usr/share/pki/rpm-gpg/RPM-GPG-KEY-fedora-${relver}-aarch64"; do
      [[ -r "$gpgkey" ]] && break || gpgkey=""
    done
    if [[ -n "$gpgkey" ]]; then
      for repo_id in ${repos//,/ }; do
        dnf_gpg_opts+=(--setopt="${repo_id}.gpgkey=file://${gpgkey}")
      done
    fi
    say "$NAME: installing missing target packages (${repos}): ${missing[*]}"
    dnf -y --installroot="$_RAW_MNT" --releasever="$relver" \
      --disablerepo='*' --enablerepo="$repos" "${dnf_gpg_opts[@]}" install "${missing[@]}"
    dnf -y --installroot="$_RAW_MNT" --releasever="$relver" \
      --disablerepo='*' --enablerepo="$repos" clean all >/dev/null 2>&1 || true
  fi
  check_raw_fedora_tools "$_RAW_MNT"

  addfw "$_RAW_MNT"
  add_power_tweaks "$_RAW_MNT"

  # Fedora Disk images ship /etc/machine-id="uninitialized"; 20-grub.install skips
  # BLS creation unless a valid machine-id is present during kernel-install.
  if [[ -e "$_RAW_MNT/etc/machine-id" ]]; then
    orig_mid_existed=1
    orig_mid=$(cat "$_RAW_MNT/etc/machine-id")
  fi
  if [[ ! "$orig_mid" =~ ^[0-9a-f]{32}$ ]]; then
    shopt -s nullglob
    for m in "$_RAW_MNT"/boot/loader/entries/*.conf; do
      m=$(basename "$m" .conf)
      [[ "$m" == *-0-rescue ]] && continue
      if [[ "$m" =~ ^([0-9a-f]{32})- ]]; then
        bls_token="${BASH_REMATCH[1]}"
        break
      fi
    done
    shopt -u nullglob
    if [[ -n "$bls_token" ]]; then
      printf '%s\n' "$bls_token" > "$_RAW_MNT/etc/machine-id"
    else
      : > "$_RAW_MNT/etc/machine-id"
      chroot "$_RAW_MNT" systemd-machine-id-setup
    fi
  fi

  local has_rpms=0
  if [[ -d "$STAGE/rpms" ]]; then
    shopt -s nullglob
    local stage_rpms=("$STAGE/rpms"/*.rpm)
    shopt -u nullglob
    (( ${#stage_rpms[@]} > 0 )) && has_rpms=1
  fi

  if (( has_rpms )); then
    mkdir -p "$_RAW_MNT/run/a16-rpms"
    mount --bind "$STAGE/rpms" "$_RAW_MNT/run/a16-rpms"
    _RAW_MOUNTS+=("$_RAW_MNT/run/a16-rpms")
    mount -o remount,ro,bind "$_RAW_MNT/run/a16-rpms"
    discover_raw_fedora_rpms_in_chroot "$_RAW_MNT" "/run/a16-rpms"
    say "$NAME: installing native A16 RPMs inside target chroot"
    chroot "$_RAW_MNT" rpm -Uvh --nosignature --test "${raw_chroot_rpms[@]}"
    chroot "$_RAW_MNT" rpm -Uvh --nosignature "${raw_chroot_rpms[@]}"
    cmp -s "$VM"  "$_RAW_MNT/boot/vmlinuz-$KREL" || { say "$NAME: FAIL RPM vmlinuz does not match staged $VM"; return 1; }
    cmp -s "$DTB" "$_RAW_MNT/boot/dtb-$KREL"     || { say "$NAME: FAIL RPM DTB does not match staged $DTB"; return 1; }
    # Force hardware activation even when building on a non-A16 aarch64 host.
    bash "$_RAW_MNT/usr/lib/zenbook-a16/activate-hardware" --root "$_RAW_MNT" --kernel-release "$KREL" --force
  else
    say "$NAME: installing loose A16 kernel bundle and hooks"
    mkdir -p "$_RAW_MNT/boot/glymur" "$_RAW_MNT/boot/dtbs/$KREL/qcom" "$_RAW_MNT/usr/share/doc/linux-zenbook-a16"
    install -Dm644 "$VM" "$_RAW_MNT/boot/vmlinuz-$KREL"
    install -Dm644 "$DTB" "$_RAW_MNT/boot/dtb-$KREL"
    install -Dm644 "$DTB" "$_RAW_MNT/boot/dtbs/$KREL/qcom/glymur-asus-zenbook-a16-ux3607oa.dtb"
    install -Dm644 "$DTB" "$_RAW_MNT/boot/glymur/$KREL.dtb"
    [[ ! -f "$STAGE/config-$KREL" ]] || install -Dm644 "$STAGE/config-$KREL" "$_RAW_MNT/boot/config-$KREL"
    addmods "$_RAW_MNT"
    printf '%s\n' "$KREL" > "$_RAW_MNT/usr/share/doc/linux-zenbook-a16/kernel-release"
    bash "$REPO/packaging/zenbook-a16-hooks/install-hooks.sh" --root "$_RAW_MNT" --distro fedora
    bash "$_RAW_MNT/usr/lib/zenbook-a16/activate-hardware" --root "$_RAW_MNT" --kernel-release "$KREL" --force
    chroot "$_RAW_MNT" depmod -a "$KREL"
    chroot "$_RAW_MNT" dracut --force --no-hostonly --kver "$KREL" "/boot/initramfs-$KREL.img"
    [[ ! "$_RAW_MNT/boot/initramfs-$KREL.img" -ot "$_RAW_MNT/boot/vmlinuz-$KREL" ]] ||
      touch -r "$_RAW_MNT/boot/vmlinuz-$KREL" "$_RAW_MNT/boot/initramfs-$KREL.img"
    # kernel-install add invokes /etc/kernel/install.d/95-zenbook-a16.install.
    chroot "$_RAW_MNT" kernel-install add "$KREL" "/boot/vmlinuz-$KREL" "/boot/initramfs-$KREL.img"
  fi

  say "$NAME: verifying boot artifacts and setting $KREL as default"
  chroot "$_RAW_MNT" python3 /usr/lib/zenbook-a16/verify-boot.py --bootloader grub-bls --kernel-release "$KREL"
  shopt -s nullglob
  entries=("$_RAW_MNT"/boot/loader/entries/*-"$KREL".conf)
  shopt -u nullglob
  [[ ${#entries[@]} -eq 1 && -f "${entries[0]}" ]] || { say "$NAME: FAIL expected one BLS entry for $KREL"; return 1; }
  entry_id=$(basename "${entries[0]}" .conf)
  chroot "$_RAW_MNT" grub2-set-default "$entry_id"
  rm -f "$_RAW_MNT/var/lib/zenbook-a16/rollback.json"
  chroot "$_RAW_MNT" python3 /usr/lib/zenbook-a16/boot-artifacts.py preserve-default fedora
  grep -qF "\"entry_id\": \"$entry_id\"" "$_RAW_MNT/var/lib/zenbook-a16/rollback.json" || {
    say "$NAME: FAIL rollback.json does not record default entry $entry_id"
    return 1
  }

  # Restore original first-boot machine-id state (typically "uninitialized").
  if (( orig_mid_existed )); then
    if [[ -n "$orig_mid" ]]; then
      printf '%s\n' "$orig_mid" > "$_RAW_MNT/etc/machine-id"
    else
      : > "$_RAW_MNT/etc/machine-id"
    fi
  else
    rm -f "$_RAW_MNT/etc/machine-id"
  fi

  sync
  teardown_raw_strict

  say "$NAME: compressing raw image with zstd"
  zstd -T0 -10 --rm -f "$IMG" -o "$_RAW_OUTIMG_TMP"
  mv -f "$_RAW_OUTIMG_TMP" "$OUTIMG"
  _RAW_OUTIMG_TMP=""
  trap - EXIT INT TERM
  say "$NAME: DONE -> $OUTIMG ($(du -h "$OUTIMG" | cut -f1))"
}

build_fedora_raw(){
  say "FEDORA raw: === START ==="
  local disk_in name
  disk_in=$(find_fedora_raw_input) || {
    say "FEDORA raw: FAIL no Fedora-*-Disk-*aarch64*.raw.xz (or .raw) in $STAGE"
    return 1
  }
  case "$(basename "$disk_in")" in
    *KDE*|*kde*)                 name="fedora-glymur-kde-raw" ;;
    *Workstation*|*workstation*) name="fedora-glymur-workstation-raw" ;;
    *)                           name="fedora-glymur-raw" ;;
  esac
  patch_fedora_raw "$disk_in" "$name"
}

build_ubuntu(){
  say "UBUNTU live: === START ==="
  local RD=$STAGE/rd_ubuntu ISO SMIN=$STAGE/u-min.squashfs SDE=$STAGE/u-de.squashfs
  ISO=$(ls "$STAGE"/ubuntu-*-desktop-arm64.iso 2>/dev/null | tail -1)
  [ -n "${ISO:-}" ] || { say "UBUNTU: FAIL no ISO"; return 1; }
  rm -f "$SMIN" "$SDE"
  for sname in minimal.standard.live.squashfs minimal.squashfs; do
    if bsdtar -tf "$ISO" "casper/$sname" >/dev/null 2>&1; then
      say "UBUNTU: extracting casper/$sname"
      bsdtar -xOf "$ISO" "casper/$sname" > "$SMIN"
      break
    fi
  done
  [ -s "$SMIN" ] || { say "UBUNTU: FAIL no minimal squashfs in $ISO"; return 1; }
  if bsdtar -tf "$ISO" casper/minimal.de.squashfs >/dev/null 2>&1; then
    bsdtar -xOf "$ISO" casper/minimal.de.squashfs > "$SDE"
  fi
  rm -rf "$RD"
  unsquashfs -f -d "$RD" "$SMIN" >/dev/null 2>&1
  [ -s "$SDE" ] && unsquashfs -f -d "$RD" "$SDE" >/dev/null 2>&1
  check_live_tools "$RD"
  addmods "$RD"
  addfw "$RD"
  add_power_tweaks "$RD"
  bash "$REPO/packaging/zenbook-a16-hooks/install-hooks.sh" --root "$RD" --distro ubuntu
  stage_bundle_rootfs "$RD"
  add_installer "$RD"
  mklive "$RD" "ubuntu-glymur-gnome-live"
  rm -rf "$RD" "$SMIN" "$SDE"
}

main(){
targets=()
for arg in "$@"; do
  case "$arg" in
    --fedora|fedora)         targets+=(fedora) ;;
    --fedora-raw|fedora-raw) targets+=(fedora-raw) ;;
    --ubuntu|ubuntu)         targets+=(ubuntu) ;;
    --arch|arch) echo "error: generic Arch/Limine installation is unsupported; use the packaged Omarchy workflow" >&2; exit 1 ;;
    --all|all)               targets=(fedora ubuntu) ;;
    *) echo "error: unknown target: $arg" >&2; exit 1 ;;
  esac
done
if [ ${#targets[@]} -eq 0 ]; then
  targets=(fedora)
fi

mkdir -p "$STAGE" "$OUT"
echo "======== LIVE RUN $(date) targets=[${targets[*]}] ========" >> "$ST"
say "kernel=$KREL  stage=$STAGE  out=$OUT"
preflight || { say "preflight failed"; exit 1; }
status=0
for t in "${targets[@]}"; do
  # A separate shell keeps errexit active inside helpers while collecting status.
  if bash -Eeuo pipefail -c 'source "$1"; "build_${2//-/_}"' bash "${BASH_SOURCE[0]}" "$t"; then
    :
  else
    say "$t: aborted"
    status=1
  fi
done
say "======== LIVE RUN DONE $(date) ========"
exit "$status"
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  main "$@"
fi
