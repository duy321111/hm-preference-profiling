# Phần chung cho cả ba người

Mọi lệnh chạy trong PowerShell, từ thư mục gốc của repo.

## Tạo nhánh làm việc

Mỗi người một nhánh, tách từ `main`. Thay `<tên>` bằng `huy`, `trdphat` hoặc `duy`:

```powershell
git fetch origin
git switch -c eda/<tên> origin/main
```

## CP1. Local DB và 6 phép kiểm tra

**Bước 1. Cài thư viện.** Đã có thư mục `venv` thì bỏ dòng đầu.

```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install duckdb pyspark jupyter
```

**Bước 2. Nạp dữ liệu.** Để `articles.csv`, `customers.csv`, `transactions_train.csv` trong `data/` rồi chạy, không thêm `--start`:

```powershell
.\venv\Scripts\python.exe src\ingest_duckdb.py --csv-dir data
```

Phải thấy `transactions: 31,788,324 rows`. Nếu báo `already exists` mà lần trước nạp bị lỗi thì xoá `data/hm_full.duckdb` rồi chạy lại.

**Bước 3. Tạo notebook** `notebooks/eda_<tên>.ipynb`. Ô đầu tiên:

```python
import duckdb

con = duckdb.connect("../data/hm_full.duckdb", read_only=True)
con.sql("SHOW TABLES").show()
```

Các ô sau viết SQL theo mẫu `con.sql("""SELECT ...""").show()`.

**Bước 4. Tự viết SQL cho 6 câu hỏi:**

| # | Câu hỏi | Lưu ý để ba người ra cùng số |
|---|---|---|
| 1 | Mỗi bảng bao nhiêu dòng? Giao dịch từ ngày nào đến ngày nào, có ngày nào không bán gì? | So số ngày có bán với số ngày trên lịch |
| 2 | Có giao dịch nào mang mã khách hoặc mã món không tồn tại? | Dùng `LEFT JOIN`, đếm dòng không khớp |
| 3a | Mỗi cột có bao nhiêu phần trăm ô trống? | Cột `FN`, `Active`, `age` của customers; làm tròn 1 số lẻ |
| 3b | Cột `fashion_news_frequency` có những giá trị nào, giá trị nào trùng nghĩa? | Đừng gộp chữ `None` với ô trống `NULL` |
| 4 | Mỗi khách mua bao nhiêu món: trung bình, trung vị, lớn nhất? | Chỉ tính khách có mua; mỗi dòng là một món |
| 5 | Mỗi tháng bán bao nhiêu món ở cửa hàng và online? | `sales_channel_id`: 1 là cửa hàng, 2 là online |
| 6 | Năm nhóm hàng (`garment_group_name`) bán nhiều nhất? | Phần trăm trên tổng số món bán |

**Bước 5. So số.** Gửi kết quả vào nhóm, sau đó mới mở [so-doi-chieu.md](so-doi-chieu.md). Lệch thì so hai câu SQL để tìm lý do, không chọn theo số đông.

## CP2. Cụm Spark trên máy mình

Cần Java 17 (`java -version` để kiểm tra). Cụm gồm 1 master và 2 worker.

**Bước 1.** Mở 3 cửa sổ PowerShell ở thư mục gốc của repo. Chạy trong cả ba:

```powershell
$env:SPARK_HOME = .\venv\Scripts\python.exe -c "import pyspark, os; print(os.path.dirname(pyspark.__file__))"
$env:SPARK_SCALA_VERSION = "2.13"
```

Thiếu dòng cuối thì Spark báo `Cannot find any build directories`.

**Bước 2.** Cửa sổ 1 chạy master:

```powershell
& "$env:SPARK_HOME\bin\spark-class.cmd" org.apache.spark.deploy.master.Master --host 127.0.0.1 --port 7077 --webui-port 8080
```

**Bước 3.** Cửa sổ 2 và 3, mỗi cửa sổ một worker:

```powershell
& "$env:SPARK_HOME\bin\spark-class.cmd" org.apache.spark.deploy.worker.Worker spark://127.0.0.1:7077 --host 127.0.0.1 --cores 2 --memory 1g --work-dir data\spark-work
```

Mở http://127.0.0.1:8080, thấy 2 worker ALIVE là được. Cảnh báo về `winutils.exe` bỏ qua được.

**Bước 4.** Chạy trong một ô notebook:

```python
from pyspark.sql import SparkSession

spark = (
    SparkSession.builder.master("spark://127.0.0.1:7077")
    .appName("hm")
    .config("spark.driver.host", "127.0.0.1")
    .config("spark.executor.memory", "1g")
    .getOrCreate()
)
spark.read.csv(
    "../data/transactions_train.csv",
    header=True,
    schema="t_dat DATE, customer_id STRING, article_id STRING, price DOUBLE, sales_channel_id INT",
).createOrReplaceTempView("transactions")
spark.sql("""
SELECT sales_channel_id, count(*) AS so_mon
FROM transactions
GROUP BY sales_channel_id
""").show()
spark.stop()
```

Chạy cùng câu SQL đó bằng DuckDB, hai bên phải ra cùng số. Xong thì bấm Ctrl+C ở ba cửa sổ để tắt cụm.

**Nếu 15:00 vẫn chưa được:** đổi `spark://127.0.0.1:7077` thành `local[*]`, ghi lại lỗi rồi sang CP3.

## CP3. Mỗi điểm lạ đi đủ 5 bước

1. **Con số:** thấy số nào?
2. **Lạ ở đâu:** vì sao không như mình nghĩ?
3. **Giả thuyết:** lý do có thể là gì?
4. **Kiểm chứng:** câu SQL nào ủng hộ hoặc bác bỏ giả thuyết?
5. **Xử lý:** giữ, sửa hay bỏ, ảnh hưởng bao nhiêu dòng?

Ví dụ: trung bình mỗi khách mua 23,3 món nhưng trung vị chỉ 9. Giả thuyết là một nhóm nhỏ mua rất nhiều. Kiểm chứng: 10% khách mua nhiều nhất chiếm 48,5% số món. Xử lý: không xoá ai, báo cáo dùng trung vị.

Không sửa dữ liệu gốc.

## CP4. Mở pull request và review

Đưa notebook lên, thay `<tên>`:

```powershell
git add notebooks/eda_<tên>.ipynb ke-hoach/2026-12-22/<tên>.md
git commit -m "EDA: <tên>"
git push -u origin eda/<tên>
```

Lên GitHub mở pull request vào `main`. Người review:

- Chạy lại notebook trên máy mình, xem có ra cùng số không.
- Hỏi ít nhất 3 câu ngay trên pull request, ví dụ: còn giả thuyết nào khác? Kiểm chứng vậy đủ chưa? Cách xử lý ảnh hưởng bao nhiêu dòng?
- Bấm Approve khi đã được trả lời. **Không tự merge bài của mình khi chưa có Approve.**
