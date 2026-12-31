# Kiểm tra độ tin cậy hồ sơ NBT — M2 CP3

Mã dựng và đánh giá: `src/evaluate_nbt.py`. Đầu vào là Silver đầy đủ và hồ sơ CP2 ngày 28/7/2020. Các phép thử mô tả **độ ổn định của thuộc tính**, chưa phải đánh giá dự đoán ngày mua tiếp theo.

**Phạm vi:** kết quả dưới đây thuộc bộ thuộc tính thử nghiệm cũ, gồm nhãn thứ/quý đứng đầu. CP2 hiện chốt 34 cột, không lưu các nhãn/tỷ trọng đứng đầu; vẫn lưu số đếm theo lịch và bổ sung last_gap_days. Kết quả cũ chưa đánh giá đầy đủ bộ 34 cột. Xem [CP2](profile_nbt.md).

## Thiết kế phép thử

| Mục | Quy ước |
|---|---|
| Kỳ 1 | 20/9/2018–28/7/2019, tính cả hai đầu |
| Kỳ 2 | 20/9/2019–28/7/2020, tính cả hai đầu |
| Đơn vị quan sát | Một khách trong một ngày mua; nhiều món và hai kênh trong ngày vẫn chỉ là một ngày |
| Điều kiện so hai kỳ | Khách có ít nhất 3 ngày mua trong **mỗi** kỳ |
| Nhịp mua | Trung vị chính xác khoảng cách giữa các ngày mua liên tiếp **trong từng kỳ**, NULL khi dưới 3 ngày |
| Thứ / quý | Nhãn có nhiều ngày mua nhất; phá hòa bằng tổng số ngày mua toàn bộ khách trong **cùng kỳ**, rồi mã nhỏ hơn |
| Mã thứ | 1 = thứ Hai, …, 7 = Chủ nhật |
| Mã quý | Q1 = tháng 1–3, Q2 = tháng 4–6, Q3 = tháng 7–9, Q4 = tháng 10–12 |
| Tỷ trọng | Số ngày mua mang nhãn đứng đầu / tổng số ngày mua trong kỳ |

Hai kỳ có cùng các tháng để giảm khác biệt theo tháng; kỳ sau có thêm ngày nhuận 29/2/2020. Giao dịch trong khoảng nghỉ giữa hai kỳ hoặc sau 28/7/2020 bị loại. Không nối khoảng cách từ cuối kỳ 1 sang đầu kỳ 2.

Các kỳ này không chứa bốn quý trọn vẹn: mỗi kỳ chỉ quan sát 39 ngày thuộc Q3 (20–30/9 và 1–28/7), trong khi Q1/Q2/Q4 gần đủ ba tháng. Vì vậy phân bố quý trong phép thử CP3 không phải phân bố cả năm. Hai kỳ có cùng cách cắt để so ổn định, nhưng vẫn phải ghi hạn chế này khi diễn giải quý đứng đầu. CP2 dùng 365 ngày cuối và gộp các ngày có cùng mã quý, kể cả khi nằm ở hai năm khác nhau.

Với mỗi kỳ, sắp các ngày mua riêng của từng khách rồi chia thành nhóm **1, 3, 5…** và **2, 4, 6…**. Chỉ so khi mỗi nhóm có ít nhất 3 ngày, tương đương ít nhất 6 ngày trong kỳ. Mỗi nhóm có nhịp mua và nhãn tính lại độc lập, gồm cả số đếm phổ biến dùng phá hòa.

Ngoài so sánh chính với điều kiện 3 ngày, báo cáo có nhóm **cùng tập khách có ít nhất 6 ngày ở cả hai kỳ**. Nhờ đó có thể đối chiếu phép so hai kỳ và phép chia xen kẽ mà không thay đổi tập khách được xét.

## Mốc so sánh và cách đọc

- **Nhãn cá nhân:** lấy nhãn của khách ở nguồn, so với nhãn cùng khách ở đích. Báo cáo tỷ lệ giữ nguyên.
- **Nhãn chung:** lấy nhãn hồ sơ phổ biến nhất trong toàn bộ khách đủ điều kiện ở nguồn rồi dùng cho mọi khách. Nếu hòa, lấy mã nhỏ hơn. Nguồn là kỳ 1 khi so hai kỳ, nhóm ngày lẻ khi so lẻ/chẵn. Không dùng dữ liệu đích để chọn nhãn chung.
- Hai cách được chấm trên **cùng các khách**. `lift_pp` là tỷ lệ giữ nguyên nhãn cá nhân trừ tỷ lệ khớp của nhãn chung, theo điểm phần trăm. Khoảng 95% là xấp xỉ chuẩn từ các chênh lệch ghép cặp trên khách, không phải khoảng tin cậy về khả năng chạy ở môi trường thực tế.
- Khi giới hạn về nhóm chung 6 ngày, vẫn giữ mốc chung đã chọn từ toàn bộ nguồn đủ 3 ngày để cùng một phép so có cùng mốc ở hai nhóm khách. Vì vậy mốc số này chưa được tối ưu riêng cho nhóm mua thường xuyên; không dùng mức cải thiện trong nhóm đó làm bằng chứng duy nhất.
- **Cột số:** báo cáo chênh lệch tuyệt đối trung bình (MAE). Với nhịp mua, so thêm MAE khi dùng trung vị nhịp mua của khách đủ điều kiện ở nguồn làm giá trị chung cho mọi khách.
- Nhịp mua của các nhóm lẻ/chẵn tự nhiên dài hơn vì bỏ qua một ngày mua xen giữa. Vì vậy không so trực tiếp MAE theo ngày giữa phép chia lẻ/chẵn và phép so hai kỳ. Báo cáo thêm `mean(2 × abs(a−b)/(a+b))` để tham khảo độ lệch tương đối đối xứng; điều này cũng không loại bỏ hoàn toàn khác biệt số ngày quan sát.
- Số khách kỳ đầu không mua kỳ sau dùng **mọi khách đã mua kỳ đầu**, không chỉ khách đủ 3 ngày. “Không mua kỳ sau” chỉ nói về khoảng thời gian kỳ 2, không đồng nghĩa khách đã rời đi vĩnh viễn.

Không đặt một ngưỡng tự động để loại cột. Kết luận giữ/bỏ cần xét đồng thời độ phủ, biến thiên giữa khách, ổn định, mốc so sánh và mục đích sử dụng.

## Chạy lại

Cluster và Silver cần sẵn sàng. Giữ nguyên hồ sơ CP2 tại `spark_output/profile_nbt_20200728/`.

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master spark://spark-master:7077 --conf spark.driver.host=spark-master --conf spark.sql.shuffle.partitions=48 --conf spark.sql.adaptive.coalescePartitions.enabled=false --conf spark.executor.extraJavaOptions=-XX:ActiveProcessorCount=2 --executor-memory 512m /workspace/src/evaluate_nbt.py --output /output/nbt_cp3_20200728
```

`features/` trong đầu ra là dữ liệu khách riêng tư, không đưa lên Git. `report.json` chỉ chứa số tổng hợp. Job không ghi đè báo cáo hoặc đặc trưng đã có. Nếu đặc trưng đã ghi xong nhưng bước tổng hợp bị gián đoạn, có thể thêm `--resume-features` với đúng nguồn và quy ước của lần chạy đó.

Kiểm thử nhỏ:

```powershell
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" /workspace/tests/test_evaluate_nbt.py
```

Ba kiểm thử CP3 đã qua trên Spark 3.5.7 (46,58 giây): ngày chuyển quý, ranh giới kỳ, giao dịch trùng ngày, nhóm dưới ngưỡng 3/6 ngày, khoảng cách lẻ/chẵn, khách không quay lại và mốc so sánh chỉ dùng nguồn. Ba kiểm thử CP2 (80,84 giây) còn kiểm tra đủ 12 tháng và so cách tính chuyển đổi với cách dựng bảng từ đầu.


## Kết quả theo quý trên dữ liệu đầy đủ

Job kết thúc với `NBT_QUARTER_REBUILD_COMPLETED`. Đặc trưng quý được tính từ giao dịch Silver, không đổi tên các giá trị mùa cũ thành quý. Báo cáo đã xác nhận `unchanged_feature_checks_passed = true`: số khách, chỉ số thứ và nhịp mua không thay đổi so với bản trước.

Nguồn số liệu: [nbt_cp3_metrics.json](nbt_cp3_metrics.json); [notebook có kết quả](../notebooks/profile_nbt_duy.ipynb). Dữ liệu từng khách ở `spark_output/nbt_cp3_20200728/features/`, không đưa lên Git.

### Khách không mua kỳ sau

- Kỳ 1 có **957.022** khách mua hàng; **362.001 khách (37,83%)** không có ngày mua trong kỳ 2.
- **294.217** khách đủ ít nhất ba ngày ở mỗi kỳ.
- **130.084** khách đủ ít nhất sáu ngày ở cả hai kỳ, dùng cho nhóm chung.

Các kết quả ổn định trên khách còn mua không đại diện cho nhóm không mua trong kỳ sau.

### Nhãn thứ và quý có giữ nguyên không?

| Phép so | Khách | Thứ: cá nhân / chung | Chênh thứ (điểm %) | Quý: cá nhân / chung | Chênh quý (điểm %) |
|---|---:|---:|---:|---:|---:|
| Hai kỳ, ≥3 ngày | 294.217 | 23,85% / 31,09% | -7,23 | 34,47% / 39,74% | -5,27 |
| Hai kỳ, nhóm chung ≥6 ngày | 130.084 | 24,03% / 28,53% | -4,50 | 35,26% / 39,09% | -3,83 |
| Lẻ/chẵn kỳ 1 | 233.912 | 21,64% / 21,85% | -0,21 | 54,59% / 18,74% | 35,85 |
| Lẻ/chẵn kỳ 2 | 206.283 | 21,72% / 31,38% | -9,66 | 58,47% / 29,61% | 28,87 |
| Lẻ/chẵn kỳ 1, nhóm chung | 130.084 | 21,16% / 21,26% | -0,10 | 57,48% / 18,33% | 39,15 |
| Lẻ/chẵn kỳ 2, nhóm chung | 130.084 | 21,59% / 30,70% | -9,11 | 59,24% / 33,19% | 26,05 |

Mốc chung từ kỳ 1 là **thứ Bảy** và **Q2**. Quý cá nhân giữ nguyên **34,47%**, trong khi gán Q2 cho mọi khách khớp **39,74%**: chênh **-5,27 điểm**. Khoảng 95% cho chênh quý là **-5,48 đến -5,06 điểm**, giả định chênh lệch theo khách độc lập; không bao quát các thay đổi chung giữa những năm khác. Trên nhóm chung ≥6 ngày, quý cá nhân vẫn kém **3,83 điểm**.

Phép chia lẻ/chẵn trong cùng kỳ có mức khớp quý cao hơn, nhưng không thay thế bằng chứng giữa hai kỳ. Hai nửa có các ngày xen kẽ, có thể chịu ảnh hưởng của thứ tự bắt đầu và phá hòa; đây không phải bài dự đoán tương lai độc lập. Không dùng chênh lệch cao của phép chia này để kết luận quý là thói quen cá nhân bền vững.

### Nhịp mua và tỷ trọng thay đổi bao nhiêu?

| Phép so | MAE nhịp mua cá nhân / chung (ngày) | Độ lệch nhịp mua tương đối | MAE tỷ trọng thứ / quý (thang 0–1) |
|---|---:|---:|---:|
| Hai kỳ, ≥3 ngày | 24,41 / 21,16 | 0.663 | 0.136 / 0.158 |
| Hai kỳ, nhóm chung ≥6 ngày | 10,58 / 11,69 | 0.521 | 0.097 / 0.119 |
| Lẻ/chẵn kỳ 1 | 15,21 / 24,99 | 0.281 | 0.150 / 0.115 |
| Lẻ/chẵn kỳ 2 | 16,32 / 26,47 | 0.293 | 0.150 / 0.118 |
| Lẻ/chẵn kỳ 1, nhóm chung | 12,65 / 24,27 | 0.259 | 0.136 / 0.100 |
| Lẻ/chẵn kỳ 2, nhóm chung | 14,69 / 26,00 | 0.275 | 0.142 / 0.108 |

Mốc nhịp mua chung giữa hai kỳ là **27 ngày**. Trên nhóm ≥3 ngày, nhịp cá nhân có MAE **24,41 ngày**, kém mốc chung **21,16 ngày**. Nhóm ≥6 ngày có MAE cá nhân nhỏ hơn, nhưng mốc chung 27 ngày chưa được tối ưu riêng cho nhóm mua thường xuyên. Không suy ra khả năng dự đoán lần mua tới từ riêng kết quả này.

### Có phân biệt được khách không?

| Cột | Độ phủ | Phân vị 10% / 50% / 90% hoặc phân bố nhãn |
|---|---:|---|
| `purchase_days_all` | 100,00% | 1 / 3 / 16 |
| `purchase_days_365d` | 100,00% | 0 / 1 / 8 |
| `purchase_days_180d` | 100,00% | 0 / 1 / 4 |
| `days_since_last` | 96,17% | 12 / 142 / 562 |
| `median_gap_days` | 51,19% | 12 / 38 / 133 |
| `preferred_weekday_share` | 71,67% | 0,286 / 0,5 / 1 |
| `preferred_quarter_share` | 71,67% | 0,368 / 0,667 / 1 |
| `last_purchase_date` | 96,17% | Từ 20/9/2018 tới 28/7/2020; cùng thứ tự ngược với `days_since_last` |
| `preferred_weekday` | 71,67% | thứ Bảy: 24,54% số khách có nhãn |
| `preferred_quarter` | 71,67% | Q2: 35,52% số khách có nhãn |

`preferred_weekday_share`: đúng 0 = **0,00%**, đúng 1 = **37,08%** số khách có giá trị.

`preferred_quarter_share`: đúng 0 = **0,00%**, đúng 1 = **43,27%** số khách có giá trị.

Phân vị bỏ NULL và được tính xấp xỉ với độ chính xác 10.000. Tỷ trọng 100% có thể chỉ dựa trên một ngày mua; phải đọc kèm số ngày.

## Quyết định sau khi chuyển sang quý

| Cột | Cách dùng đề xuất | Căn cứ |
|---|---|---|
| `purchase_days_365d` | Giữ, tần suất chính | P10/P50/P90 = 0/1/8; tách khách còn mua gần đây |
| `purchase_days_180d`, `purchase_days_all` | Giữ để đối chiếu | Phân biệt hoạt động gần đây với lịch sử dài hạn |
| `last_purchase_date`, `days_since_last` | Giữ | Độ phủ 96,17%; mô tả lần mua gần nhất |
| `median_gap_days` | Giữ để mô tả lịch sử, chưa dùng riêng để đặt lịch | Chỉ có ở 51,19% khách; MAE giữa hai kỳ còn cao và kém mốc chung trên nhóm ≥3 ngày |
| `preferred_weekday`, `preferred_weekday_share` | Giữ trong bảng ứng viên để review, chưa chọn cho tập thuộc tính dùng chính | Thứ cá nhân kém mốc chung 7,23 điểm; trên nhóm chung vẫn kém 4,50 điểm |
| `preferred_quarter`, `preferred_quarter_share` | Giữ trong bảng ứng viên để phân tích; chưa coi là thuộc tính cá nhân bền vững trong tập dùng chính | Quý cá nhân kém mốc Q2 5,27 điểm; trên nhóm chung vẫn kém 3,83 điểm, dù chia lẻ/chẵn cùng kỳ có mức khớp cao |

Bảng CP2 vẫn giữ các cột quý để truy xuất, tái lập và review. Đề xuất chưa dùng quý trong tập thuộc tính dùng chính không có nghĩa cột quý bị xóa khỏi bảng dữ liệu, hoặc đã chứng minh nó không có ích cho mọi mục tiêu khác. Nếu M3/M4 thử quý như tín hiệu phụ, cần đánh giá lợi ích trên mục tiêu dự đoán cụ thể.

Kết quả mùa trước đây không áp dụng cho quý. Báo cáo lịch sử ở `docs/archive/nbt_season_20261229/`, dữ liệu cũ ở `spark_output/archive/season_before_quarter_20261229_074019/`.

Nội dung bàn giao cho Huy/Phát: **37,83% khách kỳ 1 không mua kỳ 2; 294.217 khách đủ ba ngày mỗi kỳ. Thứ và quý cá nhân đều kém mốc chung giữa hai kỳ. Ưu tiên tần suất và lần mua cuối; nhịp mua là mô tả lịch sử.** Chưa gửi tin nhắn hoặc yêu cầu review tự động.

Câu cần review: (1) Có nên thử quý như tín hiệu phụ ở M3/M4 dù độ ổn định giữa hai kỳ kém mốc chung? (2) Cần xử lý thế nào việc Q3 chỉ có 39 ngày quan sát mỗi kỳ? (3) Có cần tăng số ngày tối thiểu khi dùng nhịp mua không?
