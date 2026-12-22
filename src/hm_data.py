"""Đọc dữ liệu H&M và lưu / đọc bản mẫu ~100k khách."""

from __future__ import annotations

from pathlib import Path

import pyarrow.parquet as pq
from pyspark.sql import DataFrame, SparkSession

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
SAMPLE_DIR = DATA_DIR / "sample"
HF_CACHE = (
    Path.home() / ".cache/huggingface/hub/datasets--einrafh--hnm-fashion-recommendations-data"
)

TXN_SCHEMA = (
    "t_dat DATE, customer_id STRING, article_id STRING, price DOUBLE, sales_channel_id INT"
)


def raw_dir() -> Path:
    """Thư mục chứa 3 file CSV gốc: ưu tiên data/, sau đó tới cache Hugging Face."""
    candidates = [DATA_DIR, *sorted(HF_CACHE.glob("snapshots/*/data/raw"), reverse=True)]
    names = ("articles.csv", "customers.csv", "transactions_train.csv")
    for folder in candidates:
        if all((folder / name).exists() for name in names):
            return folder
    raise FileNotFoundError(f"Chưa thấy đủ {', '.join(names)}. Hãy đặt chúng vào {DATA_DIR}")


def read_raw(spark: SparkSession, name: str) -> DataFrame:
    """name: 'articles' | 'customers' | 'transactions_train'."""
    reader = spark.read.option("header", True).option("quote", '"').option("escape", '"')
    if name == "transactions_train":
        reader = reader.schema(TXN_SCHEMA)
    # Hai bảng còn lại để nguyên string: article_id có số 0 ở đầu, ép sang số là mất.
    return reader.csv(str(raw_dir() / f"{name}.csv"))


def save_sample(df: DataFrame, name: str) -> None:
    """Ghi qua PyArrow vì Spark trên Windows cần winutils mới ghi được file.

    Hàm này kéo toàn bộ df về RAM: chỉ dùng cho bản mẫu, không dùng cho 31,8 triệu dòng.
    """
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    pq.write_table(df.toArrow(), SAMPLE_DIR / f"{name}.parquet")


def read_sample(spark: SparkSession, name: str) -> DataFrame:
    return spark.read.parquet(str(SAMPLE_DIR / f"{name}.parquet"))
