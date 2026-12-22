# Đề xuất: cách chia dữ liệu, profile và metric

Bản đề xuất để nhóm thảo luận, chưa phải quyết định chung.

## Lựa chọn đề xuất

- **Mẫu:** khoảng 100k khách chọn bằng hash, giữ đủ 2 năm. Chỉ lấy 6 tháng thì không thấy mùa vụ.
- **Chia thời gian:** train đến 2020-07-28, validation 4 tuần kế tiếp, test 4 tuần cuối (2020-08-26 → 2020-09-22).
- **Prototype chính: NBP.** Phụ: **NBC**. Với **NBT**, làm spec và một luật đơn giản dựa trên nhịp mua, để không bỏ trống chiều thời điểm.
- **Công cụ:** Spark để tổng hợp dữ liệu. Khi bảng đã gọn còn 1 dòng/khách thì dùng pandas/scikit-learn cũng được.

## Profile phiên bản 1

Tất cả ở cấp khách hàng và chỉ tính từ giai đoạn train.

| Tên | Định nghĩa | Nguồn | Dùng cho |
|---|---|---|---|
| `preferred_garment_group` | Nhóm hàng mua nhiều nhất (mở rộng thành top 3) | transactions + articles | NBP |
| `preferred_colour` | Nhóm màu mua nhiều nhất | transactions + articles | NBP |
| `avg_price` | Giá trung bình mỗi món | transactions.price | NBP |
| `online_ratio` | Tỷ lệ món mua qua kênh 2 | transactions.sales_channel_id | NBC |
| `median_gap_days` | Trung vị số ngày giữa hai ngày mua khác nhau | transactions.t_dat | NBT |
| `days_since_last` | Số ngày từ lần mua cuối đến hết train | transactions.t_dat | NBT |

Khách chưa mua lần nào không có profile: để null, gắn cờ `is_cold_start` và dùng sản phẩm bán chạy theo nhóm tuổi.

## Baseline và metric

| Use case | Baseline | Prototype đầu tiên | Metric |
|---|---|---|---|
| NBP | Sản phẩm bán chạy các tuần gần nhất | Bán chạy trong nhóm hàng và mức giá khách thích | precision@12, recall@12 |
| NBC | Kênh phổ biến nhất | Dự đoán từ `online_ratio` | AUC, accuracy |
| NBT | Một mốc chung cho mọi khách | Lần mua cuối + `median_gap_days` | hit-rate ±7 ngày |

Để trả lời "profile có đóng góp thật không", chạy thêm bản prototype đã bỏ phần profile rồi so sánh.

## Bẫy cần tránh

- **Leak:** tính profile hoặc danh sách bán chạy bằng dữ liệu của giai đoạn test.
- **Kênh:** dữ liệu chỉ có hai kênh mua hàng, không có email/push. Khách mua online không có nghĩa là họ phản hồi tốt với tin nhắn online; nêu rõ trong phần hạn chế.
- **Giá:** `price` đã được biến đổi, không phải tiền thật. Chỉ dùng để so sánh tương đối.
- **Thời điểm:** dữ liệu có giai đoạn COVID-19 năm 2020, thói quen mua và kênh mua có thể lệch.
- **Độ nhạy giá:** không có cột khuyến mãi, nên chỉ suy ra gián tiếp được từ chênh lệch giá của cùng một sản phẩm.
