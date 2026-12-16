"""Outline tests for the merge. Run with: python -m unittest discover tests"""

import os
import sys
import tempfile
import threading
import unittest

import fitz

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from superfusion.fusion import fuse


class OutlineTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = tmp.name

    def outline(self, *rows, missing=()):
        """Merge one-page PDFs described by (title, level, ticked) rows and
        return the outline as (level, title, page)."""
        entries = []
        for i, (title, level, ticked) in enumerate(rows):
            path = os.path.join(self.dir, f"{title}.pdf")
            if title not in missing:
                with fitz.open() as doc:
                    doc.new_page()
                    doc.save(path)
            entries.append({"seq": str(i), "path": path, "level": level,
                            "bookmark": ticked, "title": title})
        output = os.path.join(self.dir, "out.pdf")
        fuse(entries, output, threading.Event(), lambda tag, msg: None)
        with fitz.open(output) as doc:
            return [tuple(item) for item in doc.get_toc()]

    def test_outline_follows_nesting(self):
        self.assertEqual(
            self.outline(("A", 1, True), ("B", 2, True), ("C", 3, True), ("D", 1, True)),
            [(1, "A", 1), (2, "B", 2), (3, "C", 3), (1, "D", 4)])

    def test_child_of_unticked_parent_moves_up(self):
        self.assertEqual(
            self.outline(("A", 1, False), ("B", 2, True), ("C", 2, True)),
            [(1, "B", 2), (1, "C", 3)])

    def test_unticked_middle_level_is_skipped(self):
        self.assertEqual(
            self.outline(("A", 1, True), ("B", 2, False), ("C", 3, True)),
            [(1, "A", 1), (2, "C", 3)])

    def test_child_of_unticked_row_does_not_join_previous_branch(self):
        self.assertEqual(
            self.outline(("A", 1, True), ("B", 1, False), ("C", 2, True)),
            [(1, "A", 1), (1, "C", 3)])

    def test_child_of_missing_file_moves_up(self):
        self.assertEqual(
            self.outline(("A", 1, True), ("B", 2, True), missing=("A",)),
            [(1, "B", 1)])


if __name__ == "__main__":
    unittest.main()
