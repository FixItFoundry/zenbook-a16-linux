#!/usr/bin/env bash
# Check or copy the firmware layout used by the promoted Zenbook A16 kernel.
set -Eeuo pipefail

dest=${DEST:-/lib/firmware}

usage() {
    cat <<'EOF'
Usage:
  glymur-fetch-firmware.sh --check
  glymur-fetch-firmware.sh --from-linux PATH
  glymur-fetch-firmware.sh --install-updates PATH
  glymur-fetch-firmware.sh --migrate-updates

--check verifies DEST (default: /lib/firmware) using Linux firmware_loader
precedence (uncompressed, .zst, .xz outer; updates/, base inner).
--from-linux copies from PATH, PATH/lib/firmware, or PATH/usr/lib/firmware.
--install-updates installs validated A16 Wi-Fi and audio topology overrides
uncompressed under DEST/updates/ from a firmware directory root PATH.
--migrate-updates migrates existing valid A16 overrides in DEST into
DEST/updates/ uncompressed without failing when absent or stock.

Checks the known firmware requests of the current A16 baseline, that board-2.bin
(or a board.bin fallback) carries A16 board data, and that the audio topology has
the current layout. A successful
check does not establish Bluetooth pairing or firmware redistribution rights.
See firmware/README.md for board-specific sources and remaining limits.
EOF
}

required=(
    ath12k/QCC2072/hw1.0/board-2.bin
    ath12k/QCC2072/hw1.0/firmware-2.bin
    qca/ornbtfw11.tlv
    qca/ornnv11.bin
    qca/ornbcscal11.bin
    qcom/gen80100_sqe.fw
    qcom/gen80100_gmu.bin
    qcom/glymur/ASUSTeK/UX3607OA/qcadsp8480.mbn
    qcom/glymur/ASUSTeK/UX3607OA/adsp_dtbs.elf
    qcom/glymur/ASUSTeK/UX3607OA/qccdsp8480.mbn
    qcom/glymur/ASUSTeK/UX3607OA/cdsp_dtbs.elf
    qcom/glymur/ASUSTeK/UX3607OA/qcvss8480.mbn
    qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin
)

# Count matches over the whole stream so pipefail never sees a SIGPIPE'd decompressor.
contains() {
    local n
    case $1 in
        *.xz) n=$(xz -dc -- "$1" 2>/dev/null | grep -a -c -F -- "$2") ;;
        *.zst) n=$(zstd -dc -- "$1" 2>/dev/null | grep -a -c -F -- "$2") ;;
        *) n=$(grep -a -c -F -- "$2" "$1" 2>/dev/null) ;;
    esac || true
    (( ${n:-0} > 0 ))
}

# Require a non-variant A16 entry: BIOS 314 dropped SMBIOS type 248 (BDF_UX3407Q),
# and ath12k falls back from variant to the bare entry on BIOS <= 312 automatically.
has_a16_board2() {
    local n
    case $1 in
        *.xz)  n=$(xz -dc -- "$1" 2>/dev/null | LC_ALL=C tr -c '[:print:]' '\n' | LC_ALL=C grep -F 'subsystem-vendor=105b,subsystem-device=e14f' | LC_ALL=C grep -c -v ',variant=') ;;
        *.zst) n=$(zstd -dc -- "$1" 2>/dev/null | LC_ALL=C tr -c '[:print:]' '\n' | LC_ALL=C grep -F 'subsystem-vendor=105b,subsystem-device=e14f' | LC_ALL=C grep -c -v ',variant=') ;;
        *)     n=$(LC_ALL=C tr -c '[:print:]' '\n' < "$1" 2>/dev/null | LC_ALL=C grep -F 'subsystem-vendor=105b,subsystem-device=e14f' | LC_ALL=C grep -c -v ',variant=') ;;
    esac || true
    (( ${n:-0} > 0 ))
}

is_crd_topology() {
    local path=$1 target
    if [[ -L "$path" ]]; then
        target=$(readlink "$path" 2>/dev/null || true)
        [[ "$target" == *GLYMUR-CRD-tplg.bin* ]] && return 0
    fi
    target=$(readlink -f "$path" 2>/dev/null || true)
    [[ "$target" == *GLYMUR-CRD-tplg.bin* ]]
}

# Mirror Linux drivers/base/firmware_loader/main.c: outer suffix ("", .zst, .xz), inner updates/ then base.
find_firmware() {
    local base=$1 relpath=$2 ext sub cand
    for ext in "" ".zst" ".xz"; do
        for sub in "updates/" ""; do
            cand="$base/$sub$relpath$ext"
            if [[ -f "$cand" && -s "$cand" ]]; then
                printf '%s\n' "$sub$relpath$ext"
                return 0
            fi
        done
    done
    return 0
}

# Print why a present file is still unusable for the A16; print nothing when it is fine.
problem() {
    local file=$1 path=$2 pcm
    case $file in
        */board-2.bin)
            has_a16_board2 "$path" && return
            # ath12k falls back to board.bin when board-2.bin has no matching entry.
            [[ -n "$(find_firmware "$dest" "${file%board-2.bin}board.bin")" ]] && return
            if contains "$path" 'subsystem-vendor=105b,subsystem-device=e14f'; then
                echo "only variant-tagged A16 board data (breaks on BIOS 314+); add bare qmi-board-id=255 entry or board.bin; see firmware/README.md"
            else
                echo "no A16 board data (105b:e14f) and no board.bin; see firmware/README.md"
            fi
            ;;
        *-tplg.bin)
            # The A16 UCM needs the upstream audioreach-topology PCM layout (firmware/tplg/).
            for pcm in 'MultiMedia1 Playback' 'MultiMedia2 Capture' 'MultiMedia3 Playback' \
                       'MultiMedia4 Playback' 'MultiMedia5 Playback' 'MultiMedia6 Capture' \
                       'MultiMedia7 Playback'; do
                contains "$path" "$pcm" ||
                    { echo "stale or reference-board layout (no '$pcm'); rebuild from firmware/tplg/"; return; }
            done
            ;;
    esac
}

check_all() {
    local missing=0 file found why
    echo "Checking $dest"
    for file in "${required[@]}"; do
        found=$(find_firmware "$dest" "$file")
        # linux-firmware links the A16 topology name to the reference-board (CRD) file.
        if [[ -n "$found" ]] && is_crd_topology "$dest/$found"; then
            found=""
        fi
        if [[ -z "$found" ]]; then
            printf '  MISSING  %s\n' "$file"
            missing=$((missing + 1))
        elif why=$(problem "$file" "$dest/$found") && [[ -n "$why" ]]; then
            printf '  WRONG    %s: %s\n' "$found" "$why"
            missing=$((missing + 1))
        else
            printf '  OK       %s\n' "$found"
        fi
    done
    if (( missing )); then
        echo "Incomplete: $missing required file(s) are missing or wrong." >&2
        return 1
    fi
    echo "Complete: all known required files are present; hardware acceptance remains separate."
}

resolve_source() {
    local input=$1 candidate
    [[ -d "$input" ]] || { echo "error: no such directory: $input" >&2; return 1; }
    for candidate in "$input" "$input/lib/firmware" "$input/usr/lib/firmware"; do
        if [[ -d "$candidate/ath12k" || -d "$candidate/qcom" || \
              -d "$candidate/updates/ath12k" || -d "$candidate/updates/qcom" ]]; then
            printf '%s\n' "$candidate"
            return 0
        fi
    done
    echo "error: no firmware tree found below $input" >&2
    return 1
}

write_uncompressed() {
    local src=$1 dst=$2 dir tmp rc=0
    dir=$(dirname "$dst")
    mkdir -p "$dir" || return 1
    tmp=$(mktemp "$dir/.tmp.XXXXXX") || return 1
    case $src in
        *.xz)  xz -dc -- "$src" > "$tmp" || rc=1 ;;
        *.zst) zstd -dc -- "$src" > "$tmp" || rc=1 ;;
        *)     cat -- "$src" > "$tmp" || rc=1 ;;
    esac
    if (( rc != 0 )) || [[ ! -f "$tmp" || ! -s "$tmp" ]]; then
        rm -f "$tmp"
        return 1
    fi
    if ! chmod 644 "$tmp" || ! mv -f "$tmp" "$dst"; then
        rm -f "$tmp"
        return 1
    fi
    rm -f "$dst.xz" "$dst.zst"
}

install_updates() {
    local input=$1 source found bfound tfound rc=0
    local b2="ath12k/QCC2072/hw1.0/board-2.bin"
    local b1="ath12k/QCC2072/hw1.0/board.bin"
    local tplg="qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin"
    source=$(resolve_source "$input") || return 1

    found=$(find_firmware "$source" "$b2")
    if [[ -n "$found" ]] && has_a16_board2 "$source/$found"; then
        write_uncompressed "$source/$found" "$dest/updates/$b2" || rc=1
    else
        bfound=$(find_firmware "$source" "$b1")
        if [[ -n "$bfound" ]]; then
            write_uncompressed "$source/$bfound" "$dest/updates/$b1" || rc=1
        else
            echo "error: no BIOS-314-safe A16 board-2.bin (non-variant 105b:e14f) or board.bin in $source" >&2
            rc=1
        fi
    fi

    tfound=$(find_firmware "$source" "$tplg")
    if [[ -n "$tfound" ]] && ! is_crd_topology "$source/$tfound" && [[ -z "$(problem "$tplg" "$source/$tfound")" ]]; then
        write_uncompressed "$source/$tfound" "$dest/updates/$tplg" || rc=1
    fi
    return "$rc"
}

migrate_updates() {
    [[ -d "$dest" ]] || return 0
    local b2_rel="ath12k/QCC2072/hw1.0/board-2.bin"
    local b1_rel="ath12k/QCC2072/hw1.0/board.bin"
    local tplg_rel="qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin"
    local b2_dst="$dest/updates/$b2_rel" b1_dst="$dest/updates/$b1_rel" tplg_dst="$dest/updates/$tplg_rel"
    local cand migrated_wifi=0

    if [[ -f "$b2_dst" && -s "$b2_dst" ]] && has_a16_board2 "$b2_dst"; then
        rm -f "$b2_dst.xz" "$b2_dst.zst" || true
        migrated_wifi=1
    else
        for cand in \
            "$dest/updates/$b2_rel.zst" "$dest/updates/$b2_rel.xz" \
            "$dest/$b2_rel" "$dest/$b2_rel.zst" "$dest/$b2_rel.xz"; do
            if [[ -f "$cand" && -s "$cand" ]] && has_a16_board2 "$cand"; then
                if ! write_uncompressed "$cand" "$b2_dst"; then
                    echo "warning: failed to migrate $cand to $b2_dst" >&2
                fi
                migrated_wifi=1
                break
            fi
        done
    fi

    if (( migrated_wifi == 0 )); then
        if [[ -f "$b1_dst" && -s "$b1_dst" ]]; then
            rm -f "$b1_dst.xz" "$b1_dst.zst" || true
        else
            for cand in \
                "$dest/updates/$b1_rel.zst" "$dest/updates/$b1_rel.xz" \
                "$dest/$b1_rel" "$dest/$b1_rel.zst" "$dest/$b1_rel.xz"; do
                if [[ -f "$cand" && -s "$cand" ]]; then
                    if ! write_uncompressed "$cand" "$b1_dst"; then
                        echo "warning: failed to migrate $cand to $b1_dst" >&2
                    fi
                    break
                fi
            done
        fi
    fi

    if [[ -f "$tplg_dst" && -s "$tplg_dst" ]] && ! is_crd_topology "$tplg_dst" && [[ -z "$(problem "$tplg_rel" "$tplg_dst")" ]]; then
        rm -f "$tplg_dst.xz" "$tplg_dst.zst" || true
    else
        for cand in \
            "$dest/updates/$tplg_rel.zst" "$dest/updates/$tplg_rel.xz" \
            "$dest/$tplg_rel" "$dest/$tplg_rel.zst" "$dest/$tplg_rel.xz"; do
            if [[ -f "$cand" && -s "$cand" ]] && ! is_crd_topology "$cand" && [[ -z "$(problem "$tplg_rel" "$cand")" ]]; then
                if ! write_uncompressed "$cand" "$tplg_dst"; then
                    echo "warning: failed to migrate $cand to $tplg_dst" >&2
                fi
                break
            fi
        done
    fi
    return 0
}

copy_from_linux() {
    local input=$1 source candidate subdir
    source=$(resolve_source "$input") || return 1

    echo "Copying from $source to $dest"
    mkdir -p "$dest/ath12k" "$dest/qca" "$dest/qcom"

    # Wi-Fi
    if [[ -d "$source/ath12k/QCC2072" ]]; then
        cp -a --no-preserve=ownership "$source/ath12k/QCC2072" "$dest/ath12k/"
    fi

    # Bluetooth
    # Preserve board-specific NVM filenames; the missing rampatch alone does not identify them.
    if [[ -d "$source/qca" ]]; then
        cp -a --no-preserve=ownership "$source/qca/." "$dest/qca/"
    fi

    # GPU
    for candidate in gen80100_sqe.fw gen80100_gmu.bin gen80100_zap.mbn; do
        cp -a --no-preserve=ownership "$source/qcom/$candidate"* "$dest/qcom/" 2>/dev/null || true
    done

    # Glymur / ASUS platform and optional VPU (iris) firmware
    for subdir in glymur vpu; do
        if [[ -d "$source/qcom/$subdir" ]]; then
            cp -a --no-preserve=ownership "$source/qcom/$subdir" "$dest/qcom/"
        fi
    done

    # Preserve A16 overrides from /lib/firmware/updates when staging from an A16 host.
    if [[ -d "$source/updates/ath12k/QCC2072" ]]; then
        mkdir -p "$dest/updates/ath12k"
        cp -a --no-preserve=ownership "$source/updates/ath12k/QCC2072" "$dest/updates/ath12k/"
    fi
    if [[ -d "$source/updates/qcom/glymur" ]]; then
        mkdir -p "$dest/updates/qcom"
        cp -a --no-preserve=ownership "$source/updates/qcom/glymur" "$dest/updates/qcom/"
    fi

    check_all
}

case ${1:---check} in
    --check)
        [[ $# -le 1 ]] || { usage >&2; exit 2; }
        check_all
        ;;
    --from-linux)
        [[ $# -eq 2 ]] || { usage >&2; exit 2; }
        copy_from_linux "$2"
        ;;
    --install-updates)
        [[ $# -eq 2 ]] || { usage >&2; exit 2; }
        install_updates "$2"
        ;;
    --migrate-updates)
        [[ $# -eq 1 ]] || { usage >&2; exit 2; }
        migrate_updates
        ;;
    -h|--help)
        usage
        ;;
    *)
        usage >&2
        exit 2
        ;;
esac
