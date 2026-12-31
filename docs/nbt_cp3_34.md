# CP3 — Phân bố và kiểm chứng profile 34 cột

## CP2 — Phân bố profile đã tạo

Bộ **34 cột**, **1,371,980 khách**, ngày chốt **28/7/2020**. Phần này mô tả profile CP2 thực tế; phần CP3 sau đó dùng 11 snapshot từ 02/10/2019 đến 28/7/2020, mỗi bước đúng 30 ngày. Hai cột định danh kiểm tra khóa; hai cột ngày có biểu đồ thời gian; 30 cột số được thể hiện trong histogram, heatmap và box plot.

**Các số thống kê:** P50 là trung vị: một nửa giá trị không vượt mốc này. P90 là mốc mà 90% giá trị không vượt qua; đây không phải “độ tin cậy 90%”. TV đo mức khác biệt giữa hai phân bố lịch: 0 là giống nhau, 1 là không chồng lấn; không phải tỷ lệ khách dự đoán đúng.

**Cách đọc hình:** các trục đều dùng thang thường; biểu đồ cột chia nhóm giá trị, nhóm cuối giữ cả phần đuôi. Trong box plot, hộp chứa 50% khách ở giữa và vạch giữa là trung vị. Hộp = P25–P75; vạch giữa = P50; râu = P5–P95. Không vẽ các điểm ngoài râu; P99/Max trong CSV/JSON giữ thông tin phần đuôi. n = số khách có giá trị hợp lệ. Không coi hai phân bố giống nhau là bằng chứng đủ về thói quen.

### Có giá trị, bằng 0 và thiếu dữ liệu

![Có giá trị, bằng 0 và thiếu dữ liệu](figures/nbt_cp3_34_30_90/01_coverage_zero_null.png)

Đọc tỷ lệ NULL trước khi xem nhịp mua: không đủ lịch sử khác với nhịp mua bằng 0. Số đếm bằng 0 là giá trị hợp lệ.
### Phân bố mức mua

![Phân bố mức mua](figures/nbt_cp3_34_30_90/02_purchase_counts.png)

Bốn cửa sổ được vẽ riêng, giữ cả khách chưa mua. 80.8% khách có 0 ngày mua trong 30 ngày, 60.9% có 0 ngày mua trong 90 ngày. P99 và Max cho thấy đuôi dài.
### Phân bố nhịp mua, CV và khoảng mua mới nhất

![Phân bố nhịp mua, CV và khoảng mua mới nhất](figures/nbt_cp3_34_30_90/03_purchase_gaps.png)

Nhịp mua có giá trị ở 702,325 khách (51.2%); trong nhóm này P50=38 ngày, P90=133 ngày. Histogram chỉ dùng giá trị không NULL. CV không có đơn vị; hai khoảng cách còn lại tính bằng ngày.
### Phân bố ngày mua đầu và cuối

![Phân bố ngày mua đầu và cuối](figures/nbt_cp3_34_30_90/04_purchase_dates.png)

Ngày đầu là lần đầu quan sát trong bộ dữ liệu. Các tháng ở ranh giới dữ liệu không trọn vẹn, nên không diễn giải độ cao cột thành mùa vụ.
### Phân bố toàn bộ 23 cột lịch

![Phân bố toàn bộ 23 cột lịch](figures/nbt_cp3_34_30_90/05_calendar_count_heatmap.png)

Mỗi hàng cộng thành 100% khách. Heatmap giúp thấy trực tiếp mỗi thuộc tính có bao nhiêu số 0, bao nhiêu khách có lịch sử dày hơn. Ô làm tròn thành 0.0% vẫn có thể chứa một số ít khách; số đếm chính xác được lưu trong JSON.
### Box plot 23 cột lịch

![Box plot 23 cột lịch](figures/nbt_cp3_34_30_90/06_calendar_boxes.png)

Chỉ giữ khách có ít nhất một ngày mua trong cửa sổ 365 ngày, nhưng vẫn giữ số 0 ở từng nhóm lịch. Hộp co về 0 là đặc điểm thật của phân bố thưa.
### Phân bố lịch tổng thể và trung bình mỗi khách

![Phân bố lịch tổng thể và trung bình mỗi khách](figures/nbt_cp3_34_30_90/07_calendar_shares.png)

Hai cách gộp có trọng số khác nhau. Tỷ trọng chưa điều chỉnh cơ hội quan sát lịch, nên chưa gọi là sở thích.
### Box plot thuộc tính theo lượng lịch sử

![Box plot thuộc tính theo lượng lịch sử](figures/nbt_cp3_34_30_90/08_gaps_by_history.png)

So hình dạng phân bố giữa các nhóm trước khi xem độ ổn định. Nhóm 1–2 ngày mua không có median_gap/CV theo định nghĩa CP2.

## CP3 — Thiết kế so thời gian


- Giữ nguyên định nghĩa CP2 và cả 34 cột; tính toàn bộ bằng SQL độc lập, đối chiếu Spark trên mẫu. Dựng 11 snapshot từ 02/10/2019 đến 28/7/2020, mỗi bước đúng 30 ngày. Mỗi cửa sổ 365 ngày được bao phủ bởi nguồn; không tính thuộc tính chỉ từ giao dịch trong riêng một tháng/quý.
- Có 8 mốc đầu dùng chung cho hai phép so: mỗi mốc so với đúng 30 ngày và đúng 90 ngày sau, tổng cộng 16 cặp. Lùi từng bước 30 ngày từ cutoff cuối 28/7/2020; chỉ nhận mốc đầu đã có đủ 365 ngày nguồn và còn đủ 90 ngày theo dõi.
- Lý do chọn 30/90 ngày: sau 30 ngày cửa sổ mua 30 ngày được thay mới hoàn toàn; sau 90 ngày cửa sổ 90 ngày cũng được thay mới. Đây là phép kiểm tra mức thay đổi khi cập nhật profile, không khẳng định đó là lịch cập nhật tối ưu.
- Dùng toàn bộ giao dịch 20/9/2018–28/7/2020. Mỗi snapshot chỉ nhìn lịch sử đến ngày chốt của nó; đoạn đầu dữ liệu là lịch sử tính nhịp/CV/tổng ngày mua. Không chia giao dịch thành các tháng riêng để tính lại thuộc tính.
- Dữ liệu đến hết 28/7/2020 có 8,403,399 cặp khách–ngày mua khác nhau. Giao dịch cùng khách cùng ngày được gộp; đây không phải số món hàng.
- Cùng tập khách ở hai mốc. Nhịp/CV chỉ so khi có giá trị ở cả hai mốc; phân bố chỉ so khi có ít nhất một ngày mua trong 365 ngày ở cả hai mốc. Luôn báo cáo độ phủ.
- Chia theo số ngày mua toàn lịch sử tại mốc đầu (0, 1–2, 3–5, 6–10, 11+) và có/không mua thêm. Đây là nhóm mô tả, không phải ngưỡng chứng nhận độ tin cậy.
- Chênh lệch số = |giá trị sau − giá trị trước|. TV = 1/2 × tổng chênh lệch tuyệt đối tỷ trọng; 0 nghĩa phân bố giống nhau, 1 nghĩa không chồng lấn. Tỷ trọng chỉ tính để đánh giá, không đổi schema CP2.
- P50/P90 toàn bộ dùng quantile_cont chính xác; P90 mô tả đuôi biến động, không phải khoảng tin cậy. Chênh lệch gap_cv ≤ 1e-10 được xem là 0 để loại nhiễu làm tròn.

### Lịch so sánh cụ thể

| Mốc đầu T | T + 30 ngày | T + 90 ngày |
|---|---|---|
| 2019-10-02 | 2019-11-01 | 2019-12-31 |
| 2019-11-01 | 2019-12-01 | 2020-01-30 |
| 2019-12-01 | 2019-12-31 | 2020-02-29 |
| 2019-12-31 | 2020-01-30 | 2020-03-30 |
| 2020-01-30 | 2020-02-29 | 2020-04-29 |
| 2020-02-29 | 2020-03-30 | 2020-05-29 |
| 2020-03-30 | 2020-04-29 | 2020-06-28 |
| 2020-04-29 | 2020-05-29 | 2020-07-28 |

## Độ phủ tại từng mốc

### Độ phủ qua các ngày chốt

![Độ phủ qua các ngày chốt](figures/nbt_cp3_34_30_90/09_coverage_over_time.png)

Tỷ lệ có thuộc tính thay đổi cùng lượng lịch sử; bảng bên dưới cung cấp số khách chính xác.

| Ngày chốt | Khách | Chưa mua | Có nhịp/CV | Có last_gap | Có phân bố lịch |
|---|---:|---:|---:|---:|---:|
| 2019-10-02 | 1,371,980 | 351,477 | 510,338 (37.20%) | 663,848 (48.39%) | 996,467 (72.63%) |
| 2019-11-01 | 1,371,980 | 321,762 | 531,227 (38.72%) | 686,538 (50.04%) | 984,883 (71.79%) |
| 2019-12-01 | 1,371,980 | 283,655 | 553,841 (40.37%) | 712,300 (51.92%) | 981,803 (71.56%) |
| 2019-12-31 | 1,371,980 | 255,103 | 574,148 (41.85%) | 734,594 (53.54%) | 976,801 (71.20%) |
| 2020-01-30 | 1,371,980 | 230,716 | 590,802 (43.06%) | 752,685 (54.86%) | 971,633 (70.82%) |
| 2020-02-29 | 1,371,980 | 204,908 | 607,868 (44.31%) | 771,694 (56.25%) | 962,257 (70.14%) |
| 2020-03-30 | 1,371,980 | 177,772 | 622,393 (45.36%) | 789,202 (57.52%) | 966,244 (70.43%) |
| 2020-04-29 | 1,371,980 | 137,100 | 640,367 (46.67%) | 813,206 (59.27%) | 982,931 (71.64%) |
| 2020-05-29 | 1,371,980 | 107,368 | 659,490 (48.07%) | 836,372 (60.96%) | 987,748 (71.99%) |
| 2020-06-28 | 1,371,980 | 76,013 | 683,813 (49.84%) | 863,488 (62.94%) | 989,447 (72.12%) |
| 2020-07-28 | 1,371,980 | 52,577 | 702,325 (51.19%) | 883,060 (64.36%) | 983,303 (71.67%) |

## Phân bố thuộc tính qua các snapshot

### Phân bố thuộc tính qua 11 snapshot

![Phân bố thuộc tính qua 11 snapshot](figures/nbt_cp3_34_30_90/10_snapshot_gap_boxes.png)

Đây là phân bố tại từng mốc, tập đủ điều kiện có thể thay đổi. Các biểu đồ tiếp theo mới đo chênh lệch trên cùng khách.

## Cách đúng 30 ngày

### Box plot thay đổi sau đúng 30 ngày

![Box plot thay đổi sau đúng 30 ngày](figures/nbt_cp3_34_30_90/11_change_gaps_days_30.png)

Tách khách có mua thêm để tránh phần lớn giá trị 0 ở khách không mua thêm che khuất biến động.
### Box plot thay đổi phân bố lịch sau đúng 30 ngày

![Box plot thay đổi phân bố lịch sau đúng 30 ngày](figures/nbt_cp3_34_30_90/12_change_calendar_days_30.png)

TV biểu diễn mức dịch chuyển toàn bộ phân bố, không chỉ nhãn đứng đầu. Mỗi hộp ghi số khách đủ điều kiện.

**Đổi mẫu số khi đọc bảng:** các box plot bên trên chỉ xét khách có mua thêm; bảng tổng hợp bên dưới gộp cả khách có và không mua thêm. Vì vậy P50 của bảng có thể bằng 0 dù hộp của nhóm mua thêm dịch chuyển rõ.


| Cặp mốc | Khách có nhịp cả hai mốc | Δ nhịp P50/P90 (ngày) | Δ CV P50/P90 | Khách so được lịch | TV thứ P50/P90 | TV tháng P50/P90 | TV quý P50/P90 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019-10-02 → 2019-11-01 | 510,338 | 0 / 7 | 0 / 0.109 | 954,522 | 0 / 0.25 | 0 / 0.25 | 0 / 0.2 |
| 2019-11-01 → 2019-12-01 | 531,227 | 0 / 7.5 | 0 / 0.1106 | 941,494 | 0 / 0.25 | 0 / 0.3 | 0 / 0.2083 |
| 2019-12-01 → 2019-12-31 | 553,841 | 0 / 7 | 0 / 0.1011 | 945,222 | 0 / 0.25 | 0 / 0.25 | 0 / 0.2 |
| 2019-12-31 → 2020-01-30 | 574,148 | 0 / 5 | 0 / 0.0777 | 943,940 | 0 / 0.2 | 0 / 0.25 | 0 / 0.2 |
| 2020-01-30 → 2020-02-29 | 590,802 | 0 / 5 | 0 / 0.0794 | 932,194 | 0 / 0.21 | 0 / 0.25 | 0 / 0.2 |
| 2020-02-29 → 2020-03-30 | 607,868 | 0 / 3.5 | 0 / 0.0626 | 934,374 | 0 / 0.2 | 0 / 0.25 | 0 / 0.2 |
| 2020-03-30 → 2020-04-29 | 622,393 | 0 / 3.5 | 0 / 0.063 | 935,242 | 0 / 0.25 | 0 / 0.2857 | 0 / 0.2 |
| 2020-04-29 → 2020-05-29 | 640,367 | 0 / 4.5 | 0 / 0.0789 | 951,101 | 0 / 0.25 | 0 / 0.3333 | 0 / 0.2 |

## Cách đúng 90 ngày

### Box plot thay đổi sau đúng 90 ngày

![Box plot thay đổi sau đúng 90 ngày](figures/nbt_cp3_34_30_90/11_change_gaps_days_90.png)

Cùng định nghĩa CP2, ngày chốt cách nhau đúng 90 ngày. Không tính nhịp chỉ từ giao dịch nằm trong một quý.
### Box plot thay đổi phân bố lịch sau đúng 90 ngày

![Box plot thay đổi phân bố lịch sau đúng 90 ngày](figures/nbt_cp3_34_30_90/12_change_calendar_days_90.png)

Các cửa sổ 365 ngày vẫn chồng lấn; đây là mức cập nhật profile, chưa chứng minh thói quen hằng năm.

**Đổi mẫu số khi đọc bảng:** các box plot bên trên chỉ xét khách có mua thêm; bảng tổng hợp bên dưới gộp cả khách có và không mua thêm. Vì vậy P50 của bảng có thể bằng 0 dù hộp của nhóm mua thêm dịch chuyển rõ.


| Cặp mốc | Khách có nhịp cả hai mốc | Δ nhịp P50/P90 (ngày) | Δ CV P50/P90 | Khách so được lịch | TV thứ P50/P90 | TV tháng P50/P90 | TV quý P50/P90 |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2019-10-02 → 2019-12-31 | 510,338 | 0.5 / 19 | 0.0345 / 0.2467 | 878,624 | 0.1333 / 0.5 | 0.1538 / 0.5 | 0.0705 / 0.5 |
| 2019-11-01 → 2020-01-30 | 531,227 | 0 / 18 | 0.0288 / 0.2313 | 875,557 | 0.1282 / 0.5 | 0.1429 / 0.5 | 0.0833 / 0.5 |
| 2019-12-01 → 2020-02-29 | 553,841 | 0 / 17.5 | 0.0212 / 0.2135 | 875,976 | 0.125 / 0.5 | 0.1429 / 0.5 | 0.0833 / 0.5 |
| 2019-12-31 → 2020-03-30 | 574,148 | 0 / 15.5 | 0.0122 / 0.1883 | 879,662 | 0.1128 / 0.5 | 0.1378 / 0.5 | 0.0556 / 0.5 |
| 2020-01-30 → 2020-04-29 | 590,802 | 0 / 15 | 0.0068 / 0.1806 | 877,016 | 0.1231 / 0.5 | 0.1429 / 0.5 | 0.0833 / 0.5 |
| 2020-02-29 → 2020-05-29 | 607,868 | 0 / 14.5 | 0.0019 / 0.1828 | 875,444 | 0.1269 / 0.5 | 0.15 / 0.5 | 0.0833 / 0.5 |
| 2020-03-30 → 2020-06-28 | 622,393 | 0 / 17 | 0.0139 / 0.2225 | 869,063 | 0.1637 / 0.5 | 0.1853 / 0.5 | 0.0952 / 0.5 |
| 2020-04-29 → 2020-07-28 | 640,367 | 0 / 18 | 0.0174 / 0.2396 | 878,994 | 0.1667 / 0.5 | 0.2 / 0.5 | 0.1128 / 0.5 |

## Khách có mua thêm: phân tích theo lượng lịch sử

### Box plot biến động theo lượng lịch sử

![Box plot biến động theo lượng lịch sử](figures/nbt_cp3_34_30_90/13_change_by_history.png)

So riêng các nhóm có mua thêm và đủ lịch sử. Hai hàng cùng mốc đầu 29/4/2020, nhưng tập khách có mua thêm trong 30 và 90 ngày có thể khác nhau.

Hai cặp gần nhất bên dưới minh họa việc tách nhóm; CSV chứa đủ mọi cặp. Không dùng P50 gộp cả khách không mua thêm để kết luận mọi khách đều ổn định.

| Cặp mốc | Số ngày mua tại mốc đầu | Khách có mua thêm | Có nhịp cả hai mốc | Δ nhịp P50/P90 (ngày) | Δ CV P50/P90 | Khách so được lịch | TV thứ P50/P90 |
|---|---|---:|---:|---:|---:|---:|---:|
| 2020-04-29 → 2020-05-29 | 0 | 29,732 | 0 | — | — | 0 | — |
| 2020-04-29 → 2020-05-29 | 1-2 | 33,566 | 0 | — | — | 28,025 | 0.5 / 0.6667 |
| 2020-04-29 → 2020-05-29 | 3-5 | 35,813 | 35,813 | 18.5 / 81.5 | 0.1456 / 0.5121 | 34,600 | 0.25 / 0.5 |
| 2020-04-29 → 2020-05-29 | 6-10 | 46,255 | 46,255 | 5 / 21.5 | 0.0714 / 0.237 | 46,104 | 0.1667 / 0.3333 |
| 2020-04-29 → 2020-05-29 | 11+ | 94,095 | 94,095 | 0.5 / 5 | 0.0328 / 0.1231 | 94,085 | 0.0972 / 0.1889 |
| 2020-04-29 → 2020-07-28 | 0 | 84,523 | 0 | — | — | 0 | — |
| 2020-04-29 → 2020-07-28 | 1-2 | 86,549 | 0 | — | — | 70,698 | 0.5 / 1 |
| 2020-04-29 → 2020-07-28 | 3-5 | 91,511 | 91,511 | 18.5 / 84.5 | 0.164 / 0.6088 | 88,081 | 0.3333 / 0.6667 |
| 2020-04-29 → 2020-07-28 | 6-10 | 108,835 | 108,835 | 5 / 23.5 | 0.0871 / 0.3243 | 108,364 | 0.2619 / 0.5 |
| 2020-04-29 → 2020-07-28 | 11+ | 164,874 | 164,874 | 1 / 6.5 | 0.0522 / 0.2085 | 164,840 | 0.1882 / 0.3364 |

## Tính đúng và thông tin tương lai


- Đối chiếu độc lập bằng DuckDB 2.0.1 trên toàn bộ **1,371,980 khách**; tổng số ô lệch ngoài dung sai: **0**. Không thiếu/thừa khách.
- Sai số tuyệt đối lớn nhất của gap_cv giữa Spark và DuckDB: 8.88e-16. So gap_cv bằng dung sai 1e-10 × max(1, |a|, |b|); các cột khác so chính xác, kể cả NULL.
- Dựng lại CP2 tại 28/7/2020 bằng SQL từ ngày mua đã loại trùng: **0** chênh lệch ngoài dung sai so với Parquet đã lưu.
- Kiểm tra toàn bộ khách tại hai ngày chốt 31/12/2019 và 29/4/2020: đầu vào đầy đủ đến cutoff cuối so với đầu vào đã cắt đến ngày chốt đang xét. Thử thêm giao dịch 30/4/2020 cho mọi khách, vẫn chốt tại 29/4/2020.
- Tổng chênh lệch trong các phép thử tương lai: **0**. Phạm vi kết luận là 34 cột tính từ lịch sử giao dịch với danh sách khách cố định; không xác nhận danh sách khách đã tồn tại đầy đủ tại mỗi thời điểm quá khứ.
- Pipeline Spark thực tế được kiểm chứng riêng trên mẫu cố định **10,000 khách** chọn theo thứ tự md5(customer_id), giữ toàn bộ lịch sử của các khách này. Đối chiếu SQL tại ba mốc có **0** chênh lệch; kiểm tra cắt tương lai tại hai mốc có **0** chênh lệch; thêm giao dịch tương lai có **0** chênh lệch. Các phép leak Spark này chỉ chạy trên mẫu, không phải toàn bộ 1,37 triệu khách.
- Mỗi snapshot qua kiểm tra khóa, số dòng, cửa sổ, ngày, điều kiện NULL, tổng thứ/tháng/quý và quý bằng tổng ba tháng.
- Kiểm tra độc lập trên đủ 16 cặp: tại T+30, số ngày mua 30 ngày phải bằng số ngày mua mới kể từ T; tại T+90, số ngày mua 90 ngày cũng phải bằng số ngày mua mới kể từ T. Kết quả: 0 vi phạm. Nhịp/CV của khách không mua thêm cũng giữ nguyên trong dung sai.
- Vi phạm quy tắc chuyển tiếp (tổng ngày mua không giảm; ngày đầu không đổi sau lần đầu; ngày cuối/last_gap không đổi khi không mua thêm): **0** lượt khách-cặp kỳ.

## Kết luận theo từng nhóm thuộc tính

**Kết luận chính:** các phép đối chiếu đã chạy chưa phát hiện lỗi tính toán hoặc chênh lệch do dữ liệu tương lai. Về độ ổn định, nhịp mua và CV ít thay đổi hơn ở nhóm có nhiều lịch sử. Không gán nhãn “đáng tin” cho toàn bộ 34 cột hoặc cho mọi khách.

**Phân biệt hai việc:** “tính đúng” là khớp giao dịch đã quan sát; “ổn định” là ít đổi giữa hai lần cập nhật. Một thuộc tính có thể tính đúng nhưng thay đổi mạnh vì hành vi thực tế thay đổi.

| Nhóm thuộc tính | Bằng chứng hiện có | Cách dùng và kết luận |
|---|---|---|
| Hai cột định danh: customer_id, cutoff_date | Đủ khách, đúng khóa và ngày chốt trong các phép kiểm tra | Dùng để ghép và kiểm soát thời điểm; không phải thói quen mua |
| Bốn số đếm ngày mua và hai ngày mua đầu/cuối | Đối chiếu toàn bộ CP2 không có chênh lệch ngoài dung sai | Giữ để mô tả lịch sử đã quan sát; được phép đổi theo hoạt động thật |
| median_gap_days | Ít thay đổi hơn ở nhóm nhiều lịch sử, nhất quán qua các mốc đang xét | Diễn giải thận trọng khi ít ngày mua; chưa đặt ngưỡng chứng nhận đáng tin |
| gap_cv | Mức thay đổi cũng thấp hơn ở nhóm nhiều lịch sử | Mô tả độ đều của khoảng mua; tính được chưa có nghĩa đã phản ánh chắc thói quen |
| last_gap_days | Khớp hai ngày mua cuối, nhưng có thể thay đổi mạnh khi mua thêm | Giữ như mô tả khoảng mua mới nhất, không đại diện cho nhịp lâu dài |
| 23 số đếm thứ/tháng/quý | Đếm đúng; phân bố của khách ít lịch sử dễ dịch chuyển | Giữ để mô tả lịch mua, chưa khẳng định sở thích hoặc mùa vụ bền vững |

### 1. Số ngày mua và ngày mua — đáng tin trong phạm vi mô tả lịch sử

Gồm purchase_days_30d, purchase_days_90d, purchase_days_365d, purchase_days_all, first_purchase_date và last_purchase_date. Đối chiếu trên **1.371.980 khách** không phát hiện chênh lệch ngoài dung sai.

**Giải thích dễ hiểu:** nếu nguồn ghi khách mua ba ngày khác nhau thì số đếm phải là ba. Thêm ngày mua mới hoặc một ngày cũ ra khỏi cửa sổ thì số đếm thay đổi là đúng, không phải thuộc tính kém tin cậy.

**Lưu ý:** ngày mua đầu chỉ là ngày đầu thấy trong bộ dữ liệu; chưa chắc là lần mua đầu tiên thực tế. Kết quả không xác nhận nguồn đã thu đủ mọi giao dịch ngoài thực tế.

### 2. Nhịp mua trung vị — ổn định hơn khi có nhiều lịch sử

Ví dụ dùng cùng mốc đầu **29/04/2020**, so với **29/05/2020** sau 30 ngày và **28/07/2020** sau 90 ngày. Chỉ xét khách có mua thêm và có nhịp ở cả hai mốc:

| Số ngày mua đã quan sát tại mốc đầu | Khách đủ điều kiện: 30 / 90 ngày | Thay đổi trung vị sau 30 ngày | Sau 90 ngày | P90 thay đổi sau 90 ngày |
|---|---:|---:|---:|---:|
| 3–5 ngày | 35.813 / 91.511 | 18,5 ngày | 18,5 ngày | 84,5 ngày |
| 6–10 ngày | 46.255 / 108.835 | 5 ngày | 5 ngày | 23,5 ngày |
| Trên 10 ngày | 94.095 / 164.874 | 0,5 ngày | 1 ngày | 6,5 ngày |

Xu hướng trung vị mức thay đổi ở nhóm trên 10 ngày thấp hơn nhóm 6–10, rồi đến nhóm 3–5 xuất hiện ở **16/16 cặp so**. Đây là nhận xét mô tả từ các nhóm lịch sử, không phải chứng minh quan hệ nhân quả.

**Giải thích dễ hiểu:** khi khách mới có vài ngày mua, chỉ một ngày mua mới cũng có thể làm nhịp thay đổi nhiều. Khi có nhiều khoảng mua để tính trung vị, một khoảng mới thường ít làm con số đó dịch chuyển hơn.

Ở nhóm trên 10 ngày mua và có mua thêm sau 90 ngày, P90=6,5 ngày: 90% khách trong nhóm có nhịp thay đổi không quá 6,5 ngày. **Đây là mức biến động của thuộc tính, không phải sai số dự đoán ngày mua tiếp theo.**

**Kết luận sử dụng:** nhịp mua có bằng chứng ổn định hơn ở nhóm nhiều lịch sử trong thiết kế này. Không lấy “trên 10 ngày” làm ngưỡng bảo đảm đáng tin; nhóm này là cách chia để phân tích. Có đủ ba ngày mua chỉ là điều kiện tính được nhịp.

### 3. CV — cần lượng lịch sử đủ lớn để diễn giải

CV mô tả các khoảng mua đều hay thất thường; không có đơn vị ngày. Trong cặp 30 ngày gần nhất, trung vị mức thay đổi CV ở nhóm 3–5 ngày mua là **0,146**, còn nhóm trên 10 ngày là **0,033**. Thứ tự ít biến động hơn ở nhóm nhiều lịch sử xuất hiện ở **16/16 cặp so**.

**Giải thích dễ hiểu:** mới có hai khoảng cách mua thì thêm một khoảng rất dài có thể làm mức “đều hay thất thường” đổi mạnh. Nhiều khoảng mua hơn cho kết quả ít nhạy hơn trong dữ liệu đang xét.

**Kết luận sử dụng:** giữ CV để mô tả lịch sử, đọc cùng số ngày mua. Không kết luận khách có thói quen đều hoặc thất thường một cách chắc chắn chỉ vì tính được CV.

### 4. Khoảng mua gần nhất — đúng nhưng không cần ổn định

last_gap_days chỉ là khoảng giữa hai ngày mua cuối. Ngay nhóm trên 10 ngày mua, ở cặp 30 ngày gần nhất, trung vị mức thay đổi last_gap là **24 ngày**, trong khi nhịp trung vị chỉ đổi **0,5 ngày**.

**Giải thích dễ hiểu:** một lần quay lại sau thời gian dài có thể đổi khoảng mua mới nhất rất nhiều, nhưng chưa làm nhịp điển hình của cả lịch sử đổi nhiều.

**Kết luận sử dụng:** giữ last_gap_days như thông tin về khoảng mua mới nhất. Biến động mạnh không tự động có nghĩa tính sai; không dùng nó thay cho nhịp mua lâu dài.

### 5. Thứ, tháng, quý — mô tả lịch mua, chưa khẳng định sở thích

23 cột này đếm đúng ngày mua theo lịch trong 365 ngày. Khách có ít lịch sử dễ thay đổi phân bố khi thêm một vài ngày mua mới.

**Giải thích dễ hiểu:** khách mua một ngày vào thứ Hai rồi thêm một ngày vào thứ Sáu thì phân bố thay đổi rõ, nhưng mình chưa đủ dữ liệu để nói khách đã đổi sở thích.

**Kết luận sử dụng:** giữ số đếm để mô tả khách từng mua lúc nào. Chưa gọi đó là sở thích bền vững hoặc xác suất mua trong tương lai. Quý được gộp từ tháng nên ít thay đổi hơn không tự chứng minh quý đáng tin hơn tháng.

### 6. Giới hạn cần nói rõ với mentor

- Hai profile cách nhau 30 ngày vẫn dùng chung 335 ngày trong cửa sổ 365 ngày; cách nhau 90 ngày dùng chung 275 ngày. Nhịp và CV dùng lịch sử tích lũy cũng có nhiều dữ liệu chung. Vì vậy ít đổi chưa đủ chứng minh thói quen lâu dài.
- Hai khoảng cách dùng cùng mốc đầu, nhưng tập khách có mua thêm sau 30 và 90 ngày có thể khác nhau. Không so hai trung vị như một thí nghiệm nhân quả trên cùng một mẫu cố định.
- Đối chiếu CP2 và thống kê SQL chạy trên toàn bộ khách; kiểm chứng pipeline Spark qua nhiều ngày chốt chỉ chạy trên mẫu cố định 10.000 khách.
- Chưa đánh giá khả năng dự đoán lần mua tiếp theo. Chưa có ngưỡng chung để kết luận cột nào đáng tin cho mọi khách.

### Đoạn trình bày ngắn với mentor

“Em kiểm tra hai việc: các thuộc tính có tính đúng không, và khi có thêm dữ liệu thì chúng thay đổi bao nhiêu. Các phép đối chiếu đã chạy chưa phát hiện lỗi tính toán hoặc ảnh hưởng từ giao dịch tương lai. Nhịp mua và CV ổn định hơn ở nhóm có nhiều lịch sử; khách ít lịch sử cần diễn giải thận trọng. Em giữ số đếm, ngày mua và khoảng mua gần nhất để mô tả hành vi. Với các cột thứ/tháng/quý, em chưa khẳng định đó là sở thích lâu dài. CP3 này đánh giá mức cập nhật profile, chưa chứng minh khả năng dự đoán.”

## Đọc kết quả và giới hạn


- Xem CSV để đối chiếu nhóm ít/nhiều lịch sử và có/không mua thêm. Một khách xuất hiện ở nhiều cặp, không cộng các cặp thành số khách độc lập và không lấy trung bình các P50/P90 để coi là phân vị toàn bộ.
- Sai phép tính hoặc leak thì sửa pipeline. Biến động đúng do giao dịch mới/cửa sổ trượt thì giữ giá trị và giải thích; chưa có ngưỡng chung để loại cột chỉ vì profile thay đổi.
- Các cửa sổ 365 ngày chồng lấn mạnh, nhịp mua dùng lịch sử tích lũy cũng dùng chung dữ liệu. Hai cửa sổ 365 ngày cách nhau 30 ngày có 335 ngày chung; cách nhau 90 ngày có 275 ngày chung. Ít đổi chỉ chứng minh profile cập nhật tương đối chậm trong thiết kế này, chưa chứng minh thói quen bền vững hoặc khả năng dự đoán. Không dùng kết quả này để khẳng định mùa vụ lặp lại hằng năm.
- Các tháng/quý trong cửa sổ có thời lượng quan sát khác nhau. TV đo biến động phân bố số ngày mua đã quan sát, chưa tách ảnh hưởng cơ hội lịch và thay đổi sở thích.
- Tính đúng được kiểm chứng trong Silver; không chứng minh nguồn đã thu đủ giao dịch thực tế.

## Tái lập


Mã chạy toàn bộ: `scripts/duy_nbt_duy_nbt_calculate_cp3_sql.py`, `scripts/duy_nbt_duy_nbt_audit_cp2_34.py`, `src/duy_nbt_spark_audit.py`, `scripts/duy_nbt_duy_nbt_report_cp3_snapshots.py`. Kiểm thử đáp án tính tay: `tests/test_cp3_snapshots.py`.

Snapshot SQL đầy đủ dạng Parquet nén, mẫu kiểm chứng Spark và log lưu tại `spark_output/cp3_34_30_90_v2/` (được Git bỏ qua). JSON/CSV trong docs chỉ chứa số tổng hợp. Báo cáo CP3 cũ được giữ riêng.

Lệnh tính số liệu và xuất báo cáo trên Windows:

```powershell
.\venv\Scripts\python.exe scripts/duy_nbt_duy_nbt_audit_cp2_34.py
.\venv\Scripts\python.exe scripts/duy_nbt_duy_nbt_calculate_cp3_sql.py
.\venv\Scripts\python.exe scripts/duy_nbt_duy_nbt_verify_cp3_30_90.py
docker compose -f compose.spark.yaml up -d spark-master
docker compose -f compose.spark.yaml exec -T spark-master /opt/spark/bin/spark-submit --master "local[2]" --driver-memory 1g --conf spark.sql.shuffle.partitions=8 /workspace/src/duy_nbt_spark_audit.py
.\venv\Scripts\python.exe scripts/duy_nbt_duy_nbt_plot_cp3_distributions.py
.\venv\Scripts\python.exe scripts/duy_nbt_duy_nbt_report_cp3_snapshots.py
.\venv\Scripts\python.exe scripts/duy_nbt_duy_nbt_update_cp3_notebook.py
```


Phân vị đầy đủ, kể cả P99/Max: [CSV phân bố](nbt_cp3_34_distributions.csv). Dữ liệu hộp, râu và đuôi phân bố: [CSV box plot](nbt_cp3_34_boxplots.csv). Các số dùng để vẽ: [JSON biểu đồ](nbt_cp3_34_plot_stats.json). Bản xem có biểu đồ nhúng, dùng ngoại tuyến: [HTML](nbt_cp3_34.html).
