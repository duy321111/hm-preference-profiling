# Huy: cái gì và giá nào (bảng `profile_nbp`)

**Phải trả lời được với mentor:** nếu đoán ai cũng thích Jersey Fancy còn đúng nhiều hơn đoán theo từng khách (28,0% so với 25,7%), thì hồ sơ này có ích gì?

Gợi ý: nhãn "thích nhất" và tỷ trọng là hai chuyện khác nhau. Hai con số trên sẽ đổi một chút khi chia lại kỳ ở CP3.

## CP1. Chốt quy ước (28/12)

- [ ] Gửi nhóm bảng quy ước trong [README.md](README.md), ghi lại chỗ nhóm sửa
- [ ] Chốt tên cột với Phát và Duy. Bản nháp đang ghi `online_ratio`, đổi thành `online_share`
- [ ] Đẩy bản nháp `notebooks/nbp_huy.ipynb` lên và mở pull request nháp ngay tối nay, để Phát và Duy chép phần đọc dữ liệu, ô tự kiểm tra và cách ghi Parquet

## CP2. Bảng riêng (29/12)

Bản nháp đã có bảng này, chỉ còn:

- [x] Điền 4 ô "Nhận xét của mình"
- [x] Thêm loại món (`product_type_name`), vì đề bài có nhắc
- [x] Giữ tỷ trọng của ba giá trị đầu, hiện mới giữ tỷ trọng của giá trị đứng đầu
- [x] Thêm `price_level`: trung bình các lượt mua, với `low` = 1, `mid` = 2, `high` = 3. Đề bài hỏi "price band trung bình", và số trung bình thì không cần luật chọn khi hai mức có số lượt bằng nhau
- [x] `price_band`: khi hai hoặc ba mức giá đứng đầu có số lượt bằng nhau thì ghi `mixed`. Sửa cả ô tự kiểm tra, vì ô đó chỉ nhận `low`, `mid`, `high`
- [x] Thêm `items_purchased`: số món đã mua, đếm từng dòng giao dịch
- [x] Qua phép kiểm tra 1, 2, 3. Dựng bằng job `src/profile_nbp.py`, cách chạy và kết quả ở [profile_nbp.md](../../docs/profile_nbp.md)
- [x] Viết phép kiểm tra 4 thành một hàm, gửi Phát và Duy trong tối 29/12 để sáng 30/12 hai bạn dùng được ngay. Hàm ở [kiem_tra_on_dinh.py](../../src/kiem_tra_on_dinh.py), đưa lên ngày 30/12 cùng pull request của bảng

## CP3. Có đáng tin không (30/12)

- [x] Sửa bước 8 của bản nháp theo cách làm chung trong [README.md](README.md). Hiện hai kỳ dài lệch nhau (313 và 365 ngày), còn hàng bán chạy và mốc giá thì tính gộp cả hai kỳ. Mỗi kỳ phải tự tính của mình
- [x] Phép kiểm tra 4 và 5 cho nhóm hàng, nhánh hàng, màu, loại món, mức giá. Vì bảng giữ ba nhóm hàng đầu, đếm thêm trung bình còn trùng mấy nhóm
- [x] Đừng dẫn riêng "50,5% so với 40,4%" của `price_band`. Chỉ cần tính mốc giá theo lượt thay vì theo dòng, số 40,4% đã thành 47,3%
- [x] Quyết định giữ hay bỏ loại món, kèm số: giữ để mô tả, chưa dùng để xếp hạng. Bảng số cho cả năm thuộc tính ở [profile_nbp.md](../../docs/profile_nbp.md#giữ-hay-bỏ-từng-thuộc-tính). Đã đổi thành bỏ sau góp ý của mentor, xem mục dưới
- [x] Mở pull request chính thức trước 18 giờ, nhờ Phát review

## Sửa sau góp ý của mentor (tối 30/12)

- [x] Chọn Phương án A: bảng còn 9 cột, giữ nhóm hàng và màu. Bỏ các cột `preferred_*`, nhánh hàng, loại món, và tạm bỏ mức giá
- [x] Ghi phân bố từng cột và bảng giữ hay bỏ kèm số vào [profile_nbp.md](../../docs/profile_nbp.md#phân-bố-từng-cột)
- [x] Rà nhãn cả 11 cột của `articles`. Hai cột đang giữ đều sạch, không phải đổi tên nhãn nào
- [ ] Hỏi mentor: đề bài có "price band trung bình", vậy có cần thêm lại `price_level` không?
- [ ] Báo Phát và Duy bảng đổi từ 22 xuống 9 cột trước khi ghép ở CP5

## CP4 và CP5 (31/12)

- [ ] Review bài của Duy, hỏi ít nhất 3 câu
- [ ] Ghi vào từ điển cột: bảng này chỉ giữ ba giá trị đầu cho dễ đọc. Khi chấm điểm, M3 lấy số đếm đầy đủ (`so_thich` trong notebook), vì thử nhanh thì chỉ dùng ba giá trị đầu làm tỷ lệ trúng của NBP giảm 0,2 đến 0,5 điểm
- [ ] Giảng lại phần "khi nào" của Duy
