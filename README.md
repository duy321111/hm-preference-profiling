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
- `src/` — Mã nguồn PySpark xử lý dữ liệu và mô hình ([check_spark.py](src/check_spark.py))
- `sample_data/` — Dữ liệu mẫu nhỏ để chạy thử nhanh (không đưa file raw 31.7M dòng lên Git)
- `pyproject.toml` — Khai báo thông tin dự án và các thư viện phụ thuộc
- `README.md` — Giới thiệu repository và phân công công việc

## Cài đặt môi trường & PySpark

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
