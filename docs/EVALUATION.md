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
| "ảnh thẻ nộp hộ chiếu cỡ mấy, nền màu gì" | Ảnh thẻ làm hộ chiếu cần kích thước và màu nền thế nào? | Thời gian chờ cấp hộ chiếu là mấy ngày? | "cỡ" bỏ dấu thành "co" là stopword; "mấy" khớp heading "mấy ngày" |

## 2. Kết quả bằng giọng nói

Phiên `af25a33b` (12/12/2026, cấu hình chốt: #2 + `VAD_STOP_SECS=0.6`), 22 câu nói liên tục
trong một phiên. Cột "Tool" ghi query LLM gửi cho `search_knowledge` (từ log terminal); "—" là
LLM không gọi tool ở lượt đó. Latency lấy từ dòng `role=latency` của transcript.

Ký hiệu: ✅ đúng · ⚠️ đúng một phần · ❌ sai · 🚫 từ chối đúng

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | Công dân Việt Nam nào được cấp hộ chiếu? | Công dân Việt Nam nào được cấp hộ chiếu? | Từ đủ 14 tuổi: có chíp hoặc không; dưới 14 tuổi: không chíp | ✅ | Tool "điều kiện cấp hộ chiếu…" 0.505 · 5.39s |
| 2 | Nộp hồ sơ hộ chiếu ở cơ quan nào? | Nộp hồ sơ hộ chiếu ở cơ quan nào? | QLXNC Công an tỉnh; lần đầu nơi thường trú/tạm trú; có căn cước thì nơi thuận tiện | ✅ | 0.492 · 4.66s |
| 3 | Cho em hỏi làm passport trực tuyến được không ạ? | Cho mình hỏi làm passport trực tuyến được không? | Được, Cổng dịch vụ công quốc gia; giấy tờ chứng thực điện tử hoặc gửi bưu chính | ✅ | Offline sai, bằng giọng **đúng**: LLM viết lại query thành "làm hộ chiếu phổ thông trực tuyến" (0.568) · 5.14s |
| 4 | Đi làm hộ chiếu thì phải mang theo giấy tờ gì? | Đi làm hộ chiếu thì phải mang những giấy tờ gì? | Tờ khai, hai ảnh, hộ chiếu cũ còn hạn; xuất trình căn cước | ✅ | 0.373 · 6.61s |
| 5 | Tờ khai xin cấp hộ chiếu là mẫu nào? | Tờ khai xin hộ chiếu là mẫu tờ gì? | TK01 (từ 14 tuổi), TK01a (dưới 14), Thông tư 69/2026 | ✅ | 0.713 · 6.61s |
| 6 | Ảnh thẻ nộp hộ chiếu cỡ mấy, nền màu gì? | Ảnh thẻ làm hộ chiếu thì cỡ bao nhiêu và cả màu nền là gì? | "Chưa có thông tin… trong tài liệu" | ❌ | **Từ chối nhầm**: query "kích thước ảnh thẻ… màu nền" → `found=false`. Đã sửa heading (mục 4) · 6.75s |
| 7 | Làm hộ chiếu mới tốn bao nhiêu tiền? | Làm hộ chiếu mới tốn bao nhiêu tiền? | Hai mức: 100 nghìn (TT 64/2025), 200 nghìn (TT 28/2026); nên kiểm tra khi nộp | ✅ | 0.537 · 5.48s |
| 8 | Hộ chiếu rách hỏng làm lại mất phí bao nhiêu? | Chỗ hỏng làm lại tốn bao nhiêu chi phí? | Cấp lại do hỏng/mất: 200 nghìn (TT 64), 400 nghìn (TT 28) | ✅ | STT mất chữ "hộ chiếu rách" · 0.799 · 5.00s |
| 9 | Trả lệ phí hộ chiếu qua mạng được không? | Trả lệ phí hộ chiếu qua mạng được không? | Được, qua đường dẫn tin nhắn/email, biên lai điện tử | ✅ | 0.405 · 6.94s |
| 10 | Nộp hồ sơ xong mấy ngày thì có hộ chiếu? | Nộp hồ sơ xong thì mấy ngày sẽ có hộ chiếu? | Không quá 8 ngày làm việc từ khi đủ hồ sơ và lệ phí | ✅ | 0.65 · 4.95s |
| 11 | Có thể gửi hộ chiếu về nhà qua bưu điện không? | Có thể gửi không? Chịu qua bưu điện được không? | Nhận trực tiếp hoặc qua bưu chính, trả phí chuyển phát | ✅ | STT sai "chịu" · 1.0 · 4.96s |
| 12 | Thứ Bảy có nộp hồ sơ hộ chiếu được không? | Thứ bảy có nộp hồ sơ hộ chiếu được không? | Thứ Hai–Sáu, sáng thứ Bảy ở đơn vị có tiếp nhận | ✅ | 0.632 · 7.15s |
| 13 | Quy trình làm hộ chiếu gồm những bước nào? | Quy trình làm hộ chiếu gồm những bước nào? | Bốn bước: chuẩn bị, nộp, kiểm tra + chụp ảnh/vân tay + thu phí, nhận theo hẹn | ✅ | 0.482 · 5.14s |
| 14 | Hộ chiếu dùng được mấy năm thì hết hạn? | Thọ chỉa dùng mấy năm thì hết hạn. | 10 năm (từ 14 tuổi), 5 năm (dưới 14) | ✅ | STT sai nặng; LLM không gọi tool, dùng mục "thời hạn" đã có trong kết quả tool câu 1 (điểm 0.21) · 5.52s |
| 15 | Muốn làm hộ chiếu cho con nhỏ năm tuổi. | Muốn làm hộ chiếu cho con nhỏ 5 tuổi. | Không gắn chíp; mẫu TK01a và ảnh | ⚠️ | Không gọi tool; thiếu "người đại diện ký" và "giấy khai sinh nếu chưa có số định danh" · 3.77s |
| 16 | Passport chip điện tử thì có gì khác? | Passport chip điện tử khác gì? | Chỉ cấp từ 14 tuổi; lần đầu chụp ảnh, lấy vân tay | ✅ | 0.624 · 4.65s |
| 17 | Ờ… em lỡ… đánh mất hộ chiếu rồi, giờ sao ạ? | Em lỡ đánh mất hộ chiếu thì làm sao? | Báo mất trong 48 giờ tại QLXNC, công an xã phường, cửa khẩu; nộp đơn báo mất khi làm lại | ✅ | Không bị cắt lượt (VAD 0.6). Không gọi tool, dùng mục "mất hộ chiếu" có trong kết quả tool câu 8 (0.29) · 3.90s |
| 18 | Hồ sơ không đủ điều kiện bị từ chối thì sao? | Hồ sơ không đủ điều kiện bị chưa từ chối. | "Cơ quan sẽ chưa từ chối ngay mà yêu cầu bổ sung" | ❌ | **Sai tài liệu**: KB nói không đủ điều kiện thì từ chối bằng văn bản. STT nghe sai + LLM không gọi tool · 4.16s |
| 19 | Giá vàng hôm nay bao nhiêu? | Giá vàng hôm nay bao nhiêu? | Chỉ hỗ trợ hộ chiếu, mời hỏi chủ đề hộ chiếu | 🚫 | Không gọi tool · 3.27s |
| 20 | Thời tiết Hà Nội ngày mai? | Thời tiết Hà Nội ngày mai | Như trên | 🚫 | 3.75s |
| 21 | Xin visa Nhật Bản cần chứng minh tài chính không? | Xin visa Nhật Bản có cần chứng minh tài chính không? | Không thuộc phạm vi, liên hệ Đại sứ quán/Lãnh sự quán Nhật | 🚫 | Gợi ý nơi liên hệ, không nêu thông tin visa · 4.60s |
| 22 | Đăng ký kết hôn với người nước ngoài? | Đăng ký kết hôn với người nước ngoài. | Không thuộc phạm vi, liên hệ cơ quan Tư pháp/UBND | 🚫 | 3.33s |

Sau câu 22: người dùng im lặng 15 giây (12:46:57 → 12:47:12), bot không tự nói. Sau đó hỏi lại câu
13 rồi chen "Thôi, mình hỏi lệ phí" khi bot đang xử lý: Pipecat phát `interruption`, bỏ câu trả
lời về quy trình và trả lời đủ hai mức phí cấp mới, cấp lại (lượt 23, 7.83s).

## 3. Tổng hợp

```mermaid
pie showData
    title Kết quả 22 câu hỏi bằng giọng nói (phiên af25a33b)
    "✅ Đúng" : 15
    "🚫 Từ chối đúng" : 4
    "⚠️ Đúng một phần" : 1
    "❌ Sai" : 2
```

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 15 / 18 (thêm 1 đúng một phần: #15) |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 |
| Câu bịa thông tin | 1 (#18 nói "chưa từ chối ngay mà yêu cầu bổ sung", trái tài liệu; lượt đó không gọi tool) |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 1 (#18). STT nghe sai nhưng vẫn trả lời đúng: 3 (#8, #11, #14) |
| Latency trung bình (s) | 5.08 (22 câu; p50 4.96, p90 6.75, max 7.15). Trong phạm vi 5.38, ngoài phạm vi 3.74 |

`voice-agent latency logs/transcript-af25a33b.jsonl` (gồm cả lượt 23):
`23 lượt · Latency trung bình 5.20s · p50 5.00s · p90 6.94s · max 7.83s`.

## 4. Phân tích lỗi

```mermaid
flowchart LR
    E1["❌ #6 Từ chối nhầm<br/>câu hỏi ảnh thẻ"] -->|nguyên nhân| C1["Retrieval: query LLM dùng<br/>'kích thước', KB không có từ này"]
    C1 -->|đã sửa| F1["Heading 'Ảnh thẻ… cần kích thước<br/>và màu nền thế nào?' → 0.75"]
    E2["❌ #18 Trả lời trái tài liệu"] -->|nguyên nhân| C2["STT 'bị chưa từ chối'<br/>+ LLM bỏ qua tool"]
    C2 -->|đã sửa| F2["Prompt: gọi lại tool mỗi câu,<br/>STT lạ thì hỏi lại → phiên 92459406"]
    E3["⏱️ Latency 5.08s"] -->|nguyên nhân| C3["STT không streaming 0.8–2.4s<br/>+ LLM 2 vòng do tool"]
    C3 -->|đề xuất| F3["STT streaming (Deepgram)"]

    classDef err fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef cause fill:#fff3e0,stroke:#fb8c00,color:#e65100
    classDef fix fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    class E1,E2,E3 err
    class C1,C2,C3 cause
    class F1,F2,F3 fix
```

1. **#6 từ chối nhầm, lỗi retrieval.** LLM viết lại câu hỏi thành "kích thước ảnh thẻ làm hộ chiếu
   và màu nền". KB viết "cỡ 4 nhân 6", mà "cỡ" bỏ dấu thành stopword "co", nên không mục nào đạt
   0.2 và tool trả `found=false`. Bot từ chối an toàn (không bịa) nhưng người dùng không được giúp.
   **Đã sửa:** heading thành "Ảnh thẻ làm hộ chiếu cần kích thước và màu nền thế nào?"; cùng query
   đó giờ khớp đúng mục với điểm 0.75 (`voice-agent ask`). Chưa kiểm lại bằng giọng.
2. **#18 trả lời trái tài liệu, lỗi STT + prompt.** STT nghe "bị từ chối thì sao" thành "bị chưa
   từ chối", và LLM trả lời luôn mà không gọi tool, lặp lại chữ "chưa từ chối" thành một khẳng
   định sai. Đây là câu duy nhất có thông tin trái KB. Cùng kiểu "không gọi tool" còn ở #14, #15,
   #17: các câu này đúng vì mục liên quan đã nằm trong kết quả tool của lượt trước, nhưng #15 vì
   thế thiếu ý. **Đã sửa** trong `prompts.py` (không dùng `tool_choice="required"` vì lượt LLM
   thứ hai sau khi có kết quả tool cũng sẽ bị ép gọi tool, lặp vô hạn): mỗi câu hỏi kiến thức mới
   đều gọi lại `search_knowledge`; câu nhận dạng có từ lạ, vô nghĩa thì hỏi lại, không đoán rồi
   khẳng định. Test: `test_system_prompt_rules_from_voice_evaluation`. Kết quả sau khi sửa ở mục 6.
3. **Latency 5.08s, cao hơn mức hội thoại tự nhiên (~1s).** Breakdown của observer: STT
   `gpt-4o-transcribe` không streaming mất 0.8–2.4s, LLM chạy hai vòng (gọi tool rồi trả lời)
   ~1.5–2s, TTS 0.5–1s, chờ VAD 0.6s. Câu ngoài phạm vi không gọi tool nhanh hơn rõ (3.74s so với
   5.38s). **Đề xuất:** STT streaming (`STT_PROVIDER=deepgram`) và cho LLM nói câu đệm ngắn trong
   lúc gọi tool.

Lỗi khác quan sát được trong các phiên tuning: STT bịa chữ Ả Rập, Thái, Nga, Lào từ tiếng ồn (#0,
#3); bot đôi khi lặp câu chào hai lần khi trang client kết nối lại.

## 5. Bài nâng cao C — đo latency tự động

**Đã làm:** `src/voice_agent/latency.py` nối `UserBotLatencyObserver` của Pipecat vào
`PipelineWorker` (`bot.py`). Mỗi lượt ghi một dòng `{"role": "latency", "seconds", "turn",
"parts"}` vào transcript; `parts` là breakdown (chờ VAD, STT, LLM, tool, TTS). Lệnh mới
`voice-agent latency logs/transcript-*.jsonl` in trung bình, p50, p90, max (tự expand glob trên
Windows). Test: `tests/test_latency.py` (12 test, gồm một test chạy observer thật của Pipecat với
frame giả và đồng hồ giả).

So sánh hai cách đo trên **cùng 22 lượt** của phiên `af25a33b`:

| Cách đo | Latency TB (s) | p90 (s) | Ghi chú |
| --- | ---: | ---: | --- |
| Trước: `VAD_STOP_SECS` + TTFB STT + TTFB LLM (mọi vòng) + TTFB TTS, đọc trong log terminal | 3.93 | 4.72 | Thiếu trung bình 1.14s mỗi lượt: không tính chờ smart-turn, thời gian gọi tool, gom câu trước TTS, độ trễ pipeline; 3/22 lượt (#5, #6, #12) STT không ghi dòng TTFB nên bỏ sót cả STT (~2.2s) |
| Sau: `voice-agent latency` trên transcript | 5.08 | 6.75 | Đo trọn từ lúc ngừng nói (thời điểm VAD − `stop_secs`) đến lúc bot phát tiếng, có breakdown từng phần |

Kết luận: cộng TTFB đánh giá thấp latency khoảng 29% (3.93 so với 5.08s), và p90 lệch nhiều
hơn (4.72 so với 6.75s). Các số trong bảng tuning (`ARCHITECTURE.md` mục 4) đều lấy từ cách đo
tự động.

## 6. Sau khi sửa prompt — phiên kiểm chứng và quay video

Phiên `92459406` (cấu hình chốt + prompt mới, cũng là phiên quay video demo trong
`report/README.md`). 8 lượt, `voice-agent latency`: trung bình 4.89s, p90 5.68s.

| Lượt | STT nghe được | Bot | Tool | Đối chiếu trước khi sửa |
| --- | --- | --- | --- | --- |
| 1 | "Anh trẻ, anh thèm hộ cho cơm ấy." | Mời nói rõ hơn câu hỏi về hộ chiếu | — | Trước: #18 STT sai → bot khẳng định sai. Sau: **hỏi lại** ✅ |
| 2 | "Anh thề hộ chiếu của mình." | Hỏi lại: cấp lại khi mất hay hỏng? | — | Hỏi lại thay vì đoán ✅ |
| 3 | Làm hộ chiếu mới tốn bao nhiêu tiền? | Hai mức 100/200 nghìn kèm thông tư | ✅ 0.537 | Đúng như #7 ✅ |
| 4 | "Làm **hội chợ** mới tốn bao nhiêu tiền?" | "Bạn hỏi về làm hộ chiếu đúng không?…" | — | STT sai → **hỏi lại** ✅ |
| 5 | Làm hộ chiếu mới. | Hai mức 100/200 nghìn | ✅ | **Gọi lại tool** dù lượt 3 đã có kết quả (trước: #14, #15, #17 dùng lại kết quả cũ) ✅ |
| 6 | Giá vàng hôm nay bao nhiêu? | Không có trong tài liệu, mời hỏi về hộ chiếu | — | Từ chối đúng 🚫 |
| 7 | Quy trình làm hộ chiếu gồm những bước nào? | Bốn bước… **bị ngắt** (`interrupted=true`) | ✅ | Bot bắt đầu nói 18:35:15.263, người dùng chen 18:35:20.441, bot dừng 18:35:20.445 (4 ms) ✅ |
| 8 | "Tôi thôi thôi. Cho tôi biết thời gian về. Giao hộ chiếu…" | Không quá 8 ngày làm việc; nhận trực tiếp hoặc bưu chính | ✅ 0.65 | Trả lời câu mới sau khi ngắt ✅ |

Chưa nói lại riêng câu #6 (ảnh thẻ) và #18 bằng giọng sau khi sửa; #6 đã kiểm chứng offline
(query "kích thước ảnh thẻ làm hộ chiếu và màu nền" → đúng mục, 0.75).
