# Duy: giao dịch (bảng transactions), gộp báo cáo

**Phải trả lời được với mentor:** gần 3 triệu dòng giống hệt nhau là lỗi hay là thật, và nhóm xử lý ra sao?

Xong việc nào đánh dấu `[x]` việc đó. Cách làm chi tiết ở [chung.md](chung.md).

## CP1. Local DB (14:15)

- [x] Viết script nạp dữ liệu `src/ingest_duckdb.py`
- [x] Nạp đủ 31.788.324 giao dịch bằng bản mới nhất
- [x] Viết SQL cho 6 phép kiểm tra trong `notebooks/eda_duy.ipynb`
- [x] Gửi số vào nhóm, khớp với hai người kia
- [x] Sửa `pyproject.toml`: thêm `duckdb`, bỏ ký tự BOM ở đầu file. Mở pull request để Huy review

## CP2. Cụm Spark (15:00)

- [x] Chạy được một câu SQL trên Spark, ra cùng số với DuckDB
- [x] Nói được master, worker và executor khác nhau thế nào

Cụm local ghi nhận 2 worker ALIVE. Cả Spark và DuckDB đều đếm được 9.408.462 dòng cửa hàng (kênh 1) và 22.379.862 dòng online (kênh 2), tổng 31.788.324 dòng.

## CP3. Soi bảng transactions (16:45)

Chọn **2 trong 3** điểm, trong đó phải có điểm đầu tiên. Mỗi điểm đi đủ 5 bước:

- [x] **Dòng giống hệt nhau cả 5 cột.** Nhập trùng, hay khách mua nhiều cái? Gợi ý: so online với cửa hàng, so món có cỡ (Trousers) với món không có cỡ (Bag).
- [x] **Ngày bán nhiều nhất.** Là ngày nào, hơn hôm trước bao nhiêu? Giá hôm đó có thấp hơn bình thường không?
- [ ] **Những ngày cửa hàng không bán gì.** Phương án thứ ba, không chọn cho notebook CP3.

**Xong khi:** notebook chạy từ đầu đến cuối không lỗi, và bạn giải thích được 2 điểm lạ mà không nhìn màn hình.

## CP4. Review (17:30)

- [ ] Mở pull request cho bài của mình
- [ ] Review bài của **Huy**, hỏi ít nhất 3 câu
- [ ] Trả lời câu hỏi của **trdphat** về bài mình

## CP5. Gộp bài (18:45)

- [ ] Gộp thành `docs/eda_report.md`: 6 phép kiểm tra chung, 6 điểm lạ (mỗi người 2), bảng "đã làm sạch gì, bao nhiêu dòng, vì sao"
- [ ] Gửi Huy nội dung slide 5 (giao dịch) và slide 6 (dữ liệu sau khi làm sạch)
- [ ] Gom các câu hỏi khó gặp lúc review để dùng khi tổng duyệt

## CP6. Tổng duyệt (21:00)

- [ ] Lượt 1: nói slide 5 và 6
- [ ] Lượt 2: nói phần của Huy
