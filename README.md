# H&M Preference Profiling — NBP / NBC / NBT

Repository của nhóm cho **Chủ đề 2 — Customer Preference Profiling → NBP / NBC / NBT** (Sáng kiến roadmap **#6 Personalization Engine**) trên bộ dữ liệu **H&M Personalized Fashion Recommendations** (Kaggle).

## Tổng quan bài toán

Cá nhân hoá không bắt đầu từ model, mà bắt đầu từ **hiểu khách hàng thích gì**. Dự án gồm 2 tầng:

1. **Tầng nền tảng — Customer Preference Profile:** Tổng hợp lịch sử mua sắm thành hồ sơ đa chiều cho từng khách hàng (*cái gì, giá nào, ở đâu, khi nào*).
2. **Tầng ứng dụng — NBP / NBC / NBT:**
   - **NBP (Next Best Product):** Nên gợi ý sản phẩm nào?
   - **NBC (Next Best Channel):** Nên tiếp cận qua kênh nào (cửa hàng / online / email / push)?
   - **NBT (Next Best Timing):** Nên tiếp cận vào lúc nào?

**Dataset:** H&M Personalized Fashion Recommendations — 1.37M khách hàng, 31.7M giao dịch (~23 giao dịch/khách), 105k sản phẩm với 25 thuộc tính. Xem chi tiết tại [docs/problem_overview.md](docs/problem_overview.md).

## Lộ trình thực hiện (6 tuần)

| Cột mốc | Tuần | Mục tiêu & Đầu ra chính |
|---|---|---|
| **M1 — Khám phá** | 1 | [Landscape review](docs/landscape_review.md) (≥5 hướng tiếp cận + trade-off, ≥2 tài liệu tham khảo) |
| **M2 — Preference Profiling** | 2 | Bảng preference profile (1 dòng/khách) + data dictionary + kiểm tra tính ổn định |
| **M3 — NBP / NBC / NBT Spec** | 3 | Use case spec cho 3 chiều (input, output, metric) và chọn use case prototype |
| **M4 — Prototype & Đánh giá** | 4–5 | Baseline Most-Popular + Prototype trên profile + bảng so sánh & phân tích lỗi |
| **M5 — Thiết kế & Demo** | 6 | Design doc cho production + demo live 10 phút + tổng hợp hạn chế/rủi ro |

## Bảng phân công công việc

Mỗi người phụ trách một câu hỏi: Huy làm NBP, Phát làm NBC, Duy làm NBT.

| Hạng mục / Công việc | Cột mốc | Phụ trách | Trạng thái |
|---|---|---|---|
| Landscape Review & khảo sát hướng tiếp cận | M1 | Cả nhóm | Xong: [landscape_review.md](docs/landscape_review.md) |
| Tải dữ liệu H&M, tạo sample & EDA sơ bộ | M1–M2 | Duy: giao dịch. Huy: khách hàng, NBP. Phát: sản phẩm, giá, kênh | Đã vào `main`: [eda_duy](notebooks/eda_duy.ipynb), [eda_huy](notebooks/eda_huy.ipynb), [eda_trdphat](notebooks/eda_trdphat.ipynb), [eda_nbp_huy](notebooks/eda_nbp_huy.ipynb), [kiem_chung_nbp_huy](notebooks/kiem_chung_nbp_huy.ipynb). Còn thiếu notebook về kênh |
| Định nghĩa thuộc tính & build bảng Preference Profile (PySpark) | M2 | Huy: cái gì, giá nào. Phát: ở đâu, độ nhạy giá. Duy: khi nào, từ điển cột | Đang làm: [kế hoạch 28/12](ke-hoach/2026-12-28/README.md) |
| Viết Use Case Spec cho NBP / NBC / NBT | M3 | | Chưa phân công |
| Xây dựng Baseline (Most-Popular) & Prototype | M4 | | Chưa phân công |
| Đánh giá định lượng, kiểm định & phân tích lỗi | M4 | | Chưa phân công |
| Viết Design Doc & chuẩn bị Demo / Slide | M5 | | Chưa phân công |

## Cấu trúc thư mục

- `docs/` — Đề bài ([project2.md](docs/project2.md)), tổng quan bài toán ([problem_overview.md](docs/problem_overview.md)), kết quả M1 ([landscape_review.md](docs/landscape_review.md))
- `notebooks/` — Notebook khám phá dữ liệu (EDA) và thử nghiệm. Số liệu của M1 ở [m1_bang_chung.ipynb](notebooks/m1_bang_chung.ipynb)
- `src/` — Các job PySpark dùng chung [create_spark](src/spark_session.py) và [đường dẫn dữ liệu](src/data_paths.py).
- `scripts/run_pipeline.ps1` — Chạy các job theo thứ tự trên Spark Standalone.
- `config/paths.json` — Tên thư mục CSV, Bronze và Silver.
- `sample_data/` — Dữ liệu mẫu nhỏ để chạy thử nhanh (không đưa file raw 31.7M dòng lên Git)
- `pyproject.toml` — Khai báo thông tin dự án và các thư viện phụ thuộc
- `README.md` — Giới thiệu repository và phân công công việc

## Chạy pipeline trên Docker Desktop

Mở Docker Desktop ở chế độ Linux containers. Từ thư mục gốc của repo, mở PowerShell và đặt ba file `articles.csv`, `customers.csv`, `transactions_train.csv` vào `data/` cho lần ingest đầu tiên. Container đã có Spark 3.5.7, Java và Python.

```powershell
.\scripts\run_pipeline.ps1
```

Nếu Windows PowerShell chặn script cục bộ, có thể chạy với chính sách chỉ áp dụng cho tiến trình này.

```powershell
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\scripts\run_pipeline.ps1
```

Script khởi động [cluster](compose.spark.yaml), chờ tối đa 90 giây cho 2 Worker đăng ký với Master và gửi từng job bằng `spark-submit --master spark://spark-master:7077`. Thứ tự mặc định là **ingest → validate → clean → EDA**. Nếu một job trả mã lỗi, script dừng trước bước kế tiếp. Khi thành công, terminal hiện `[OK] all`.

### Chọn bước chạy

| Lệnh PowerShell | Tác dụng |
|---|---|
| `.\scripts\run_pipeline.ps1 -Step ingest` | Chuyển CSV sang Bronze. Phân vùng giao dịch theo năm và tháng. |
| `.\scripts\run_pipeline.ps1 -Step validate` | Kiểm tra Bronze, chỉ đọc dữ liệu. |
| `.\scripts\run_pipeline.ps1 -Step clean` | Kiểm tra Bronze trước khi tạo Silver. Đối chiếu số dòng khi ghi từng bảng. |
| `.\scripts\run_pipeline.ps1 -Step eda` | Phân tích sản phẩm và giá trên Silver. Bài EDA hiện yêu cầu đủ 31.788.324 giao dịch H&M. |
| `.\scripts\run_pipeline.ps1 -Step query` | Xem số dòng, thời gian, mẫu giao dịch và nhóm sản phẩm trên Bronze. |
| `.\scripts\run_pipeline.ps1 -Step checks -Questions Q1,Q2` | Kiểm tra số dòng, ngày thiếu và khóa ngoại trên Bronze. Bỏ `-Questions` để chạy cả Q1–Q6. |

`query` và `checks` là hai bước tùy chọn. Để thử với bộ dữ liệu nhỏ, chạy `ingest` rồi `clean` và `query` riêng.

### Vị trí dữ liệu và cách chạy lại

| Tầng | Trên máy | Trong container | Nội dung |
|---|---|---|---|
| CSV | `data/` | `/workspace/data` | File gốc, chỉ đọc |
| Bronze | `spark_output/hm_v1/` | `/output/hm_v1` | Parquet sau ingest, giữ ID dạng chuỗi |
| Silver | `spark_output/silver/` | `/output/silver` | Parquet đã chuẩn hóa tuổi, nhãn sản phẩm và kênh mua |

Mỗi tầng Parquet gồm `articles`, `customers` và `transactions`. Script kiểm tra file `_SUCCESS` và dữ liệu Parquet của từng bảng. Với các tầng do script tạo mới, file `_pipeline.json` còn ghi tên thư mục nguồn và trạng thái hoàn thành của job. Dữ liệu cũ chưa có file này vẫn dùng được.

Khi chạy lại, script in `[SKIP]` cho tầng đã hoàn thành. Validation và EDA vẫn chạy khi chọn `all`. Nếu phát hiện dữ liệu dang dở hoặc nguồn khác với thông tin đã ghi, script dừng và báo thư mục cần kiểm tra. Các job ghi dữ liệu giữ chế độ `errorifexists`.

Script không tự phát hiện thay đổi nội dung CSV hay logic làm sạch. Để tạo bản mới, sửa [config/paths.json](config/paths.json) rồi chạy lại. Dùng tên thư mục đơn, ví dụ đặt `bronze` thành `hm_v2` và `silver` thành `silver_v2` cho bộ CSV mới. Nếu chỉ thay đổi cách làm sạch, chỉ cần đổi giá trị `silver`. Giữ các thư mục cũ cho đến khi đã kiểm tra bản mới.

### Quy tắc kiểm tra Bronze

- **Dừng** khi bảng rỗng, khóa chính của sản phẩm hoặc khách hàng bị thiếu hay trùng, giao dịch thiếu ngày hoặc thiếu mã sản phẩm/khách hàng.
- **Dừng** khi giá thiếu, không hữu hạn hoặc không dương, mã kênh mua bị thiếu hoặc nằm ngoài tập `{1, 2}`, hoặc tuổi có giá trị nhưng không chuyển được thành số nguyên.
- **Cảnh báo** khi thiếu tuổi. Bước clean lưu cờ `age_missing` trong Silver. Kiểm tra tham chiếu đến danh mục sản phẩm và khách hàng nằm ở `checks -Questions Q2`.

Nếu kiểm tra thất bại, xem dòng `VALIDATION_FAILED` để biết bảng, chỉ số và số dòng vi phạm. Mã nguồn nằm trong [validate_input.py](src/validate_input.py). Có thể chạy kiểm thử bằng dữ liệu Parquet tạm khi container đã khởi động.

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" /workspace/tests/test_validate_input.py
```

### Theo dõi và dừng cluster

Mở [Spark Master](http://127.0.0.1:8080) để xem Worker đã đăng ký. Khi job đang chạy, mở [Spark UI](http://127.0.0.1:4040) và chọn **Executors** để xem số task mỗi executor đã xử lý. Có thể xem thêm [Worker 1](http://127.0.0.1:8081) và [Worker 2](http://127.0.0.1:8082).

Cluster vẫn chạy sau khi script kết thúc. Lệnh dưới đây dừng cluster và giữ dữ liệu trong `spark_output/`.

```powershell
docker compose -f compose.spark.yaml down
```

## Hồ sơ thời điểm mua (M2 — Duy)

CP2 đã chốt **34 cột**: 2 định danh, 5 mức mua, 4 lịch sử/nhịp mua, 23 số đếm theo thứ/tháng/quý. Bao gồm last_gap_days giữa hai ngày mua gần nhất. Xem [định nghĩa CP2](docs/profile_nbt.md) và [notebook](notebooks/profile_nbt_duy.ipynb). Các kết quả [CP3 cũ](docs/nbt_cp3.md) được giữ riêng để tham chiếu, chưa đánh giá đầy đủ bộ 34 cột mới.

[CP3 cho bộ 34 cột](docs/nbt_cp3_34.md) đã đối chiếu đầy đủ CP2, tính **11 snapshot, 8 mốc đầu dùng chung để so sau đúng 30 và 90 ngày** (16 cặp) bằng SQL; pipeline Spark được kiểm chứng riêng trên mẫu cố định 10.000 khách. Dữ liệu dùng từ 20/9/2018 đến cutoff 28/7/2020, mỗi profile chỉ nhìn đến ngày chốt của nó. Có [CSV theo nhóm khách](docs/nbt_cp3_34_drift.csv) và [metrics JSON](docs/nbt_cp3_34_metrics.json). Không phát hiện lỗi trong các phép thử đã chạy; nhịp mua biến động mạnh hơn ở nhóm ít lịch sử, chưa kết luận mọi thuộc tính là thói quen bền vững.

Bản trình bày cho review: [HTML có 15 biểu đồ nhúng và phóng to](docs/nbt_cp3_34.html), tách phần CP2 mô tả phân bố và phần CP3 so thời gian. Dùng trục thường, ghi rõ các nhóm giá trị và ngày chốt. Có [CSV phân bố](docs/nbt_cp3_34_distributions.csv) và [CSV box plot](docs/nbt_cp3_34_boxplots.csv), bao gồm cả P99/Max để kiểm tra đuôi phân bố.

[Notebook CP2/CP3 hiện tại](notebooks/profile_nbt_duy.ipynb) đã nhúng đủ 15 hình và có 5 ô kiểm tra số tổng hợp đã chạy. [Notebook trước khi cập nhật](notebooks/archive/profile_nbt_duy_legacy_before_cp3_34.ipynb) giữ nguyên 67 ô cũ để tham khảo; không dùng schema/kết luận CP3 cũ cho bộ 34 cột hiện tại.

Bản so cuối tháng trước khi đổi sang đúng 30/90 ngày được giữ tại [HTML tham chiếu](docs/archive/cp3_34_calendar_v1/nbt_cp3_34.html) và [notebook tham chiếu](notebooks/archive/profile_nbt_duy_cp3_calendar_v1.ipynb). Đầu ra tính mới: `spark_output/cp3_34_30_90_v2/`.

## Hồ sơ món và mức giá (M2, Huy)

Job `src/profile_nbp.py` tạo bảng một dòng mỗi khách từ Silver: nhóm hàng, nhánh hàng, màu, loại món hay mua, và mức giá so với món cùng loại. Xem [cách tính, định nghĩa cột và lệnh chạy](docs/profile_nbp.md).

## Kiểm tra PySpark cục bộ (tùy chọn)

Yêu cầu: **Python >= 3.10** và **Java (OpenJDK 17)**.

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -e .
```

Kiểm tra nhanh PySpark trên máy:

```powershell
java -version
.\venv\Scripts\python.exe src\check_spark.py
```

> **Lưu ý dữ liệu:** Dữ liệu gốc H&M (`articles.csv`, `customers.csv`, `transactions_train.csv`) đặt trong thư mục `data/` (đã được cấu hình bỏ qua trong `.gitignore`).
