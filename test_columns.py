import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import build
import pages


def load_js(path):
    return json.loads(path.read_text(encoding="utf8").split("=", 1)[1][:-1])


class ColumnTests(unittest.TestCase):
    def test_added_reordered_and_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            out = root / "tables"
            out.mkdir()
            folder = root / "options"
            folder.mkdir()
            (root / "index.html").write_text("<header></header>")
            with patch.multiple(build, root=root, out=out, size=1,
                                base_columns={"options": ["Date", "Close"]}):
                (folder / "old.csv").write_text("Date,Close\n2025-01-01,10\n")
                build.update(build.scan())
                (folder / "added.csv").write_text("Volume,Date,Close\n8,2025-01-01,15\n")
                (folder / "partial.csv").write_text("Date,Volume\n2025-01-01,12\n")
                build.update(build.scan())
                build.update(build.scan())
                pages.main()
                expected = [["2025-01-01", "10", ""], ["2025-01-01", "15", "8"],
                            ["2025-01-01", "", "12"]]
                for directory in (out, root / "dist/tables"):
                    table = load_js(directory / "catalog.js")["tables"][0]
                    self.assertEqual(table["columns"], ["Date", "Close", "Volume"])
                    self.assertEqual(table["count"], 3)
                    self.assertCountEqual([load_js(directory / f"0-{i}.js")[0]
                                           for i in range(3)], expected)
                html = (root / "dist/data/options/2025-01-01/index.html").read_text()
                lines = html.split("<pre>")[1].split("</pre>")[0].splitlines()
                self.assertEqual(lines[0], "Date,Close,Volume")
                self.assertCountEqual(lines[1:], [",".join(row) for row in expected])
