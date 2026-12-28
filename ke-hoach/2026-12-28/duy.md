# Duy: khi nào (bảng `profile_nbt`), gộp từ điển cột

**Phải trả lời được với mentor:** mùa và ngày trong tuần có phân biệt được khách với nhau không, hay ai cũng mua nhiều vào cùng một lúc?

## CP1. Chốt quy ước (28/12)

- [ ] Đồng ý hoặc sửa bảng quy ước trong [README.md](README.md)
- [ ] Mở pull request cho nhánh `docs/hm-database`, vì từ điển cột sẽ dẫn về đó

## CP2. Bảng riêng (29/12)

- [ ] `purchase_days_180d` và `purchase_days_all`: số ngày mua trong 180 ngày gần nhất và trong toàn bộ lịch sử
- [ ] `last_purchase_date`, `days_since_last`: ngày mua cuối và số ngày từ đó tới ngày chốt
- [ ] `median_gap_days`: khoảng cách giữa hai lần mua. Khách mua dưới 3 ngày thì để trống
- [ ] Mùa và ngày trong tuần khách mua nhiều nhất
- [ ] Qua phép kiểm tra 1, 2, 3

## CP3. Có đáng tin không (30/12)

- [ ] Phép kiểm tra 4 và 5. Dữ liệu tới ngày chốt chưa đủ hai năm, nên mùa chỉ so được ở những tháng có mặt hai lần
- [ ] Quyết định giữ hay bỏ mùa và ngày trong tuần, kèm số
- [ ] Làm lại bằng PySpark hai phép thử lúc review M1 mới tính bằng DuckDB: 180 ngày so với toàn bộ lịch sử, và chia khách thành 9 ô theo thói quen mua ([mục 5 bản khảo sát](../../docs/landscape_review.md#5-vì-sao-chọn-vậy))
- [ ] Mở pull request, nhờ Huy review

## CP4 và CP5 (31/12)

- [ ] Review bài của Phát, hỏi ít nhất 3 câu
- [ ] Gộp ba phần thành `docs/data_dictionary.md`: tên, định nghĩa, cấp khách hàng, lấy từ bảng và cột nào
- [ ] Giảng lại phần "ở đâu" của Phát
