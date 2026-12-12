# PLAN — Hoàn thành lab Day 26 Voice Agent

Kế hoạch dựa trên toàn bộ source code, test, CI và tài liệu đề bài trong repo
(README, CHECKPOINTS, RUBRIC, RULES, SUBMISSION, `src/`, `tests/`, `docs/`).

## 0. Hiện trạng

Cập nhật 12/12/2026 (domain đã chốt: **thủ tục cấp hộ chiếu phổ thông**).

| Hạng mục | Trạng thái | Ghi chú |
| --- | --- | --- |
| Tên repo | ✅ Đúng mẫu | `K5-L3A-Track3-Day26-ThanDucTrung-2A202603449-VoiceAgent` |
| Python | ✅ 3.11.5 | Nằm trong khoảng 3.11–3.14 |
| `.venv`, `.env` | ✅ Đã tạo, đã cài `pipecat-ai` 1.18.0 | **Bạn** điền `OPENAI_API_KEY` vào `.env` |
| `knowledge/faq.md` | ✅ 18 mục, nguồn chính thức | Nguồn ghi ở đầu file và `ARCHITECTURE.md` mục 2 |
| `eval/questions.json` | ✅ 22 câu, 4 ngoài phạm vi, 91% (20/22) | Đạt với `KB_MIN_SCORE=0.2` như CI |
| Bonus C (`latency.py`, `voice-agent latency`) | ✅ Code + 12 test | Dùng `UserBotLatencyObserver` có sẵn của Pipecat |
| `ruff` + `pytest` | ✅ Sạch, 65 test qua | |
| `ARCHITECTURE.md` | 🟡 Đã điền phần lấy từ code | Còn TODO: số đo tuning, "Đã kiểm tra?", phần cứng/mạng |
| `docs/EVALUATION.md` | 🟡 Mục 1 + phân tích retrieval xong | Còn TODO: kết quả giọng nói, tổng hợp, latency trước/sau |
| `report/README.md` | 🟡 Đã điền người nộp, domain, khai báo AI | Còn link video |
| `TEAM.md` | — | Làm cá nhân thì để nguyên |

**Việc còn lại cần bạn làm** (theo thứ tự): điền key → `voice-agent check --online` → chạy 4
cấu hình ở CP4, mỗi cấu hình lưu log và gửi `logs/` cho Claude → nói 22 câu eval với cấu hình
chốt → quay video, tải Drive, gửi link → Claude điền phần TODO còn lại từ log thật.

## 1. Nguyên tắc bắt buộc (đọc trước khi làm)

1. **Số liệu phải đo thật** (RULES §1, RUBRIC "Trừ điểm"). Latency, transcript, kết quả đánh giá
   lấy từ `logs/` và log terminal của lần chạy thật. AI chỉ được giúp *định dạng* số liệu,
   không được tạo ra số liệu. Bịa số liệu = 0 điểm các mục dùng số liệu đó.
2. **Không commit** `.env`, API key, file ghi âm/video, transcript đầy đủ. `logs/*` đã nằm
   trong `.gitignore`; chỉ trích đoạn transcript vào `docs/EVALUATION.md`.
3. **Khai báo AI** trong `report/README.md` (Claude Code dùng cho phần nào).
4. Phải **giải thích được** mọi phần đã nộp, kể cả code bonus.

## 2. Những điểm dễ sai phát hiện khi đọc code

| # | Chỗ trong code | Hệ quả | Cách tránh |
| --- | --- | --- | --- |
| 1 | `tests/test_evaluation.py::test_project_eval_set_meets_accuracy` và CI chạy với **giá trị mặc định** (`KB_MIN_SCORE=0.2`), không đọc `.env` của bạn | Hạ `KB_MIN_SCORE` trong `.env` để eval đạt 80% ở máy mình, nhưng CI vẫn fail | Phải đạt ≥ 80% **với `KB_MIN_SCORE=0.2`**. Sửa heading/KB, đừng chỉ chỉnh ngưỡng |
| 2 | `evaluation.py`: `passed = got == expect` | `expect` phải trùng **từng ký tự** với heading `## ...`, kể cả dấu `?` | Copy heading từ `faq.md` sang `expect` |
| 3 | `knowledge.py` `STOPWORDS` gồm: `la gi cua va co khong the nao nhu cho voi duoc mot cac nhung toi minh ban em anh chi a oi nhe ha vay thi ma de o tai sao bao nhieu hay lam ra` | Các âm tiết này bị bỏ khi so khớp. Heading chỉ khác nhau ở các từ này sẽ không phân biệt được | Heading phải chứa **danh từ / động từ đặc trưng** (học phí, bảo lưu, gia hạn...) |
| 4 | `search` dùng IDF: từ xuất hiện ở nhiều mục có trọng số thấp | Câu ngoài phạm vi dùng chung từ domain (vd "thư viện") có thể vượt 0.2 → sai | Câu ngoài phạm vi trong eval nên khác hẳn domain; kiểm tra bằng `voice-agent ask` |
| 5 | `test_project_knowledge_base_is_valid` | Fail nếu trùng heading hoặc heading `## ` rỗng; `parse_markdown` báo lỗi nếu mục không có câu trả lời | Mỗi heading là duy nhất, mỗi mục có ít nhất một dòng trả lời |
| 6 | `cli.count_todos` | Chữ `TODO` ở **bất kỳ đâu** ngoài backtick trong `ARCHITECTURE.md` / `docs/EVALUATION.md` đều bị đếm | Xoá sạch, kể cả trong ghi chú |
| 7 | `cli.DRIVE_FILE_LINK` | Chỉ nhận `https://drive.google.com/file/d/<id>` hoặc `open?id=<id>`; link YouTube, link thư mục Drive bị từ chối | Dùng link **file** Drive, quyền "Bất kỳ ai có đường liên kết" |
| 8 | `test_release_safety::test_no_secret_in_tracked_sources` quét `*.md`, `docs/**/*.md`, `src/**/*.py` | Dán nhầm key vào tài liệu → CI fail và mất điểm | Không bao giờ dán key vào file nào ngoài `.env` |
| 9 | `ruff` có rule `E,F,I,UP,B,SIM`, line-length 100 | Code bonus viết ẩu → CI đỏ | Chạy `ruff check .` trước mỗi commit |
| 10 | `bot.py` không lưu latency theo lượt, transcript chỉ có `ts` lúc ghi | Phải đọc TTFB từ log terminal hoặc bấm giờ | Lưu log terminal ra file (mục 5), hoặc làm bonus C để đo tự động |

## 3. Quyết định cần chốt trước (người làm bài chọn)

**Domain cho knowledge base.** Đề yêu cầu "tài liệu thật của một domain". Tiêu chí chọn:

- có **nguồn tài liệu thật** để trích (quy chế, FAQ công khai, hướng dẫn thủ tục), không tự bịa;
- đủ **≥ 15 câu hỏi rời nhau**, mỗi câu trả lời 1–3 câu;
- câu trả lời **đọc lên nghe rõ** (ít bảng, ít mã, ít ký hiệu).

Gợi ý: quy chế học vụ / FAQ tuyển sinh của trường, FAQ một sản phẩm hoặc dịch vụ quen dùng,
hướng dẫn một thủ tục hành chính (làm CCCD, hộ chiếu...). Cần ghi nguồn trong
`ARCHITECTURE.md` mục 2. Không dùng lại domain "Thư viện" của bài mẫu (RULES §2).

## 4. Lộ trình theo checkpoint

Tổng ≈ 4 giờ. Cột "Ai làm": **Bạn** = việc cần mic, tai, trình duyệt, tài khoản;
**Claude** = việc Claude Code làm được trong repo.

### CP1 — Cài đặt và chạy baseline (30 phút)

| Bước | Việc | Ai làm |
| --- | --- | --- |
| 1.1 | `py -3.11 -m venv .venv` → `.\.venv\Scripts\Activate.ps1` → `python -m pip install -e ".[dev]"` | Claude |
| 1.2 | `Copy-Item .env.example .env`, điền `OPENAI_API_KEY` thật | Bạn (tự dán key) |
| 1.3 | `ruff check .` + `pytest -q` (offline) phải xanh | Claude |
| 1.4 | `voice-agent check --online` báo key hợp lệ | Bạn / Claude |
| 1.5 | `voice-agent run` → mở <http://localhost:7860/client> → **Connect** → hỏi 5 câu (3 câu trong KB mẫu, 1 câu ngoài phạm vi, 1 lần ngắt lời). Dùng tai nghe | Bạn |
| 1.6 | **Lưu log baseline** ngay ở lần chạy này (mục 5): đây là dòng #0 của bảng tuning | Bạn |
| 1.7 | Ghi chú vấn đề quan sát (bị cắt lời? đọc số khó nghe? chậm?) vào nháp | Bạn |

Xong khi: nghe được bot trả lời bằng giọng, có `logs/transcript-*.jsonl` và file log terminal.

### CP2 — Domain và knowledge base (60 phút)

| Bước | Việc | Ai làm |
| --- | --- | --- |
| 2.1 | Chọn domain, gom nguồn tài liệu thật (dán text / link vào chat) | Bạn |
| 2.2 | Viết `knowledge/faq.md`: **16–18 mục** (dư 1–3 mục phòng khi phải gộp). Mỗi mục `## <câu hỏi kiểu văn nói, chứa từ khoá>` + 1–3 câu trả lời. Số, tên riêng viết sao cho đọc lên dễ nghe | Claude (từ nguồn bạn đưa) |
| 2.3 | Rà nội dung KB với nguồn gốc: đúng, không bịa | Bạn |
| 2.4 | Sửa `.env`: `AGENT_NAME`, `AGENT_PERSONA` (một dòng, chỉ giọng điệu + hướng dẫn khi ngoài phạm vi, không chứa kiến thức), `AGENT_GREETING` | Claude |
| 2.5 | `voice-agent ask "<câu>"` cho 5–6 câu thử, xem đúng mục và điểm | Claude |
| 2.6 | `pytest -q` xanh (KB parse được, không trùng heading) | Claude |

Lưu ý: sau 2.2, `eval/questions.json` cũ không còn khớp KB nên
`test_project_eval_set_meets_accuracy` sẽ fail cho đến khi xong CP3. Làm CP2 và CP3 trong
**cùng một commit** để không có commit đỏ CI.

### CP3 — Bộ đánh giá (40 phút)

| Bước | Việc | Ai làm |
| --- | --- | --- |
| 3.1 | Viết lại `eval/questions.json`: **≥ 18 câu**, trong đó **≥ 4 câu ngoài phạm vi** (`"expect": null`) | Claude |
| 3.2 | Phân bố cách diễn đạt: ≥ 4 câu **không dấu**, ≥ 4 câu **văn nói** ("cho em hỏi...", "...ạ"), ≥ 4 câu **đồng nghĩa** (không lặp từ của heading). Không copy heading | Claude |
| 3.3 | Câu ngoài phạm vi: 2 câu khác hẳn domain (giá vàng, thời tiết) + 2 câu **gần domain nhưng không có trong KB** (kiểm tra từ chối khó hơn) | Claude |
| 3.4 | `voice-agent eval` đạt ≥ 80% **với `KB_MIN_SCORE=0.2`** (lỗi #1). Câu fail → sửa heading KB cho tự nhiên hơn, không sửa câu eval cho dễ | Claude |
| 3.5 | Lưu dòng cuối `Retrieval accuracy: ...` để dán vào `docs/EVALUATION.md` mục 1 | Claude |
| 3.6 | `ruff check . && pytest -q` → commit `Replace sample KB and eval set with <domain>` | Claude |

### CP4 — Tuning (60 phút)

Mỗi lần **chỉ đổi một tham số** trong `.env`, tắt rồi chạy lại `voice-agent run`, hỏi
**cùng 5–6 câu** (cố định ngay từ đầu, gồm 1 câu ngập ngừng kiểu "ờ... cho em hỏi..." để
thử cắt lời và 1 câu ngoài phạm vi).

Ma trận đề xuất:

| # | Thay đổi | Mục đích |
| --- | --- | --- |
| 0 | Baseline (`.env.example`, chỉ đổi KB + agent name) | Mốc so sánh |
| 1 | `VAD_STOP_SECS=0.6` | Bớt cắt lời khi ngập ngừng, đổi lại chậm hơn |
| 2 | `VAD_STOP_SECS=1.0` | Điểm cực của trade-off |
| 3 | Giá trị VAD tốt nhất + `LLM_MAX_TOKENS=150`, `LLM_TEMPERATURE=0.2` | Câu ngắn hơn, bám tài liệu hơn |
| 4 (tuỳ chọn) | `LLM_MODEL=gpt-4.1` hoặc `KB_TOP_K=1` | So model lớn / prompt ngắn |

Mỗi cấu hình ghi lại (từ log thật, mục 5):

- latency mỗi lượt: TTFB STT + TTFB LLM (có thể 2 lần do tool call) + TTFB TTS, **cộng**
  `VAD_STOP_SECS`; hoặc bấm giờ từ lúc ngừng nói đến lúc nghe tiếng bot. Ghi rõ dùng cách nào;
- số lần bị cắt lời;
- số câu đúng / tổng.

| Bước | Việc | Ai làm |
| --- | --- | --- |
| 4.1 | Chạy từng cấu hình, nói 5–6 câu, lưu log `logs/run-cfgN.log` | Bạn |
| 4.2 | Đọc các dòng `TTFB` trong log, tính trung bình mỗi cấu hình | Claude (đọc file log thật) |
| 4.3 | Điền `ARCHITECTURE.md` mục 4 + kết luận chọn cấu hình nào và vì sao | Claude, bạn duyệt số |
| 4.4 | Chốt cấu hình vào `.env`; ghi cấu hình chốt vào `ARCHITECTURE.md` mục 2 và 6 | Claude |

### CP5 — Đánh giá bằng giọng nói, tài liệu, video, nộp bài (50 phút)

| Bước | Việc | Ai làm |
| --- | --- | --- |
| 5.1 | Với cấu hình chốt, **nói toàn bộ câu trong `eval/questions.json`** trong 1–2 phiên | Bạn |
| 5.2 | Từ `logs/transcript-*.jsonl` điền `docs/EVALUATION.md` mục 2 (câu nói, STT nghe được, bot trả lời tóm tắt, đúng/sai), mục 3 (tổng hợp), mục 4 (3 lỗi đáng chú ý + nguyên nhân STT/retrieval/prompt/TTS + cách sửa) | Claude (đọc transcript thật), bạn duyệt |
| 5.3 | Hoàn thiện `ARCHITECTURE.md`: mục 1 (domain, người dùng, phạm vi, sơ đồ), mục 3 (grounding theo `prompts.py` + `tools.py`), mục 5 (failure policy: thử thật key sai → `check --online` báo 401; câu mơ hồ; ngắt lời; im lặng), mục 6 (Python 3.11.5, phiên bản `pipecat-ai` từ `pip show pipecat-ai`, OS, mạng) | Claude, bạn xác nhận các ô "Đã kiểm tra?" |
| 5.4 | Quay video 1–2 phút: (1) câu trả lời đúng, (2) câu ngoài phạm vi bị từ chối, (3) ngắt lời bot đang nói. Thấy cả màn hình và nghe được tiếng | Bạn |
| 5.5 | Tải lên Google Drive, đặt quyền "Bất kỳ ai có đường liên kết đều xem được", thử mở bằng cửa sổ ẩn danh | Bạn |
| 5.6 | Điền `report/README.md`: họ tên + MSSV, lớp L3A, domain, link video, bảng khai báo AI | Claude (bạn đưa link) |
| 5.7 | `ruff check . && pytest -q && voice-agent submission-check` → "Sẵn sàng nộp bài." | Claude |
| 5.8 | Commit, push, kiểm tra tab Actions trên GitHub xanh | Claude commit/push khi bạn đồng ý |
| 5.9 | Nộp link repo lên LMS trước 23h59 (GMT+7) | Bạn |

## 5. Cách lưu số liệu latency (PowerShell)

Loguru in log ra stderr; lưu cả màn hình lẫn file:

```powershell
voice-agent run 2>&1 | Tee-Object -FilePath logs\run-cfg0.log
```

Sau đó lọc TTFB:

```powershell
Select-String -Path logs\run-cfg0.log -Pattern "TTFB"
```

`logs/` đã bị ignore nên log không bị commit. Đặt tên file theo số cấu hình để khớp bảng
mục 4 trong `ARCHITECTURE.md`.

## 6. Nội dung từng file cần nộp

| File | Phần cần có | Nguồn dữ liệu |
| --- | --- | --- |
| `knowledge/faq.md` | ≥ 15 mục, heading văn nói chứa từ khoá, trả lời 1–3 câu | Tài liệu thật của domain |
| `eval/questions.json` | ≥ 15 câu, ≥ 3 `null`, diễn đạt khác heading, ≥ 80% | Tự viết |
| `ARCHITECTURE.md` | 6 mục, không còn TODO, sơ đồ khớp `bot.py` | Code + log tuning |
| `docs/EVALUATION.md` | 4 mục, mỗi câu eval có một dòng kết quả giọng nói | `voice-agent eval` + transcript |
| `report/README.md` | Thông tin người nộp, link Drive, khai báo AI | Bạn |
| `.env` | Cấu hình chốt (không commit) | — |

Tham khảo cách trình bày trong `docs/examples/` (chỉ để tham khảo, không chép).

## 7. Bonus (tối đa 10 điểm, bù điểm mất ở phần bắt buộc)

Yêu cầu chung: code + **test mới** + cập nhật `ARCHITECTURE.md` + số liệu trước/sau trong
`docs/EVALUATION.md`.

**Đề xuất: bài C — đo latency tự động.** Lý do: nó làm số liệu CP4/CP5 chính xác hơn bấm
giờ, và nên làm **trước CP4** để dùng luôn cho bảng tuning.

Đã làm (khác phác thảo ban đầu: dùng observer có sẵn thay vì tự viết):

1. `src/voice_agent/latency.py`: `LatencyRecorder` nối `UserBotLatencyObserver` của Pipecat
   1.18 (đo từ `VADUserStoppedSpeakingFrame.timestamp − stop_secs` đến `BotStartedSpeakingFrame`)
   với `TranscriptLogger`, ghi `{"role": "latency", "seconds", "turn", "parts"}`.
2. `summarize` / `read_latencies` thuần Python, test offline.
3. `bot.py`: `PipelineWorker(..., observers=[latency_observer])`.
4. `cli.py`: `voice-agent latency logs/transcript-*.jsonl` in trung bình, p50, p90, max
   (tự expand glob vì PowerShell không làm).
5. `tests/test_latency.py`: 12 test, gồm một test chạy observer thật với frame giả, đồng hồ giả.
6. Trước/sau (còn phải đo): TTFB cộng tay từ log terminal so với `voice-agent latency`.

Phương án thay thế:

- **D — xử lý im lặng**: dễ, lấp luôn dòng "Người dùng im lặng lâu" trong failure policy.
- **A — retrieval bằng embedding**: có số trước/sau rõ nhất (`voice-agent eval`), nhưng cần
  giữ CI offline: cache vector ra file và test không gọi API.

## 8. Thứ tự commit đề xuất

1. `Replace sample KB and eval set with <domain>` (CP2 + CP3, CI xanh)
2. `Add latency observer and voice-agent latency command` (bonus C, kèm test)
3. `Record tuning experiments in ARCHITECTURE.md` (CP4)
4. `Fill EVALUATION.md from voice transcripts` (CP5)
5. `Add demo video link and AI usage declaration` (report)

Trước mỗi commit: `ruff check . && pytest -q`.

## 9. Checklist cuối

- [ ] `ruff check .` sạch, `pytest -q` xanh
- [ ] `voice-agent eval` ≥ 80% với mặc định `KB_MIN_SCORE=0.2`
- [ ] `voice-agent submission-check` báo "Sẵn sàng nộp bài."
- [ ] CI trên GitHub xanh
- [ ] Link video mở được trong cửa sổ ẩn danh, đủ 3 tình huống
- [ ] Mọi số latency và transcript lấy từ log thật
- [ ] Khai báo AI trong `report/README.md`
- [ ] `git ls-files` không có `.env`, key, audio, video
- [ ] Đã nộp link repo lên LMS
