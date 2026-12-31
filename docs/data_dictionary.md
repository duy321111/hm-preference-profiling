# Từ điển hồ sơ chung NBT–NBP–NBC

Bản tổng hợp phục vụ review và trình bày lại. Mỗi dòng hồ sơ là **một khách tại một ngày chốt**; hiện dùng **28/7/2020**. Nguồn là các bảng Silver, chỉ dùng giao dịch đến ngày chốt.

## 1. Phạm vi bàn giao và căn cứ

| Hồ sơ | Người phụ trách | Trả lời câu hỏi | Số cột bàn giao hiện tại | Căn cứ |
|---|---|---|---:|---|
| NBT | Duy | Mua thường xuyên không, gần đây ra sao, vào thời điểm nào? | 34 = 2 khóa + 32 thuộc tính | [Định nghĩa NBT](../docs/profile_nbt.md), [code Duy](../src/duy_nbt_profile.py) |
| NBP | Huy | Hay chọn nhóm hàng và màu nào? | 9 = 2 khóa + 7 thuộc tính | [Tài liệu Huy](../docs/profile_nbp.md), [code NBP](../src/profile_nbp.py) |
| NBC | Phát | Mua ở kênh nào, giá đã trả thấp hơn giá đỉnh quan sát bao nhiêu? | 8 = 2 khóa + 6 thuộc tính | [Notebook Phát](../notebooks/nbc_trdphat.ipynb), `write_gold` trong [code NBC](../src/profile_nbc.py) |

**Nếu giữ đủ các cột bàn giao trên:** 34 + 9 + 8 − 4 khóa lặp = **47 cột chung**. Chưa đưa tám cột thử nghiệm NBC hoặc hai cột nội bộ vào phép cộng. Đây là thiết kế ghép theo tài liệu/code hiện có, chưa phải kết quả đã chạy ghép hoặc biên bản cả nhóm đã duyệt.

NBT ghi bộ 34 cột đã chốt trong tài liệu Duy. Tài liệu NBP mới ghi mentor yêu cầu rút từ 22 xuống 9 cột; chỉ giữ nhóm hàng và màu trong các danh sách top3, cùng khóa và cột đếm. NBC ghi rõ sáu thuộc tính chính trong notebook và hàm xuất Gold. Khi trình bày, dẫn những căn cứ này; không tự thay bằng khẳng định mentor đã duyệt tất cả.

## 2. Ba đơn vị đếm phải phân biệt

| Đơn vị | Cách đếm | Ví dụ: một ngày mua ba áo cùng mã và một quần khác mã |
|---|---|---:|
| Món | Mỗi dòng giao dịch là một món theo quy ước dữ liệu | 4 món |
| Lượt | Một tổ hợp khách–mã hàng–ngày | 2 lượt |
| Ngày mua | Một khách mua trong một ngày, không phân biệt số món | 1 ngày |

NBT chủ yếu đếm ngày; NBP chủ yếu đếm lượt, riêng items_purchased đếm món; NBC đếm kênh theo ngày nhưng tính chỉ số giá theo lượt. Không thay các mẫu số này cho nhau.

## 3. Khóa chung: giữ một lần khi ghép

| Cột | Kiểu / đơn vị | Ý nghĩa và nguồn | Quy tắc |
|---|---|---|---|
| `customer_id` | Chuỗi | Mã từ Silver.customers.customer_id | Giữ nguyên chuỗi; không NULL, không trùng trong cùng cutoff |
| `cutoff_date` | Ngày | Tham số ngày chốt | Cùng một ngày cho ba bảng; không lấy giao dịch sau ngày này |

## 4. NBT — Khi nào, nhịp mua và mức hoạt động

Tất cả phép tính theo customer_id. Số đếm cửa sổ n ngày dùng từ T−(n−1) đến T, tính cả hai đầu. Nhịp mua dùng toàn bộ lịch sử đến T.

| Cột | Đơn vị | Giải thích / cách tính | Nguồn Silver | 0 và NULL / lưu ý |
|---|---|---|---|---|
| `purchase_days_30d` | Ngày mua | Số ngày mua khác nhau trong ngày chốt và 29 ngày trước đó. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_90d` | Ngày mua | Số ngày mua khác nhau trong ngày chốt và 89 ngày trước đó. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_365d` | Ngày mua | Số ngày mua khác nhau trong ngày chốt và 364 ngày trước đó. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_all` | Ngày mua | Tổng số ngày mua khác nhau trong toàn bộ lịch sử có đến ngày chốt; không phải số món/đơn. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `last_purchase_date` | Ngày lịch | Ngày mua gần nhất đến ngày chốt; chưa mua thì NULL. | transactions.customer_id, t_dat | NULL nếu chưa mua; ngày đầu chỉ là ngày đầu quan sát trong nguồn. |
| `first_purchase_date` | Ngày lịch | Ngày mua đầu tiên nhìn thấy trong dữ liệu đến ngày chốt; chưa mua thì NULL. Không chắc là lần mua đầu tiên thực tế. | transactions.customer_id, t_dat | NULL nếu chưa mua; ngày đầu chỉ là ngày đầu quan sát trong nguồn. |
| `median_gap_days` | Ngày | Trung vị khoảng cách giữa các ngày mua liên tiếp, dùng toàn bộ lịch sử; ít nhất 3 ngày mua, thiếu thì NULL. | transactions.customer_id, t_dat | NULL nếu dưới 3 ngày mua; không thay NULL bằng 0. |
| `gap_cv` | Không đơn vị | Độ lệch chuẩn tổng thể của các khoảng cách mua chia khoảng cách trung bình; dùng toàn bộ lịch sử, ít nhất 3 ngày mua. Bằng 0 nếu các khoảng đều nhau; không đủ dữ liệu thì NULL. Mean/std chỉ tính trung gian. | transactions.customer_id, t_dat | NULL nếu dưới 3 ngày mua; 0 nghĩa các khoảng mua bằng nhau. |
| `last_gap_days` | Ngày | Ngày mua cuối trừ ngày mua ngay trước đó; dùng hai ngày mua khác nhau gần nhất đến ngày chốt. Ít nhất 2 ngày mua, thiếu thì NULL. | transactions.customer_id, t_dat | NULL nếu dưới 2 ngày mua; không thay NULL bằng 0. |
| `purchase_days_weekday_01_365d` | Ngày mua | Số ngày mua vào thứ Hai trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_weekday_02_365d` | Ngày mua | Số ngày mua vào thứ Ba trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_weekday_03_365d` | Ngày mua | Số ngày mua vào thứ Tư trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_weekday_04_365d` | Ngày mua | Số ngày mua vào thứ Năm trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_weekday_05_365d` | Ngày mua | Số ngày mua vào thứ Sáu trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_weekday_06_365d` | Ngày mua | Số ngày mua vào thứ Bảy trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_weekday_07_365d` | Ngày mua | Số ngày mua vào thứ Chủ nhật trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_01_365d` | Ngày mua | Số ngày mua thuộc tháng 1 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_02_365d` | Ngày mua | Số ngày mua thuộc tháng 2 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_03_365d` | Ngày mua | Số ngày mua thuộc tháng 3 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_04_365d` | Ngày mua | Số ngày mua thuộc tháng 4 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_05_365d` | Ngày mua | Số ngày mua thuộc tháng 5 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_06_365d` | Ngày mua | Số ngày mua thuộc tháng 6 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_07_365d` | Ngày mua | Số ngày mua thuộc tháng 7 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_08_365d` | Ngày mua | Số ngày mua thuộc tháng 8 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_09_365d` | Ngày mua | Số ngày mua thuộc tháng 9 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_10_365d` | Ngày mua | Số ngày mua thuộc tháng 10 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_11_365d` | Ngày mua | Số ngày mua thuộc tháng 11 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_month_12_365d` | Ngày mua | Số ngày mua thuộc tháng 12 trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_quarter_01_365d` | Ngày mua | Số ngày mua thuộc Q1 (tháng 1–3) trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_quarter_02_365d` | Ngày mua | Số ngày mua thuộc Q2 (tháng 4–6) trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_quarter_03_365d` | Ngày mua | Số ngày mua thuộc Q3 (tháng 7–9) trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |
| `purchase_days_quarter_04_365d` | Ngày mua | Số ngày mua thuộc Q4 (tháng 10–12) trong 365 ngày cuối. | transactions.customer_id, t_dat | 0 nếu không có ngày mua phù hợp; không điền NULL. |

**Cách đọc:** số ngày mua không phải số đơn hoặc số món. Tổng bảy thứ, tổng 12 tháng, tổng bốn quý đều bằng purchase_days_365d. Nhịp trung vị cần ít nhất ba ngày mua; trường hợp chẵn lấy trung bình hai khoảng ở giữa. CV = độ lệch chuẩn tổng thể của các khoảng / khoảng trung bình. Giữ số đếm lịch để mô tả, chưa gọi là sở thích hoặc xác suất mua.

## 5. NBP — Nhóm hàng và màu, bản 9 cột hiện tại

Theo bản rút gọn mới của Huy sau góp ý mentor. Không còn price_band, price_level, index_group hoặc product_type trong bảng bàn giao. Nhãn đứng đầu lấy từ phần tử đầu của top3, không lưu cột riêng.

| Cột | Kiểu | Giải thích / cách tính | Nguồn Silver | 0 và NULL / lưu ý |
|---|---|---|---|---|
| `is_cold_start` | boolean | `true` nếu khách chưa mua lần nào đến ngày chốt | `transactions.customer_id`, `t_dat` | true khi chưa mua; không NULL. |
| `purchase_count` | long | Số lượt mua | `transactions.article_id`, `t_dat` | 0 khi chưa mua; không NULL. |
| `items_purchased` | long | Số món đã mua, đếm từng dòng giao dịch | Số dòng của `transactions` | 0 khi chưa mua; không NULL. |
| `top3_garment_group` | array&lt;string&gt; | Tối đa ba nhóm hàng có nhiều lượt nhất, từ nhiều đến ít | `articles.garment_group_name` | NULL khi chưa mua hoặc toàn nhãn Unknown; không thay bằng danh sách có nhãn giả. |
| `top3_garment_group_share` | array&lt;double&gt; | Số lượt của từng nhóm đó chia `purchase_count`, cùng thứ tự | `articles.garment_group_name` | NULL khi chưa mua hoặc toàn nhãn Unknown; không thay bằng danh sách có nhãn giả. |
| `top3_colour` | array&lt;string&gt; | Tối đa ba màu có nhiều lượt nhất, từ nhiều đến ít | `articles.colour_group_name` | NULL khi chưa mua hoặc toàn nhãn Unknown; không thay bằng danh sách có nhãn giả. |
| `top3_colour_share` | array&lt;double&gt; | Số lượt của từng màu đó chia `purchase_count`, cùng thứ tự | `articles.colour_group_name` | NULL khi chưa mua hoặc toàn nhãn Unknown; không thay bằng danh sách có nhãn giả. |

Danh sách dài tối đa ba, nhãn và tỷ trọng cùng thứ tự. Nhãn có nhiều lượt hơn đứng trước; hòa thì xét độ phổ biến toàn kỳ, rồi chữ cái. Unknown không xếp hạng nhưng vẫn trong mẫu số. Tỷ trọng của top3 có thể cộng dưới 1. Khách có mua nhưng chỉ mua Unknown có danh sách NULL và is_cold_start=false.

## 6. NBC — Sáu thuộc tính bàn giao Gold

Mã kênh 1 là cửa hàng, 2 là online. Các số ngày dùng toàn lịch sử đến T.

| Cột | Đơn vị | Giải thích / cách tính | Nguồn Silver | 0 và NULL / lưu ý |
|---|---|---|---|---|
| `store_days` | Ngày có kênh cửa hàng | Số ngày khác nhau khách có mua tại cửa hàng. | transactions.t_dat, sales_channel_id | 0 nếu chưa mua hoặc chưa dùng cửa hàng. |
| `online_days` | Ngày có kênh online | Số ngày khác nhau khách có mua online. | transactions.t_dat, sales_channel_id | 0 nếu chưa mua hoặc chưa dùng online. |
| `online_share` | Tỷ trọng 0–1 | online_days / (online_days + store_days). | transactions.t_dat, sales_channel_id | 0 là chỉ mua cửa hàng; NULL là chưa có lịch sử. |
| `preferred_channel` | Nhãn store/online | Kênh có nhiều ngày hơn; hòa thì lấy kênh ngày cuối, ngày cuối both thì chọn online. | transactions.t_dat, sales_channel_id | NULL nếu chưa mua; quy tắc phá hòa không chứng minh sở thích mạnh. |
| `last_channel` | Nhãn store/online/both | Kênh của ngày mua cuối; both nếu ngày đó có cả hai kênh. | transactions.t_dat, sales_channel_id | NULL nếu chưa mua; không đổi both thành online ở cột này. |
| `avg_below_peak` | Tỷ lệ 0–1 | Với từng lượt: (đỉnh của mã hàng đến T − giá thấp nhất của lượt) / đỉnh; lấy trung bình theo lượt của khách. | transactions.customer_id, article_id, t_dat, price | NULL nếu chưa mua. 0 nghĩa giá đã trả bằng đỉnh quan sát; đỉnh phải dương. |

**Ngày both được tính ở cả hai kênh.** Ví dụ thứ Hai dùng cả hai kênh, thứ Ba chỉ online: store_days=1, online_days=2, online_share=2/3; có hai ngày lịch chứ không phải ba. Không lấy store_days+online_days làm tổng ngày mua lịch.

**Chỉ số giá không phải mức giảm giá chính thức.** avg_below_peak=0,10 nghĩa giá đã trả thấp hơn giá cao nhất từng quan sát của cùng mã trung bình 10% theo lượt. Nguồn không có cờ khuyến mãi/giá niêm yết nên chưa kết luận khách nhạy giá. Bản NBP 9 cột hiện tại không bàn giao thuộc tính giá; avg_below_peak là phần giá trong NBC.

## 7. NBC thử nghiệm — Không đưa vào Gold mặc định

| Cột thử nghiệm | Giải thích | Điều kiện / giới hạn |
|---|---|---|
| `both_days` | Số ngày có cả hai kênh | Tổng ngày lịch = store_days + online_days − both_days |
| `channel_pairs` | Số cặp ngày mua kề nhau mà mỗi ngày chỉ có một kênh | Loại cặp có ngày both; không nối tắt qua ngày đó |
| `channel_switch_rate` | Số cặp đổi kênh / channel_pairs | NULL khi không có cặp hợp lệ |
| `active_days_90d` | Số ngày lịch mua trong T−89…T | 0 nếu không mua trong kỳ |
| `active_days_prev90d` | Số ngày lịch mua trong T−179…T−90 | 0 nếu không mua trong kỳ trước |
| `online_share_90d` | Tỷ trọng online theo ngày-kênh trong 90 ngày cuối | NULL nếu không mua trong kỳ |
| `online_share_delta_90d` | Tỷ trọng kỳ gần trừ kỳ trước | Chỉ tính nếu mỗi kỳ có ≥3 ngày mua; 0,25 nghĩa tăng 25 điểm phần trăm |
| `below_peak_10_share` | Tỷ lệ lượt trả giá thấp hơn đỉnh quan sát trên 10% | Cùng quy tắc giá với avg_below_peak |

Hai cột `_purchases` và `_min_vs_avg` chỉ phục vụ kiểm tra nội bộ trong code Phát, không bàn giao. Tám cột trên nằm ở bản phân tích, không phải tám cột Gold.

## 8. Ghép và rà soát trước khi nhóm duyệt

1. Dùng danh sách khách Silver làm gốc; giữ đủ khách, kể cả chưa có giao dịch.
2. Ba bảng phải cùng cutoff_date và cùng kiểu customer_id dạng chuỗi, cutoff_date dạng ngày.
3. Kiểm tra từng bảng không trùng khóa (customer_id, cutoff_date), rồi left join theo cả hai khóa.
4. Giữ hai khóa một lần; theo phạm vi trên dự kiến 47 cột. Rà lại tên và số cột thực tế sau ghép, không coi số dự kiến là kiểm thử đã chạy.
5. Kiểm tra số dòng không tăng/giảm, số khách khác nhau khớp nguồn và NULL/0 đúng định nghĩa từng cột.
6. Từng chủ phần xác nhận bảng diễn giải khớp code và phần đã được review; ghi người duyệt/ngày duyệt sau buổi họp.

## 9. Những câu mỗi người phải giải thích được

| Người trình bày lại theo kế hoạch review chéo | Phần cần giảng | Câu phải trả lời được |
|---|---|---|
| Huy | NBT của Duy | Ngày mua khác số lượt thế nào? Vì sao nhịp cần ≥3 ngày? Ổn định khác tính đúng ra sao? |
| Phát | NBP của Huy | Mẫu số tỷ trọng là gì? Unknown xử lý ra sao? Lấy nhãn đầu từ top3 thế nào? |
| Duy | NBC của Phát | Ngày both đếm thế nào? Hòa kênh chọn gì? Chênh giá đỉnh có phải giảm giá không? |

Phân công trên lấy từ [kế hoạch M2](../ke-hoach/2026-12-28/README.md); cần xác nhận lại nếu nhóm đã đổi người. Không tự đánh dấu CP4/CP5 hoàn thành chỉ vì đã viết từ điển.
