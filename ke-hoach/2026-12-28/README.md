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
| Huy | Cái gì, giá nào | `profile_nbp` | Chốt quy ước | Duy |
| Phát | Ở đâu, độ nhạy giá | `profile_nbc` | Ghép ba bảng thành một | Huy |
| Duy | Khi nào | `profile_nbt` | Gộp từ điển cột | Phát |

## Các checkpoint

| Checkpoint | Hạn | Phải có |
|---|---|---|
| CP1. Chốt quy ước | Thứ Hai 28/12 | Ba người đồng ý bảng quy ước bên dưới và tên cột của mình |
| CP2. Bảng riêng | Thứ Ba 29/12 | Mỗi người một bảng, qua ba phép kiểm tra đầu |
| CP3. Bảng có đáng tin không | Thứ Tư 30/12 | Mỗi người trả lời hai phép kiểm tra sau và mở pull request |
| CP4. Review chéo | Sáng thứ Năm 31/12 | Mỗi pull request có ít nhất 3 câu hỏi và đã được trả lời |
| CP5. Gộp | Chiều thứ Năm 31/12 | Một bảng, một từ điển cột, mỗi người giảng lại phần của người mình review |

## Quy ước (đề xuất, chốt ở CP1)

| Việc | Đề xuất | Lý do |
|---|---|---|
| Khoá | `customer_id`, đủ 1.371.980 dòng | Khách chưa mua vẫn phải có hồ sơ |
| Ngày chốt | 28/7/2020, chỉ dùng giao dịch tới hết ngày này | Giống M1. Từ 26/8/2020 để dành cho lần chấm cuối |
| Khách chưa có lịch sử | `is_cold_start = true`, cột sở thích để trống | Điền 0 sẽ bị hiểu nhầm là "không thích". Có 52.577 khách như vậy |
| Đếm sở thích | Mỗi khách, món, ngày tính một lượt | Mua ba cái cùng mã một ngày chỉ là một lần thích |
| Đếm kênh và thời điểm | Theo ngày mua | Đoán kênh theo ngày đúng 75,8%, theo món 74,2% |
| Hai giá trị bằng nhau | Chọn giá trị bán chạy hơn | Trúng nhiều hơn chọn theo chữ cái 0,7 đến 0,8 điểm phần trăm |
| Lịch sử dài bao lâu | Cái gì, giá nào, ở đâu: toàn bộ. Khi nào: tạm lấy 180 ngày | Đúng như đã thử ở M1. Riêng "khi nào", đếm trên toàn bộ lịch sử cũng gần bằng (54,9% so với 55,2%), nên Duy so lại rồi chốt |
| Khách mới có 1 đến 4 lượt | Vẫn ghi hồ sơ, kèm số lượt | Có 452.309 khách như vậy. Hồ sơ vẫn giúp họ, nhưng ít chắc hơn |
| Giao file | Một file Parquet mỗi bảng, để trong `data/`, không đưa lên Git | Repo công khai, H&M không cho phát lại dữ liệu |

## Năm phép kiểm tra cho mỗi bảng

1. **Đủ dòng:** 1.371.980 dòng, mỗi khách đúng một dòng.
2. **Khách chưa có lịch sử:** 52.577 dòng, cột sở thích đều trống.
3. **Không nhìn trước tương lai:** không có ngày nào sau 28/7/2020 lọt vào phép tính, kể cả khi tính giá cao nhất hay hàng bán chạy.
4. **Có ổn định không:** lấy hồ sơ năm trước đoán năm sau, rồi so với cách đoán ai cũng giống nhau.
5. **Có phân biệt được khách không:** bao nhiêu phần trăm khách có cùng một giá trị? Cột nào gần như ai cũng giống thì nói rõ và cân nhắc bỏ.

## Xong M2 khi

- [ ] Một bảng hồ sơ, 1 dòng mỗi khách, dựng lại được bằng code trong repo
- [ ] `docs/data_dictionary.md`: mỗi cột có tên, định nghĩa, cấp khách hàng, lấy từ bảng và cột nào
- [ ] Trả lời được ba câu của đề bài: khách chưa mua thì hồ sơ là gì, hồ sơ đổi bao nhiêu giữa hai giai đoạn, cột nào thật sự phân biệt khách
