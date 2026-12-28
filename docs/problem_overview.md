# Chủ đề 2 — Customer Preference Profiling → NBP / NBC / NBT

**Sáng kiến roadmap:** #6 Personalization Engine  
**Dataset:** H&M Personalized Fashion Recommendations (Kaggle — 1.37M khách hàng, 31.7M giao dịch, ~23 giao dịch/khách, 105k sản phẩm)

---

## 1. Bối cảnh & Mục tiêu bài toán

Cá nhân hoá không bắt đầu từ model, mà bắt đầu từ **hiểu khách hàng thích gì**. Bài toán được chia thành 2 tầng liên kết chặt chẽ:

### 1.1 — Customer Preference Profile

**Nền tảng.** Tổng hợp lịch sử mua sắm thành hồ sơ sở thích cho từng khách hàng theo 4 chiều:
- **Cái gì (Product):** Nhóm trang phục, kiểu dáng, màu sắc (`articles.csv`: `garment_group_name`, `index_group_name`, `colour_group_name`, `product_type_name`).
- **Giá nào (Price):** Mức chi tiêu trung bình, độ nhạy giá (`transactions_train.csv`: `price`).
- **Ở đâu (Channel):** Tỷ lệ mua tại cửa hàng vs online (`transactions_train.csv`: `sales_channel_id`, 1 = store, 2 = online).
- **Khi nào (Timing):** Tần suất mua, mùa vụ, ngày trong tuần (`transactions_train.csv`: `t_dat`).

### 1.2 — NBP / NBC / NBT

**Tầng ứng dụng.** Dùng Preference Profile làm đầu vào để trả lời 3 câu hỏi nghiệp vụ:
- **NBP (Next Best Product):** Nên gợi ý sản phẩm nào? *(Dựa trên sở thích sản phẩm + mức giá)*
- **NBC (Next Best Channel):** Nên tiếp cận qua kênh nào (cửa hàng / online / email / push)? *(Dựa trên sở thích kênh + thông tin thành viên trong `customers.csv`)*
- **NBT (Next Best Timing):** Nên tiếp cận vào lúc nào? *(Dựa trên nhịp mua, khoảng cách giữa các lần mua, mùa vụ)*

### 1.3 — Khảo sát các hướng tiếp cận và tài liệu đã đọc

Bảng 7 hướng và phần đọc tài liệu đã chuyển sang [landscape_review.md](landscape_review.md), kèm số liệu trên dữ liệu H&M và hướng nhóm đề xuất.

---

## 2. Phân biệt Preference Profile vs Segmentation vs Recommendation

| Tiêu chí | Customer Preference Profile | Segmentation (Phân khúc) | Recommendation (Gợi ý) |
|---|---|---|---|
| **Đơn vị** | Cấp từng cá nhân (1 dòng / khách) | Cấp nhóm khách hàng | Cặp `(khách, sản phẩm/hành động)` |
| **Mục tiêu** | Mô tả sở thích & thói quen đa chiều | Gom nhóm để chạy chiến dịch chung | Xếp hạng / dự đoán lựa chọn tiếp theo |
| **Tính động** | Cập nhật liên tục theo giao dịch mới | Tương đối tĩnh theo chu kỳ | Real-time hoặc batch theo ngữ cảnh |
| **Vai trò** | **Nền tảng (Feature/Profile Store)** | Dùng cho chiến lược / báo cáo | **Tầng ứng dụng (NBP / NBC / NBT)** |

---

## 3. Áp dụng PySpark cho dữ liệu H&M (31.7M giao dịch)

Do `transactions_train.csv` có **31.7M dòng** (~3.5 GB), PySpark được sử dụng để xử lý phân tán thay cho pandas thuần:

| Giai đoạn | Bài toán | Hướng áp dụng PySpark |
|---|---|---|
| **Sampling & EDA** | Giảm tải 31.7M dòng xuống tập sample hợp lý (6 tháng gần nhất hoặc 100k khách) | `spark.read.csv(...)` → lọc theo `t_dat` hoặc `sample` theo `customer_id` |
| **Preference Profiling** | Tổng hợp `transactions` + `articles` + `customers` thành **1 dòng / khách** | `join` theo `article_id`, `groupBy("customer_id").agg(...)`, dùng `Window` (`row_number()`) lấy top-K thuộc tính |
| **Baseline & Prototype** | Tính Most-Popular & gợi ý NBP/NBC/NBT theo profile | Tính top-K phổ biến toàn cục hoặc theo profile bằng PySpark SQL & đánh giá `precision@k`, `recall@k` |
