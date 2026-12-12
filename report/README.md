# Báo cáo nộp bài

## Người nộp

- Họ tên và MSSV (hoặc tên nhóm): Thân Đức Trung — 2A202603449
- Lớp (L3A / L3B): L3A
- Domain đã chọn: Thủ tục cấp hộ chiếu phổ thông ở trong nước (nguồn: thủ tục hành chính của
  Bộ Công an đăng trên Báo Điện tử Chính phủ 14/7/2026 và Cổng thông tin Công an tỉnh An Giang;
  Luật Xuất cảnh, nhập cảnh 49/2019/QH14)

## Video demo

Dài 1–2 phút, có đủ: một câu trả lời đúng, một câu ngoài phạm vi bị từ chối, một lần ngắt lời bot.
Đặt quyền *Bất kỳ ai có đường liên kết đều xem được*.

Link video: https://drive.google.com/file/d/1QXn3FcS3aOP8_9JsBwmNxrFBuadIwJX9/view?usp=sharing

## Khai báo sử dụng AI

| Công cụ | Dùng cho phần nào |
| --- | --- |
| Claude Code (Claude Opus 5.5) | Đọc source và lập `PLAN.md`; tra cứu nguồn chính thức và soạn `knowledge/faq.md`; viết `eval/questions.json` và chỉnh heading để đạt retrieval ≥ 80%; viết code + test bài nâng cao C (`latency.py`, lệnh `voice-agent latency`); định dạng `ARCHITECTURE.md`, `docs/EVALUATION.md` từ log và transcript do tôi chạy thật |
| (tự làm) | Chạy agent bằng giọng nói, đo latency, thu transcript, quay video demo, kiểm tra lại nội dung KB với nguồn |

Mọi số liệu latency, transcript và kết quả đánh giá bằng giọng nói được đo từ lần chạy thật trên
máy của tôi, không do AI tạo ra.
