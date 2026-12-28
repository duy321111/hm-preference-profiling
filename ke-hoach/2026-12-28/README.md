# Kế hoạch M2, từ 28/12 đến 31/12

**Mục tiêu:** một bảng hồ sơ sở thích, mỗi khách một dòng, kèm từ điển cột. Ai trong nhóm cũng giải thích được cả bảng, không chỉ phần mình làm.

Thứ Sáu 1/1 nghỉ Tết Dương lịch, nên hẹn xong trong thứ Năm.

## Bắt đầu từ đâu

1. Đọc trang này.
2. Mở file của mình: [huy.md](huy.md), [trdphat.md](trdphat.md) hoặc [duy.md](duy.md).
3. Làm từng checkpoint theo thứ tự. Kẹt quá 15 phút thì nhắn nhóm: đang ở checkpoint nào, đã thử gì, lỗi gì.

Lý do chọn các thuộc tính nằm ở mục 9 của [bản khảo sát M1](../../docs/landscape_review.md#9-m2-nhận-gì-từ-bản-này). Cách dựng Spark xem [chung.md](../2026-12-22/chung.md).

## Ai làm gì

| Người | Chiều | Bảng nộp | Việc chung | Review bài của |
|---|---|---|---|---|
| Huy | Cái gì, giá nào | `profile_nbp` | Chốt quy ước, đưa code mẫu cho hai bạn | Duy |
| Phát | Ở đâu, mua lúc giá thấp | `profile_nbc` | Ghép ba bảng thành một | Huy |
| Duy | Khi nào | `profile_nbt` | Gộp từ điển cột | Phát |

## Các checkpoint

| Checkpoint | Hạn | Phải có |
|---|---|---|
| CP1. Chốt quy ước | Thứ Hai 28/12 | Ba người đồng ý bảng quy ước bên dưới và tên cột của mình. Huy đẩy bản nháp lên để hai bạn dùng lại code |
| CP2. Bảng riêng | Thứ Ba 29/12 | Mỗi người một bảng, qua ba phép kiểm tra đầu, có định nghĩa cột viết trong notebook. Tối: Phát ghép thử lần đầu |
| CP3. Bảng có đáng tin không | Thứ Tư 30/12 | Mỗi người trả lời hai phép kiểm tra sau và mở pull request trước 18 giờ |
| CP4. Review chéo | Sáng thứ Năm 31/12 | Mỗi pull request có ít nhất 3 câu hỏi, đã được trả lời và sửa xong trước 12 giờ |
| CP5. Gộp | Chiều thứ Năm 31/12 | Chạy lại từ đầu ra một bảng, một từ điển cột, mỗi người giảng lại phần của người mình review |

**Nếu trễ, lo xong sáu thuộc tính này trước:** nhóm hàng, màu, mức giá trung bình, tỷ lệ mua online, số ngày mua trong 180 ngày, ngày mua cuối. Đề bài đòi ít nhất 5 thuộc tính, và sáu cái này phủ đủ cả bốn chiều.

## Quy ước (đề xuất, chốt ở CP1)

| Việc | Đề xuất | Lý do |
|---|---|---|
| Khoá | `customer_id`, đủ 1.371.980 dòng, không trùng | Khách chưa mua vẫn phải có hồ sơ |
| Dữ liệu | Toàn bộ giao dịch, không lấy mẫu | Đề cho lấy mẫu, nhưng máy chạy được hết. Ghi rõ trong từ điển cột |
| Ngày chốt | 28/7/2020. M2 không cần mở giao dịch nào sau ngày này | Giống M1. Từ 26/8/2020 để dành cho lần chấm cuối |
| Cột dùng chung | Cả ba bảng chỉ cùng có `customer_id` và `cutoff_date`. `is_cold_start`, `purchase_count` do Huy tạo; `purchase_days_all` do Duy; `store_days`, `online_days` do Phát | Ghép không bị trùng tên cột, và mỗi cột có một người chịu trách nhiệm |
| Đếm sở thích | Mỗi khách, món, ngày tính một lượt | Mua ba cái cùng mã một ngày chỉ là một lần thích |
| Đếm kênh và thời điểm | Theo ngày mua | Đoán kênh theo ngày đúng 75,8%, theo món 74,2% |
| Hai món bằng nhau | Chọn giá trị bán chạy hơn | Trúng nhiều hơn chọn theo chữ cái 0,7 đến 0,8 điểm phần trăm |
| Hai kênh bằng nhau | Chọn kênh của ngày mua gần nhất, như M1 | Đúng hơn cách luôn chọn online 0,3 đến 0,7 điểm, ở cả bốn ngày chốt của M1 |
| Hai mức giá bằng nhau | Chọn mức thấp hơn | `low` và `mid` phổ biến gần như nhau, chọn theo bán chạy thì đổi ngày chốt là nhãn có thể đổi theo |
| Số tính chung cho mọi khách | Hàng bán chạy, mốc giá, giá cao nhất của món: chỉ tính từ giao dịch trong đúng khoảng thời gian đang dựng hồ sơ | Lấy lẫn khoảng khác là nhìn trước tương lai |
| Lịch sử dài bao lâu | Cái gì, giá nào, ở đâu: toàn bộ. Khi nào: giữ cả cột 180 ngày và cột toàn bộ | Ở M1 hai cách gần bằng nhau (55,2% và 54,9%), nên để M3 chọn |
| Khách mới có 1 đến 4 lượt | Vẫn ghi hồ sơ, kèm số lượt | Có 452.309 khách như vậy. Hồ sơ vẫn giúp họ, nhưng ít chắc hơn |
| Giao file | Một file Parquet mỗi bảng, để trong `data/`, gửi nhau qua thư mục riêng của nhóm, không đưa lên Git | Repo công khai, H&M không cho phát lại dữ liệu |

**Ô trống và số 0 là hai chuyện khác nhau:**

| Khách | Số khách | Ghi thế nào |
|---|---|---|
| Chưa mua lần nào | 52.577 | `is_cold_start = true`, cột đếm bằng 0, các cột khác để trống |
| Từng mua, nhưng không mua trong 180 ngày gần nhất | 585.579 | `is_cold_start = false`, `purchase_days_180d = 0`. Sở thích và ngày mua cuối vẫn có giá trị |
| Mua quá ít để tính một cột | 617.078 khách mới có 1 hoặc 2 ngày mua | Chỉ cột đó trống, ví dụ `median_gap_days` |
| Chỉ mua món ghi `Unknown` | 2.899 khách ở cột nhóm hàng | Cột đó trống, `purchase_count` vẫn lớn hơn 0 |
| Thật sự bằng 0 | 247.584 khách chỉ mua ở cửa hàng | `online_share = 0`, không để trống |

## Năm phép kiểm tra cho mỗi bảng

1. **Đủ dòng:** 1.371.980 dòng, mỗi khách đúng một dòng.
2. **Khách chưa có lịch sử:** 52.577 dòng, cột đếm bằng 0, cột sở thích đều trống.
3. **Không nhìn trước tương lai:** không có ngày nào sau 28/7/2020 lọt vào phép tính, kể cả khi tính giá cao nhất hay hàng bán chạy.
4. **Có ổn định không:** dựng hồ sơ riêng cho hai kỳ rồi so với nhau.
5. **Có phân biệt được khách không:** khách này có khác khách kia ở cột đó không?

**Cách làm phép 4, cả ba người dùng chung:**

- **Hai kỳ:** 20/9/2018 đến 28/7/2019, và 20/9/2019 đến 28/7/2020. Cùng các tháng và dài gần bằng nhau (312 và 313 ngày), nên chênh lệch không phải do mùa.
- **Khách được xét:** món và giá thì từ 5 lượt trở lên ở mỗi kỳ, kênh và thời điểm thì từ 3 ngày mua trở lên ở mỗi kỳ. Luôn ghi kèm số khách được xét: 38% khách của kỳ đầu không mua lại ở kỳ sau, nên kết quả chỉ đúng cho khách còn mua.
- **Đo gì:** cột chữ thì bao nhiêu phần trăm khách giữ nguyên. Cột số thì trung bình lệch bao nhiêu.
- **So với gì:** cột chữ so với cách đoán ai cũng giống nhau. Mọi cột so thêm với hai nửa của chính khách đó, chia xen kẽ theo ngày mua (ngày thứ 1, 3, 5 và ngày thứ 2, 4, 6). Hai nửa lệch nhau là do mua ít lần, không phải đổi gu. Ví dụ 20,9% khách đổi kênh hay dùng giữa hai kỳ, nhưng hai nửa cũng đã lệch 16,5%, nên không được nói "một phần năm khách đổi thói quen".
- **Không áp dụng** cho `purchase_days_180d` và `days_since_last`. Hai cột này tả tình trạng hiện tại, đổi theo thời gian là đúng.

**Cách làm phép 5:** ghi phần trăm khách có giá trị, rồi:

- Cột chữ: giá trị hay gặp nhất chiếm bao nhiêu phần trăm khách.
- Cột số: giá trị ở mốc 10%, 50% và 90% số khách. Cột tỷ lệ thì thêm phần trăm khách ở đúng 0 và đúng 1. Ví dụ 65% khách chỉ mua một kênh, nên `online_share` của họ là 0 hoặc 1.

Không đặt ngưỡng để tự động loại cột. Mỗi cột ghi giữ hay bỏ, kèm một câu lý do. Ví dụ khoảng 80% khách có màu đứng đầu là Black, nhưng ở M1 bỏ tỷ trọng màu thì NBP vẫn giảm 0,2 đến 0,3 điểm, nên màu đáng giữ.

## Xong M2 khi

- [ ] Một bảng hồ sơ, 1 dòng mỗi khách, dựng lại được bằng code trong repo
- [ ] `docs/data_dictionary.md`: ít nhất 5 thuộc tính, cột nào cũng có tên, định nghĩa, cấp khách hàng, lấy từ bảng và cột nào. Cột đã thử rồi bỏ cũng ghi lại, kèm số
- [ ] Trả lời được ba câu của đề bài, câu nào cũng có số: khách chưa mua thì hồ sơ là gì, hồ sơ đổi bao nhiêu giữa hai giai đoạn, cột nào thật sự phân biệt khách

**Để sang M3 và M4:** chấm điểm NBP, NBC, NBT, chọn 180 ngày hay toàn bộ lịch sử, và làm lại bằng PySpark hai phép thử NBT của M1.
