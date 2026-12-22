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

Chọn **2 trong 3** điểm, mỗi điểm đi đủ 5 bước:

- [ ] **Giá cao nhất chưa tới 1.** Đơn vị là gì? Gợi ý: thử nhân với 590 rồi xem phần lẻ.
- [ ] **Nhóm hàng `Unknown`.** Bên trong là món gì, chiếm bao nhiêu phần trăm lượt mua? Đoán lại nhóm được không?
- [ ] **Một món có nhiều mức giá.** Bao nhiêu phần trăm lượt mua có giá thấp hơn mức cao nhất của món đó trên 10%? Có phải giảm giá không?

**Xong khi:** notebook chạy từ đầu đến cuối không lỗi, và bạn giải thích được 2 điểm lạ mà không nhìn màn hình.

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
