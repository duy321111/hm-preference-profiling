# Duy — Dàn ý trình bày lại hồ sơ của nhóm

Dùng cùng [từ điển chung](../docs/data_dictionary.md). Phạm vi gồm NBT 34 cột, NBP 9 cột, NBC Gold 8 cột; tám cột thử nghiệm NBC để riêng. Phân công review hiện tại yêu cầu Duy giảng lại NBC của Phát. Các nội dung dưới đây đối chiếu code/tài liệu đang có, không thay biên bản nhóm duyệt.

## 1. Mở đầu chung, khoảng 30 giây

“Hồ sơ có một dòng cho mỗi khách tại ngày chốt 28/7/2020. Ba phần cùng nhìn giao dịch đến ngày đó. Huy mô tả nhóm hàng và màu hay mua; Phát mô tả kênh và giá so với đỉnh của mã; em mô tả mức hoạt động và nhịp mua. Ghép bằng mã khách và ngày chốt, giữ cả khách chưa mua.”

## 2. Duy giảng lại NBC của Phát, khoảng 2 phút

“Phần NBC bàn giao sáu thuộc tính ngoài hai khóa. store_days và online_days đếm ngày có mua ở mỗi kênh. Một ngày mua cả hai kênh được cộng vào cả hai cột. online_share lấy số ngày online chia tổng ngày của hai kênh, nên không phải tỷ lệ món mua online.

Ví dụ ngày đầu mua cả hai kênh, ngày sau chỉ online: có một ngày cửa hàng, hai ngày online, tỷ lệ online là 2/3. Khách thực tế mua trong hai ngày lịch.

preferred_channel là kênh nhiều ngày hơn. Khi bằng nhau, lấy kênh ngày mua cuối; nếu ngày cuối có cả hai thì chọn online. Cột last_channel vẫn giữ both để biết thực tế hôm đó dùng hai kênh. Chưa mua thì số ngày bằng 0, nhãn và tỷ lệ để NULL; chỉ mua cửa hàng thì tỷ lệ online bằng 0.

avg_below_peak đo giá đã trả thấp hơn mức cao nhất quan sát của cùng mã bao nhiêu. Code tính đỉnh từ giao dịch trước ngày chốt; một lượt là khách–mã hàng–ngày và dùng giá thấp nhất nếu lượt có nhiều giá. Ví dụ đỉnh 100, hai lượt trả 100 và 80, mức chênh trung bình là 10%. Đây là ví dụ minh họa, không phải tiền thật trong H&M. Không gọi nó là mức khuyến mãi hay độ nhạy giá vì nguồn thiếu thông tin để kết luận như vậy.

Tám thuộc tính thử nghiệm như tỷ lệ đổi kênh và chênh tỷ trọng online không nằm trong Gold bàn giao mặc định.”

## 3. Nếu cần trình bày NBP của Huy, khoảng 1 phút

“NBP mới có chín cột: hai khóa, cờ chưa mua, hai số đếm và bốn danh sách nhóm hàng/màu cùng tỷ trọng. Phần này đếm lượt khách–mã hàng–ngày. Mua ba chiếc cùng mã trong ngày là ba món nhưng một lượt. Top3 giữ tối đa ba nhãn có nhiều lượt nhất; danh sách tỷ trọng đi cùng thứ tự. Muốn xem nhãn đứng đầu thì lấy phần tử đầu, không cần cột preferred riêng.

Unknown không được xếp hạng nhưng vẫn có trong mẫu số. Vì vậy top3 có thể cộng dưới 100%; khách đã mua nhưng toàn Unknown vẫn có danh sách trống. Khi hòa lượt, xét nhãn phổ biến hơn trong kỳ rồi chữ cái. Theo góp ý mentor, bản này bỏ mức giá, nhánh hàng, loại món và các cột đã suy ra từ top3.”

## 4. Nếu cần trình bày NBT của mình, khoảng 1 phút

“NBT có 34 cột: hai khóa và 32 thông tin về mức mua, lịch sử/nhịp mua, phân bố theo thứ/tháng/quý. Một ngày mua nhiều món vẫn chỉ tính một ngày mua. Các số đếm 30/90/365 ngày mô tả hoạt động gần đây; nhịp trung vị và CV dùng toàn bộ lịch sử đến ngày chốt. Nhịp/CV cần ba ngày mua, còn khoảng mua mới nhất cần hai ngày.

CP3 mới so cùng tám mốc đầu với đúng 30 và 90 ngày sau. Kết quả cho thấy nhịp và CV ít biến động hơn ở khách nhiều lịch sử. Các phép đối chiếu đã chạy không phát hiện lỗi, nhưng ít đổi chưa chứng minh sở thích bền vững hoặc dự đoán ngày mua tốt. Các số đếm lịch vẫn là mô tả quá khứ.”

## 5. Ví dụ chung để kiểm tra cả nhóm hiểu cùng một cách

Khách mua trong một ngày: ba áo đen cùng mã A, một quần trắng mã B; ngày sau mua lại một áo mã A.

| Thông tin | Kết quả minh họa | Lý do |
|---|---:|---|
| items_purchased | 5 món | Có năm dòng/món theo ví dụ |
| purchase_count | 3 lượt | A ngày đầu, B ngày đầu, A ngày sau |
| purchase_days_all | 2 ngày | Hai ngày lịch khác nhau |
| Tỷ trọng màu đen nếu A đen, B trắng | 2/3 | Hai trong ba lượt, không phải 4/5 số món |
| median_gap_days và gap_cv | NULL | Chỉ có hai ngày mua, chưa đủ ba |
| last_gap_days | 1 ngày | Hai ngày mua liên tiếp trong ví dụ |

## 6. Những điểm cần chủ phần xác nhận trong buổi duyệt

- Huy xác nhận bản mới đủ 9 cột, chỉ còn nhóm hàng/màu và các quy tắc Unknown, top3, phá hòa; không dùng schema 22 cột cũ.
- Phát xác nhận Gold chỉ gồm hai khóa và sáu cột chính, cùng quy tắc both và giá thấp nhất mỗi lượt.
- Duy xác nhận bộ 34 cột, không đưa nhãn thứ/quý đứng đầu cũ hoặc cửa sổ 180 ngày vào bảng hiện tại.
- Nhóm xác nhận giữ toàn bộ 47 cột dự kiến hay chỉ một tập con; người ghép ghi lại schema cuối và kiểm tra trên dữ liệu thực tế.
- Ghi người duyệt, ngày duyệt, các câu hỏi và thay đổi được thống nhất. Chưa có xác nhận thì ghi “chờ xác nhận”, không ghi “đã duyệt”.
