# Kế hoạch ngày 22/12, chuẩn bị báo cáo 23/12

**Mục tiêu:** làm xong những việc mentor yêu cầu, và ai trong nhóm cũng giải thích được cả bài. Xong đến đâu báo cáo đến đó.

## Bắt đầu từ đâu

1. Đọc trang này (2 phút).
2. Mở file của mình: [huy.md](huy.md), [trdphat.md](trdphat.md) hoặc [duy.md](duy.md).
3. Làm từng checkpoint theo thứ tự. **Chưa xong checkpoint này thì chưa sang checkpoint sau.**

Lệnh cài đặt, 6 phép kiểm tra và cách dựng Spark nằm ở [chung.md](chung.md).

## Các checkpoint

| Checkpoint | Hạn | Cả nhóm phải có |
|---|---|---|
| CP1. Local DB | 14:15 | Ba người nạp đủ dữ liệu, 6 phép kiểm tra ra cùng số |
| CP2. Cụm Spark | 15:00 | Ai cũng chạy được một câu SQL trên Spark, trdphat hướng dẫn |
| CP3. EDA riêng | 16:45 | Mỗi người có notebook với 2 điểm lạ, đi đủ 5 bước |
| CP4. Review chéo | 17:30 | Mỗi pull request có ít nhất 3 câu hỏi và đã được trả lời |
| CP5. Gộp bài | 18:45 | Một báo cáo `docs/eda_report.md` và một bộ slide |
| CP6. Tổng duyệt | 21:00 | 19:30 trdphat giảng Spark 30 phút, rồi tập hai lượt; lượt hai đổi người nói |

Giờ là đề xuất, nhóm dời được. Trễ quá 20 phút thì báo nhóm, đừng im lặng làm tiếp.

## Ai làm gì

| Người | Bảng phải soi (CP3) | Review bài của (CP4) | Việc chung |
|---|---|---|---|
| Huy | customers | trdphat | Chủ trì, làm slide |
| trdphat | articles và cột price | Duy | Hướng dẫn Spark, đóng vai mentor |
| Duy | transactions | Huy | Gộp báo cáo, gom câu hỏi khó |

## Báo tiến độ

Xong checkpoint nào thì nhắn vào nhóm một dòng, kèm bằng chứng:

> CP1 xong. Giao dịch 31.788.324. Trung bình / trung vị / lớn nhất: ... / ... / ...

Kẹt quá 15 phút thì nhắn: **đang ở CP mấy, đã thử gì, lỗi gì** (dán nguyên văn lỗi).

Mỗi người chỉ sửa file kế hoạch của mình, để khỏi đụng nhau khi gộp code.

## Dùng với AI agent

Mở agent trong thư mục repo rồi dán, thay `<tên>` bằng tên file của mình:

```text
Đọc ke-hoach/2026-12-22/README.md, ke-hoach/2026-12-22/chung.md và ke-hoach/2026-12-22/<tên>.md. Tôi là <tên>.
Cho tôi biết checkpoint đầu tiên chưa xong và việc phải làm ngay. Chỉ làm từng checkpoint một.
Trước mỗi câu SQL, hỏi tôi đoán kết quả. Sau đó giải thích câu SQL và hỏi lại xem tôi đã hiểu chưa.
Không mở ke-hoach/2026-12-22/so-doi-chieu.md cho đến khi tôi tự tính xong.
Điều gì chưa chứng minh được thì nói rõ là chưa.
```

## Để sau, chưa làm hôm nay

- Đọc sâu hơn về Spark: thứ Năm 24/12.
- Câu hỏi về NBP, NBC, NBT và so sánh các hướng tiếp cận: hoàn thành trước hết thứ Sáu 25/12.
