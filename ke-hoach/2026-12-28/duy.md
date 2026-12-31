# Duy: khi nào (bảng `profile_nbt`), gộp từ điển cột

**Phải trả lời được với mentor:** quý và ngày trong tuần có phân biệt được khách với nhau không, hay ai cũng mua nhiều vào cùng một lúc?

## CP1. Chốt quy ước (28/12)

- [ ] Đồng ý hoặc sửa bảng quy ước trong [README.md](README.md)
- [ ] Mở pull request cho nhánh `docs/hm-database`, vì từ điển cột sẽ dẫn về đó

## CP2. Bảng riêng (29/12)

- [x] `purchase_days_365d`, `purchase_days_180d` và `purchase_days_all`: số ngày mua trong 365 ngày gần nhất, 180 ngày gần nhất và toàn bộ lịch sử. Cột 365 ngày là cột chính, hai cột kia để so
- [x] `last_purchase_date`, `days_since_last`: ngày mua cuối và số ngày từ đó tới ngày chốt
- [x] `median_gap_days`: khoảng cách giữa hai lần mua. Khách mua dưới 3 ngày thì để trống
- [x] Quý và ngày trong tuần khách mua nhiều nhất, chỉ tính trên 365 ngày cuối. Tính trên toàn bộ lịch sử thì tháng 8 mới có mặt một lần, còn tháng 10 đến tháng 7 có mặt hai lần
- [x] Qua phép kiểm tra 1, 2, 3

Đã dựng bằng `src/profile_nbt.py` trên Silver đầy đủ với Spark 3.5.7, ngày chốt 28/7/2020: **1.371.980 dòng, mỗi khách đúng một dòng, 52.577 khách chưa mua**. Kiểm tra trước và sau khi ghi Parquet đều đạt. Trung vị khoảng cách dùng toàn bộ lịch sử đến ngày chốt, cần ít nhất ba ngày mua. Quy ước và lệnh dựng lại: [profile_nbt.md](../../docs/profile_nbt.md). Đầu ra trên máy: `spark_output/profile_nbt_20200728/`. CP3 đã đánh giá quý theo lịch; các cột quý/thứ giữ trong bảng ứng viên để review nhưng chưa chọn làm thuộc tính bền vững dùng chính.

## CP3. Có đáng tin không (30/12)

- [x] Phép kiểm tra 4 và 5 cho `median_gap_days`, quý và ngày trong tuần. Các cột còn lại chỉ cần phép 5
- [x] Đếm bao nhiêu khách của kỳ đầu không mua lại ở kỳ sau: **362.001 / 957.022 = 37,83%**
- [ ] Gửi Huy và Phát số khách không mua lại kèm điều kiện mẫu đánh giá; nội dung đã chuẩn bị trong báo cáo
- [x] Quyết định giữ hay bỏ quý và ngày trong tuần, kèm số. Bỏ cũng được, nhưng phải ghi lại là đã thử, vì đề bài có nhắc
- [ ] Mở pull request trước 18 giờ, nhờ Huy review

Đã tính lại CP2/CP3 theo quý lịch bằng Spark 3.5.7. Đủ 1.371.980 khách; 294.217 khách đủ ba ngày mỗi kỳ và 130.084 khách đủ sáu ngày ở cả hai kỳ. Quý cá nhân kém mốc Q2 **5,27 điểm phần trăm**, trên nhóm chung vẫn kém **3,83 điểm**. Giữ các cột quý trong bảng ứng viên để review, chưa chọn quý/thứ làm thuộc tính bền vững dùng chính. [Báo cáo CP3](../../docs/nbt_cp3.md), [notebook](../../notebooks/profile_nbt_duy.ipynb).

## CP4 và CP5 (31/12)

- [ ] Review bài của Phát, hỏi ít nhất 3 câu
- [ ] Gộp phần định nghĩa cột trong ba notebook thành `docs/data_dictionary.md`: tên, định nghĩa, cấp khách hàng, lấy từ bảng và cột nào
- [ ] Giảng lại phần "ở đâu" của Phát

**Chỉ làm khi còn giờ, không kịp thì để M4:** làm lại bằng PySpark hai phép thử lúc review M1 mới tính bằng DuckDB, gồm so 180 ngày, 365 ngày và toàn bộ lịch sử, và chia khách thành 9 ô theo thói quen mua ([mục 5 bản khảo sát](../../docs/landscape_review.md#5-vì-sao-chọn-vậy)).
