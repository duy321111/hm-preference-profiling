# Số đối chiếu

**Tự tính xong rồi mới mở.** Lệch số thì tìm lý do, đừng chép số ở đây vào bài. Tính ngày 22/12/2026 bằng DuckDB trên toàn bộ dữ liệu.

## CP1. Sáu phép kiểm tra chung

| # | Số cần so | Kết quả |
|---|---|---|
| 1 | articles / customers / transactions | 105.542 / 1.371.980 / 31.788.324 |
| 1 | Khoảng ngày | 20/9/2018 đến 22/9/2020, 734 ngày, ngày nào cũng có bán |
| 2 | Mã khách / mã món không tồn tại | 0 / 0 |
| 3a | Trống: FN / Active / age | 65,2% / 66,2% / 1,2% |
| 3b | `NONE` / `None` / NULL | 877.711 / 2 / 16.009 |
| 4 | Trung bình / trung vị / lớn nhất | 23,3 / 9 / 1.895 |
| 5 | Tháng 4/2020: cửa hàng / online | 0 / 1.340.882 |
| 6 | Năm nhóm đầu | Jersey Fancy 16,3%; Jersey Basic 10,3%; Under-, Nightwear 9,3%; Trousers 9,3%; Swimwear 8,0% |

Số giao dịch là 8.150.956 thì bạn đang dùng bản 6 tháng: nạp lại, không thêm `--start`.

## CP2. Spark

Cửa hàng 9.408.462, online 22.379.862.

## CP3. Huy, customers

| Điểm lạ | Số |
|---|---|
| FN | Chỉ có 1 hoặc trống. Trong 877.711 khách `NONE`, 876.922 người trống FN; trong 477.416 khách `Regularly`, 475.310 người có FN = 1 |
| Mã bưu chính đông nhất | 120.303 khách, mã thứ hai 261. Khách ở đó mua trung bình 5,2 món (người khác 24,9), online 22,8% (người khác 70,4%) |
| Người mua nhiều nhất | 1.895 món |

## CP3. trdphat, articles và price

| Điểm lạ | Số |
|---|---|
| Giá | Cao nhất 0,59. Nhân 590 thì giá nào cũng tròn đến hai số lẻ, 77,8% kết thúc bằng ,99 |
| Nhóm `Unknown` | 3.873 món, 1,2% lượt mua. Đoán lại nhóm từ loại món chỉ đúng 72,5% |
| Nhiều mức giá | 92,3% số món đã bán có từ hai mức giá. 42,6% lượt mua thấp hơn mức cao nhất trên 10% |

## CP3. Duy, transactions

| Điểm lạ | Số |
|---|---|
| Dòng giống hệt nhau | 2.974.905 dòng thừa, 9,4%. Online 12,0%, cửa hàng 3,0%. Mua online: Bikini top 16,9%, Trousers 14,6%, Bag 3,4%, Earring 3,1% |
| Ngày bán nhiều nhất | 28/9/2019: 198.622 món, hôm trước 35.597. Tỷ lệ món giảm giá 89,9%, hôm trước 24,2% |
| Cửa hàng không bán gì | 45 ngày, từ 20/3 đến 5/5/2020 |

Các con số là dữ kiện; lý do phía sau vẫn là giả thuyết. Ví dụ dòng giống hệt nhau trông như khách đặt nhiều cỡ, nhưng dữ liệu không có cột cỡ nên chưa chứng minh được.
