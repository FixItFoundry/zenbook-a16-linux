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
