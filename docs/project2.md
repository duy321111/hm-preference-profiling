# Chủ đề 2 — Customer Preference Profiling → NBP / NBC / NBT
 
**Sáng kiến roadmap:** #6 Personalization Engine — *Next Best Product, Next Best Channel, Next Best Timing*
**Thời lượng:** 6 tuần
**Dataset:** **H&M Personalized Fashion Recommendations** (Kaggle)
 
---
 
## Bối cảnh
 
**Ý tưởng cốt lõi:** cá nhân hoá không bắt đầu từ model, mà bắt đầu từ **hiểu khách hàng thích gì**. Vì vậy chủ đề này có **hai tầng**:
 
1. **Nền tảng — Customer Preference Profile:** xây hồ sơ sở thích cho từng khách — họ thích *cái gì*, *ở đâu*, *khi nào*, *giá nào*.
2. **Use case — NBP / NBC / NBT:** dùng hồ sơ đó để trả lời 3 câu hỏi nghiệp vụ:
   - **NBP (Next Best Product):** nên gợi ý sản phẩm nào?
   - **NBC (Next Best Channel):** nên tiếp cận qua kênh nào?
   - **NBT (Next Best Timing):** nên tiếp cận vào lúc nào?
 
**Điểm mấu chốt:** NBP/NBC/NBT **không tự nghĩ ra** — chúng là *đầu ra* của preference profile. Nếu profile tốt, 3 use case sẽ rõ ràng; nếu profile mơ hồ, cả 3 sẽ mơ hồ theo.
 
**Dataset:** H&M Personalized Fashion Recommendations (Kaggle) — 1.37M khách, 31.7M giao dịch, ~23 giao dịch/khách.
 
**Vì sao chọn H&M:** cá nhân hoá cần **hành vi mua lặp lại**. Olist chỉ có 3.00% khách mua lại → không học được sở thích. H&M có ~23 giao dịch/khách + metadata sản phẩm giàu (105k article, 25 thuộc tính).
 
**Nguyên liệu cho preference profile:**
 
| Nguồn | Cho biết sở thích gì |
|---|---|
| `articles.csv` | **Cái gì** — garment group, index group, colour, product type |
| `transactions_train.csv` (price) | **Giá nào** — price band, độ nhạy giá |
| `transactions_train.csv` (sales_channel_id) | **Ở đâu** — store (1) vs online (2) |
| `transactions_train.csv` (t_dat) | **Khi nào** — tần suất, mùa, ngày trong tuần |
| `customers.csv` | **Ai** — tuổi, club member, fashion news frequency |
 
**Lưu ý:** 31.7M dòng rất lớn — hãy **sample** (6 tháng gần nhất hoặc 100k khách) và nêu rõ trong báo cáo.
 
**Vì sao "khám phá & thiết kế":** sáng kiến đang ở giai đoạn thiết kế — hiểu không gian, đánh giá lựa chọn, đề xuất hướng đi.
 
---
 
## Lộ trình — 5 cột mốc
 
```
M1: Khám phá  →  M2: Preference Profiling  →  M3: NBP/NBC/NBT use case  →  M4: Prototype & Đánh giá  →  M5: Thiết kế & Demo
   (tuần 1)           (tuần 2)                      (tuần 3)                     (tuần 4–5)                  (tuần 6)
```
 
| Cột mốc | Tuần | Đầu ra chính |
|---|---|---|
| **M1 — Khám phá** | 1 | Landscape review |
| **M2 — Preference Profiling** | 2 | Bảng preference profile + data dictionary |
| **M3 — NBP/NBC/NBT use case** | 3 | Use case spec cho 3 chiều |
| **M4 — Prototype & Đánh giá** | 4–5 | Prototype + bảng so sánh với baseline |
| **M5 — Thiết kế & Demo** | 6 | Design doc + demo 10 phút |
 
---
 
## M1 — Khám phá (tuần 1)
 
**Mục tiêu:** hiểu preference profiling là gì, và NBP/NBC/NBT là gì. Chưa viết code model.
 
### Các bước
 
**1.1 — Hiểu preference profiling**
- Hồ sơ sở thích khác gì với **segmentation** (chia nhóm) và với **recommendation** (gợi ý)?
- Profile trả lời: khách này *thích gì*, *ở đâu*, *khi nào*, *giá nào*
 
**1.2 — Hiểu 3 use case**
- **NBP:** nên gợi ý sản phẩm nào?
- **NBC:** nên tiếp cận qua kênh nào? (cửa hàng / online / email / push)
- **NBT:** nên tiếp cận vào lúc nào?
 
**1.3 — Khảo sát các hướng tiếp cận**
- Mỗi hướng ghi rõ: ý tưởng, điểm mạnh, điểm yếu, khi nào dùng
- Tối thiểu 5 hướng
 
**1.4 — Đọc tài liệu**
- Ít nhất 2 bài báo/blog về personalization hoặc preference modeling
 
### Câu hỏi tự kiểm tra
- Profile khác segment ở chỗ nào?
- Collaborative filtering hoạt động dựa trên giả định gì?
- Vấn đề cold-start là gì? Hướng nào giải quyết được?
 
### Đầu ra
Landscape review — 5+ hướng với trade-off.
 
---
 
## M2 — Preference Profiling (tuần 2)
 
**Mục tiêu:** từ dữ liệu thô, xây **hồ sơ sở thích** cho từng khách. Đây là nền của cả chủ đề.
 
### Các bước
 
**2.1 — Chọn chiều sở thích**
- **Cái gì:** garment group, index group, colour, product type
- **Giá nào:** price band trung bình, độ nhạy giá
- **Ở đâu:** tỷ lệ store vs online
- **Khi nào:** tần suất, mùa, ngày trong tuần
 
**2.2 — Định nghĩa từng thuộc tính profile** theo 4 thuộc tính:
- **Tên:** ví dụ `preferred_garment_group`
- **Định nghĩa:** "nhóm trang phục khách mua nhiều nhất"
- **Granularity:** cấp khách hàng
- **Nguồn:** tính từ bảng nào, cột nào
 
**2.3 — Build profile**
- Aggregate từ `transactions` + `articles` → **1 dòng / khách**
- Ví dụ: top-3 garment group, price band trung bình, % online, tháng mua nhiều nhất
 
**2.4 — Kiểm tra tính đúng**
- Profile có ổn định theo thời gian không, hay đổi liên tục?
- Có leak thông tin tương lai không?
 
### Câu hỏi tự kiểm tra
- Khách chưa mua lần nào thì profile bằng gì?
- Profile này thay đổi bao nhiêu giữa 2 giai đoạn thời gian?
- Thuộc tính nào thực sự phân biệt khách với nhau, thuộc tính nào ai cũng giống?
 
### Đầu ra
Bảng preference profile (1 dòng/khách) + data dictionary.
 
---
 
## M3 — NBP/NBC/NBT use case (tuần 3)
 
**Mục tiêu:** biến profile thành 3 use case cụ thể, đo được. Mỗi use case phải chỉ rõ nó dùng thuộc tính profile nào.
 
### Các bước
 
**3.1 — NBP (Next Best Product)**
- Input: sở thích sản phẩm + giá từ profile
- Output: danh sách article gợi ý
- Metric: precision@k / recall@k
 
**3.2 — NBC (Next Best Channel)**
- Input: sở thích kênh từ profile
- Output: kênh dự đoán (store / online)
- Metric: accuracy / AUC
 
**3.3 — NBT (Next Best Timing)**
- Input: nhịp mua từ profile
- Output: thời điểm nên tiếp cận
- Metric: hit-rate theo cửa sổ thời gian
 
**3.4 — Chọn use case để prototype**
- Không nhất thiết làm cả 3 nếu thời gian không đủ
- Chọn 1–2 use case mạnh nhất, giải thích vì sao
 
### Câu hỏi tự kiểm tra
- Use case này dùng thuộc tính profile nào?
- Nếu bỏ profile đi, use case còn hoạt động không? (Nếu có, profile chưa cần thiết.)
- Metric bạn chọn có phản ánh đúng điều bạn muốn tối ưu không?
 
### Đầu ra
Use case spec cho NBP / NBC / NBT — mỗi cái có input, output, metric.
 
---
 
## M4 — Prototype & Đánh giá (tuần 4–5)
 
**Mục tiêu:** chứng minh use case dựa trên profile tốt hơn baseline — hoặc giải thích được vì sao không.
 
### Các bước
 
**4.1 — Build baseline trước**
- Most-popular. Đây là mốc so sánh bắt buộc.
 
**4.2 — Build prototype trên nền profile**
- Dùng preference profile làm input
- Chạy được end-to-end, tái lập được
 
**4.3 — So sánh với baseline**
- Bảng so sánh: baseline vs prototype, trên cùng metric
 
**4.4 — Kiểm tra ý nghĩa + phân tích lỗi**
- Chênh lệch có ý nghĩa thống kê không, hay chỉ là nhiễu?
- Prototype sai ở đâu? Loại khách nào bị sai nhiều nhất?
 
### Câu hỏi tự kiểm tra
- Baseline đạt bao nhiêu? Prototype đạt bao nhiêu?
- Chênh lệch đó có ý nghĩa thống kê không?
- Profile có thực sự đóng góp, hay prototype thắng nhờ yếu tố khác?
 
### Đầu ra
Prototype chạy được + bảng so sánh với baseline + phân tích lỗi.
 
---
 
## M5 — Thiết kế & Demo (tuần 6)
 
**Mục tiêu:** từ prototype, đề xuất thiết kế cho production.
 
### Các bước
 
**5.1 — Viết design doc**
- **Kiến trúc:** profile store → use case layer (NBP/NBC/NBT)
- **Yêu cầu dữ liệu:** cần bảng gì, cập nhật bao lâu một lần
- **Kế hoạch đánh giá:** đo gì, đo khi nào, ngưỡng nào thì coi là tốt
 
**5.2 — Chuẩn bị demo 10 phút**
- Chạy live prototype
 
**5.3 — Nêu rõ hạn chế**
- Điều gì chưa làm được, rủi ro nào còn mở
 
### Đầu ra
Design doc + demo 10 phút.
 
---
 
## Tiêu chí nghiệm thu
 
1. Landscape review bao phủ ≥5 hướng tiếp cận với trade-off trung thực.
2. Preference profile định nghĩa rõ ≥5 thuộc tính, mỗi thuộc tính có tên, định nghĩa, granularity, nguồn.
3. Use case spec cho NBP/NBC/NBT chỉ rõ input, output, metric và thuộc tính profile được dùng.
4. Prototype chạy được end-to-end và tốt hơn baseline (hoặc giải thích được vì sao không).
5. Design doc nêu rõ kiến trúc profile → use case, yêu cầu dữ liệu, kế hoạch đánh giá.
6. Demo cho thấy prototype chạy live.
 
---
 
## Cách chấm điểm
 
| Kỹ năng | Trọng số | Cách chấm |
|---|---|---|
| **Lập luận** | 45% | Chất lượng thiết kế; phân tích trade-off; trung thực về hạn chế |
| **Mô hình hoá** | 35% | Prototype chạy được; tốt hơn baseline; đánh giá đúng |
| **Phân tích** | 20% | Độ sâu landscape review; chất lượng preference profile |
 
**Điểm phân biệt:** họ có **đề xuất một hướng và bảo vệ được nó**, hay chỉ liệt kê các lựa chọn? Công việc thiết kế được chấm trên **quyết định**, không phải trên bản khảo sát.
 
---
 
## Các hướng tiếp cận gợi ý
 
| Hướng | Điểm mạnh | Điểm yếu |
|---|---|---|
| Most-popular baseline | Đơn giản, baseline mạnh | Không cá nhân hoá |
| Collaborative filtering | Hiệu quả khi tương tác dày | Cold start |
| Content-based | Xử lý được cold start | Cần metadata sản phẩm |
| Hybrid | Kết hợp cả hai | Khó tune |
| Contextual bandits | Xử lý được NBT (thời điểm) | Cần dữ liệu exploration |
| LLM-based | Ngữ nghĩa phong phú | Đắt, không tất định |
 
**Ánh xạ profile → use case:** sở thích sản phẩm = *cái gì* (NBP), sở thích kênh = *ở đâu* (NBC), nhịp mua = *khi nào* (NBT). Bandit phù hợp cho thời điểm; CF phù hợp cho sản phẩm; kênh cần tín hiệu riêng.
 
---
 
## Dấu hiệu cảnh báo (red flags)
 
- Nhảy thẳng vào model mà không xây preference profile
- Profile chỉ là vài cột thô, không định nghĩa rõ
- Liệt kê nhiều hướng nhưng không đề xuất hướng nào
- Prototype không tốt hơn baseline most-popular
- Không có kế hoạch đánh giá cho production
- Bỏ qua hoàn toàn chiều thời điểm (NBT)