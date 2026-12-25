#!/usr/bin/env bash
# Check or copy the firmware layout used by the promoted Zenbook A16 kernel.
set -Eeuo pipefail

dest=${DEST:-/lib/firmware}

usage() {
    cat <<'EOF'
Usage:
  glymur-fetch-firmware.sh --check
  glymur-fetch-firmware.sh --check-usb4
  glymur-fetch-firmware.sh --from-linux PATH
  glymur-fetch-firmware.sh --from-asus [ARCHIVE]
  glymur-fetch-firmware.sh --install-updates PATH
  glymur-fetch-firmware.sh --migrate-updates

--check verifies DEST (default: /lib/firmware) using Linux firmware_loader
precedence (uncompressed, .zst, .xz outer; updates/, base inner).
--from-linux copies from PATH, PATH/lib/firmware, or PATH/usr/lib/firmware.
--from-asus downloads (or reads local ARCHIVE) ASUS's pinned UX3607OA Qualcomm
SoC driver package (7-Zip self-extracting .exe, never executed), verifies
archive and per-file SHA-256 checksums, and installs the board-specific Wi-Fi
board.bin (uncompressed under DEST/updates/) and ADSP/CDSP/VSS firmware under
DEST/qcom/glymur/ASUSTeK/UX3607OA/ without needing a Windows partition.
  Env overrides: ASUS_CACHE_DIR, ASUS_SOC_URL, ASUS_SOC_SIZE, ASUS_SOC_SHA256,
  ASUS_FIRMWARE_UNPINNED=1.
--install-updates installs validated A16 Wi-Fi and audio topology overrides
uncompressed under DEST/updates/ from a firmware directory root PATH.
--migrate-updates migrates existing valid A16 overrides in DEST into
DEST/updates/ uncompressed without failing when absent or stock.

--check-usb4 checks only the two optional upstream Glymur USB4 router images
under DEST. It does not change the baseline or enable USB4.

--check checks the known firmware requests of the current A16 baseline, that board-2.bin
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

# BIOS 314 dropped the SMBIOS variant. Earlier firmware can also use the
# bare name. Match the full BOARD_NAME and its BOARD_DATA in the same IE.
has_a16_board2() {
    case $1 in
        *.xz)  xz -dc -- "$1" ;;
        *.zst) zstd -dc -- "$1" ;;
        *)     cat -- "$1" ;;
    esac | python3 -I -c '
import struct
import sys

name = (b"bus=pci,vendor=17cb,device=1112,subsystem-vendor=105b,subsystem-device=e14f,"
        b"qmi-chip-id=33,qmi-board-id=255")

def fields(data):
    while data:
        if len(data) < 8:
            sys.exit(1)
        tag, size = struct.unpack_from("<II", data)
        end = 8 + ((size + 3) & ~3)
        if end > len(data):
            sys.exit(1)
        yield tag, data[8:8 + size]
        data = data[end:]

blob = memoryview(sys.stdin.buffer.read())
if blob[:17] != b"QCA-ATH12K-BOARD\0":
    sys.exit(1)
for kind, record in fields(blob[20:]):
    if kind != 0:
        continue
    matched = False
    for tag, value in fields(record):
        if tag == 0 and value == name:
            matched = True
        elif tag == 1 and matched and value:
            sys.exit(0)
sys.exit(1)
'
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
                echo "no usable bare A16 entry for BIOS 314+ (chip 33, board 255) or board.bin; see firmware/README.md"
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

# Pinned ASUS UX3607OA Qualcomm SoC package (V1.314.4500.0, build 53534).
# Archive layout and SHA-256 manifest credited to zenbook-a16-dkms (surfaced via #26).
asus_soc_file="SOCPackage_forWebSite_Qualcomm_Z_V1.314.4500.0_53534.exe"
asus_soc_default_url="https://dlcdnets.asus.com/pub/ASUS/nb/Image/Driver/DriverPackage/53534/${asus_soc_file}"
asus_soc_default_size="414307760"
asus_soc_default_sha256="7a3b40566f6452349b13cd35ca9679c8ebbf902ad3354bd75e4b50cc599b2ed3"

asus_firmware_map=(
    "updates/ath12k/QCC2072/hw1.0/board.bin QualcommBSP/WIFI_BT/qcwlancol8480/bdwlan_qcc2072_1p0_ncm820A.elf eeb1311ec3e4955323f1b62247d4caeaad1f292938e2077dfdc466d6a4d3be86"
    "qcom/glymur/ASUSTeK/UX3607OA/qcadsp8480.mbn QualcommBSP/Subsystem/qcsubsys_ext_adsp8480/qcadsp8480.mbn 67b4e129d4d60fccd05d85be3754168f46535549a03a3627c598d634e73df49d"
    "qcom/glymur/ASUSTeK/UX3607OA/adsp_dtbs.elf QualcommBSP/Subsystem/qcsubsys_ext_adsp8480/adsp_dtbs.elf 7906466c734b2f360d48cf086f80b6e04d84e9b02255c74545aa28d5df1e932c"
    "qcom/glymur/ASUSTeK/UX3607OA/adspr.jsn QualcommBSP/Subsystem/qcsubsys_ext_adsp8480/adspr.jsn 66ce8531efb7979d234e0f0eabbe18d038ac97da771a8a194f613df8f0724e81"
    "qcom/glymur/ASUSTeK/UX3607OA/adsps.jsn QualcommBSP/Subsystem/qcsubsys_ext_adsp8480/adsps.jsn 12ac2f3ae8ced12aa4b06b3ab3a01bc4d8efe1c92ebea503c002f209a6ec176f"
    "qcom/glymur/ASUSTeK/UX3607OA/adspua.jsn QualcommBSP/Subsystem/qcsubsys_ext_adsp8480/adspua.jsn 982a99853495e34726b8e44697fdfad303334de0a67cbf6cde306c8f1731000b"
    "qcom/glymur/ASUSTeK/UX3607OA/qccdsp8480.mbn QualcommBSP/NPU/qcnspmcdm8480/qccdsp8480.mbn acf13d29288d283793f418a36650e8a261eed927d30de109a59cb2210f458794"
    "qcom/glymur/ASUSTeK/UX3607OA/cdsp_dtbs.elf QualcommBSP/NPU/qcnspmcdm8480/cdsp_dtbs.elf 9bee104a48d4aac647287d6c1454df170c1cff7158a2352711fd1e2163ea6d1d"
    "qcom/glymur/ASUSTeK/UX3607OA/qcvss8480.mbn QualcommBSP/GFX/qcdx8480/qcvss8480.mbn cb696e6dd56a7e5ec2d1b09295c26ac5b6c239f63c6114a66a5839d89d3b1fd1"
)

sha256_file() {
    if command -v sha256sum >/dev/null 2>&1; then
        sha256sum -- "$1" | awk '{print $1}'
    elif command -v shasum >/dev/null 2>&1; then
        shasum -a 256 -- "$1" | awk '{print $1}'
    else
        echo "error: need sha256sum or shasum to verify checksums" >&2
        return 1
    fi
}

# Reference pair from linux-firmware 41a5089b2bc3, also present in ASUS
# build 50616. Verify the file that would win lookup, including updates/.
check_usb4() {
    local name rel file expected actual failed=0
    for name in usb4.bin usb4_v2.bin; do
        case $name in
            usb4.bin)    expected=0f2eb991490ce26b7d3932f2af44987f61e033f5b689e5bf7642f457a13cbb1d ;;
            usb4_v2.bin) expected=2fc59d3dba382135defd85dc303052c85aefb22001f675f33ade0b7f6a52963f ;;
        esac
        rel=$(find_firmware "$dest" "qcom/glymur/$name")
        if [[ -z "$rel" ]]; then
            echo "MISSING  qcom/glymur/$name"
            failed=1
            continue
        fi
        file="$dest/$rel"
        if ! actual=$(case $file in
            *.xz)  xz -dc -- "$file" ;;
            *.zst) zstd -dc -- "$file" ;;
            *)     cat -- "$file" ;;
        esac | sha256_file /dev/stdin) || [[ "$actual" != "$expected" ]]; then
            echo "WRONG    $rel (expected SHA-256 $expected)"
            failed=1
        else
            echo "OK       $rel"
        fi
    done
    return "$failed"
}

file_size() {
    wc -c < "$1" | tr -d '[:space:]'
}

verify_asus_archive() {
    local path=$1 want_size=$2 want_sha=$3 magic actual_size actual_sha
    [[ -f "$path" && -s "$path" ]] || { echo "error: archive not found or empty: $path" >&2; return 1; }
    magic=$(head -c 2 "$path" 2>/dev/null || true)
    [[ "$magic" == MZ ]] || { echo "error: $path is not a Windows SFX archive (missing MZ header)" >&2; return 1; }
    if [[ "${ASUS_FIRMWARE_UNPINNED:-0}" == "1" ]]; then
        return 0
    fi
    actual_size=$(file_size "$path")
    if [[ "$actual_size" != "$want_size" ]]; then
        echo "error: $(basename "$path") size mismatch: got $actual_size bytes, expected $want_size" >&2
        return 1
    fi
    actual_sha=$(sha256_file "$path") || return 1
    if [[ "$actual_sha" != "$want_sha" ]]; then
        echo "error: $(basename "$path") SHA-256 mismatch: got $actual_sha, expected $want_sha" >&2
        return 1
    fi
}

download_https() {
    local url=$1 out=$2
    [[ "$url" == https://* ]] || { echo "error: refusing non-HTTPS URL: $url" >&2; return 1; }
    if command -v curl >/dev/null 2>&1; then
        curl -fL --proto '=https' --retry 4 --retry-connrefused --retry-delay 3 \
            --connect-timeout 20 -C - -o "$out" "$url"
    elif command -v wget >/dev/null 2>&1; then
        wget -c --https-only --tries=4 --waitretry=3 --connect-timeout=20 -O "$out" "$url"
    else
        echo "error: need curl or wget to download ASUS firmware package" >&2
        return 1
    fi
}

fetch_from_asus() {
    local archive=${1:-}
    local url=${ASUS_SOC_URL:-$asus_soc_default_url}
    local want_size=${ASUS_SOC_SIZE:-$asus_soc_default_size}
    local want_sha=${ASUS_SOC_SHA256:-$asus_soc_default_sha256}
    local sevenz workdir extdir cached part entry rel src want have bad=0
    local srcs=()

    sevenz=$(command -v 7z || command -v 7zz || true)
    if [[ -z "$sevenz" ]]; then
        echo "error: need 7z or 7zz to extract ASUS firmware archive (Fedora: sudo dnf install 7zip; Ubuntu/Debian: sudo apt install 7zip)" >&2
        return 1
    fi

    _asus_workdir=$(mktemp -d "${TMPDIR:-/tmp}/glymur-asus-fw.XXXXXX") || return 1
    workdir=$_asus_workdir
    trap 'rm -rf -- "${_asus_workdir:-}"' RETURN EXIT

    if [[ -n "$archive" ]]; then
        verify_asus_archive "$archive" "$want_size" "$want_sha" || return 1
    else
        if [[ -n "${ASUS_CACHE_DIR:-}" ]]; then
            mkdir -p "$ASUS_CACHE_DIR" || return 1
            cached="$ASUS_CACHE_DIR/$asus_soc_file"
        else
            cached="$workdir/$asus_soc_file"
        fi
        if [[ -f "$cached" ]] && verify_asus_archive "$cached" "$want_size" "$want_sha" 2>/dev/null; then
            echo "Using verified cached archive: $cached"
            archive="$cached"
        else
            part="$cached.part"
            echo "Downloading $asus_soc_file from ASUS..."
            if ! download_https "$url" "$part" || ! verify_asus_archive "$part" "$want_size" "$want_sha"; then
                if [[ -f "$part" ]]; then
                    echo "Download verification failed; retrying once from scratch..." >&2
                    rm -f "$part"
                    if ! download_https "$url" "$part" || ! verify_asus_archive "$part" "$want_size" "$want_sha"; then
                        rm -f "$part"
                        return 1
                    fi
                else
                    return 1
                fi
            fi
            mv -f "$part" "$cached"
            archive="$cached"
        fi
    fi

    extdir="$workdir/extracted"
    mkdir -p "$extdir"
    for entry in "${asus_firmware_map[@]}"; do
        read -r _ src _ <<< "$entry"
        srcs+=("$src")
    done

    "$sevenz" x -y -bso0 -bsp0 "-o$extdir" -- "$archive" "${srcs[@]}" || {
        echo "error: failed to extract firmware files from $archive" >&2
        return 1
    }

    # Verify every extracted file before writing anything into DEST.
    for entry in "${asus_firmware_map[@]}"; do
        read -r rel src want <<< "$entry"
        if [[ ! -f "$extdir/$src" || ! -s "$extdir/$src" ]]; then
            echo "error: missing expected file inside archive: $src" >&2
            bad=1
            continue
        fi
        if [[ "${ASUS_FIRMWARE_UNPINNED:-0}" != "1" ]]; then
            have=$(sha256_file "$extdir/$src") || return 1
            if [[ "$have" != "$want" ]]; then
                echo "error: checksum mismatch for $src ($rel): got $have, expected $want" >&2
                bad=1
            fi
        fi
    done
    if (( bad )); then
        echo "error: refusing to install unverified firmware (set ASUS_FIRMWARE_UNPINNED=1 to override)" >&2
        return 1
    fi

    echo "Installing ASUS UX3607OA firmware into $dest"
    for entry in "${asus_firmware_map[@]}"; do
        read -r rel src _ <<< "$entry"
        write_uncompressed "$extdir/$src" "$dest/$rel" || return 1
        printf '  INSTALLED  %s\n' "$rel"
    done

    # Warn if a stale BIOS-312-only updates/board-2.bin override could shadow board.bin.
    local stale_b2="$dest/updates/ath12k/QCC2072/hw1.0/board-2.bin"
    if [[ -f "$stale_b2" && -s "$stale_b2" ]] && ! has_a16_board2 "$stale_b2"; then
        echo "warning: $stale_b2 lacks a bare non-variant A16 entry; remove it so updates/.../board.bin works on BIOS 314+" >&2
    fi

    echo "ASUS board firmware installed. Upstream Wi-Fi/BT/GPU files come from distro linux-firmware and audio topology from firmware/tplg/; run --check to verify the full set."
}

case ${1:---check} in
    --check-usb4)
        [[ $# -eq 1 ]] || { usage >&2; exit 2; }
        check_usb4
        ;;
    --check)
        [[ $# -le 1 ]] || { usage >&2; exit 2; }
        check_all
        ;;
    --from-linux)
        [[ $# -eq 2 ]] || { usage >&2; exit 2; }
        copy_from_linux "$2"
        ;;
    --from-asus)
        [[ $# -le 2 ]] || { usage >&2; exit 2; }
        fetch_from_asus "${2:-}"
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
