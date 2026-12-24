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

### 1.3 — Khảo sát các hướng tiếp cận

| Hướng tiếp cận | Ý tưởng | Điểm mạnh | Điểm yếu | Khi nào dùng |
|---|---|---|---|---|
| **Most-Popular** | Xếp sản phẩm theo lượt mua gần đây, toàn cục hoặc theo nhóm hàng. | Dễ triển khai và áp dụng cho khách chưa có lịch sử. | Thiên về hàng bán chạy, khó phát hiện sở thích riêng hoặc hàng mới. | Dùng làm mốc so sánh NBP và gợi ý dự phòng. |
| **Hồ sơ sở thích theo luật** | Tổng hợp nhóm hàng và màu mua nhiều, khoảng giá đã mua, tỷ lệ mua theo kênh và khoảng cách giữa các lần mua. Có thể tăng trọng số cho giao dịch gần đây. | Dễ giải thích và dùng chung cho NBP, dự đoán kênh mua và dự đoán nhịp mua. | Hồ sơ dễ dao động khi ít giao dịch. Giá đã mua chỉ phản ánh mức chi quan sát được. | Dùng khi cần hồ sơ cấp khách hàng có thể đối chiếu với dữ liệu gốc. |
| **Content-Based Filtering** | Chấm điểm sản phẩm theo mức khớp giữa thuộc tính sản phẩm và hồ sơ của khách. | Có thể đưa sản phẩm mới có metadata vào danh sách và giải thích lý do gợi ý. | Phụ thuộc vào metadata và dễ lặp lại các nhóm hàng khách đã mua. | Dùng cho NBP khi khách có lịch sử và sản phẩm cần gợi ý ít lượt mua. |
| **Collaborative Filtering với ALS** | Học vector khách và sản phẩm từ ma trận giao dịch, dùng số lượt mua làm tín hiệu phản hồi ngầm. | Phát hiện sản phẩm liên quan qua hành vi mua, kể cả khi thuộc tính khác nhau. | Khó xử lý khách hoặc sản phẩm chưa có giao dịch. Điểm số khó giải thích theo từng thuộc tính. | Dùng cho NBP khi khách có đủ lịch sử trước mốc dự đoán. |
| **Hybrid hai tầng** | Lấy ứng viên từ Most-Popular, Content-Based và ALS, rồi xếp hạng theo độ khớp hồ sơ, giá và độ phổ biến gần đây. | Kết hợp nhiều tín hiệu và giới hạn chi phí chấm điểm. | Tốn công tinh chỉnh. Tầng xếp hạng chỉ xử lý được sản phẩm có trong tập ứng viên. | Dùng khi cần cải thiện NBP trên danh mục lớn và có thể đánh giá từng tầng. |
| **Contextual Bandits** | Chọn kênh hoặc khung giờ tiếp cận dựa trên hồ sơ khách, rồi cập nhật theo phản hồi của từng lần tiếp cận. | Có thể học từ phản hồi mới và cân bằng giữa thử nghiệm với khai thác. | Cần nhật ký gửi, lựa chọn đã thực hiện và kết quả phản hồi. | Dùng cho NBC/NBT khi có dữ liệu chiến dịch. Với H&M hiện tại, có thể đánh giá dự đoán kênh mua và thời điểm mua. |
| **LLM hỗ trợ gợi ý** | Khai thác mô tả sản phẩm để chuẩn hóa thuộc tính hoặc giải thích gợi ý trên danh sách ứng viên ngắn. | Tận dụng thông tin ngữ nghĩa trong mô tả văn bản. | Tăng chi phí và độ trễ. Giải thích cần đối chiếu với metadata và lịch sử mua thực tế. | Dùng khi cần xử lý mô tả tự do hoặc giải thích gợi ý cho một tập ứng viên nhỏ. |

### 1.4 — Đọc tài liệu

1. **Yehuda Koren, Robert Bell và Chris Volinsky (2009)**, *Matrix Factorization Techniques for Recommender Systems*. Bài báo trình bày cách biểu diễn khách hàng và sản phẩm bằng vector nhân tố ẩn, cùng cách đưa phản hồi ngầm và độ tin cậy vào mô hình. Với H&M, có thể dùng lượt mua làm tín hiệu tương tác và so ALS với Most-Popular trên tuần kiểm thử. Các cặp khách–sản phẩm chưa quan sát được có độ tin cậy thấp hơn giao dịch thực tế. [Bài báo IEEE](https://doi.org/10.1109/MC.2009.263)
2. **Paul Covington, Jay Adams và Emre Sargin (2016)**, *Deep Neural Networks for YouTube Recommendations*. Bài báo mô tả kiến trúc lấy ứng viên rồi xếp hạng để cá nhân hoá trên danh mục lớn. Với H&M, có thể lấy ứng viên từ lịch sử mua, sản phẩm tương tự và hàng bán chạy, rồi xếp hạng bằng độ khớp nhóm hàng, màu và giá. Có thể đo Recall@K ở tầng lấy ứng viên và MAP@12 ở danh sách cuối trên giao dịch diễn ra sau mốc huấn luyện. [Bài báo trên Google Research](https://research.google/pubs/deep-neural-networks-for-youtube-recommendations/)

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
