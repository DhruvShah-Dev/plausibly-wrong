from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "idr.duckdb"
QUARTERS = ["2025Q1", "2025Q2", "2025Q3", "2025Q4"]
