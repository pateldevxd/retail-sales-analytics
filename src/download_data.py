"""
Download the Olist Brazilian E-Commerce dataset into data/raw.

Option A (official): Kaggle API - needs ~/.kaggle/kaggle.json (Kaggle > Settings > API > Create New Token)
    kaggle datasets download olistbr/brazilian-ecommerce -p data/raw --unzip
Option B (this script): public GitHub mirror of the same CSVs (no geolocation file).

Run from the project folder:  python src/download_data.py
"""
from pathlib import Path
from urllib.request import urlretrieve

BASE = "https://raw.githubusercontent.com/spdrio/Brazilian-E-Commerce-Public-Dataset-by-Olist/HEAD/files/"
FILES = [f"olist_{t}_dataset.csv" for t in
         ["customers", "orders", "order_items", "order_payments", "order_reviews", "products", "sellers"]]
FILES.append("product_category_name_translation.csv")

raw = Path(__file__).resolve().parents[1] / "data/raw"
raw.mkdir(parents=True, exist_ok=True)
for f in FILES:
    print("Downloading", f)
    urlretrieve(BASE + f, raw / f)
print("Done ->", raw)
