# Phát: ở đâu và mua lúc giá thấp (bảng `profile_nbc`), ghép ba bảng

**Phải trả lời được với mentor:** kênh khách hay dùng là thói quen thật, hay do cửa hàng đóng cửa từ 20/3 đến 5/5/2020?

## CP1. Chốt quy ước (28/12)

- [ ] Đồng ý hoặc sửa bảng quy ước trong [README.md](README.md)
- [ ] Đưa notebook về kênh (nguồn của slide 16 đến 19) lên repo

## CP2. Bảng riêng (29/12)

- [ ] `store_days`, `online_days`: số ngày mua ở mỗi kênh. Ngày mua cả hai kênh thì mỗi kênh tính một
- [ ] `online_share` = `online_days / (online_days + store_days)`, từ 0 đến 1. Trên 0,5 nghĩa là mua online nhiều ngày hơn, khớp cách đoán kênh của M1. Nếu chia cho tổng số ngày mua thì 4.475 khách ra trên 0,5 dù online không nhiều hơn
- [ ] `preferred_channel`: kênh có nhiều ngày mua hơn. Số ngày ở hai kênh bằng nhau thì lấy kênh của ngày mua gần nhất
- [ ] `last_channel`: `store`, `online` hoặc `both`. Có 6.055 khách mua cả hai kênh trong ngày cuối. Nếu số ngày ở hai kênh bằng nhau và ngày cuối là `both` (1.198 khách) thì `preferred_channel` ghi online, như M1
- [ ] `avg_below_peak`: mỗi lượt mua thấp hơn giá cao nhất của chính món đó bao nhiêu phần trăm, rồi lấy trung bình theo khách. Giá cao nhất chỉ lấy tới hết ngày chốt, không lấy cả 2 năm như trong EDA
- [ ] Qua phép kiểm tra 1, 2, 3
- [ ] Tối 29/12: ghép thử ba bảng trong `notebooks/ghep_profile.ipynb`, bắt đầu từ `customers` và lấy thêm cột `age`. Bản nháp cũng ghép, để lỗi lộ ra sớm

**Vì sao không gọi là độ nhạy giá:** dữ liệu không có giá niêm yết, không ghi món nào đang khuyến mãi, cũng không biết khách xem gì mà không mua. Cột này chỉ nói khách hay mua lúc giá thấp. Từ điển cột phải ghi rõ câu đó, và ghi rằng con số này còn tuỳ tháng: trung bình 8% trong tháng 4/2019, 25% trong tháng 8/2019.

**Vì sao thêm `age`:** khách chưa mua lần nào thì 99% vẫn có tuổi, nên M3 còn có cái để dựa vào. Không lấy `FN`, `Active` và hạng hội viên, vì file không ghi các cột đó là của ngày nào.

**Ba bảng ghép xong phải khớp nhau**, lệch nghĩa là có người đếm khác cách hoặc khác ngày chốt:

- Đủ 1.371.980 dòng, không khách nào bị trùng
- `is_cold_start = true` đúng ở những khách có `purchase_days_all = 0`, và cũng đúng ở những khách có `store_days + online_days = 0`
- `purchase_days_all` không nhỏ hơn số ngày của từng kênh, và không lớn hơn `store_days + online_days`

## CP3. Có đáng tin không (30/12)

- [ ] Phép kiểm tra 4 và 5 cho `online_share`, `preferred_channel`, `avg_below_peak`
- [ ] Bỏ khoảng 20/3 đến 5/5 ở cả hai kỳ rồi so lại. Xem hai điều: số khách đổi kênh có giảm không, và họ đổi sang kênh nào
- [ ] Mở pull request trước 18 giờ, nhờ Duy review

## CP4 và CP5 (31/12)

- [ ] Review bài của Huy, hỏi ít nhất 3 câu
- [ ] Khi cả ba đã sửa xong: chạy lại ba notebook từ đầu, ghép bảng cuối, kiểm tra lại ba điều ở trên
- [ ] Giảng lại phần "cái gì, giá nào" của Huy
