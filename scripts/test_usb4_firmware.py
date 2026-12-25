"""Optional firmware check with synthetic images only."""
import hashlib
import lzma
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class RouterImages(unittest.TestCase):
    def test_usb4_lookup(self):
        script = Path(__file__).resolve().parents[1] / "iso/glymur-fetch-firmware.sh"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tool = root / script.name
            image = root / "qcom/glymur"
            image.mkdir(parents=True)
            override = root / "updates/qcom/glymur"
            override.mkdir(parents=True)
            # Substitute only the expected hashes, never a firmware payload.
            tool.write_text(script.read_text().replace(
                "0f2eb991490ce26b7d3932f2af44987f61e033f5b689e5bf7642f457a13cbb1d",
                hashlib.sha256(b"legacy").hexdigest()).replace(
                "2fc59d3dba382135defd85dc303052c85aefb22001f675f33ade0b7f6a52963f",
                hashlib.sha256(b"v2").hexdigest()))

            def check(ok, message):
                result = subprocess.run(["bash", str(tool), "--check-usb4"],
                                        env={**os.environ, "DEST": tmp}, capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, ok, result.stdout + result.stderr)
                self.assertIn(message, result.stdout)

            check(False, "MISSING  qcom/glymur/usb4_v2.bin")
            (image / "usb4.bin.xz").write_bytes(lzma.compress(b"legacy"))
            (image / "usb4_v2.bin.zst").write_bytes(
                subprocess.check_output(["zstd", "-qc"], input=b"v2"))
            check(True, "OK       qcom/glymur/usb4.bin.xz")
            (override / "usb4.bin").write_bytes(b"v2")
            check(False, "WRONG    updates/qcom/glymur/usb4.bin")
            (override / "usb4.bin").write_bytes(b"legacy")
            check(True, "OK       updates/qcom/glymur/usb4.bin")
            (image / "usb4_v2.bin.zst").write_bytes(b"broken")
            check(False, "WRONG    qcom/glymur/usb4_v2.bin.zst")


if __name__ == "__main__":
    unittest.main()
