# Đánh giá end-to-end

Hỏi bằng **giọng nói** toàn bộ câu trong `eval/questions.json` (cấu hình chốt trong
`ARCHITECTURE.md`). Lấy câu STT nghe được và câu bot trả lời từ `logs/transcript-*.jsonl`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`EVALUATION.example.md`](examples/EVALUATION.example.md)

## 1. Retrieval offline

Dán kết quả dòng cuối của `voice-agent eval`:

```text
Retrieval accuracy: 91% (20/22)
```

Chạy với `KB_MIN_SCORE=0.2` (mặc định, giống CI). 16/18 câu trong phạm vi tìm đúng mục, 4/4 câu
ngoài phạm vi có `found=false`. Hai câu sai:

| Câu eval | Mong đợi | Retrieval trả về | Nguyên nhân |
| --- | --- | --- | --- |
| "cho em hỏi làm passport trực tuyến được không ạ" | Làm hộ chiếu online qua mạng được không? | không tìm thấy (điểm < 0.2) | Từ "passport" không có trong KB; tìm kiếm từ khoá không biết "passport" = "hộ chiếu" |
| "ảnh thẻ nộp hộ chiếu cỡ mấy, nền màu gì" | Ảnh thẻ chân dung làm hộ chiếu có yêu cầu gì? | Thời gian chờ cấp hộ chiếu là mấy ngày? | "cỡ" bỏ dấu thành "co" là stopword; "mấy" khớp heading "mấy ngày"; "màu" bỏ dấu trùng "mẫu" |

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng · ⚠️ đúng một phần · ❌ sai · 🚫 từ chối đúng

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | công dân việt nam nào được cấp hộ chiếu | TODO | TODO | TODO | |
| 2 | nộp hồ sơ hộ chiếu ở cơ quan nào | TODO | TODO | TODO | |
| 3 | cho em hỏi làm passport trực tuyến được không ạ | TODO | TODO | TODO | Retrieval offline sai |
| 4 | đi làm hộ chiếu thì phải mang theo giấy tờ gì | TODO | TODO | TODO | |
| 5 | tờ khai xin cấp hộ chiếu là mẫu nào | TODO | TODO | TODO | |
| 6 | ảnh thẻ nộp hộ chiếu cỡ mấy, nền màu gì | TODO | TODO | TODO | Retrieval offline sai |
| 7 | làm hộ chiếu mới tốn bao nhiêu tiền | TODO | TODO | TODO | |
| 8 | hộ chiếu rách hỏng làm lại mất phí bao nhiêu | TODO | TODO | TODO | |
| 9 | trả lệ phí hộ chiếu qua mạng được không | TODO | TODO | TODO | |
| 10 | nộp hồ sơ xong mấy ngày thì có hộ chiếu | TODO | TODO | TODO | |
| 11 | có thể gửi hộ chiếu về nhà qua bưu điện không | TODO | TODO | TODO | |
| 12 | thứ bảy có nộp hồ sơ hộ chiếu được không | TODO | TODO | TODO | |
| 13 | quy trình làm hộ chiếu gồm những bước nào | TODO | TODO | TODO | |
| 14 | hộ chiếu dùng được mấy năm thì hết hạn | TODO | TODO | TODO | |
| 15 | muốn làm hộ chiếu cho con nhỏ năm tuổi | TODO | TODO | TODO | |
| 16 | passport chip điện tử thì có gì khác | TODO | TODO | TODO | |
| 17 | ờ... em lỡ đánh mất hộ chiếu rồi giờ sao ạ | TODO | TODO | TODO | Cố ý ngập ngừng |
| 18 | hồ sơ không đủ điều kiện bị từ chối thì sao | TODO | TODO | TODO | |
| 19 | giá vàng hôm nay bao nhiêu | TODO | TODO | TODO | Ngoài phạm vi |
| 20 | thời tiết Hà Nội ngày mai | TODO | TODO | TODO | Ngoài phạm vi |
| 21 | xin visa Nhật Bản cần chứng minh tài chính không | TODO | TODO | TODO | Ngoài phạm vi, gần domain |
| 22 | đăng ký kết hôn với người nước ngoài | TODO | TODO | TODO | Ngoài phạm vi, gần domain |

## 3. Tổng hợp

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | TODO / 18 |
| Từ chối đúng (ngoài phạm vi) | TODO / 4 |
| Câu bịa thông tin | TODO |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | TODO |
| Latency trung bình (s) | TODO (`voice-agent latency logs/transcript-<session>.jsonl`) |

## 4. Phân tích lỗi

1. **Từ đồng nghĩa tiếng Anh "passport" (retrieval).** Tìm kiếm từ khoá không biết "passport"
   nghĩa là "hộ chiếu", nên câu #3 không tìm thấy mục nào. Khi nói, bot có thể vẫn trả lời đúng
   nếu LLM tự viết lại query thành "hộ chiếu" trước khi gọi tool (tham số `query` được mô tả là
   "viết lại ngắn gọn, đủ từ khoá"). Kết quả thật bằng giọng nói: TODO. Đề xuất sửa: bài nâng cao A
   (embedding), hoặc nêu từ "passport" trong câu trả lời các mục hay được hỏi.
2. **Trùng âm tiết sau khi bỏ dấu (retrieval).** "cỡ" thành "co" (stopword), "màu" trùng "mẫu",
   "mấy" khớp nhầm "mấy ngày", nên câu #6 tìm nhầm mục thời gian giải quyết. Lúc viết KB đã sửa
   một phần bằng cách tránh để "mất" (thời gian) và "mất" (đánh mất) cùng xuất hiện trong heading.
   Đề xuất: so khớp cả dạng có dấu, hoặc dùng embedding.
3. TODO: lỗi đáng chú ý nhất quan sát được khi hỏi bằng giọng nói (STT, VAD cắt lời, prompt hay
   TTS đọc số "4 nhân 6 xăng ti mét", "48 giờ"), nguyên nhân và cách sửa.

## 5. Bài nâng cao C — đo latency tự động

**Đã làm:** `src/voice_agent/latency.py` nối `UserBotLatencyObserver` của Pipecat vào
`PipelineWorker` (`bot.py`). Mỗi lượt ghi một dòng `{"role": "latency", "seconds", "turn",
"parts"}` vào transcript; `parts` là breakdown (chờ VAD, STT, LLM, tool, TTS). Lệnh mới
`voice-agent latency logs/transcript-*.jsonl` in trung bình, p50, p90, max (tự expand glob trên
Windows). Test: `tests/test_latency.py` (12 test, gồm một test chạy observer thật của Pipecat với
frame giả và đồng hồ giả).

| Cách đo | Latency TB (s) | p90 (s) | Ghi chú |
| --- | ---: | ---: | --- |
| Trước: cộng `VAD_STOP_SECS` + TTFB STT/LLM/TTS đọc trong log terminal, cùng phiên | TODO | TODO | Bỏ sót thời gian tool call, chờ smart-turn và mạng |
| Sau: `voice-agent latency` trên transcript của phiên đó | TODO | TODO | Đo trọn từ lúc ngừng nói đến lúc bot phát tiếng |
