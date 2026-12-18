"""Generate script-free HTML with CSV records and ordinary navigation links."""
import csv
import html
import io
from collections import defaultdict
from datetime import datetime
from functools import lru_cache

escape = html.escape


@lru_cache(None)
def iso(value):
    value = value.strip()
    for fmt in ("%d-%b-%Y", "%d %b %Y", "%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    return "undated"


def start(title):
    safe = escape(title)
    return (f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{safe}</title>'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<style>body{font:16px/1.6 system-ui;margin:2rem;color:#10283f}'
            'a{color:#006f64}pre{font-size:14px}</style>'
            f'<a href="/">Viewer</a> / <a href="/data/">All datasets</a><h1>{safe}</h1>')


def index(directory, title, links):
    directory.mkdir(parents=True, exist_ok=True)
    items = ''.join(f'<li><a href="{url}">{escape(label)}</a></li>' for url, label in links)
    (directory / "index.html").write_text(start(title) + '<ul>' + items + '</ul></html>', encoding="utf8")


class Reader:
    def __init__(self, site):
        self.root = site / "data"
        self.links = []
        self.counts = defaultdict(int)

    def append(self, folder, columns, rows):
        daily = folder == "options"
        date = columns.index("Date") if "Date" in columns else None
        buffers = {}
        for row in rows:
            key = iso(row[date]) if date is not None else "undated"
            if not daily and key != "undated":
                key = key[:4]
            if key not in buffers:
                stream = io.StringIO()
                buffers[key] = stream, csv.writer(stream, lineterminator="\n")
            buffers[key][1].writerow(row)
            self.counts[folder, key] += 1
        for key, (stream, _) in buffers.items():
            path = self.root / folder / key / "index.html"
            path.parent.mkdir(parents=True, exist_ok=True)
            new = not path.exists()
            with path.open("a", encoding="utf8", newline="") as f:
                if new:
                    f.write(start(f"NIFTY | {folder} | {key}"))
                    f.write(f'<a href="../">All dates for {escape(folder)}</a>')
                    header = io.StringIO()
                    csv.writer(header, lineterminator="\n").writerow(columns)
                    f.write('<p>CSV records in source order. Duplicate rows are retained.</p><pre>' + escape(header.getvalue(), quote=False))
                f.write(escape(stream.getvalue(), quote=False))

    def finish(self, tables):
        for table in tables:
            folder = table["folder"]
            keys = sorted((k for f,k in self.counts if f == folder), reverse=True)
            total = sum(self.counts[folder,k] for k in keys)
            if total != table["count"]:
                raise ValueError(folder)
            links = []
            years = defaultdict(list)
            for key in keys:
                path = self.root / folder / key / "index.html"
                with path.open("a", encoding="utf8") as f:
                    f.write("</pre></html>")
                label = f"{key} ({self.counts[folder,key]:,} rows)"
                if folder == "options":
                    years[key[:4]].append((f"../{key}/", label))
                else:
                    links.append((key + "/", label))
            for year, days in years.items():
                index(self.root / folder / year, f"NIFTY options | {year}", days)
                links.append((year + "/", year))
            index(self.root / folder, "NIFTY | " + folder, links)
            self.links.append((folder + "/", f"{folder} ({total:,} rows)"))
        index(self.root, "NIFTY datasets by year and trading date", self.links)
