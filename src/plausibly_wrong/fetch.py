"""Download the 2025 CMS Federal IDR files (about 4 GB) and unpack the CSVs. Skips what is already there."""
import shutil
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor

from . import RAW

ZIP = "https://downloads.cms.gov/files/federal-idr-puf-2025-q{}.zip"
SUPP = {
    1: "https://www.cms.gov/files/document/federal-idr-supplemental-tables-2025-q1.xlsx",
    2: "https://www.cms.gov/files/document/federal-idr-supplemental-tables-2025-q2.xlsx",
    3: "https://www.cms.gov/priorities/innovation/data-and-reports/2026/federal-idr-supplemental-tables-2025-q3",
    4: "https://www.cms.gov/priorities/innovation/data-and-reports/2026/federal-idr-supplemental-tables-2025-q4",
}


def get(url, dest):
    if dest.exists():
        return
    part = dest.with_suffix(dest.suffix + ".part")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r, open(part, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 20)
    part.replace(dest)


def quarter(q):
    get(SUPP[q], RAW / f"supp-2025-q{q}.xlsx")
    get(ZIP.format(q), RAW / f"puf-2025-q{q}.zip")
    out = RAW / "csv" / f"q{q}"
    out.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(RAW / f"puf-2025-q{q}.zip") as z:
        for m in z.infolist():
            if m.filename.endswith(".csv"):
                dest = out / m.filename.rsplit("/", 1)[-1]
                if not dest.exists() or dest.stat().st_size != m.file_size:
                    with z.open(m) as src, open(dest, "wb") as f:
                        shutil.copyfileobj(src, f, 1 << 20)
    print("ready: 2025 Q", q, sep="", flush=True)


if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(quarter, [1, 2, 3, 4]))
