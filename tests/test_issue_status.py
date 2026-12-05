"""Closed GitHub issues must not be described as still open in documentation."""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "docs/issues/README.md"
SKIP_DIR = {".git", "node_modules", "_site", "vendor", "evidence"}
STATUS_ROW = re.compile(r"^\|\s*#?(\d+)\s*\|\s*(open|closed)\s*\|", re.I | re.M)
ISSUE_REF = re.compile(r"(?:#|issues/)(\d+)\b")
OPEN_CLAIM = re.compile(
    r"still under review|under review in their issues|still tracks|"
    r"do not close the issue|does not close the issue|"
    r"issues? (?:are|is) still open|issue is still open|"
    r"remains (?:an )?open issue|still listed as open|"
    r"ainda (?:está|estão) (?:em revisão|aberta)|em revisão nas issues|"
    r"blocked until(?: the)? issue|bloqueada até a issue",
    re.I,
)


def issue_states():
    text = INDEX.read_text()
    heading = re.search(r"^## Issue status\b", text, re.M)
    if not heading:
        raise AssertionError(f"{INDEX.relative_to(ROOT)} must contain an 'Issue status' table")
    return {int(num): state.lower() for num, state in STATUS_ROW.findall(text[heading.start():])}


def markdown_files():
    for path in ROOT.rglob("*.md"):
        if SKIP_DIR.intersection(path.parts):
            continue
        yield path


def paragraphs(text):
    return [block.strip() for block in re.split(r"\n\s*\n", text) if block.strip()]


class IssueStatus(unittest.TestCase):
    def test_status_table_lists_closed_and_open_states(self):
        states = issue_states()
        self.assertTrue(states, f"{INDEX.relative_to(ROOT)} issue status table is empty")
        self.assertTrue(all(state in {"open", "closed"} for state in states.values()))
        for number in (16, 17, 18, 19, 20, 21):
            self.assertIn(number, states)

    def test_docs_do_not_describe_closed_issues_as_open(self):
        closed = {number for number, state in issue_states().items() if state == "closed"}
        failures = []
        for path in markdown_files():
            for block in paragraphs(path.read_text()):
                mentioned = {int(num) for num in ISSUE_REF.findall(block)} & closed
                if mentioned and OPEN_CLAIM.search(block):
                    relative = path.relative_to(ROOT)
                    ids = ", ".join(f"#{n}" for n in sorted(mentioned))
                    failures.append(f"{relative}: describes closed {ids} as open:\n{block}")
        self.assertEqual(failures, [], "\n\n".join(failures))


if __name__ == "__main__":
    unittest.main()
