"""Check the public manifest and the complete numbered catalog."""

import re
import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[2]))
from WSP_framework import PROTOCOLS


FRAMEWORK = Path(__file__).resolve().parents[1]
SOURCE = FRAMEWORK / "src"


class TestFrameworkCoherence(unittest.TestCase):
    def test_protocol_files_exist(self):
        for name, path in PROTOCOLS.items():
            with self.subTest(protocol=name):
                self.assertTrue((FRAMEWORK / path).is_file(), path)

    def test_structural_compliance(self):
        index = (SOURCE / "WSP_MASTER_INDEX.md").read_text(encoding="utf-8")
        numbers = {int(path.name.split("_")[1]) for path in SOURCE.glob("WSP_[0-9]*.md")}
        entry = "WSP_00_Zen_State_Attainment_Protocol.md"
        self.assertTrue((SOURCE / entry).is_file())
        self.assertIn(entry, index)
        rows = re.findall(r"^\|\s*WSP\s+(\d+)\s*\|", index, re.MULTILINE)
        self.assertCountEqual(map(int, rows), numbers - {0})

    def test_cross_reference_validation(self):
        index = (SOURCE / "WSP_MASTER_INDEX.md").read_text(encoding="utf-8")
        rows = dict(re.findall(r"^\| WSP (\d+) \| [^|]+ \| ([^|]+) \|", index, re.MULTILINE))
        for number in ("9", "35", "55", "59"):
            with self.subTest(number=number):
                path, = SOURCE.glob(f"WSP_{number}_*.md")
                header = path.read_text(encoding="utf-8").splitlines()[1]
                self.assertEqual(header, f"- **Status:** {rows[number]}")


if __name__ == "__main__":
    unittest.main()
