# Huy: khách hàng (bảng customers)

**Phải trả lời được với mentor:** dữ liệu khách hàng có chỗ nào không tin được, và nhóm xử lý ra sao?

Xong việc nào đánh dấu `[x]` việc đó. Cách làm chi tiết ở [chung.md](chung.md).

## CP1. Local DB (14:15)

- [ ] Nạp đủ 31.788.324 giao dịch
- [ ] Viết SQL cho 6 phép kiểm tra trong `notebooks/eda_huy.ipynb`
- [ ] Gửi số vào nhóm, khớp với hai người kia

## CP2. Cụm Spark (15:00)

- [ ] Chạy được một câu SQL trên Spark, ra cùng số với DuckDB
- [ ] Nói được master, worker và executor khác nhau thế nào

## CP3. Soi bảng customers (16:45)

Chọn **2 trong 3** điểm, mỗi điểm đi đủ 5 bước:

- [ ] **FN và Active trống khoảng 2/3.** Mất dữ liệu, hay ô trống có nghĩa riêng? Gợi ý: đối chiếu với `fashion_news_frequency`.
- [ ] **Một mã bưu chính đông bất thường.** Mã đông nhất gấp bao nhiêu lần mã thứ hai? Khách ở đó mua khác người khác thế nào?
- [ ] **Người mua nhiều nhất.** Mua bao nhiêu món, trong bao nhiêu ngày? Có giống khách thật không?

**Xong khi:** notebook chạy từ đầu đến cuối không lỗi, và bạn giải thích được 2 điểm lạ mà không nhìn màn hình.

## CP4. Review (17:30)

- [ ] Mở pull request cho bài của mình
- [ ] Review bài của **trdphat**, hỏi ít nhất 3 câu
- [ ] Trả lời câu hỏi của **Duy** về bài mình

## CP5. Gộp bài (18:45)

- [ ] Gửi Duy 2 điểm lạ để đưa vào báo cáo
- [ ] Làm slide:

| Slide | Người nói | Phút |
|---|---|---|
| 1. Bài toán và cách nhóm làm việc | Huy | 1 |
| 2. Local DB và cụm Spark | trdphat | 2 |
| 3. Khách hàng | Huy | 2 |
| 4. Sản phẩm và giá | trdphat | 1 |
| 5. Giao dịch | Duy | 2 |
| 6. Dữ liệu sau khi làm sạch | Duy | 1 |
| 7. Đang dở, bước sau, câu xin ý kiến mentor | Huy | 1 |

## CP6. Tổng duyệt (21:00)

- [ ] Lượt 1: nói slide 1, 3, 7
- [ ] Lượt 2: nói phần của trdphat
