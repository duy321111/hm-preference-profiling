"""Thư mục dữ liệu trong container, dùng chung cấu hình với run_pipeline.ps1."""

import json
import re
from pathlib import Path


_config = Path(__file__).resolve().parents[1] / "config" / "paths.json"
_paths = json.loads(_config.read_text(encoding="utf-8-sig"))

for _key in ("raw", "bronze", "silver"):
    if not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", _paths.get(_key, "")):
        raise ValueError(f"Cần một tên thư mục cho {_key} trong {_config}")
if _paths["bronze"].lower() == _paths["silver"].lower():
    raise ValueError("Bronze và Silver phải là hai thư mục khác nhau.")

RAW = f"/workspace/{_paths['raw']}"
BRONZE = f"/output/{_paths['bronze']}"
SILVER = f"/output/{_paths['silver']}"
