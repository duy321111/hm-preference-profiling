# Kiểm tra độ tin cậy hồ sơ NBT — M2 CP3

Mã dựng và đánh giá: `src/evaluate_nbt.py`. Đầu vào là Silver đầy đủ và hồ sơ CP2 ngày 28/7/2020. Các phép thử mô tả **độ ổn định của thuộc tính**, chưa phải đánh giá dự đoán ngày mua tiếp theo.

## Thiết kế phép thử

| Mục | Quy ước |
|---|---|
| Kỳ 1 | 20/9/2018–28/7/2019, tính cả hai đầu |
| Kỳ 2 | 20/9/2019–28/7/2020, tính cả hai đầu |
| Đơn vị quan sát | Một khách trong một ngày mua; nhiều món và hai kênh trong ngày vẫn chỉ là một ngày |
| Điều kiện so hai kỳ | Khách có ít nhất 3 ngày mua trong **mỗi** kỳ |
| Nhịp mua | Trung vị chính xác khoảng cách giữa các ngày mua liên tiếp **trong từng kỳ**, NULL khi dưới 3 ngày |
| Thứ / mùa | Nhãn có nhiều ngày mua nhất; phá hòa bằng tổng số ngày mua toàn bộ khách trong **cùng kỳ**, rồi mã nhỏ hơn |
| Mã thứ | 1 = thứ Hai, …, 7 = Chủ nhật |
| Mã mùa | 1 = tháng 12–2, 2 = tháng 3–5, 3 = tháng 6–8, 4 = tháng 9–11 |
| Tỷ trọng | Số ngày mua mang nhãn đứng đầu / tổng số ngày mua trong kỳ |

Hai kỳ có cùng các tháng để giảm ảnh hưởng mùa; kỳ sau có thêm ngày nhuận 29/2/2020. Giao dịch trong khoảng nghỉ giữa hai kỳ hoặc sau 28/7/2020 bị loại. Không nối khoảng cách từ cuối kỳ 1 sang đầu kỳ 2.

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

Hai kiểm thử đã qua trên Spark 3.5.7 (37,98 giây): ranh giới kỳ, giao dịch trùng ngày, nhóm dưới ngưỡng 3/6 ngày, khoảng cách lẻ/chẵn, khách không quay lại và mốc so sánh chỉ dùng nguồn.

## Kết quả trên dữ liệu đầy đủ

Job kết thúc với `NBT_CP3_COMPLETED`. Báo cáo số tổng hợp được lưu tại [nbt_cp3_metrics.json](nbt_cp3_metrics.json); notebook có kết quả thực thi tại [profile_nbt_duy.ipynb](../notebooks/profile_nbt_duy.ipynb). Đặc trưng từng khách nằm ở `spark_output/nbt_cp3_20200728/features/`, không đưa lên Git.

### Khách không mua kỳ sau

- Kỳ 1 có **957.022** khách mua hàng.
- **362.001 khách (37,83%)** không có ngày mua trong kỳ 2. Có 595.021 khách mua ở cả hai kỳ.
- **294.217** khách có ít nhất 3 ngày mua ở mỗi kỳ, là tập so sánh chính.
- **130.084** khách có ít nhất 6 ngày ở cả hai kỳ, là tập chung cho các phép so có kiểm soát nhóm khách.

Không chấm hồ sơ ổn định chỉ trên toàn bộ khách kỳ 1 vì khách không mua kỳ 2 không có nhãn để so. Ngược lại, tỷ lệ ổn định trên nhóm còn mua không đại diện cho 37,83% khách không có giao dịch ở kỳ sau.

### Nhãn có giữ nguyên không?

Các tỷ lệ trong bảng dùng cùng mẫu cho nhãn cá nhân và nhãn chung. Chênh lệch tính theo điểm phần trăm.

| Phép so | Khách | Thứ: cá nhân / chung | Chênh thứ | Mùa: cá nhân / chung | Chênh mùa |
|---|---:|---:|---:|---:|---:|
| Hai kỳ, ≥3 ngày mỗi kỳ | 294.217 | 23,85% / 31,09% | −7,23 | 27,50% / 23,05% | +4,45 |
| Hai kỳ, nhóm chung ≥6 ngày | 130.084 | 24,03% / 28,53% | −4,50 | 28,07% / 23,75% | +4,32 |
| Lẻ/chẵn kỳ 1 | 233.912 | 21,64% / 21,85% | −0,21 | 49,05% / 8,06% | +40,99 |
| Lẻ/chẵn kỳ 2 | 206.283 | 21,72% / 31,38% | −9,66 | 48,88% / 9,75% | +39,12 |
| Lẻ/chẵn kỳ 1, nhóm chung | 130.084 | 21,16% / 21,26% | −0,10 | 51,79% / 7,49% | +44,30 |
| Lẻ/chẵn kỳ 2, nhóm chung | 130.084 | 21,59% / 30,70% | −9,11 | 49,07% / 11,30% | +37,77 |

Trong phép so chính, nhãn chung từ kỳ 1 là **thứ Bảy** và **mùa tháng 3–5**. Khoảng 95% cho chênh lệch cá nhân so với chung: thứ **−7,44 đến −7,03 điểm**, mùa **+4,26 đến +4,65 điểm**. Các khoảng này giả định các chênh lệch theo khách độc lập; không bao quát ảnh hưởng chung của chiến dịch bán hàng hoặc thay đổi hành vi giữa những năm khác.

Mức chênh mùa rất lớn ở phép chia lẻ/chẵn phải đọc thận trọng: chia theo thứ tự ngày mua và phá hòa có thể làm phân bố nhãn hai nửa khác nhau. Nhãn chung của nhóm lẻ là tháng 9–11 nhưng chỉ khớp 8–11% nhóm chẵn. Đây là phép thử độ nhạy, không phải một bài dự đoán tương lai độc lập. Kết luận về mùa ưu tiên bằng chứng **+4,45/+4,32 điểm giữa hai kỳ**, không dựa vào mức +40 điểm của lẻ/chẵn.

### Nhịp mua và tỷ trọng thay đổi bao nhiêu?

| Phép so | MAE nhịp mua cá nhân / chung (ngày) | Độ lệch nhịp mua tương đối đối xứng | MAE tỷ trọng thứ / mùa |
|---|---:|---:|---:|
| Hai kỳ, ≥3 ngày | 24,41 / 21,16 | 0,663 | 0,136 / 0,155 |
| Hai kỳ, nhóm chung ≥6 ngày | 10,58 / 11,69 | 0,521 | 0,097 / 0,114 |
| Lẻ/chẵn kỳ 1 | 15,21 / 24,99 | 0,281 | 0,150 / 0,112 |
| Lẻ/chẵn kỳ 2 | 16,32 / 26,47 | 0,293 | 0,150 / 0,114 |
| Lẻ/chẵn kỳ 1, nhóm chung | 12,65 / 24,27 | 0,259 | 0,136 / 0,096 |
| Lẻ/chẵn kỳ 2, nhóm chung | 14,69 / 26,00 | 0,275 | 0,142 / 0,104 |

Mốc nhịp mua chung giữa hai kỳ là **27 ngày**, lấy từ nguồn. Nhịp cá nhân chưa tốt hơn mốc này trên toàn bộ nhóm ≥3 ngày. Nhóm hoạt động nhiều có chênh lệch nhỏ hơn, nhưng không suy ra đó là khả năng dự đoán ngày mua tiếp theo. Độ lệch tương đối giữa hai kỳ cũng cao hơn các nhóm xen kẽ trong cùng kỳ.

### Các cột có phân biệt khách không?

| Cột | Độ phủ trên 1.371.980 khách | P10 / P50 / P90 hoặc nhãn phổ biến |
|---|---:|---|
| `purchase_days_all` | 100% | 1 / 3 / 16 ngày |
| `purchase_days_365d` | 100% | 0 / 1 / 8 ngày |
| `purchase_days_180d` | 100% | 0 / 1 / 4 ngày |
| `last_purchase_date` | 96,17% | Từ 20/9/2018 tới 28/7/2020; cùng thứ tự ngược với `days_since_last` |
| `days_since_last` | 96,17% | 12 / 142 / 561 ngày |
| `median_gap_days` | 51,19% | 12 / 38 / 133 ngày |
| `preferred_weekday` | 71,67% | Thứ Bảy: 24,54% số khách có nhãn |
| `preferred_season` | 71,67% | Tháng 6–8: 36,14% số khách có nhãn |
| `preferred_weekday_share` | 71,67% | 0,286 / 0,5 / 1; đúng 0: 0%; đúng 1: 37,08% |
| `preferred_season_share` | 71,67% | 0,375 / 0,667 / 1; đúng 0: 0%; đúng 1: 43,23% |

Các tỷ lệ đúng 0/1 dùng số khách **có giá trị** làm mẫu số. Phân vị bỏ NULL và được tính xấp xỉ với độ chính xác 10.000. Nhãn/tỷ trọng có NULL ở khách không mua trong 365 ngày; tỷ trọng 100% có thể chỉ dựa trên một ngày mua, nên phải đọc kèm số ngày.

## Quyết định giữ / bỏ

| Cột | Quyết định cho hồ sơ M2 | Căn cứ và giới hạn |
|---|---|---|
| `purchase_days_365d` | Giữ, tần suất chính | Phân biệt khách không hoạt động với khách mua gần đây; P10/P50/P90 = 0/1/8 |
| `purchase_days_180d`, `purchase_days_all` | Giữ để đối chiếu | Cùng khách có thể có lịch sử dài nhưng gần đây không mua; các phân bố khác cột 365 ngày |
| `last_purchase_date`, `days_since_last` | Giữ | Bao phủ 96,17%; mô tả lần mua gần nhất, không coi là sở thích bất biến |
| `median_gap_days` | Giữ làm mô tả nhịp lịch sử, không dùng một mình để đặt lịch tiếp cận | Chỉ có ở 51,19% khách, P10/P90 khác nhau rõ; MAE giữa hai kỳ 24,41 ngày và kém mốc chung ở nhóm ≥3 ngày, nên chưa chứng minh được năng lực dự đoán |
| `preferred_season`, `preferred_season_share` | Giữ như tín hiệu mô tả yếu, dùng kèm số ngày và tỷ trọng | Cá nhân hơn mốc chung +4,45 điểm, còn +4,32 điểm trên nhóm chung; tỷ lệ giữ nguyên chỉ 27,50%, cần kiểm chứng dự đoán ở M3/M4 |
| `preferred_weekday`, `preferred_weekday_share` | Bỏ khỏi tập thuộc tính dùng chính; giữ trong dữ liệu thử nghiệm để review | Thứ cá nhân kém mốc chung −7,23 điểm và −4,50 điểm ở nhóm chung; chưa có lợi ích thuyết phục cho cá nhân hóa theo thứ |

Không xóa cột ứng viên khỏi Parquet CP2 đã kiểm chứng: đó là dữ liệu thí nghiệm và giúp tái lập kết quả. Khi Phát ghép bảng phục vụ M2, chọn các cột giữ theo quyết định trên và bỏ hai cột `preferred_weekday*` khỏi đầu vào dùng chính. Ba phép kiểm tra CP2 vẫn áp dụng cho bản ứng viên.

Nội dung bàn giao cho Huy/Phát: **37,83% khách kỳ 1 không mua trong kỳ 2; chỉ 294.217 khách đủ 3 ngày mỗi kỳ để so độ ổn định. Bỏ thuộc tính thứ khỏi tập dùng chính; giữ mùa có điều kiện, nhịp mua chỉ là mô tả lịch sử.** Chưa gửi tin nhắn hay yêu cầu review tự động.

Ba câu nên review: (1) Có chấp nhận giữ mùa khi tỷ lệ giữ nguyên chỉ 27,5% dù hơn mốc chung không? (2) Có cần nâng điều kiện dùng nhịp mua ngoài mức ba ngày tối thiểu không? (3) Nên kiểm chứng các quyết định này bằng mục tiêu timing nào ở M3/M4?
