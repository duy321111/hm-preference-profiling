# Phát: ở đâu và độ nhạy giá (bảng `profile_nbc`), ghép ba bảng

**Phải trả lời được với mentor:** kênh khách hay dùng là thói quen thật, hay do cửa hàng đóng cửa từ 20/3 đến 5/5/2020?

## CP1. Chốt quy ước (28/12)

- [ ] Đồng ý hoặc sửa bảng quy ước trong [README.md](README.md)
- [ ] Đưa notebook về kênh (nguồn của slide 16 đến 19) lên repo

## CP2. Bảng riêng (29/12)

- [ ] `store_days`, `online_days`: số ngày mua ở mỗi kênh
- [ ] `online_share`: phần ngày mua online, từ 0 đến 1
- [ ] `last_channel`: kênh của lần mua cuối. Hôm đó mua cả hai kênh thì ghi thế nào, nhóm chốt
- [ ] Độ nhạy giá: đề xuất một cách đo. Dữ liệu không ghi món nào đang giảm giá, nên phải nói rõ so với giá nào. Giá cao nhất chỉ được lấy tới hết ngày chốt, không lấy cả 2 năm như trong EDA
- [ ] Qua phép kiểm tra 1, 2, 3

## CP3. Có đáng tin không (30/12)

- [ ] Phép kiểm tra 4 và 5 cho kênh và độ nhạy giá
- [ ] Thử bỏ khoảng cửa hàng đóng cửa ra, xem bao nhiêu khách đổi kênh hay dùng
- [ ] Mở pull request, nhờ Duy review

## CP4 và CP5 (31/12)

- [ ] Review bài của Huy, hỏi ít nhất 3 câu
- [ ] Ghép ba bảng theo `customer_id`, kiểm tra vẫn đủ 1.371.980 dòng
- [ ] Giảng lại phần "cái gì, giá nào" của Huy
