"""Build the Cloudflare Pages publish directory using only standard Python."""
import shutil
import tempfile
from pathlib import Path

import build
from reader import Reader


def main():
    destination = build.root / "dist"
    with tempfile.TemporaryDirectory(dir=build.root, prefix=".pages-build-") as staging:
        site = Path(staging) / "dist"
        build.out = site / "tables"
        build.out.mkdir(parents=True)
        groups = build.scan()
        if not groups:
            raise SystemExit("No CSVs found. Include the data folders in Git.")
        build.update(groups, Reader(site))
        viewer = (build.root / "index.html").read_text(encoding="utf-8-sig")
        (site / "index.html").write_text(viewer.replace("</header>", '<a style="color:white;margin-left:auto" href="/data/">Data directory</a></header>'), encoding="utf8")
        assets = [p for p in site.rglob("*") if p.is_file()]
        largest = max(p.stat().st_size for p in assets)
        print(f"{len(assets)} files, largest {largest:,} bytes")
        if largest > 25 * 1024**2:
            raise SystemExit("Reduce the chunk size in build.py for Cloudflare Pages.")
        if len(assets) > 20000:
            print("Warning: exceeds the Pages Free plan file limit.")
        if destination.exists():
            if not (destination / ".nifty-build").is_file():
                raise SystemExit("Existing dist is unmanaged. Preserve it before rebuilding.")
            destination.rename(Path(staging) / "previous")
        (site / ".nifty-build").touch()
        site.rename(destination)


if __name__ == "__main__":
    main()
