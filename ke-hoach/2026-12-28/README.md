# Kế hoạch M2, từ 28/12 đến 31/12

**Mục tiêu:** một bảng hồ sơ sở thích, mỗi khách một dòng, kèm từ điển cột. Ai trong nhóm cũng giải thích được cả bảng, không chỉ phần mình làm.

Thứ Sáu 1/1 nghỉ Tết Dương lịch, nên hẹn xong trong thứ Năm.

## Bắt đầu từ đâu

1. Đọc trang này.
2. Mở file của mình: [huy.md](huy.md), [trdphat.md](trdphat.md) hoặc [duy.md](duy.md).
3. Làm từng checkpoint theo thứ tự. Kẹt quá 15 phút thì nhắn nhóm: đang ở checkpoint nào, đã thử gì, lỗi gì.

Lý do chọn các thuộc tính nằm ở mục 9 của [bản khảo sát M1](../../docs/landscape_review.md#9-m2-nhận-gì-từ-bản-này). Cách dựng Spark xem [chung.md](../2026-12-22/chung.md).

## Ai làm gì

| Người | Chiều | Bảng nộp | Việc chung | Review bài của | Đóng góp vào hồ sơ |
|---|---|---|---|---|---|
| Huy | Cái gì, giá nào | `profile_nbp` | Chốt quy ước, đưa code mẫu cho hai bạn | Duy | Cho biết khách thường mua nhóm hàng nào và màu gì. Mức giá tạm bỏ từ 30/12, xem ghi chú dưới bảng checkpoint. |
| Phát | Ở đâu, mua lúc giá thấp | `profile_nbc` | Ghép ba bảng thành một | Huy | Cho biết khách mua ở kênh nào và giá đã mua thấp hơn mức cao nhất bao nhiêu. |
| Duy | Khi nào | `profile_nbt` | Gộp từ điển cột | Phát | Cho biết khách mua thường xuyên đến đâu và lần gần nhất là khi nào. |

## Các checkpoint

CP1 thống nhất cách đọc và tính hồ sơ. CP2–CP3 tạo bảng và kiểm tra số liệu. CP4–CP5 rà lại cách tính rồi ghép thành một bảng chung.

| Checkpoint | Hạn | Phải có |
|---|---|---|
| CP1. Chốt quy ước | Thứ Hai 28/12 | Ba người đồng ý phần quy ước bên dưới và tên cột của mình. Huy đẩy bản nháp lên để hai bạn dùng lại code |
| CP2. Bảng riêng | Thứ Ba 29/12 | Mỗi người một bảng, qua ba phép kiểm tra đầu, có định nghĩa cột viết trong notebook. Tối: Phát ghép thử lần đầu |
| CP3. Bảng có đáng tin không | Thứ Tư 30/12 | Mỗi người trả lời hai phép kiểm tra sau và mở pull request trước 18 giờ |
| CP4. Review chéo | Sáng thứ Năm 31/12 | Mỗi pull request có ít nhất 3 câu hỏi, đã được trả lời và sửa xong trước 12 giờ |
| CP5. Gộp | Chiều thứ Năm 31/12 | Chạy lại từ đầu ra một bảng, một từ điển cột, mỗi người giảng lại phần của người mình review |

**Nếu trễ, lo xong sáu thuộc tính này trước:** nhóm hàng, màu, mức giá trung bình, tỷ lệ mua online, số ngày mua trong 365 ngày, ngày mua cuối. Đề bài đòi ít nhất 5 thuộc tính, và sáu cái này phủ đủ cả bốn chiều.

**Cập nhật 30/12, bảng của Huy còn 9 cột (Phương án A):** theo góp ý của mentor, `profile_nbp` chỉ giữ nhóm hàng và màu, mỗi thứ tối đa ba nhãn đầu kèm tỷ trọng. Tạm bỏ "mức giá trung bình", nhánh hàng và loại món. Năm thuộc tính còn lại ở trên vẫn đủ mức tối thiểu của đề bài, và chiều giá còn `avg_below_peak` của Phát. Đề bài có nhắc "price band trung bình", nên nhóm đang chờ mentor xác nhận có cần thêm lại `price_level` không. Lý do và số liệu ở [profile_nbp.md](../../docs/profile_nbp.md#giữ-hay-bỏ-từng-thuộc-tính).

## Quy ước (đề xuất, chốt ở CP1)

Cả nhóm dùng chung các định nghĩa dưới đây để tính và ghép hồ sơ.

| Mục | Cách tính hoặc cách dùng | Tác dụng trong hồ sơ | Ví dụ |
|---|---|---|---|
| Số món (`items_purchased`) | Đếm từng dòng giao dịch của khách. | Cho biết khách đã mua bao nhiêu món. | Mua 3 áo cùng mã và 1 quần khác mã trong một ngày tính **4 món**. |
| Lượt mua (`purchase_count`) | Một khách mua nhiều món cùng mã trong cùng ngày thì tính chung 1 lượt. Nếu khách mua lại mã đó vào ngày khác thì tính thêm 1 lượt. | Cho biết khách chọn một mã vào bao nhiêu ngày, cộng lại trên tất cả các mã. | Cùng ví dụ trên tính **2 lượt**, một lượt cho mã áo và một lượt cho mã quần. |
| Ngày mua | Đếm số ngày khác nhau mà khách có mua hàng. | Cho biết khách mua vào bao nhiêu ngày, dùng để mô tả tần suất mua. | Cùng ví dụ trên tính **1 ngày mua**. |
| Xem khách hay mua bao nhiêu chiếc | Lấy số món trừ số lượt để đếm số chiếc mua thêm. Lấy số món chia số lượt để biết trung bình mỗi lượt mua mấy chiếc. Khách chưa mua thì để trống kết quả phép chia. | Biết khách thường lấy một chiếc hay lấy nhiều chiếc cùng mã trong ngày. | Mua 3 áo cùng mã và 1 quần trong một ngày là 4 món, 2 lượt. Khách lấy thêm 2 áo ngoài chiếc đầu tiên và mua trung bình 2 món mỗi lượt. |
| Thử chia nhóm khách | Xem khách mua mấy chiếc mỗi lượt và mua trong bao nhiêu ngày. Sau khi xem số liệu, nhóm chọn mức nào thì gọi là mua nhiều. | Thấy hai khách mua cùng số món nhưng cách mua khác nhau. | A mua 6 áo cùng mã trong một ngày, tức 6 chiếc một lượt. B mua mỗi ngày 1 áo cùng mã trong 6 ngày, tức 1 chiếc mỗi lượt. |

### 1. Danh sách khách và dữ liệu đầu vào

| Việc | Quy ước | Lý do và tác dụng |
| --- | --- | --- |
| Mỗi dòng là gì | Một khách. Đủ 1.371.980 khách, không ai bị trùng | Giữ đủ khách để ghép ba bảng, kể cả khách chưa mua. |
| Dữ liệu tới ngày nào | Hết ngày 28/7/2020 | Cố định ngày chốt để hồ sơ chỉ mô tả lịch sử đến 28/7 và có thể đối chiếu với giao dịch sau đó. |
| Có lấy mẫu không | Không, dùng toàn bộ giao dịch | Dùng đủ lịch sử trong phạm vi đã chọn để hồ sơ phản ánh mọi giao dịch hợp lệ của khách. |
| Số tính chung cho mọi khách (hàng bán chạy, mốc giá, giá cao nhất của món) | Chỉ tính từ giao dịch trong khoảng thời gian đang dựng hồ sơ | Dùng cùng mốc cho mọi khách trong kỳ. Ví dụ, giá cao nhất đến 28/7 là 100 thì hồ sơ ngày đó dùng 100, dù đến 5/8 giá tăng lên 120. |

Trong các kết quả dưới đây, **điểm phần trăm** là hiệu giữa hai tỷ lệ. Ví dụ, tỷ lệ đúng tăng từ 55% lên 56% là tăng 1 điểm phần trăm, tương đương thêm 10 trường hợp đúng trên cùng 1.000 trường hợp.

### 2. Cách tính các thuộc tính hồ sơ

| Việc | Quy ước | Ví dụ | Lý do và tác dụng |
| --- | --- | --- | --- |
| Nhóm hàng, màu | Đếm lượt mua theo từng giá trị rồi lưu tối đa ba giá trị đứng đầu và tỷ trọng của từng giá trị. Mỗi lượt là một tổ hợp khách, mã món và ngày như định nghĩa ở trên | Trong 4 lượt mua có 3 lượt mua món đen và 1 lượt mua món trắng. Màu đứng đầu là đen, chiếm 3/4 = 75% | Nhãn cho biết khách mua gì nhiều nhất. Tỷ trọng phân biệt khách mua đen 75% với khách mua đen 100%. |
| Kênh: `online_share` | Số ngày mua online chia cho (số ngày online + số ngày ở cửa hàng). Ngày mua cả hai kênh thì mỗi kênh tính một | Thứ Hai mua ở cả hai kênh, thứ Ba chỉ mua online. Có 2 ngày online và 1 ngày cửa hàng, nên `online_share = 2/3` | Đếm theo ngày để một lần mua nhiều món không lấn át các ngày khác. Tỷ lệ 2/3 cho thấy khách có nhiều ngày mua online hơn ngày mua tại cửa hàng. |
| Khách hay mua mức giá nào: `price_level` (tạm bỏ từ 30/12) | So giá với món cùng loại, chia thành thấp = 1, vừa = 2, cao = 3, rồi lấy trung bình các lượt. Ghi rõ cột phân loại món và hai ngưỡng tách ba mức trong từ điển cột | 2 lượt thấp, 1 vừa, 1 cao: (1 + 1 + 2 + 3) / 4 = 1,75 | So trong cùng loại món để biết khách thường mua ở mức thấp, vừa hay cao của loại đó. Ví dụ, áo khoác giá thấp vẫn có thể đắt hơn áo thun. |
| Khách có hay mua lúc giá thấp: `avg_below_peak` | Với mỗi lượt mua, lấy (giá cao nhất của cùng `article_id` − giá đã mua) / giá cao nhất. Tính giá cao nhất đến hết ngày chốt, rồi lấy trung bình các tỷ lệ theo khách | Nếu giá cao nhất của món đến ngày chốt là 100 và khách mua hai lượt với giá 100 và 80, hai mức chênh là 0% và 20%, trung bình 10% | So với giá cao nhất từng thấy của cùng món để mô tả mức giá khách đã trả. Kết quả 10% nghĩa là khách trả thấp hơn mốc này trung bình 10%. |

M1 ghi tỷ lệ dự đoán kênh đúng 75,8% khi đếm ngày mua và 74,2% khi đếm món. Cần đối chiếu kỳ đánh giá và cách xử lý ngày mua ở cả hai kênh.

### 3. Cách chọn nhãn khi số lượt mua bằng nhau

| Cột | Nếu bằng nhau thì chọn | Ví dụ | Lý do và tác dụng |
| --- | --- | --- | --- |
| Nhóm hàng, màu | Giá trị được mua nhiều hơn trên toàn bộ khách trong kỳ | Khách mua đen và trắng mỗi màu 3 lượt. Nếu toàn bộ khách mua đen nhiều hơn trắng, ghi đen. | Dùng độ phổ biến chung để chọn nhãn đứng đầu khi số lượt cá nhân bằng nhau. Hồ sơ vẫn giữ tỷ trọng đen 50% và trắng 50% để thể hiện hai màu ngang nhau. |
| Kênh hay dùng | Kênh khách dùng vào ngày mua cuối. Nếu hôm đó mua cả hai kênh, ghi online. | Số ngày mua hai kênh bằng nhau. Ngày cuối chỉ mua ở cửa hàng thì ghi cửa hàng. | Dùng ngày mua cuối để ghi một kênh khi số ngày mua hòa. Hồ sơ vẫn giữ số ngày mua ở từng kênh để người đọc thấy mức sử dụng ngang nhau. |
| Mức giá (tạm bỏ từ 30/12) | Ghi `mixed` nếu hai hoặc ba mức đứng đầu có cùng số lượt. Có 173.786 khách như vậy, 13,2% số khách đã mua. | 3 lượt giá thấp và 3 lượt giá vừa thì `price_band = mixed`, còn `price_level = 1,5`. | Nhãn `mixed` cho biết khách có nhiều mức giá cùng đứng đầu. `price_level = 1,5` vẫn cho biết mức trung bình nằm giữa thấp và vừa. |

M1 ghi mức cải thiện 0,7–0,8 điểm phần trăm so với chọn theo chữ cái, 0,4–1,2 điểm so với chọn theo lần mua gần nhất, và 0,3–0,7 điểm so với luôn chọn online khi hòa kênh. Cần đối chiếu phép thử gốc để xác nhận cách chấm.

### 4. Khoảng thời gian dùng để tính hồ sơ

| Cột | Dùng lịch sử nào? | Lý do và tác dụng |
| --- | --- | --- |
| Sở thích sản phẩm, mức giá và kênh mua | Toàn bộ lịch sử đến hết ngày chốt. | Giữ thông tin về thói quen dài hạn, kể cả với khách lâu rồi chưa mua. Trong phép thử của Huy, chỉ dùng 90–365 ngày gần nhất cho tỷ lệ gợi ý trúng thấp hơn 0,2–0,9 điểm phần trăm. |
| Số ngày mua | Dùng 365 ngày làm cột chính. Giữ 180 ngày và toàn bộ lịch sử để so sánh. | Tách khách còn mua gần đây khỏi khách có cùng tổng số ngày mua nhưng đã lâu không mua. So với 180 ngày, dùng 365 ngày chọn thêm 8–14 khách mua trong 28 ngày tới trên mỗi 1.000 khách được chọn, ở cả bốn ngày chốt. |

### 5. Cách ghi số 0 và giá trị chưa biết

Ví dụ, khách chỉ mua ở cửa hàng có `online_share = 0`. Khách chưa từng mua có `online_share = NULL` vì chưa có ngày mua nào để tính tỷ lệ. Số khách trong bảng tính tại ngày chốt 28/7/2020.

| Khách | Số khách | Ghi thế nào | Đọc hồ sơ thế nào? |
|---|---|---| --- |
| Chưa mua lần nào | 52.577 | `is_cold_start = true`, các cột đếm bằng 0, các cột khác để trống. Riêng `age` có thì vẫn ghi | Đã có mã khách, sở thích mua hàng chưa quan sát được. |
| Từng mua, nhưng không mua trong 365 ngày cuối | 336.100 | `is_cold_start = false`, `purchase_days_365d = 0`. Sở thích và ngày mua cuối vẫn ghi | Khách có lịch sử mua, nhưng không hoạt động trong năm gần nhất. |
| Mới có 1 hoặc 2 ngày mua | 617.078 | Để trống `median_gap_days` vì chưa có hai khoảng cách giữa các ngày mua. Ví dụ, mua ngày 1 và ngày 5 chỉ có một khoảng là 4 ngày. Ghi rõ cửa sổ dùng để đếm ba ngày mua trong từ điển cột. Các cột khác vẫn ghi | Có thể biết khách đã mua ngày nào, còn nhịp mua cần thêm dữ liệu. |
| Chỉ mua món có nhóm hàng ghi `Unknown` | 2.899 | Để trống cột nhóm hàng. `purchase_count` vẫn lớn hơn 0 | Khách có mua hàng, nhưng nhóm hàng của các món đã mua chưa xác định được. |
| Chỉ mua ở cửa hàng | 247.584 | `online_share = 0`, không để trống | Khách đã mua và toàn bộ ngày mua quan sát được đều ở cửa hàng. |

Khách mới có 1 đến 4 lượt (452.309 khách) vẫn có hồ sơ. Ví dụ, tỷ trọng màu đen 100% có thể đến từ 1 lượt hoặc 20 lượt. Dùng `purchase_count` để biết mỗi hồ sơ dựa trên bao nhiêu lượt.

### 6. Khóa ghép bảng và cách bàn giao dữ liệu

| Việc | Quy ước | Lý do và tác dụng |
| --- | --- | --- |
| Cột có ở cả ba bảng | Chỉ `customer_id` và `cutoff_date` | Ghép đúng ba phần của cùng một khách tại cùng ngày chốt. Ví dụ, hồ sơ 28/7 và 25/8 là hai bản khác nhau. |
| Cột nhiều người cần | Chỉ một người tạo. Huy: `is_cold_start`, `items_purchased`, `purchase_count`. Duy: `purchase_days_all`. Phát: `store_days`, `online_days`, `age` | Mỗi cột có một nguồn duy nhất để ghép bảng và đối chiếu nếu số liệu lệch. |
| Gửi file | Mỗi bảng một file Parquet, để trong `data/`, gửi qua thư mục riêng của nhóm. Không đưa lên Git | Dùng Parquet để Phát đọc và ghép ba bảng bằng Spark. Lưu trong thư mục riêng của nhóm để giữ dữ liệu khách ngoài repo công khai. |

**Đã tham khảo:** lời giải của 18 đội trong 25 hạng đầu [cuộc thi H&M trên Kaggle](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/leaderboard). Chỗ nào họ làm khác thì nhóm thử lại trên dữ liệu của mình, không chép theo. Bài nên đọc: [hạng 1](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/writeups/senkin13-30crmnsia-1st-place-solution) về nhiều khoảng thời gian, [hạng 5](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/writeups/hao-5th-place-solution) về lỗi nhìn trước tương lai, [hạng 6](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/writeups/hard2rec-6th-place-solution) về giá giảm, [hạng 17](https://www.kaggle.com/competitions/h-and-m-personalized-fashion-recommendations/writeups/apolo-17th-place-solution) về tỷ trọng.

## Năm phép kiểm tra cho mỗi bảng

Ba phép đầu kiểm tra hồ sơ đúng khách, đúng dữ liệu và đúng ngày chốt. Hai phép sau cho biết hồ sơ thay đổi thế nào giữa các kỳ và khách khác nhau ra sao ở từng cột.

1. **Đủ dòng:** 1.371.980 dòng, mỗi khách đúng một dòng.
2. **Khách chưa có lịch sử:** 52.577 dòng, cột đếm bằng 0, cột sở thích đều trống.
3. **Không nhìn trước tương lai:** không có ngày nào sau 28/7/2020 lọt vào phép tính, kể cả khi tính giá cao nhất hay hàng bán chạy.
4. **Có ổn định không:** dựng hồ sơ riêng cho hai kỳ rồi so với nhau.
5. **Có phân biệt được khách không:** khách này có khác khách kia ở cột đó không?

**Cách làm phép 4, cả ba người dùng chung:**

- **Hai kỳ** — 20/9/2018–28/7/2019 và 20/9/2019–28/7/2020. Hai kỳ bao phủ cùng các tháng để giảm ảnh hưởng của mùa.
- **Khách được xét** — Mỗi kỳ cần ít nhất 5 lượt mua cho món và giá, hoặc 3 ngày mua cho kênh và thời điểm. Ghi số khách đủ điều kiện ở cả hai kỳ. Trong nhóm mua kỳ đầu, 38% không mua kỳ sau.
- **Cách đo** — Với nhãn, tính tỷ lệ khách giữ nguyên. Với số, tính mức chênh lệch tuyệt đối trung bình.
- **Mốc so sánh** — Với nhãn, thử dùng nhãn phổ biến nhất kỳ đầu cho mọi khách. Với mọi cột, so thêm hai nhóm ngày mua xen kẽ (1, 3, 5 và 2, 4, 6). Ví dụ, nhãn kênh lệch 20,9% giữa hai kỳ và 16,5% giữa hai nhóm cùng kỳ.
- **Ba cột theo dõi riêng** — `purchase_days_365d`, `purchase_days_180d` và `days_since_last` thay đổi theo ngày chốt nên bỏ qua phép kiểm tra này.

**Cách làm phép 5:** ghi phần trăm khách có giá trị, rồi:

- Cột chữ: giá trị hay gặp nhất chiếm bao nhiêu phần trăm khách.
- Cột số: sắp giá trị từ thấp đến cao rồi báo cáo các mốc 10%, 50% và 90%. Mốc 50% là trung vị. Cột tỷ lệ thì thêm phần trăm khách ở đúng 0 và đúng 1. Ví dụ 65% khách chỉ mua một kênh, nên `online_share` của họ là 0 hoặc 1.

Không đặt ngưỡng để tự động loại cột. Mỗi cột ghi giữ hay bỏ, kèm một câu lý do. Ví dụ khoảng 80% khách có màu đứng đầu là Black, nhưng ở M1 bỏ tỷ trọng màu thì tỷ lệ gợi ý sản phẩm trúng giảm 0,2–0,3 điểm phần trăm, nên màu đáng giữ.

## Xong M2 khi

- [ ] Một bảng hồ sơ, 1 dòng mỗi khách, dựng lại được bằng code trong repo
- [ ] `docs/data_dictionary.md`: ít nhất 5 thuộc tính, cột nào cũng có tên, định nghĩa, cấp khách hàng, lấy từ bảng và cột nào. Cột đã thử rồi bỏ cũng ghi lại, kèm số
- [ ] Trả lời được ba câu của đề bài, câu nào cũng có số: khách chưa mua thì hồ sơ là gì, hồ sơ đổi bao nhiêu giữa hai giai đoạn, cột nào thật sự phân biệt khách

**Để sang M3 và M4:** đối chiếu dự đoán sản phẩm, kênh và thời điểm với giao dịch thực tế, và làm lại bằng PySpark hai phép thử NBT của M1. M3 nên thử thêm hai cách các đội Kaggle hay dùng: gợi ý lại món khách đã mua, và đếm ngày mua sao cho ngày càng xa càng nhẹ.
