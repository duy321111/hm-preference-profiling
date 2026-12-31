# CP3 — Phân bố và kiểm chứng profile 34 cột

## Đọc phân bố profile trước khi đánh giá

Bộ **34 cột**, **1,371,980 khách**, ngày chốt **28/7/2020**. Phần này mô tả profile CP2 thực tế; phần so thời gian sau đó dùng 10 snapshot cuối tháng từ 9/2019 đến 6/2020. Hai cột định danh kiểm tra khóa; hai cột ngày có biểu đồ thời gian; 30 cột số được thể hiện trong histogram, heatmap và box plot.

**Cách đọc box plot:** Hộp = P25–P75; vạch giữa = P50; râu = P5–P95. Không vẽ các điểm ngoài râu; P99/Max trong CSV/JSON giữ thông tin phần đuôi. n = số khách có giá trị hợp lệ. Trục symlog tuyến tính gần 0 và nén phần đuôi; số trên trục vẫn là giá trị gốc. Không coi hai phân bố giống nhau là bằng chứng đủ về thói quen.

### Có giá trị, bằng 0 và thiếu dữ liệu

![Có giá trị, bằng 0 và thiếu dữ liệu](../../figures/nbt_cp3_34/01_coverage_zero_null.png)

Đọc tỷ lệ NULL trước khi xem nhịp mua: không đủ lịch sử khác với nhịp mua bằng 0. Số đếm bằng 0 là giá trị hợp lệ.
### Phân bố mức mua

![Phân bố mức mua](../../figures/nbt_cp3_34/02_purchase_counts.png)

Bốn cửa sổ được vẽ riêng, giữ cả khách chưa mua. 80.8% khách có 0 ngày mua trong 30 ngày, 60.9% có 0 ngày mua trong 90 ngày. P99 và Max cho thấy đuôi dài.
### Phân bố nhịp mua, CV và khoảng mua mới nhất

![Phân bố nhịp mua, CV và khoảng mua mới nhất](../../figures/nbt_cp3_34/03_purchase_gaps.png)

Nhịp mua có giá trị ở 702,325 khách (51.2%); trong nhóm này P50=38 ngày, P90=133 ngày. Histogram chỉ dùng giá trị không NULL. CV không có đơn vị; hai khoảng cách còn lại tính bằng ngày.
### Phân bố ngày mua đầu và cuối

![Phân bố ngày mua đầu và cuối](../../figures/nbt_cp3_34/04_purchase_dates.png)

Ngày đầu là lần đầu quan sát trong bộ dữ liệu. Các tháng ở ranh giới dữ liệu không trọn vẹn, nên không diễn giải độ cao cột thành mùa vụ.
### Phân bố toàn bộ 23 cột lịch

![Phân bố toàn bộ 23 cột lịch](../../figures/nbt_cp3_34/05_calendar_count_heatmap.png)

Mỗi hàng cộng thành 100% khách. Heatmap giúp thấy trực tiếp mỗi thuộc tính có bao nhiêu số 0, bao nhiêu khách có lịch sử dày hơn. Ô làm tròn thành 0.0% vẫn có thể chứa một số ít khách; số đếm chính xác được lưu trong JSON.
### Box plot 23 cột lịch

![Box plot 23 cột lịch](../../figures/nbt_cp3_34/06_calendar_boxes.png)

Chỉ giữ khách có ít nhất một ngày mua trong cửa sổ 365 ngày, nhưng vẫn giữ số 0 ở từng nhóm lịch. Hộp co về 0 là đặc điểm thật của phân bố thưa.
### Phân bố lịch tổng thể và trung bình mỗi khách

![Phân bố lịch tổng thể và trung bình mỗi khách](../../figures/nbt_cp3_34/07_calendar_shares.png)

Hai cách gộp có trọng số khác nhau. Tỷ trọng chưa điều chỉnh cơ hội quan sát lịch, nên chưa gọi là sở thích.
### Box plot thuộc tính theo lượng lịch sử

![Box plot thuộc tính theo lượng lịch sử](../../figures/nbt_cp3_34/08_gaps_by_history.png)

So hình dạng phân bố giữa các nhóm trước khi xem độ ổn định. Nhóm 1–2 ngày mua không có median_gap/CV theo định nghĩa CP2.

## Thiết kế so thời gian


- Giữ nguyên định nghĩa CP2 và cả 34 cột; tính toàn bộ bằng SQL độc lập, đối chiếu Spark trên mẫu. Dựng 10 snapshot cuối tháng từ 30/9/2019 đến 30/6/2020. Mỗi cửa sổ 365 ngày được bao phủ bởi nguồn; không tính thuộc tính chỉ từ giao dịch trong riêng một tháng/quý.
- Chín cặp cách một tháng và bảy cặp cách ba tháng. “Theo quý” ở đây là độ trễ ba tháng, không phải chỉ các quý lịch độc lập. Số ngày thực tế của từng cặp được lưu trong JSON.
- Cùng tập khách ở hai mốc. Nhịp/CV chỉ so khi có giá trị ở cả hai mốc; phân bố chỉ so khi có ít nhất một ngày mua trong 365 ngày ở cả hai mốc. Luôn báo cáo độ phủ.
- Chia theo số ngày mua toàn lịch sử tại mốc đầu (0, 1–2, 3–5, 6–10, 11+) và có/không mua thêm. Đây là nhóm mô tả, không phải ngưỡng chứng nhận độ tin cậy.
- Chênh lệch số = |giá trị sau − giá trị trước|. TV = 1/2 × tổng chênh lệch tuyệt đối tỷ trọng; 0 nghĩa phân bố giống nhau, 1 nghĩa không chồng lấn. Tỷ trọng chỉ tính để đánh giá, không đổi schema CP2.
- P50/P90 toàn bộ dùng quantile_cont chính xác; P90 mô tả đuôi biến động, không phải khoảng tin cậy. Chênh lệch gap_cv ≤ 1e-10 được xem là 0 để loại nhiễu làm tròn.

## Độ phủ tại từng mốc

### Độ phủ qua các ngày chốt

![Độ phủ qua các ngày chốt](../../figures/nbt_cp3_34/09_coverage_over_time.png)

Tỷ lệ có thuộc tính thay đổi cùng lượng lịch sử; bảng bên dưới cung cấp số khách chính xác.

| Ngày chốt | Khách | Chưa mua | Có nhịp/CV | Có last_gap | Có phân bố lịch |
|---|---:|---:|---:|---:|---:|
| 2019-09-30 | 1,371,980 | 354,299 | 508,567 (37.07%) | 661,958 (48.25%) | 996,436 (72.63%) |
| 2019-10-31 | 1,371,980 | 322,673 | 530,652 (38.68%) | 685,854 (49.99%) | 985,172 (71.81%) |
| 2019-11-30 | 1,371,980 | 285,683 | 552,752 (40.29%) | 711,075 (51.83%) | 980,857 (71.49%) |
| 2019-12-31 | 1,371,980 | 255,103 | 574,148 (41.85%) | 734,594 (53.54%) | 976,801 (71.20%) |
| 2020-01-31 | 1,371,980 | 229,968 | 591,401 (43.11%) | 753,304 (54.91%) | 971,402 (70.80%) |
| 2020-02-29 | 1,371,980 | 204,908 | 607,868 (44.31%) | 771,694 (56.25%) | 962,257 (70.14%) |
| 2020-03-31 | 1,371,980 | 176,666 | 622,883 (45.40%) | 789,884 (57.57%) | 966,487 (70.44%) |
| 2020-04-30 | 1,371,980 | 135,977 | 641,007 (46.72%) | 814,117 (59.34%) | 982,872 (71.64%) |
| 2020-05-31 | 1,371,980 | 105,459 | 660,784 (48.16%) | 837,919 (61.07%) | 987,522 (71.98%) |
| 2020-06-30 | 1,371,980 | 73,774 | 685,395 (49.96%) | 865,255 (63.07%) | 989,623 (72.13%) |

## Phân bố thuộc tính qua các snapshot

### Phân bố thuộc tính qua 10 snapshot

![Phân bố thuộc tính qua 10 snapshot](../../figures/nbt_cp3_34/10_snapshot_gap_boxes.png)

Đây là phân bố tại từng mốc, tập đủ điều kiện có thể thay đổi. Các biểu đồ tiếp theo mới đo chênh lệch trên cùng khách.

## Cách một tháng

### Box plot thay đổi cách một tháng

![Box plot thay đổi cách một tháng](../../figures/nbt_cp3_34/11_change_gaps_monthly.png)

Tách khách có mua thêm để tránh phần lớn giá trị 0 ở khách không mua thêm che khuất biến động.
### Box plot thay đổi phân bố lịch cách một tháng

![Box plot thay đổi phân bố lịch cách một tháng](../../figures/nbt_cp3_34/12_change_calendar_monthly.png)

TV biểu diễn mức dịch chuyển toàn bộ phân bố, không chỉ nhãn đứng đầu. Mỗi hộp ghi số khách đủ điều kiện.

**Đổi mẫu số khi đọc bảng:** các box plot bên trên chỉ xét khách có mua thêm; bảng tổng hợp bên dưới gộp cả khách có và không mua thêm. Vì vậy P50 của bảng có thể bằng 0 dù hộp của nhóm mua thêm dịch chuyển rõ.


| Cặp mốc | Khách có nhịp cả hai mốc | Δ nhịp P50/P90 (ngày) | Δ CV P50/P90 | Khách so được lịch | TV thứ P50/P90 | TV tháng P50/P90 | TV quý P50/P90 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019-09-30 → 2019-10-31 | 508,567 | 0 / 7.5 | 0 / 0.1141 | 952,948 | 0 / 0.25 | 0 / 0.2857 | 0 / 0.2 |
| 2019-10-31 → 2019-11-30 | 530,652 | 0 / 7.5 | 0 / 0.109 | 941,738 | 0 / 0.25 | 0 / 0.3 | 0 / 0.2083 |
| 2019-11-30 → 2019-12-31 | 552,752 | 0 / 7 | 0 / 0.1067 | 943,053 | 0 / 0.25 | 0 / 0.2857 | 0 / 0.2 |
| 2019-12-31 → 2020-01-31 | 574,148 | 0 / 5.5 | 0 / 0.0804 | 942,873 | 0 / 0.2 | 0 / 0.25 | 0 / 0.2 |
| 2020-01-31 → 2020-02-29 | 591,401 | 0 / 5 | 0 / 0.0766 | 933,033 | 0 / 0.2 | 0 / 0.25 | 0 / 0.2 |
| 2020-02-29 → 2020-03-31 | 607,868 | 0 / 3.5 | 0 / 0.0645 | 933,356 | 0 / 0.2 | 0 / 0.25 | 0 / 0.2 |
| 2020-03-31 → 2020-04-30 | 622,883 | 0 / 3.5 | 0 / 0.0633 | 935,104 | 0 / 0.25 | 0 / 0.2857 | 0 / 0.2 |
| 2020-04-30 → 2020-05-31 | 641,007 | 0 / 4.5 | 0 / 0.0826 | 949,799 | 0 / 0.25 | 0 / 0.3333 | 0 / 0.225 |
| 2020-05-31 → 2020-06-30 | 660,784 | 0 / 7.5 | 0 / 0.113 | 948,223 | 0 / 0.3333 | 0 / 0.3333 | 0 / 0.2557 |

## Cách ba tháng

### Box plot thay đổi cách ba tháng

![Box plot thay đổi cách ba tháng](../../figures/nbt_cp3_34/11_change_gaps_quarterly.png)

Cùng định nghĩa CP2, ngày chốt cách nhau ba tháng. Không tính nhịp chỉ từ giao dịch nằm trong một quý.
### Box plot thay đổi phân bố lịch cách ba tháng

![Box plot thay đổi phân bố lịch cách ba tháng](../../figures/nbt_cp3_34/12_change_calendar_quarterly.png)

Các cửa sổ 365 ngày vẫn chồng lấn; đây là mức cập nhật profile, chưa chứng minh thói quen hằng năm.

**Đổi mẫu số khi đọc bảng:** các box plot bên trên chỉ xét khách có mua thêm; bảng tổng hợp bên dưới gộp cả khách có và không mua thêm. Vì vậy P50 của bảng có thể bằng 0 dù hộp của nhóm mua thêm dịch chuyển rõ.


| Cặp mốc | Khách có nhịp cả hai mốc | Δ nhịp P50/P90 (ngày) | Δ CV P50/P90 | Khách so được lịch | TV thứ P50/P90 | TV tháng P50/P90 | TV quý P50/P90 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019-09-30 → 2019-12-31 | 508,567 | 0.5 / 19 | 0.0364 / 0.2514 | 875,983 | 0.1409 / 0.5 | 0.1667 / 0.5 | 0.0758 / 0.5 |
| 2019-10-31 → 2020-01-31 | 530,652 | 0.5 / 18.5 | 0.0303 / 0.2344 | 873,690 | 0.1333 / 0.5 | 0.1538 / 0.5 | 0.0893 / 0.5 |
| 2019-11-30 → 2020-02-29 | 552,752 | 0 / 17.5 | 0.0225 / 0.2171 | 873,877 | 0.125 / 0.5 | 0.1429 / 0.5 | 0.0833 / 0.5 |
| 2019-12-31 → 2020-03-31 | 574,148 | 0 / 15.5 | 0.0127 / 0.1896 | 878,703 | 0.1164 / 0.5 | 0.1429 / 0.5 | 0.0604 / 0.5 |
| 2020-01-31 → 2020-04-30 | 591,401 | 0 / 15 | 0.0063 / 0.18 | 876,472 | 0.125 / 0.5 | 0.1429 / 0.5 | 0.0833 / 0.5 |
| 2020-02-29 → 2020-05-31 | 607,868 | 0 / 14.5 | 0.0037 / 0.1871 | 872,989 | 0.1333 / 0.5 | 0.1667 / 0.5 | 0.0893 / 0.5 |
| 2020-03-31 → 2020-06-30 | 622,883 | 0 / 17 | 0.0151 / 0.2259 | 867,774 | 0.1667 / 0.5 | 0.1952 / 0.5 | 0.0972 / 0.5 |

## Khách có mua thêm: phân tích theo lượng lịch sử

### Box plot biến động theo lượng lịch sử

![Box plot biến động theo lượng lịch sử](../../figures/nbt_cp3_34/13_change_by_history.png)

So riêng các nhóm có mua thêm và đủ lịch sử. Hàng trên và dưới có mốc đầu và tập khách khác nhau; không đọc như một thí nghiệm cùng mẫu.

Hai cặp gần nhất bên dưới minh họa việc tách nhóm; CSV chứa đủ mọi cặp. Không dùng P50 gộp cả khách không mua thêm để kết luận mọi khách đều ổn định.

| Cặp mốc | Số ngày mua tại mốc đầu | Khách có mua thêm | Có nhịp cả hai mốc | Δ nhịp P50/P90 (ngày) | Δ CV P50/P90 | Khách so được lịch | TV thứ P50/P90 |
|---|---|---:|---:|---:|---:|---:|---:|
| 2020-05-31 → 2020-06-30 | 0 | 31,685 | 0 | — | — | 0 | — |
| 2020-05-31 → 2020-06-30 | 1-2 | 41,536 | 0 | — | — | 34,253 | 0.5 / 0.6667 |
| 2020-05-31 → 2020-06-30 | 3-5 | 47,921 | 47,921 | 19.5 / 86 | 0.1535 / 0.5204 | 45,910 | 0.25 / 0.5 |
| 2020-05-31 → 2020-06-30 | 6-10 | 62,018 | 62,018 | 5.5 / 23.5 | 0.0765 / 0.2589 | 61,630 | 0.1667 / 0.35 |
| 2020-05-31 → 2020-06-30 | 11+ | 121,858 | 121,858 | 1 / 5.5 | 0.0327 / 0.1368 | 121,825 | 0.1111 / 0.2143 |
| 2020-03-31 → 2020-06-30 | 0 | 102,892 | 0 | — | — | 0 | — |
| 2020-03-31 → 2020-06-30 | 1-2 | 87,490 | 0 | — | — | 71,614 | 0.5 / 1 |
| 2020-03-31 → 2020-06-30 | 3-5 | 88,575 | 88,575 | 18 / 77.5 | 0.1578 / 0.5899 | 85,839 | 0.3333 / 0.6667 |
| 2020-03-31 → 2020-06-30 | 6-10 | 104,446 | 104,446 | 5 / 22 | 0.0849 / 0.3079 | 104,126 | 0.25 / 0.5 |
| 2020-03-31 → 2020-06-30 | 11+ | 154,949 | 154,949 | 1 / 6 | 0.0536 / 0.1995 | 154,924 | 0.175 / 0.3214 |

## Tính đúng và thông tin tương lai


- Đối chiếu độc lập bằng DuckDB 2.0.1 trên toàn bộ **1,371,980 khách**; tổng số ô lệch ngoài dung sai: **0**. Không thiếu/thừa khách.
- Sai số tuyệt đối lớn nhất của gap_cv giữa Spark và DuckDB: 8.88e-16. So gap_cv bằng dung sai 1e-10 × max(1, |a|, |b|); các cột khác so chính xác, kể cả NULL.
- Dựng lại CP2 tại 28/7/2020 bằng SQL từ ngày mua đã loại trùng: **0** chênh lệch ngoài dung sai so với Parquet đã lưu.
- Kiểm tra toàn bộ khách tại hai ngày chốt 31/12/2019 và 31/3/2020: đầu vào đầy đủ so với đầu vào đã cắt đến ngày chốt. Thử thêm giao dịch 1/4/2020 cho mọi khách, vẫn chốt tại 31/3/2020.
- Tổng chênh lệch trong các phép thử tương lai: **0**. Phạm vi kết luận là 34 cột tính từ lịch sử giao dịch với danh sách khách cố định; không xác nhận danh sách khách đã tồn tại đầy đủ tại mỗi thời điểm quá khứ.
- Pipeline Spark thực tế được kiểm chứng riêng trên mẫu cố định **10,000 khách** chọn theo thứ tự md5(customer_id), giữ toàn bộ lịch sử của các khách này. Đối chiếu SQL tại ba mốc có **0** chênh lệch; kiểm tra cắt tương lai tại hai mốc có **0** chênh lệch; thêm giao dịch tương lai có **0** chênh lệch. Các phép leak Spark này chỉ chạy trên mẫu, không phải toàn bộ 1,37 triệu khách.
- Mỗi snapshot qua kiểm tra khóa, số dòng, cửa sổ, ngày, điều kiện NULL, tổng thứ/tháng/quý và quý bằng tổng ba tháng.
- Vi phạm quy tắc chuyển tiếp (tổng ngày mua không giảm; ngày đầu không đổi sau lần đầu; ngày cuối/last_gap không đổi khi không mua thêm): **0** lượt khách-cặp kỳ.

## Kết luận từ các phép thử


- Chưa phát hiện lỗi cần sửa trong công thức CP2 qua các phép đối chiếu và kiểm tra tương lai đã chạy. Đối chiếu đầy đủ bản CP2 đã lưu đạt; kiểm tra pipeline Spark qua nhiều ngày chốt chỉ trên mẫu 10.000 khách.
- Trong cặp 2020-05-31 → 2020-06-30, với khách có mua thêm: nhóm từng mua 3–5 ngày có Δ nhịp P50/P90 = 19.5/86 ngày; nhóm trên 10 ngày có 1/5.5 ngày. Nhịp lịch sử nhạy hơn ở nhóm ít dữ liệu trong phép so này; không gọi nhịp mua đáng tin như nhau cho mọi khách.
- Tại mốc cuối, chỉ 685,395/1,371,980 (49.96%) khách tính được nhịp/CV. Đủ ba ngày mua là điều kiện tính được, chưa phải bằng chứng đủ mạnh về thói quen.
- Giữ last_gap_days như mô tả khoảng mua mới nhất; không yêu cầu nó ổn định như một đặc trưng thói quen. Giữ số đếm lịch như mô tả lịch sử, chưa diễn giải thành sở thích hay xác suất mua.
- Các cặp có tập khách đủ điều kiện và mốc đầu khác nhau; không diễn giải chênh lệch P50 giữa hai cặp như mức tăng/giảm trên một mẫu khách cố định.

## Đọc kết quả và giới hạn


- Xem CSV để đối chiếu nhóm ít/nhiều lịch sử và có/không mua thêm. Một khách xuất hiện ở nhiều cặp, không cộng các cặp thành số khách độc lập và không lấy trung bình các P50/P90 để coi là phân vị toàn bộ.
- Sai phép tính hoặc leak thì sửa pipeline. Biến động đúng do giao dịch mới/cửa sổ trượt thì giữ giá trị và giải thích; chưa có ngưỡng chung để loại cột chỉ vì profile thay đổi.
- Các cửa sổ 365 ngày chồng lấn mạnh, nhịp mua dùng lịch sử tích lũy cũng dùng chung dữ liệu. Ít đổi chỉ chứng minh profile cập nhật tương đối chậm trong thiết kế này, chưa chứng minh thói quen bền vững hoặc khả năng dự đoán. Không dùng kết quả này để khẳng định mùa vụ lặp lại hằng năm.
- Các tháng/quý trong cửa sổ có thời lượng quan sát khác nhau. TV đo biến động phân bố số ngày mua đã quan sát, chưa tách ảnh hưởng cơ hội lịch và thay đổi sở thích.
- Tính đúng được kiểm chứng trong Silver; không chứng minh nguồn đã thu đủ giao dịch thực tế.

## Tái lập


Mã chạy toàn bộ: `scripts/calculate_cp3_sql.py`, `scripts/audit_cp2_34.py`, `src/check_cp3_spark_sample.py`, `scripts/report_cp3_snapshots.py`. Kiểm thử đáp án tính tay: `tests/test_cp3_snapshots.py`.

Snapshot SQL đầy đủ dạng Parquet nén, mẫu kiểm chứng Spark và log lưu tại `spark_output/cp3_34_snapshots_v1/` (được Git bỏ qua). JSON/CSV trong docs chỉ chứa số tổng hợp. Báo cáo CP3 cũ được giữ riêng.

Lệnh tính số liệu và xuất báo cáo trên Windows:

```powershell
.\venv\Scripts\python.exe scripts/audit_cp2_34.py
.\venv\Scripts\python.exe scripts/calculate_cp3_sql.py
docker compose -f compose.spark.yaml up -d spark-master
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" --driver-memory 1g --conf spark.sql.shuffle.partitions=8 /workspace/src/check_cp3_spark_sample.py
.\venv\Scripts\python.exe scripts/plot_cp3_distributions.py
.\venv\Scripts\python.exe scripts/report_cp3_snapshots.py
.\venv\Scripts\python.exe scripts/update_cp3_notebook.py
```



Bản lưu trữ theo mốc cuối tháng: xem [HTML có hình nhúng](nbt_cp3_34.html) và [metrics gốc](nbt_cp3_34_metrics.json). Các CSV chi tiết không được đóng gói trong bản lưu trữ này.
