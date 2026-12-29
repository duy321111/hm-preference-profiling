# Hồ sơ thời điểm mua theo quý — Duy, M2

Mỗi khách có một dòng tại ngày chốt **28/7/2020**. Khóa ghép NBP/NBC: `(customer_id, cutoff_date)`. Nguồn: Silver `customers.customer_id` và `transactions.(customer_id, t_dat)`.

## Quy ước

- Chỉ tính giao dịch tới hết ngày chốt. Đếm ngày mua khác nhau, không đếm số món.
- Cửa sổ 365/180 ngày gồm ngày chốt và 364/179 ngày trước đó, tính cả hai đầu.
- `median_gap_days` dùng toàn bộ lịch sử đến ngày chốt, cần ít nhất ba ngày mua. Trung vị chẵn là trung bình hai giá trị giữa.
- Thứ và quý dùng 365 ngày cuối. **Quý theo lịch: Q1 = tháng 1–3, Q2 = tháng 4–6, Q3 = tháng 7–9, Q4 = tháng 10–12.** Thứ 1 = thứ Hai, …, 7 = Chủ nhật.
- Nếu số ngày mua hòa, chọn nhãn có nhiều ngày mua hơn trên toàn bộ khách trong cùng cửa sổ; nếu vẫn hòa, lấy mã nhỏ hơn.
- Khách chưa mua: cột đếm bằng 0, cột khác NULL. Khách từng mua nhưng không mua trong 365 ngày cuối vẫn có ngày mua cuối; thứ/quý và tỷ trọng của chúng NULL.

## Định nghĩa cột

Tất cả cột ở cấp khách hàng tại ngày chốt.

| Cột | Kiểu | Định nghĩa |
|---|---|---|
| `customer_id` | string | Mã khách giữ nguyên |
| `cutoff_date` | date | Ngày cuối được quan sát |
| `purchase_days_all` | long | Số ngày mua toàn bộ lịch sử tới ngày chốt |
| `purchase_days_365d` | long | Số ngày mua trong 365 ngày cuối |
| `purchase_days_180d` | long | Số ngày mua trong 180 ngày cuối |
| `last_purchase_date` | date | Ngày mua cuối |
| `days_since_last` | int | Ngày chốt trừ ngày mua cuối |
| `median_gap_days` | double | Trung vị khoảng cách giữa ngày mua liên tiếp, NULL khi dưới ba ngày |
| `preferred_weekday` | int | Thứ có nhiều ngày mua nhất trong 365 ngày |
| `preferred_weekday_share` | double | Số ngày của thứ đứng đầu / `purchase_days_365d` |
| `preferred_quarter` | int | Quý theo lịch có nhiều ngày mua nhất trong 365 ngày |
| `preferred_quarter_share` | double | Số ngày của quý đứng đầu / `purchase_days_365d` |

Tỷ trọng mô tả lịch sử, không phải xác suất mua tương lai. [CP3](nbt_cp3.md) đánh giá độ ổn định và quyết định cách dùng các cột.

## Chạy từ đầu

Sau khi pipeline của Phát đã tạo Silver, chọn thư mục đầu ra mới:

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-master --executor-memory 512m /workspace/src/profile_nbt.py --output /output/profile_nbt_20200728 --report /output/profile_nbt_20200728_report.json --expected-customers 1371980 --expected-cold 52577
```

`--input` mặc định là Silver theo `config/paths.json`. `--report` là file JSON mới ở ngoài thư mục Parquet. Job không ghi đè dữ liệu.

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" /workspace/tests/test_profile_nbt.py
```

Các kiểm thử gồm đủ 12 tháng, ngày chuyển quý, phá hòa, cửa sổ 180/365 ngày, ngày trùng, khách chưa mua và giao dịch tương lai.

## Chuyển bản cũ sang quý

`src/rebuild_nbt_quarters.py` tính lại quý từ giao dịch Silver, giữ các cột không phụ thuộc quý của CP2/CP3. Đầu ra được ghi ở thư mục tạm mới, kiểm tra đủ khách và NULL trước/sau ghi, đối chiếu số khách và các chỉ số thứ/nhịp mua với bản cũ. Chỉ sau khi đạt mới chuyển vào đường dẫn dùng chính; bản mùa cũ được lưu riêng.

## Kết quả CP2 theo quý

Đã tính lại bằng Spark 3.5.7 từ **8.403.399 ngày mua khác nhau** tới ngày chốt. Kiểm tra trước và sau khi ghi Parquet đều đạt: **1.371.980 khách, mỗi khách một dòng; 52.577 khách chưa mua**. Ngày mua cuối lớn nhất là **28/7/2020**.

| Cột | Độ phủ | P10 / P50 / P90 |
|---|---:|---|
| `purchase_days_all` | 100,00% | 1 / 3 / 16 |
| `purchase_days_365d` | 100,00% | 0 / 1 / 8 |
| `purchase_days_180d` | 100,00% | 0 / 1 / 4 |
| `days_since_last` | 96,17% | 12 / 142 / 562 |
| `median_gap_days` | 51,19% | 12 / 38 / 133 |
| `preferred_weekday_share` | 71,67% | 0,286 / 0,5 / 1 |
| `preferred_quarter_share` | 71,67% | 0,368 / 0,667 / 1 |

Có **983.303 khách** có quý đứng đầu. Nhãn phổ biến nhất là **Q2**, 349.228 khách, chiếm **35,52% số khách có nhãn**. Phân vị bỏ NULL và dùng xấp xỉ độ chính xác 10.000; trung vị khoảng cách của từng khách vẫn tính chính xác.

Bảng dùng chính ở `spark_output/profile_nbt_20200728/`, có `preferred_quarter` và `preferred_quarter_share`; không còn hai cột `preferred_season*`. Báo cáo: `spark_output/profile_nbt_20200728_report.json`, với `calendar_basis = calendar_quarter`. Bản dữ liệu cũ được giữ tại `spark_output/archive/season_before_quarter_20261229_074019/`; báo cáo lịch sử ở `docs/archive/nbt_season_20261229/`.

Xem vài dòng bằng PySpark:

```python
profile_nbt = spark.read.parquet("/output/profile_nbt_20200728")
profile_nbt.select("customer_id", "purchase_days_365d", "preferred_quarter", "preferred_quarter_share").show(5, truncate=False)
```

Cả 6 kiểm thử CP2/CP3 đã qua trên Spark 3.5.7. Quyết định cách dùng quý nằm trong [báo cáo CP3](nbt_cp3.md).
