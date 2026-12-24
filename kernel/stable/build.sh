#!/usr/bin/env bash
# Build the pinned 7.3 final A16/Qualcomm/camera source as a versioned candidate.
set -Eeuo pipefail

usage() {
    cat <<'EOF'
Usage: build.sh [--resume] LINUX_GIT OUTPUT_DIR

LINUX_GIT must be a Linux kernel Git repository containing the recorded base
commit. OUTPUT_DIR must not already exist unless --resume is given. Resume
reuses an unchanged, fully patched worktree and its build objects after a build or
packaging failure. Use the same environment settings as the original build.
The script never changes your current kernel checkout.

Environment:
  JOBS=4          Parallel build jobs. Keep this moderate on the A16.
  BUILD_RPM=1     Build Fedora-installable RPMs (default: 1).
  BUILD_DEB=0     Build Ubuntu/Debian-installable DEBs (default: 0).
  STAGE_BUNDLE=1  Stage portable distro-agnostic bundle (default: 1).
  PACKAGE_REVISION=1  Positive revision; changes uname and package version.
  ARCH=arm64      Kernel architecture.
  CROSS_COMPILE=  Optional cross-compiler prefix.
EOF
}

if [[ ${1:-} == -h || ${1:-} == --help ]]; then
    usage
    exit 0
fi
resume=0
if [[ ${1:-} == --resume ]]; then
    resume=1
    shift
fi
[[ $# -eq 2 ]] || { usage >&2; exit 2; }

[[ -e "$1" ]] || {
    echo "error: Linux checkout does not exist: $1" >&2
    exit 1
}
linux_git=$(realpath "$1")
output=$2
project=$(realpath "$(dirname "${BASH_SOURCE[0]}")/../..")
meta="$project/kernel/stable/build.json"
patch_dir="$project/patches/stable"
jobs=${JOBS:-4}
build_rpm=${BUILD_RPM:-1}
build_deb=${BUILD_DEB:-0}
stage_bundle=${STAGE_BUNDLE:-1}
revision=${PACKAGE_REVISION:-1}
local_version="-a16pkg${revision}+"
export ARCH=${ARCH:-arm64}
export CROSS_COMPILE=${CROSS_COMPILE:-}

# Accept a non-bare checkout or a bare repository; both are valid inputs
# because the worktree is created from the recorded base commit, not HEAD.
if [[ "$(git -C "$linux_git" rev-parse --is-inside-work-tree 2>/dev/null)" != true ]] \
    && [[ "$(git -C "$linux_git" rev-parse --is-bare-repository 2>/dev/null)" != true ]]; then
    echo "error: not a Git checkout or bare repository: $linux_git" >&2
    exit 1
fi
if [[ "$resume" == 1 ]]; then
    [[ -f "$output/source/.git" ]] || {
        echo "error: --resume requires an existing source worktree in $output/source" >&2
        exit 1
    }
else
    [[ ! -e "$output" ]] || {
        echo "error: output directory already exists: $output (use --resume to retry)" >&2
        exit 1
    }
fi
[[ "$jobs" =~ ^[1-9][0-9]*$ ]] || { echo "error: JOBS must be a positive integer" >&2; exit 1; }
[[ "$build_rpm" == 0 || "$build_rpm" == 1 ]] || { echo "error: BUILD_RPM must be 0 or 1" >&2; exit 1; }
[[ "$build_deb" == 0 || "$build_deb" == 1 ]] || { echo "error: BUILD_DEB must be 0 or 1" >&2; exit 1; }
[[ "$stage_bundle" == 0 || "$stage_bundle" == 1 ]] || { echo "error: STAGE_BUNDLE must be 0 or 1" >&2; exit 1; }

[[ "$revision" =~ ^[1-9][0-9]*$ ]] || { echo "error: PACKAGE_REVISION must be a positive integer" >&2; exit 1; }

for command in git make python3 sha256sum dtc fdtget; do
    command -v "$command" >/dev/null || { echo "error: missing command: $command" >&2; exit 1; }
done
# Without pahole, olddefconfig silently drops the BTF settings.
command -v pahole >/dev/null || {
    echo "error: pahole is required (Fedora: sudo dnf install dwarves; Ubuntu: sudo apt install pahole)" >&2
    exit 1
}
if [[ "$build_rpm" == 1 ]]; then
    for command in rpmbuild rpm; do
        command -v "$command" >/dev/null || {
            echo "error: $command is required (Fedora: sudo dnf install rpm-build rpm)" >&2
            exit 1
        }
    done
fi
if [[ "$build_deb" == 1 ]]; then
    command -v dpkg-deb >/dev/null || { echo 'error: dpkg-deb is required' >&2; exit 1; }
fi

base=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["base"])' "$meta")
expected_tree=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["source_tree"])' "$meta")
baseline_release=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["release"])' "$meta")
expected_release="${baseline_release%+}${local_version}"

git -C "$linux_git" cat-file -e "$base^{commit}" 2>/dev/null || {
    echo "error: the Linux repository does not contain base commit $base" >&2
    exit 1
}
python3 "$project/kernel/stable/replay.py" "$linux_git"

mkdir -p "$output"
output=$(realpath "$output")
source_tree="$output/source"
object_dir="$output/build"
bundle="$output/bundle"
payload="$bundle"
[[ "$stage_bundle" == 1 ]] || payload="$output/package-input"

if [[ "$resume" == 1 ]]; then
    [[ "$(git -C "$source_tree" rev-parse --path-format=absolute --git-common-dir)" == \
       "$(git -C "$linux_git" rev-parse --path-format=absolute --git-common-dir)" ]] || {
        echo "error: source worktree belongs to a different Linux repository" >&2
        exit 1
    }
    source_status=$(git -C "$source_tree" ls-files --others --exclude-standard)
    [[ -z "$source_status" && \
       ! -d "$(git -C "$source_tree" rev-parse --git-path rebase-apply)" ]] \
       && git -C "$source_tree" diff --quiet || {
        echo "error: cannot resume a modified worktree or unfinished patch application" >&2
        exit 1
    }
    echo "Resuming with existing source and build objects..."
else
    echo "Creating an isolated source worktree..."
    git -C "$linux_git" worktree add --detach "$source_tree" "$base"
    while IFS= read -r patch; do
        [[ -n "$patch" ]] || continue
        git -C "$source_tree" apply --index "$patch_dir/$patch"
    done < "$patch_dir/series"
fi

actual_tree=$(git -C "$source_tree" write-tree)
[[ "$actual_tree" == "$expected_tree" && "$(git -C "$source_tree" rev-parse HEAD)" == "$base" ]] || {
    echo "error: patched source tree is $actual_tree; expected $expected_tree (resume requires completed patch application)" >&2
    exit 1
}

mkdir -p "$object_dir"
if [[ "$resume" == 0 || ! -s "$object_dir/.config" ]]; then
    cp "$project/kernel/stable/config" "$object_dir/.config"
fi
make -C "$source_tree" O="$object_dir" LOCALVERSION="$local_version" olddefconfig
while IFS= read -r setting; do
    grep -Fxq -- "$setting" "$object_dir/.config" || {
        echo "error: required A16 setting lost after olddefconfig: $setting" >&2
        exit 1
    }
done < "$project/kernel/stable/required.config"
release=$(make -s -C "$source_tree" O="$object_dir" LOCALVERSION="$local_version" kernelrelease)
[[ "$release" == "$expected_release" ]] || {
    echo "error: kernel release is $release; expected $expected_release" >&2
    exit 1
}

echo "Building $release with $jobs jobs..."
make -C "$source_tree" O="$object_dir" LOCALVERSION="$local_version" -j"$jobs" Image modules dtbs

echo "Verifying built device tree..."
dtb_file="$object_dir/arch/arm64/boot/dts/qcom/glymur-asus-zenbook-a16-ux3607oa.dtb"
[[ -s "$dtb_file" ]] || {
    echo "error: built DTB not found: $dtb_file" >&2
    exit 1
}
dtc_bin="dtc"
if [[ -x "$object_dir/scripts/dtc/dtc" ]]; then
    dtc_bin="$object_dir/scripts/dtc/dtc"
fi
"$dtc_bin" -I dtb -O dts "$dtb_file" >/dev/null 2>&1 || {
    echo "error: failed to decompile built DTB with $dtc_bin: $dtb_file" >&2
    exit 1
}

# PDC pins 182 (lid) and 192 (EC) must reach GIC INTIDs 4147 and 4157.
# Before d793f5346645 GIC adds 32 to SPI numbers. The newer PDC driver
# expects absolute interrupt IDs for this bank. Check the compiled tree.
ranges=$(fdtget -t u "$dtb_file" /soc@0/interrupt-controller@b220000 qcom,pdc-ranges)
read -ra cells <<< "$ranges"
for ((i=0; i+2<${#cells[@]}; i+=3)); do
    if [[ ${cells[i]} == 171 && ${cells[i+1]} == 4104 && ${cells[i+2]} == 36 ]]; then
        break
    fi
done
if (( i+2 >= ${#cells[@]} || ${#cells[@]} % 3 )); then
    echo "error: expected PDC range <171 4104 36> for this stable kernel (lid and EC interrupts)" >&2
    exit 1
fi

if [[ "$stage_bundle" == 1 || "$build_rpm" == 1 || "$build_deb" == 1 ]]; then
    echo "Staging versioned build at $payload..."
    mkdir -p "$payload"
    # BTF needs a build with debug info. Strip that from the packaged modules; BTF stays.
    make -C "$source_tree" O="$object_dir" LOCALVERSION="$local_version" \
        INSTALL_MOD_PATH="$payload" INSTALL_MOD_STRIP=1 modules_install
    install -Dm644 "$object_dir/arch/arm64/boot/Image" "$payload/vmlinuz-$release"
    install -Dm644 "$dtb_file" "$payload/glymur-asus-zenbook-a16-ux3607oa.dtb"
    ln -sf "glymur-asus-zenbook-a16-ux3607oa.dtb" "$payload/$release.dtb"
    install -Dm644 "$object_dir/.config" "$payload/config-$release"
    rm -f "$payload/lib/modules/$release/build" "$payload/lib/modules/$release/source"
    # Reuse the kernel's external-module header packager, as the Arch recipe does.
    headers_arg=$(python3 -c 'import shlex,sys; print(shlex.quote(sys.argv[1]))' "$payload/lib/modules/$release/build")
    make -C "$source_tree" O="$object_dir" LOCALVERSION="$local_version" run-command \
        KBUILD_RUN_COMMAND="\$(srctree)/scripts/package/install-extmod-build $headers_arg"
    install -m644 "$object_dir/.config" "$object_dir/System.map" "$payload/lib/modules/$release/build/"
    python3 "$project/packaging/zenbook-a16-kernel/package.py" metadata "$payload" "$meta" "$revision"
    install -d "$payload/usr/share/doc/linux-zenbook-a16"
    printf '%s\n' "$release" > "$payload/usr/share/doc/linux-zenbook-a16/kernel-release"
    install -Dm755 "$project/iso/glymur-fetch-firmware.sh" "$payload/glymur-fetch-firmware.sh"
    cp -a "$project/packaging" "$project/tweaks" "$payload/"
    mkdir -p "$payload/modules"
    ln -sfn "../lib/modules/$release" "$payload/modules/$release"
fi

if [[ "$build_rpm" == 1 ]]; then
    python3 "$project/packaging/zenbook-a16-kernel/package.py" build fedora "$payload" "$bundle/rpms"
fi
if [[ "$build_deb" == 1 ]]; then
    python3 "$project/packaging/zenbook-a16-kernel/package.py" build ubuntu "$payload" "$bundle/debs"
fi

if [[ -d "$bundle" ]]; then
    (
        cd "$bundle"
        find . -type f ! -name SHA256SUMS -print0 | sort -z | xargs -0 sha256sum > SHA256SUMS
    )
fi

rpm_summary="not requested (BUILD_RPM=0)"
[[ "$build_rpm" == 1 ]] && rpm_summary=$bundle/rpms
deb_summary="not requested (BUILD_DEB=0)"
[[ "$build_deb" == 1 ]] && deb_summary=$bundle/debs
bundle_summary="not staged (STAGE_BUNDLE=0)"
[[ "$stage_bundle" == 1 ]] && bundle_summary=$bundle
cat <<EOF

Build complete: $release
  Portable bundle:    $bundle_summary
  Fedora RPMs:        $rpm_summary
  Ubuntu/Debian DEBs: $deb_summary

Nothing was installed or selected for boot. Review packaging/zenbook-a16-kernel/README.md
before installing all three packages together. Live initramfs generation is separate.
EOF
