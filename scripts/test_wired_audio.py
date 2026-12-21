"""Exercise UCM routing without enabling a real sound card."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
HIFI = ROOT / "tweaks/usr/share/alsa/ucm2/Qualcomm/glymur/HiFi.conf"
HP = ("RX_CODEC_DMA_RX_0 Audio Mixer MultiMedia5", "FU 6 Channel Switch", "Headphone Jack")
MIC = ("MultiMedia6 Mixer TX_CODEC_DMA_TX_3", "SU 35", "Mic Jack")


class WiredAudio(unittest.TestCase):
    def test_verb_routes(self):
        profile = HIFI.read_text()
        for mixer, _, jack in (HP, MIC):
            self.assertIn(f'Control "iface=CARD,name=\'{jack}\'"', profile)
            for value in (0, 1):
                self.assertIn(f'cset "name=\'{mixer}\' {value}"', profile)

    @unittest.skipUnless(shutil.which("alsaucm"), "alsa-utils unavailable")
    def test_optional_devices(self):
        # Substitute only the unavailable hardware queries. Let libasound
        # evaluate the nested conditions and resolve the complete HiFi verb.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ucm.conf").write_text(
                'Syntax 4\nUseCasePath.fixture { Directory "fixture" File "card.conf" }\n')
            (root / "fixture").mkdir()
            shutil.copy(ROOT / "packaging/zenbook-a16-hooks/ucm.conf", root / "fixture/card.conf")
            hifi = root / "Qualcomm/zenbook-a16/HiFi.conf"
            hifi.parent.mkdir(parents=True)
            for missing in ((), HP + MIC, *((control,) for control in HP + MIC)):
                with self.subTest(missing=missing):
                    def condition(match):
                        return 'Type String Empty "' + ('absent' if match[1] in missing else '') + '"'

                    text = re.sub(r'''Type ControlExists\s+Control "(?:iface=CARD,)?name='([^']+)'"''',
                                  condition, HIFI.read_text())
                    hifi.write_text(text.replace("${CardId}", "A16"))
                    result = subprocess.run(["alsaucm", "-c", "a16-fixture", "dump", "text"],
                                            env={**os.environ, "ALSA_CONFIG_UCM2": tmp},
                                            capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    routes = dict(re.findall(r"Device\.(\w+) \{[^}]*?PCM .*?hw:A16,(\d+)", result.stdout))
                    expected = dict(Speaker="0", Mic="1", HDMI0="2", HDMI1="3", HDMI2="6")
                    if not set(HP).intersection(missing):
                        expected["Headphones"] = "4"
                    if not set(MIC).intersection(missing):
                        expected["Headset"] = "5"
                    self.assertEqual(routes, expected)


if __name__ == "__main__":
    unittest.main()
