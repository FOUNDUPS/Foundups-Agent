"""WSP 81 §2.3 backup checks against the canonical Framework inventory."""

import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "WSP_framework" / "src"
BACKUP = ROOT / "WSP_knowledge" / "src"
INDEX = "WSP_MASTER_INDEX.md"
CONTRACT = "WSP_97_System_Execution_Prompting_Protocol.json"

# Record reviewed annexes here only when an active parent explicitly
# incorporates them. A reference or an annex's own parent claim is insufficient.
NORMATIVE_ATTACHMENTS: dict[str, tuple[str, ...]] = {}


def governed_files(source, attachments):
    index = (source / INDEX).read_text(encoding="utf-8")
    names = {INDEX, CONTRACT}
    names.update(path.name for path in source.glob("WSP_[0-9]*.md"))
    # The entry table also catalogs unnumbered canonical sources.
    names.update(re.findall(
        r"^\| \*\*([^/|]+\.md)\*\* \| [^|]+ \| Active \|", index, re.MULTILINE
    ))
    for parent, annexes in attachments.items():
        if parent not in names:
            raise ValueError(f"Unknown normative parent: {parent}")
        names.update(annexes)
    return names


def mirror_issues(source, backup, attachments):
    names = governed_files(source, attachments)
    issues = {path.name for path in backup.glob("WSP_[0-9]*.md")} - names
    for name in names:
        original = source / name
        copy = backup / name
        if not original.is_file() or not copy.is_file() or original.read_bytes() != copy.read_bytes():
            issues.add(name)
    return issues


class TestKnowledgeCoherence(unittest.TestCase):
    def test_governed_files_match(self):
        self.assertEqual(mirror_issues(SOURCE, BACKUP, NORMATIVE_ATTACHMENTS), set())

    def test_backup_boundary(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "source"
            backup = Path(directory) / "backup"
            parent = "WSP_1_Example.md"
            annex = "Example_Annex.md"
            attachments = {parent: (annex,)}
            for root in (source, backup):
                root.mkdir()
                (root / INDEX).write_text("| **WSP_CORE.md** | Core | Active |", encoding="utf-8")
                (root / CONTRACT).write_text("{}", encoding="utf-8")
                (root / "WSP_CORE.md").write_text("Core", encoding="utf-8")
                (root / parent).write_text(f"Active. Normative annex: {annex}", encoding="utf-8")
                (root / annex).write_text("Required", encoding="utf-8")

            (source / "WSP_Operations.md").write_text("Operational note", encoding="utf-8")
            self.assertEqual(mirror_issues(source, backup, attachments), set())
            for name in (parent, annex, "WSP_CORE.md", CONTRACT):
                with self.subTest(missing=name):
                    (backup / name).unlink()
                    self.assertEqual(mirror_issues(source, backup, attachments), {name})
                    (backup / name).write_bytes((source / name).read_bytes())


if __name__ == "__main__":
    unittest.main()
