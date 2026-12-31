# CP2 NBT — 34 cột đã chốt

Mỗi khách một dòng, khóa `(customer_id, cutoff_date)`. Ngày chốt **28/7/2020**. Đếm ngày mua khác nhau, không đếm số món; nhiều món cùng ngày chỉ tính một ngày mua. Bản này thay bộ 44 cột thử nghiệm trước đây. [Notebook chính](../notebooks/profile_nbt_duy.ipynb) đã đồng bộ bộ 34 cột và 15 biểu đồ; [notebook cũ](../notebooks/archive/profile_nbt_duy_legacy_before_cp3_34.ipynb) được giữ nguyên để tham khảo.

## Ba câu hỏi và cách dùng

| Câu hỏi | Cột | Mục đích |
|---|---|---|
| Khách mua gần đây nhiều hay ít? | Số ngày mua 30/90/365 ngày, tổng ngày mua, ngày mua cuối | Mô tả mức hoạt động và lần mua gần nhất |
| Thường quay lại sau bao lâu, có đều không? | Ngày mua đầu, nhịp trung vị, gap_cv, last_gap_days | Đối chiếu nhịp lịch sử với khoảng mua mới nhất và biết lịch sử dài đến đâu |
| Thường mua lúc nào trong lịch? | Số ngày mua ở 7 thứ, 12 tháng, 4 quý | Giữ phân bố đầy đủ thay vì chỉ một nhãn đứng đầu |

## Quy ước

- Cửa sổ n ngày gồm ngày chốt và n−1 ngày trước đó, tính cả hai đầu. Các nhóm lịch dùng 365 ngày cuối.
- Nhịp mua và gap_cv dùng toàn bộ lịch sử đến ngày chốt, cần ít nhất 3 ngày mua. Trung vị chẵn lấy trung bình hai giá trị giữa.
- last_gap_days cần ít nhất 2 ngày mua khác nhau. Đây là khoảng giữa hai ngày mua gần nhất, không phải khoảng dài nhất hay số ngày kể từ lần mua cuối.
- Chưa mua thì cột đếm ghi 0; ngày mua và nhịp mua để NULL. Có đúng 2 ngày mua thì tính được last_gap_days, còn median_gap_days/gap_cv để NULL.
- Ngày mua đầu chỉ là ngày đầu thấy trong bộ dữ liệu; dữ liệu chưa bao quát toàn bộ đời mua hàng của khách.
- Tổng 7 thứ, tổng 12 tháng và tổng 4 quý đều bằng purchase_days_365d. Mỗi quý bằng tổng ba tháng tương ứng. Giữ quý để dễ đọc dù có thể tính lại từ tháng.
- Không có giờ giao dịch trong nguồn nên không tạo cột theo giờ. Số đếm theo lịch chưa điều chỉnh số ngày quan sát từng tháng/quý, chưa chứng minh sở thích hay xác suất mua tương lai.

## Định nghĩa đủ 34 cột

| Tên cột | Ý nghĩa và cách tính |
|---|---|
| `customer_id` | Mã khách; giữ nguyên chuỗi. |
| `cutoff_date` | Ngày chốt dữ liệu; hiện là 28/7/2020. |
| `purchase_days_30d` | Số ngày mua khác nhau trong ngày chốt và 29 ngày trước đó. |
| `purchase_days_90d` | Số ngày mua khác nhau trong ngày chốt và 89 ngày trước đó. |
| `purchase_days_365d` | Số ngày mua khác nhau trong ngày chốt và 364 ngày trước đó. |
| `purchase_days_all` | Tổng số ngày mua khác nhau trong toàn bộ lịch sử có đến ngày chốt; không phải số món/đơn. |
| `last_purchase_date` | Ngày mua gần nhất đến ngày chốt; chưa mua thì NULL. |
| `first_purchase_date` | Ngày mua đầu tiên nhìn thấy trong dữ liệu đến ngày chốt; chưa mua thì NULL. Không chắc là lần mua đầu tiên thực tế. |
| `median_gap_days` | Trung vị khoảng cách giữa các ngày mua liên tiếp, dùng toàn bộ lịch sử; ít nhất 3 ngày mua, thiếu thì NULL. |
| `gap_cv` | Độ lệch chuẩn tổng thể của các khoảng cách mua chia khoảng cách trung bình; dùng toàn bộ lịch sử, ít nhất 3 ngày mua. Bằng 0 nếu các khoảng đều nhau; không đủ dữ liệu thì NULL. Mean/std chỉ tính trung gian. |
| `last_gap_days` | Ngày mua cuối trừ ngày mua ngay trước đó; dùng hai ngày mua khác nhau gần nhất đến ngày chốt. Ít nhất 2 ngày mua, thiếu thì NULL. |
| `purchase_days_weekday_01_365d` | Số ngày mua thuộc thứ, 01=Hai … 07=Chủ nhật, mã 01, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_weekday_02_365d` | Số ngày mua thuộc thứ, 01=Hai … 07=Chủ nhật, mã 02, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_weekday_03_365d` | Số ngày mua thuộc thứ, 01=Hai … 07=Chủ nhật, mã 03, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_weekday_04_365d` | Số ngày mua thuộc thứ, 01=Hai … 07=Chủ nhật, mã 04, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_weekday_05_365d` | Số ngày mua thuộc thứ, 01=Hai … 07=Chủ nhật, mã 05, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_weekday_06_365d` | Số ngày mua thuộc thứ, 01=Hai … 07=Chủ nhật, mã 06, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_weekday_07_365d` | Số ngày mua thuộc thứ, 01=Hai … 07=Chủ nhật, mã 07, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_01_365d` | Số ngày mua thuộc tháng, 01–12, mã 01, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_02_365d` | Số ngày mua thuộc tháng, 01–12, mã 02, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_03_365d` | Số ngày mua thuộc tháng, 01–12, mã 03, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_04_365d` | Số ngày mua thuộc tháng, 01–12, mã 04, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_05_365d` | Số ngày mua thuộc tháng, 01–12, mã 05, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_06_365d` | Số ngày mua thuộc tháng, 01–12, mã 06, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_07_365d` | Số ngày mua thuộc tháng, 01–12, mã 07, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_08_365d` | Số ngày mua thuộc tháng, 01–12, mã 08, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_09_365d` | Số ngày mua thuộc tháng, 01–12, mã 09, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_10_365d` | Số ngày mua thuộc tháng, 01–12, mã 10, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_11_365d` | Số ngày mua thuộc tháng, 01–12, mã 11, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_month_12_365d` | Số ngày mua thuộc tháng, 01–12, mã 12, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_quarter_01_365d` | Số ngày mua thuộc quý, 01=Q1 … 04=Q4, mã 01, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_quarter_02_365d` | Số ngày mua thuộc quý, 01=Q1 … 04=Q4, mã 02, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_quarter_03_365d` | Số ngày mua thuộc quý, 01=Q1 … 04=Q4, mã 03, trong 365 ngày gần nhất. Không có thì ghi 0. |
| `purchase_days_quarter_04_365d` | Số ngày mua thuộc quý, 01=Q1 … 04=Q4, mã 04, trong 365 ngày gần nhất. Không có thì ghi 0. |

## Các cột không còn lưu

Không lưu cửa sổ 60/180 ngày, days_since_last, gap_count, purchase_span_days, min/max/mean/std của khoảng cách, nhãn thứ/quý đứng đầu và các tỷ trọng. Một số cột tính lại được khi cần; cửa sổ 60/180 và min/max không giữ vì chưa nằm trong bộ 34 cột đã chốt, không phải vì suy ra được từ các cửa sổ còn lại.

- days_since_last = cutoff_date − last_purchase_date.
- gap_count = max(purchase_days_all − 1, 0).
- purchase_span_days = last_purchase_date − first_purchase_date.
- Tỷ trọng một nhóm lịch = số ngày mua của nhóm / purchase_days_365d; tổng bằng 0 thì NULL.

## Dữ liệu và cách chạy

Bản mới: `spark_output/profile_nbt_34_20200728/`. Báo cáo số tổng hợp: `docs/nbt_cp2_34_metrics.json`. Notebook: `notebooks/profile_nbt_duy.ipynb`. Không đưa Parquet khách thật lên Git.

Dựng từ Silver bằng `src/profile_nbt.py` (chọn tên đầu ra mới nếu đã có):

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-master --conf spark.sql.shuffle.partitions=128 --executor-memory 512m /workspace/src/profile_nbt.py --output /output/profile_nbt_34_20200728 --report /output/profile_nbt_34_20200728_report.json --expected-customers 1371980 --expected-cold 52577
```

`src/build_nbt_detailed.py` có đường chạy tận dụng 33 cột đã kiểm tra ở bản trước, chỉ tính thêm last_gap_days từ Silver. Chương trình đối chiếu toàn bộ giá trị giữ lại và kiểm tra trước/sau khi ghi; không ghi đè dữ liệu cũ.

**Phân biệt với CP3:** các phép so thứ/quý đứng đầu trong báo cáo CP3 cũ thuộc bộ thử nghiệm trước. Chúng không tự đánh giá last_gap_days, gap_cv hay toàn bộ phân bố thời gian của bộ 34 cột. Cần đánh giá bổ sung trước khi chốt dùng cho dự đoán.

[CP3 bổ sung cho bộ 34 cột](nbt_cp3_34.md) đã kiểm tra tính đúng, thông tin tương lai và mức thay đổi sau đúng 30/90 ngày: 11 snapshot, cùng 8 mốc đầu cho cả hai phép so. Mỗi snapshot dùng lịch sử từ đầu dữ liệu đến ngày chốt; các cửa sổ 30/90/365 ngày vẫn theo định nghĩa CP2. Báo cáo nêu riêng phạm vi toàn bộ khách bằng SQL và phạm vi mẫu 10.000 khách bằng Spark; chưa đánh giá khả năng dự đoán.
