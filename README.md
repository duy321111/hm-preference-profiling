# VSF — Tự tìm hiểu Customer Preference Profiling & PySpark

Repository cá nhân lưu trữ ghi chép, phân tích dữ liệu (EDA) và code thực hành PySpark trong quá trình tự tìm hiểu bài toán **Customer Preference Profiling → NBP / NBC / NBT** (*Next Best Product, Next Best Channel, Next Best Timing*) trên bộ dữ liệu **H&M Personalized Fashion Recommendations**.

## Cấu trúc thư mục

- `docs/` — Ghi chép quá trình tìm hiểu và báo cáo tiến độ
- `notebooks/` — Notebook khám phá dữ liệu (EDA) và thử nghiệm
- `src/` — Code PySpark thực hành xử lý dữ liệu
- `sample_data/` — Dữ liệu mẫu nhỏ để chạy thử nhanh
- `pyproject.toml` — Khai báo thông tin và thư viện phụ thuộc
- `README.md` — Giới thiệu repository

## Cài đặt môi trường & PySpark

Yêu cầu: **Python >= 3.10** và **Java (OpenJDK 17)**.

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -e .
```

Kiểm tra nhanh PySpark:

```powershell
java -version
.\venv\Scripts\python.exe -c "from pyspark.sql import SparkSession; spark = SparkSession.builder.master('local[*]').appName('check').getOrCreate(); print('Spark OK:', spark.version); spark.stop()"
```
