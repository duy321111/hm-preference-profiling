# Chủ đề 2 — Customer Preference Profiling → NBP / NBC / NBT

**Sáng kiến roadmap:** #6 Personalization Engine  
**Dataset:** H&M Personalized Fashion Recommendations (Kaggle — 1.37M khách hàng, 31.7M giao dịch, ~23 giao dịch/khách, 105k sản phẩm)

---

## 1. Bối cảnh & Mục tiêu bài toán

Cá nhân hoá không bắt đầu từ model, mà bắt đầu từ **hiểu khách hàng thích gì**. Bài toán được chia thành 2 tầng liên kết chặt chẽ:

1. **Nền tảng — Customer Preference Profile:** Tổng hợp lịch sử mua sắm thành hồ sơ sở thích cho từng khách hàng theo 4 chiều:
   - **Cái gì (Product):** Nhóm trang phục, kiểu dáng, màu sắc (`articles.csv`: `garment_group_name`, `index_group_name`, `colour_group_name`, `product_type_name`).
   - **Giá nào (Price):** Mức chi tiêu trung bình, độ nhạy giá (`transactions_train.csv`: `price`).
   - **Ở đâu (Channel):** Tỷ lệ mua tại cửa hàng vs online (`transactions_train.csv`: `sales_channel_id`, 1 = store, 2 = online).
   - **Khi nào (Timing):** Tần suất mua, mùa vụ, ngày trong tuần (`transactions_train.csv`: `t_dat`).

2. **Tầng ứng dụng — NBP / NBC / NBT:** Dùng Preference Profile làm đầu vào để trả lời 3 câu hỏi nghiệp vụ:
   - **NBP (Next Best Product):** Nên gợi ý sản phẩm nào? *(Dựa trên sở thích sản phẩm + mức giá)*
   - **NBC (Next Best Channel):** Nên tiếp cận qua kênh nào (cửa hàng / online / email / push)? *(Dựa trên sở thích kênh + thông tin thành viên trong `customers.csv`)*
   - **NBT (Next Best Timing):** Nên tiếp cận vào lúc nào? *(Dựa trên nhịp mua, khoảng cách giữa các lần mua, mùa vụ)*

---

## 2. Phân biệt Preference Profile vs Segmentation vs Recommendation

| Tiêu chí | Customer Preference Profile | Segmentation (Phân khúc) | Recommendation (Gợi ý) |
|---|---|---|---|
| **Đơn vị** | Cấp từng cá nhân (1 dòng / khách) | Cấp nhóm khách hàng | Cặp `(khách, sản phẩm/hành động)` |
| **Mục tiêu** | Mô tả sở thích & thói quen đa chiều | Gom nhóm để chạy chiến dịch chung | Xếp hạng / dự đoán lựa chọn tiếp theo |
| **Tính động** | Cập nhật liên tục theo giao dịch mới | Tương đối tĩnh theo chu kỳ | Real-time hoặc batch theo ngữ cảnh |
| **Vai trò** | **Nền tảng (Feature/Profile Store)** | Dùng cho chiến lược / báo cáo | **Tầng ứng dụng (NBP / NBC / NBT)** |

---

## 3. Các hướng tiếp cận chính

| Hướng tiếp cận | Ý tưởng chính | Điểm mạnh | Điểm yếu | Khi nào dùng |
|---|---|---|---|---|
| **Most-Popular Baseline** | Gợi ý top sản phẩm/kênh phổ biến nhất | Đơn giản, không bị cold-start, làm mốc so sánh chuẩn | Không cá nhân hoá | Làm baseline bắt buộc & fallback |
| **Collaborative Filtering (CF)** | Dựa trên tương đồng hành vi giữa các khách hàng (User-Item matrix) | Hiệu quả khi tương tác dày, phát hiện sở thích ẩn | Cold-start với khách/sản phẩm mới; thưa dữ liệu | Khách có lịch sử mua lặp lại đủ dày |
| **Content-Based Filtering** | Khớp thuộc tính sản phẩm khách đã mua với metadata sản phẩm | Xử lý tốt item mới, giải thích được (interpretable) | Dễ bị "filter bubble", phụ thuộc chất lượng metadata | Khi metadata giàu (H&M có 25 thuộc tính) |
| **Hybrid (CF + Content / Profile)** | Kết hợp tín hiệu hành vi (CF) và thuộc tính profile/sản phẩm | Giảm cold-start, tận dụng cả sở thích cá nhân & xu hướng chung | Kiến trúc và tuning phức tạp hơn | Production personalization tổng quát |
| **Contextual Bandits** | Học chọn hành động (kênh/thời điểm) theo ngữ cảnh dựa trên feedback | Xử lý tốt bài toán **NBT / NBC**, cân bằng explore–exploit | Cần dữ liệu exploration / log phản hồi | Tối ưu thời điểm gửi & kênh tiếp cận |
| **LLM-based** | Dùng LLM hiểu ngữ nghĩa mô tả sản phẩm & lịch sử mua | Ngữ nghĩa phong phú, zero-shot tốt | Chi phí cao, độ trễ lớn, không tất định | Tạo mô tả / giải thích hoặc rerank tập nhỏ |

---

## 4. Áp dụng PySpark cho dữ liệu H&M (31.7M giao dịch)

Do `transactions_train.csv` có **31.7M dòng** (~3.5 GB), PySpark được sử dụng để xử lý phân tán thay cho pandas thuần:

| Giai đoạn | Bài toán | Hướng áp dụng PySpark |
|---|---|---|
| **Sampling & EDA** | Giảm tải 31.7M dòng xuống tập sample hợp lý (6 tháng gần nhất hoặc 100k khách) | `spark.read.csv(...)` → lọc theo `t_dat` hoặc `sample` theo `customer_id` |
| **Preference Profiling** | Tổng hợp `transactions` + `articles` + `customers` thành **1 dòng / khách** | `join` theo `article_id`, `groupBy("customer_id").agg(...)`, dùng `Window` (`row_number()`) lấy top-K thuộc tính |
| **Baseline & Prototype** | Tính Most-Popular & gợi ý NBP/NBC/NBT theo profile | Tính top-K phổ biến toàn cục hoặc theo profile bằng PySpark SQL & đánh giá `precision@k`, `recall@k` |
