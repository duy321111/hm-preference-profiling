# trdphat: sản phẩm và giá (bảng articles, cột price), dẫn phần Spark

**Phải trả lời được với mentor:** cột giá và thông tin sản phẩm có tin được không? Khi nào DuckDB không đủ và phải dùng Spark?

Xong việc nào đánh dấu `[x]` việc đó. Cách làm chi tiết ở [chung.md](chung.md).

## CP1. Local DB (14:15)

- [ ] Nạp đủ 31.788.324 giao dịch
- [ ] Viết SQL cho 6 phép kiểm tra trong `notebooks/eda_trdphat.ipynb`
- [ ] Gửi số vào nhóm, khớp với hai người kia

## CP2. Cụm Spark, bạn hướng dẫn (15:00)

- [ ] Dựng cụm trên máy mình trước, để biết chỗ dễ lỗi
- [ ] Giúp Huy và Duy dựng được trên máy họ
- [ ] Ghi lại lỗi đã gặp và cách sửa, dùng cho slide 2

## CP3. Soi bảng articles và cột price (16:45)

Mình chọn 2 câu về giá để trình bày. Phần `Unknown` có làm thêm trong [notebook](../../notebooks/eda_trdphat.ipynb).

- [x] **Giá cao nhất chỉ 0,591525.** Thử nhân 590 thì 77,83% lượt mua có giá đuôi 99 như 9,99 hay 19,99. Vẫn chưa biết đơn vị tiền nên giữ nguyên `price`.
- [x] **Cùng một món, nhiều giá.** 42,58% lượt mua có giá thấp hơn trên 10% so với giá cao nhất của cùng mã trong cả 2 năm. Chưa biết giá niêm yết lúc mua nên chưa thể gọi là giảm giá.
- [x] **Nhóm `Unknown`.** Chiếm 1,23% lượt mua. Đầm và quần dài bán nhiều nhất trong nhóm này. Dựa vào `product_code` thì chỉ đoán được nhóm cho 58 trong 3.873 mã.
- [x] Chạy lại notebook với Parquet và DuckDB của CP1, hai bên ra cùng số.
- [ ] Tập giải thích 2 câu về giá mà không nhìn màn hình.

## CP4. Review (17:30)

- [ ] Mở pull request cho bài của mình
- [ ] Review bài của **Duy**, hỏi ít nhất 3 câu
- [ ] Trả lời câu hỏi của **Huy** về bài mình

## CP5. Gộp bài (18:45)

- [ ] Gửi Duy 2 điểm lạ để đưa vào báo cáo
- [ ] Gửi Huy nội dung slide 2 (local DB và Spark) và slide 4 (sản phẩm và giá)

## CP6. Giảng Spark và tổng duyệt (21:00)

- [ ] 19:30 giảng 30 phút: SparkSession, driver, executor, partition, shuffle. Mở http://127.0.0.1:8080 để chỉ
- [ ] Lượt 1: nói slide 2 và 4; khi người khác nói thì đóng vai mentor, hỏi "vì sao"
- [ ] Lượt 2: nói phần của Duy
