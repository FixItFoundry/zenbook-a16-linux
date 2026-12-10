#!/usr/bin/env python3
"""Exercise firmware checks and CPU-profile errors without touching host sysfs."""
import os
import hashlib
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[1]


class BuildManifestChecks(unittest.TestCase):
    def test_current_build_inputs_match_recorded_checksums(self):
        for build in ("stable", "rc"):
            manifest = REPO / "kernel" / build / "SHA256SUMS"
            for line in manifest.read_text().splitlines():
                expected, name = line.split("  ", 1)
                with self.subTest(build=build, file=name):
                    self.assertEqual(hashlib.sha256((REPO / name).read_bytes()).hexdigest(), expected)


class FirmwareChecks(unittest.TestCase):
    def test_current_board_files_copy_and_missing_rampatch(self):
        required = [
            "ath12k/QCC2072/hw1.0/board-2.bin",
            "ath12k/QCC2072/hw1.0/firmware-2.bin",
            "qca/ornbtfw11.tlv", "qca/ornnv11.bin", "qca/ornbcscal11.bin",
            "qcom/gen80100_sqe.fw.xz", "qcom/gen80100_gmu.bin.zst",
            "qcom/glymur/ASUSTeK/UX3607OA/qcadsp8480.mbn",
            "qcom/glymur/ASUSTeK/UX3607OA/adsp_dtbs.elf",
            "qcom/glymur/ASUSTeK/UX3607OA/qccdsp8480.mbn",
            "qcom/glymur/ASUSTeK/UX3607OA/cdsp_dtbs.elf",
            "qcom/glymur/ASUSTeK/UX3607OA/qcvss8480.mbn",
            "qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin",
        ]
        board = b"bus=pci,vendor=17cb,device=1112,subsystem-vendor=105b,subsystem-device=e14f,qmi-chip-id=33"
        tplg = b"\0".join(f"MultiMedia{n} {d}".encode() for n, d in (
            (1, "Playback"), (2, "Capture"), (3, "Playback"), (4, "Playback"),
            (5, "Playback"), (6, "Capture"), (7, "Playback")))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in required:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(board if name.endswith("board-2.bin") else
                                 tplg if name.endswith("-tplg.bin") else b"firmware fixture")
            def check():
                return subprocess.run(
                    ["bash", str(REPO / "iso/glymur-fetch-firmware.sh"), "--check"],
                    env={**os.environ, "DEST": directory}, capture_output=True, text=True)
            self.assertEqual(check().returncode, 0)
            # Use the host cp for fixture bytes; ownership is irrelevant to this check.
            stubs = root / "copy-stubs.sh"
            stubs.write_text('''cp() {
                local arg args=()
                for arg; do
                    [[ "$arg" == --no-preserve=ownership ]] || args+=("$arg")
                done
                command cp "${args[@]}"
            }
''')
            with tempfile.TemporaryDirectory() as destination:
                result = subprocess.run(
                    ["bash", str(REPO / "iso/glymur-fetch-firmware.sh"), "--from-linux", directory],
                    env={**os.environ, "DEST": destination, "BASH_ENV": str(stubs)},
                    capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for name in required:
                    self.assertEqual((Path(destination) / name).read_bytes(), (root / name).read_bytes())
            sqe = root / "qcom/gen80100_sqe.fw.xz"
            wrong_sqe = root / "qcom/gen80500_sqe.fw.xz"
            sqe.rename(wrong_sqe)
            self.assertIn("MISSING  qcom/gen80100_sqe.fw", check().stdout)
            self.assertNotEqual(check().returncode, 0)
            wrong_sqe.rename(sqe)
            rampatch = root / "qca/ornbtfw11.tlv"
            rampatch.rename(root / "qca/hmtbtfw20.tlv")
            result = check()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("MISSING  qca/ornbtfw11.tlv", result.stdout)
            rampatch.touch()
            self.assertNotEqual(check().returncode, 0)
            rampatch.write_bytes(b"firmware fixture")
            self.assertEqual(check().returncode, 0)
            # Stock linux-firmware board-2.bin lacks the A16 entry; board.bin is ath12k's fallback.
            board_path = root / "ath12k/QCC2072/hw1.0/board-2.bin"
            board_path.write_bytes(board.replace(b"e14f", b"e15a"))
            result = check()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("WRONG    ath12k/QCC2072/hw1.0/board-2.bin: no A16 board data", result.stdout)
            (root / "ath12k/QCC2072/hw1.0/board.bin").write_bytes(b"board data")
            self.assertEqual(check().returncode, 0)
            # The pre-Nov-27 repo topology fed the speakers from a MultiMedia2 playback PCM.
            tplg_path = root / "qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin"
            tplg_path.write_bytes(tplg.replace(b"MultiMedia2 Capture", b"MultiMedia2 Playback"))
            result = check()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("no 'MultiMedia2 Capture'", result.stdout)
            tplg_path.unlink()
            tplg_xz = tplg_path.with_name(tplg_path.name + ".xz")
            tplg_xz.write_bytes(subprocess.run(["xz", "-z", "-c"], input=tplg,
                                               capture_output=True, check=True).stdout)
            self.assertEqual(check().returncode, 0)
            tplg_xz.unlink()
            (root / "qcom/glymur/GLYMUR-CRD-tplg.bin.xz").write_bytes(b"reference board")
            (root / "qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin.xz").symlink_to("GLYMUR-CRD-tplg.bin.xz")
            result = check()
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("MISSING  qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin", result.stdout)

    def _make_firmware_tree(self, root, board_bytes, tplg_bytes, board_ext="", tplg_ext=""):
        def encode(data, ext):
            if ext == ".xz":
                return subprocess.run(["xz", "-z", "-c"], input=data, capture_output=True, check=True).stdout
            if ext == ".zst":
                return subprocess.run(["zstd", "-q", "-c"], input=data, capture_output=True, check=True).stdout
            return data

        required = [
            "ath12k/QCC2072/hw1.0/firmware-2.bin",
            "qca/ornbtfw11.tlv", "qca/ornnv11.bin", "qca/ornbcscal11.bin",
            "qcom/gen80100_sqe.fw.xz", "qcom/gen80100_gmu.bin.zst",
            "qcom/glymur/ASUSTeK/UX3607OA/qcadsp8480.mbn",
            "qcom/glymur/ASUSTeK/UX3607OA/adsp_dtbs.elf",
            "qcom/glymur/ASUSTeK/UX3607OA/qccdsp8480.mbn",
            "qcom/glymur/ASUSTeK/UX3607OA/cdsp_dtbs.elf",
            "qcom/glymur/ASUSTeK/UX3607OA/qcvss8480.mbn",
        ]
        for name in required:
            p = root / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(b"firmware fixture")
        b2 = root / f"ath12k/QCC2072/hw1.0/board-2.bin{board_ext}"
        b2.parent.mkdir(parents=True, exist_ok=True)
        b2.write_bytes(encode(board_bytes, board_ext))
        tp = root / f"qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin{tplg_ext}"
        tp.parent.mkdir(parents=True, exist_ok=True)
        tp.write_bytes(encode(tplg_bytes, tplg_ext))

    def test_updates_precedence_shadowing_and_crd_symlinks(self):
        a16_board = b"bus=pci,vendor=17cb,device=1112,subsystem-vendor=105b,subsystem-device=e14f,qmi-chip-id=33"
        stock_board = a16_board.replace(b"e14f", b"e15a")
        good_tplg = b"\0".join(f"MultiMedia{n} {d}".encode() for n, d in (
            (1, "Playback"), (2, "Capture"), (3, "Playback"), (4, "Playback"),
            (5, "Playback"), (6, "Capture"), (7, "Playback")))
        script = str(REPO / "iso/glymur-fetch-firmware.sh")

        def run_fw(dest, *args, extra_env=None):
            env = {**os.environ, "DEST": str(dest)}
            if extra_env:
                env.update(extra_env)
            return subprocess.run(["bash", script, *args], env=env, capture_output=True, text=True)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            # Base has stock board-2.bin in all three formats (raw, .zst, .xz) and CRD symlink.
            self._make_firmware_tree(root, stock_board, good_tplg, board_ext=".xz", tplg_ext=".xz")
            (root / "ath12k/QCC2072/hw1.0/board-2.bin").write_bytes(stock_board)
            (root / "ath12k/QCC2072/hw1.0/board-2.bin.zst").write_bytes(
                subprocess.run(["zstd", "-q", "-c"], input=stock_board, capture_output=True, check=True).stdout)
            crd = root / "qcom/glymur/GLYMUR-CRD-tplg.bin"
            crd.write_bytes(b"crd")
            (root / "qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin.xz").unlink()
            (root / "qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin").symlink_to(str(crd))

            # Compressed .xz in updates/ is shadowed by raw or .zst in base -> must FAIL (AC3).
            upd_b2_xz = root / "updates/ath12k/QCC2072/hw1.0/board-2.bin.xz"
            upd_b2_xz.parent.mkdir(parents=True, exist_ok=True)
            upd_b2_xz.write_bytes(
                subprocess.run(["xz", "-z", "-c"], input=a16_board, capture_output=True, check=True).stdout)
            upd_tp_xz = root / "updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin.xz"
            upd_tp_xz.parent.mkdir(parents=True, exist_ok=True)
            upd_tp_xz.write_bytes(
                subprocess.run(["xz", "-z", "-c"], input=good_tplg, capture_output=True, check=True).stdout)
            res = run_fw(root, "--check")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("WRONG    ath12k/QCC2072/hw1.0/board-2.bin", res.stdout)
            self.assertIn("MISSING  qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin", res.stdout)

            # Removing raw base still leaves .zst in base shadowing updates/*.xz -> still FAIL (AC3).
            (root / "ath12k/QCC2072/hw1.0/board-2.bin").unlink()
            res = run_fw(root, "--check")
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("WRONG    ath12k/QCC2072/hw1.0/board-2.bin.zst", res.stdout)

            # Uncompressed overrides in updates/ beat raw, .zst, .xz, and absolute CRD symlink (AC1, AC2).
            (root / "ath12k/QCC2072/hw1.0/board-2.bin").write_bytes(stock_board)
            (root / "updates/ath12k/QCC2072/hw1.0/board-2.bin").write_bytes(a16_board)
            (root / "updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin").write_bytes(good_tplg)
            res = run_fw(root, "--check")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertIn("OK       updates/ath12k/QCC2072/hw1.0/board-2.bin", res.stdout)
            self.assertIn("OK       updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin", res.stdout)

            # board.bin fallback in updates/ passes when board-2.bin is stock (AC4).
            (root / "updates/ath12k/QCC2072/hw1.0/board-2.bin").unlink()
            upd_b2_xz.unlink()
            (root / "updates/ath12k/QCC2072/hw1.0/board.bin").write_bytes(b"a16-bdf")
            res = run_fw(root, "--check")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_install_updates_migrate_and_from_linux_roundtrip(self):
        a16_board = b"bus=pci,vendor=17cb,device=1112,subsystem-vendor=105b,subsystem-device=e14f,qmi-chip-id=33"
        stock_board = a16_board.replace(b"e14f", b"e15a")
        good_tplg = b"\0".join(f"MultiMedia{n} {d}".encode() for n, d in (
            (1, "Playback"), (2, "Capture"), (3, "Playback"), (4, "Playback"),
            (5, "Playback"), (6, "Capture"), (7, "Playback")))
        script = str(REPO / "iso/glymur-fetch-firmware.sh")

        with tempfile.TemporaryDirectory() as directory:
            tmp = Path(directory)
            stubs = tmp / "copy-stubs.sh"
            stubs.write_text('''cp() {
                local arg args=()
                for arg; do [[ "$arg" == --no-preserve=ownership ]] || args+=("$arg"); done
                command cp "${args[@]}"
            }\n''')

            # 1. --install-updates decompresses .xz and .zst, cleans stale siblings, sets 0644 (AC5).
            src_xz = tmp / "src-xz"
            self._make_firmware_tree(src_xz, a16_board, good_tplg, board_ext=".xz", tplg_ext=".zst")
            dest = tmp / "dest"
            stale_xz = dest / "updates/ath12k/QCC2072/hw1.0/board-2.bin.xz"
            stale_zst = dest / "updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin.zst"
            stale_xz.parent.mkdir(parents=True)
            stale_zst.parent.mkdir(parents=True)
            stale_xz.write_bytes(b"stale")
            stale_zst.write_bytes(b"stale")
            res = subprocess.run(["bash", script, "--install-updates", str(src_xz)],
                                 env={**os.environ, "DEST": str(dest)}, capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            out_b2 = dest / "updates/ath12k/QCC2072/hw1.0/board-2.bin"
            out_tp = dest / "updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin"
            self.assertEqual(out_b2.read_bytes(), a16_board)
            self.assertEqual(out_tp.read_bytes(), good_tplg)
            self.assertEqual(out_b2.stat().st_mode & 0o777, 0o644)
            self.assertFalse(stale_xz.exists())
            self.assertFalse(stale_zst.exists())

            # 2. --install-updates rejects stock board-2.bin without board.bin & ignores stale tplg (AC5).
            src_bad = tmp / "src-bad"
            self._make_firmware_tree(src_bad, stock_board, good_tplg.replace(b"MultiMedia2 Capture", b"bad"))
            dest_bad = tmp / "dest-bad"
            res = subprocess.run(["bash", script, "--install-updates", str(src_bad)],
                                 env={**os.environ, "DEST": str(dest_bad)}, capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0)
            self.assertFalse((dest_bad / "updates").exists())

            # 3. --install-updates fails cleanly with zero .tmp.* leftovers on corrupt .xz (AC5).
            src_corrupt = tmp / "src-corrupt"
            self._make_firmware_tree(src_corrupt, stock_board, good_tplg)
            (src_corrupt / "ath12k/QCC2072/hw1.0/board.bin.xz").write_bytes(b"not valid xz stream")
            dest_corrupt = tmp / "dest-corrupt"
            res = subprocess.run(["bash", script, "--install-updates", str(src_corrupt)],
                                 env={**os.environ, "DEST": str(dest_corrupt)}, capture_output=True, text=True)
            self.assertNotEqual(res.returncode, 0)
            self.assertEqual(list(dest_corrupt.rglob(".tmp.*")), [])
            self.assertFalse((dest_corrupt / "updates/ath12k/QCC2072/hw1.0/board.bin").exists())

            # 4. --from-linux preserves updates/ when present and avoids empty updates/ on flat trees (AC6).
            flat_out = tmp / "flat-out"
            res = subprocess.run(["bash", script, "--from-linux", str(src_xz)],
                                 env={**os.environ, "DEST": str(flat_out), "BASH_ENV": str(stubs)},
                                 capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertFalse((flat_out / "updates").exists())

            host = tmp / "host-fw"
            self._make_firmware_tree(host, stock_board, good_tplg, board_ext=".xz", tplg_ext=".xz")
            (host / "updates/ath12k/QCC2072/hw1.0").mkdir(parents=True)
            (host / "updates/ath12k/QCC2072/hw1.0/board-2.bin").write_bytes(a16_board)
            staged = tmp / "staged-from-host"
            res = subprocess.run(["bash", script, "--from-linux", str(host)],
                                 env={**os.environ, "DEST": str(staged), "BASH_ENV": str(stubs)},
                                 capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual((staged / "updates/ath12k/QCC2072/hw1.0/board-2.bin").read_bytes(), a16_board)

            # 5. --migrate-updates rescues shadowed updates/*.xz next to stock .zst in base (AC7).
            mig = tmp / "mig-fw"
            self._make_firmware_tree(mig, stock_board, good_tplg, board_ext=".zst", tplg_ext=".xz")
            sh_xz = mig / "updates/ath12k/QCC2072/hw1.0/board-2.bin.xz"
            sh_xz.parent.mkdir(parents=True)
            sh_xz.write_bytes(subprocess.run(["xz", "-z", "-c"], input=a16_board, capture_output=True, check=True).stdout)
            res = subprocess.run(["bash", script, "--migrate-updates"],
                                 env={**os.environ, "DEST": str(mig)}, capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual((mig / "updates/ath12k/QCC2072/hw1.0/board-2.bin").read_bytes(), a16_board)
            self.assertFalse(sh_xz.exists())
            self.assertEqual((mig / "updates/qcom/glymur/GLYMUR-ASUS-Zenbook-A16-UX3607OA-tplg.bin").read_bytes(), good_tplg)


class CpuProfileChecks(unittest.TestCase):
    def run_profile(self, break_target=None, profile="balanced"):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for policy in ("policy0", "policy6", "policy12"):
                path = root / policy
                path.mkdir()
                (path / "cpuinfo_max_freq").write_text("4723200\n")
                (path / "scaling_max_freq").write_text("4723200\n")
                (path / "boost").write_text("1\n")
            if break_target:
                path = root / break_target
                path.unlink()
                path.mkdir()  # A write fails even when tests run as root.
            script = root / "profile.sh"
            script.write_text((REPO / "tweaks/usr/local/bin/glymur-cpu-profile.sh").read_text()
                              .replace("CPUFREQ=/sys/devices/system/cpu/cpufreq", f'CPUFREQ="{root}"'))
            logger = root / "logger"
            logger.write_text("#!/bin/sh\nexit 0\n")
            logger.chmod(0o755)
            result = subprocess.run(["bash", str(script), profile], text=True, capture_output=True,
                                    env={**os.environ, "PATH": f"{root}:{os.environ['PATH']}"})
            limits = [(root / p / "scaling_max_freq").read_text().strip()
                      for p in ("policy0", "policy6", "policy12")
                      if (root / p / "scaling_max_freq").is_file()]
            return result, limits

    def test_balanced_caps_are_applied(self):
        result, limits = self.run_profile()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(limits, ["2918400", "3628800", "3628800"])

    def test_powersave_and_performance_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "boost").write_text("0\n")
            for policy, ceil, bfreqs in (
                ("policy0", "3609600", ""),
                ("policy6", "4723200", "4569600 4723200\n"),
                ("policy12", "4723200", "4569600 4723200\n"),
            ):
                path = root / policy
                path.mkdir()
                (path / "cpuinfo_max_freq").write_text(f"{ceil}\n")
                (path / "scaling_max_freq").write_text(f"{ceil}\n")
                (path / "boost").write_text("0\n")
                (path / "scaling_boost_frequencies").write_text(bfreqs)
            script = root / "profile.sh"
            script.write_text((REPO / "tweaks/usr/local/bin/glymur-cpu-profile.sh").read_text()
                              .replace("CPUFREQ=/sys/devices/system/cpu/cpufreq", f'CPUFREQ="{root}"'))
            logger = root / "logger"
            logger.write_text("#!/bin/sh\nexit 0\n")
            logger.chmod(0o755)
            env = {**os.environ, "PATH": f"{root}:{os.environ['PATH']}"}

            # powersave: boost already 0 (no-op skip), caps applied
            res = subprocess.run(["bash", str(script), "powersave"], text=True, capture_output=True, env=env)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual([(root / p / "scaling_max_freq").read_text().strip() for p in ("policy0", "policy6", "policy12")],
                             ["2073600", "2400000", "2400000"])

            # performance: policy0 has no boost OPPs and stays 0; policy6/12 enable boost
            res = subprocess.run(["bash", str(script), "performance"], text=True, capture_output=True, env=env)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual([(root / p / "scaling_max_freq").read_text().strip() for p in ("policy0", "policy6", "policy12")],
                             ["3609600", "4723200", "4723200"])
            self.assertEqual((root / "policy0" / "boost").read_text().strip(), "0")
            self.assertEqual((root / "policy6" / "boost").read_text().strip(), "1")
            self.assertEqual((root / "policy12" / "boost").read_text().strip(), "1")

    def test_write_failures_never_report_success(self):
        for target, profile in (("policy6/scaling_max_freq", "balanced"),
                                ("policy6/boost", "balanced"),
                                ("policy6/scaling_max_freq", "reset")):
            with self.subTest(target=target, profile=profile):
                result, _ = self.run_profile(target, profile)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("applied", result.stdout)
                self.assertNotIn("reset: all policies", result.stdout)


if __name__ == "__main__":
    unittest.main()
