"""Rebuild the offline tables with python build.py."""
import csv
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent
out = root / "tables"
out.mkdir(exist_ok=True)
size = 10000
base_columns = json.loads((root / "columns.json").read_text(encoding="utf8"))


def read_header(rows, path):
    header = next((row for row in rows if row), [])
    names = [re.sub(r"\s+", " ", name.strip()) for name in header]
    if "" in names or len(set(names)) != len(names):
        raise ValueError(f"Blank or duplicate column name in {path}")
    return names


def merged_columns(paths, initial):
    columns = list(initial)
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            names = read_header(csv.reader(stream), path)
        columns.extend(name for name in names if name not in columns)
    return columns


def write(name, prefix, data):
    target = out / name
    temp = target.with_suffix(".tmp")
    temp.write_text(prefix + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf8")
    temp.replace(target)


def build(folder, paths, index, columns, previous=None, reader=None):
    batch = []
    count = 0
    part = 0
    if previous:
        count = previous["count"]
        part, remainder = divmod(count, size)
        if remainder:
            chunk = (out / f"{index}-{part}.js").read_text(encoding="utf8")
            batch = json.loads(chunk.split("=", 1)[1][:-1])[:remainder]
            if len(batch) != remainder:
                raise ValueError("Incomplete table cache")
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as stream:
            rows = csv.reader(stream)
            names = read_header(rows, path)
            if not names:
                continue
            if any(name not in columns for name in names):
                raise ValueError(f"Header changed during build in {path}")
            positions = [columns.index(name) for name in names] if names != columns else None
            for row in rows:
                if not row:
                    continue
                if len(row) != len(names):
                    raise ValueError(f"{path}:{rows.line_num} has {len(row)} fields")
                if positions is not None:
                    aligned = [""] * len(columns)
                    for target, value in zip(positions, row):
                        aligned[target] = value
                    row = aligned
                batch.append(row)
                count += 1
                if len(batch) == size:
                    write(f"{index}-{part}.js", "document.currentScript.rows=", batch)
                    if reader:
                        reader.append(folder, columns, batch)
                    batch.clear()
                    part += 1
    if batch:
        if reader:
            reader.append(folder, columns, batch)
        write(f"{index}-{part}.js", "document.currentScript.rows=", batch)
    print(folder, count, flush=True)
    return dict(folder=folder, files=len(paths), columns=columns, count=count)


def scan():
    groups = {}
    for path in sorted(root.rglob("*")):
        if path.suffix.lower() != ".csv" or not path.is_file():
            continue
        folder = path.parent.relative_to(root).as_posix()
        stat = path.stat()
        groups.setdefault(folder, {})[path.name] = [stat.st_size, stat.st_mtime_ns]
    return groups


def update(groups, reader=None):
    import time
    catalog = out / "catalog.js"
    old = {}
    if catalog.exists():
        data = json.loads(catalog.read_text(encoding="utf8").split("=", 1)[1][:-1])
        if data["size"] == size:
            old = {t["folder"]: t for t in data["tables"]}
    folders = sorted(groups, key=lambda key: ("/" in key, key))
    tables = []
    for i, folder in enumerate(folders):
        files = groups[folder]
        prev = old.get(folder)
        sources = prev.get("sources") if prev else None
        if sources and prev["index"] == i and all(files.get(k) == v for k,v in sources.items()):
            if sources == files:
                tables.append(prev)
                continue
        else:
            sources, prev = {}, None
        added = [root / folder / name for name in files if name not in sources]
        initial = prev["columns"] if prev else base_columns.get(folder, [])
        columns = merged_columns(added, initial)
        if prev and columns != initial:
            # Rewrite older chunks with blank cells, keeping the local append order.
            added = [root / folder / name for name in sources] + added
            prev = None
        table = build(folder, added, i, columns, prev, reader)
        table.update(files=len(files), sources={**sources, **files}, index=i)
        tables.append(table)
    if reader:
        reader.finish(tables)
    if tables != list(old.values()) or not catalog.exists():
        revision = str(time.time_ns())
        write("catalog.js", "const catalog=", dict(size=size, tables=tables, revision=revision))
        write("revision.js", "document.currentScript.version=", revision)


if __name__ == "__main__":
    import sys
    import time
    import webbrowser
    if "--watch" not in sys.argv:
        update(scan())
    else:
        last = None
        while True:
            try:
                current = scan()
                if current != last:
                    if last is not None:
                        time.sleep(2)
                        if current != scan():
                            continue
                    update(current)
                    if last is None:
                        webbrowser.open((root / "index.html").as_uri() + "?watch")
                    last = current
                    print("Watching CSV folders. Close this window to stop.", flush=True)
            except (OSError, ValueError, csv.Error) as error:
                print(error, flush=True)
            time.sleep(4)
