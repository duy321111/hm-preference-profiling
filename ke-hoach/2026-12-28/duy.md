# Duy: khi nào (bảng `profile_nbt`), gộp từ điển cột

**Phải trả lời được với mentor:** mùa và ngày trong tuần có phân biệt được khách với nhau không, hay ai cũng mua nhiều vào cùng một lúc?

## CP1. Chốt quy ước (28/12)

- [ ] Đồng ý hoặc sửa bảng quy ước trong [README.md](README.md)
- [ ] Mở pull request cho nhánh `docs/hm-database`, vì từ điển cột sẽ dẫn về đó

## CP2. Bảng riêng (29/12)

- [ ] `purchase_days_365d`, `purchase_days_180d` và `purchase_days_all`: số ngày mua trong 365 ngày gần nhất, 180 ngày gần nhất và toàn bộ lịch sử. Cột 365 ngày là cột chính, hai cột kia để so
- [ ] `last_purchase_date`, `days_since_last`: ngày mua cuối và số ngày từ đó tới ngày chốt
- [ ] `median_gap_days`: khoảng cách giữa hai lần mua. Khách mua dưới 3 ngày thì để trống
- [ ] Mùa và ngày trong tuần khách mua nhiều nhất, chỉ tính trên 365 ngày cuối. Tính trên toàn bộ lịch sử thì tháng 8 mới có mặt một lần, còn tháng 10 đến tháng 7 có mặt hai lần
- [ ] Qua phép kiểm tra 1, 2, 3

## CP3. Có đáng tin không (30/12)

- [ ] Phép kiểm tra 4 và 5 cho `median_gap_days`, mùa và ngày trong tuần. Các cột còn lại chỉ cần phép 5
- [ ] Đếm bao nhiêu khách của kỳ đầu không mua lại ở kỳ sau, gửi Huy và Phát ghi kèm kết quả của mình
- [ ] Quyết định giữ hay bỏ mùa và ngày trong tuần, kèm số. Bỏ cũng được, nhưng phải ghi lại là đã thử, vì đề bài có nhắc
- [ ] Mở pull request trước 18 giờ, nhờ Huy review

## CP4 và CP5 (31/12)

- [ ] Review bài của Phát, hỏi ít nhất 3 câu
- [ ] Gộp phần định nghĩa cột trong ba notebook thành `docs/data_dictionary.md`: tên, định nghĩa, cấp khách hàng, lấy từ bảng và cột nào
- [ ] Giảng lại phần "ở đâu" của Phát

**Chỉ làm khi còn giờ, không kịp thì để M4:** làm lại bằng PySpark hai phép thử lúc review M1 mới tính bằng DuckDB, gồm so 180 ngày, 365 ngày và toàn bộ lịch sử, và chia khách thành 9 ô theo thói quen mua ([mục 5 bản khảo sát](../../docs/landscape_review.md#5-vì-sao-chọn-vậy)).
