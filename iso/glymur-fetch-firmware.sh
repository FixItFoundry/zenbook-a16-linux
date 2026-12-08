#!/usr/bin/env bash
# Check or copy the firmware layout used by the promoted Zenbook A16 kernel.
set -Eeuo pipefail

dest=${DEST:-/lib/firmware}

usage() {
    cat <<'EOF'
Usage:
  glymur-fetch-firmware.sh --check
  glymur-fetch-firmware.sh --from-linux PATH

--check verifies DEST (default: /lib/firmware).
--from-linux copies from PATH, PATH/lib/firmware, or PATH/usr/lib/firmware.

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
        *.xz) n=$(xz -dc -- "$1" | grep -a -c -F -- "$2") ;;
        *.zst) n=$(zstd -dc -- "$1" | grep -a -c -F -- "$2") ;;
        *) n=$(grep -a -c -F -- "$2" "$1") ;;
    esac || true
    (( ${n:-0} > 0 ))
}

# Print why a present file is still unusable for the A16; print nothing when it is fine.
problem() {
    local file=$1 path=$2 pcm ext
    case $file in
        */board-2.bin)
            contains "$path" 'subsystem-vendor=105b,subsystem-device=e14f' && return
            # ath12k falls back to board.bin when board-2.bin has no entry for this board.
            for ext in "" ".xz" ".zst"; do
                [[ -s "$dest/${file%board-2.bin}board.bin$ext" ]] && return
            done
            echo "no A16 board data (105b:e14f) and no board.bin; see firmware/README.md"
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
    local missing=0 file found ext why
    echo "Checking $dest"
    for file in "${required[@]}"; do
        found=""
        for ext in "" ".xz" ".zst"; do
            # linux-firmware links the A16 topology name to the reference-board (CRD) file.
            if [[ -s "$dest/$file$ext" && "$(readlink -f "$dest/$file$ext")" != */GLYMUR-CRD-tplg.bin* ]]; then
                found="$file$ext"
                break
            fi
        done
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

copy_from_linux() {
    local input=$1 source='' candidate
    [[ -d "$input" ]] || { echo "error: no such directory: $input" >&2; return 1; }

    for candidate in "$input" "$input/lib/firmware" "$input/usr/lib/firmware"; do
        if [[ -d "$candidate/ath12k" || -d "$candidate/qcom" ]]; then
            source=$candidate
            break
        fi
    done
    [[ -n "$source" ]] || {
        echo "error: no firmware tree found below $input" >&2
        return 1
    }

    echo "Copying from $source to $dest"
    install -d "$dest/ath12k" "$dest/qca" "$dest/qcom"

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

    check_all
}

case ${1:---check} in
    --check)
        [[ $# -eq 1 ]] || { usage >&2; exit 2; }
        check_all
        ;;
    --from-linux)
        [[ $# -eq 2 ]] || { usage >&2; exit 2; }
        copy_from_linux "$2"
        ;;
    -h|--help)
        usage
        ;;
    *)
        usage >&2
        exit 2
        ;;
esac
