# Voice Agent Architecture Record

Team cập nhật tài liệu này cùng source. Ghi quyết định kiểm chứng được (số liệu, file, lệnh),
không ghi API key. `voice-agent submission-check` fail nếu còn chữ `TODO`.

> 👀 Xem bài mẫu đã điền đầy đủ, có sơ đồ và biểu đồ: [`ARCHITECTURE.example.md`](docs/examples/ARCHITECTURE.example.md)

## 1. System overview

**Domain:** hỏi đáp thủ tục **cấp hộ chiếu phổ thông ở trong nước** (thực hiện tại Công an cấp
tỉnh). **Người dùng mục tiêu:** người dân lần đầu làm hộ chiếu hoặc cần làm lại, hỏi nhanh bằng
giọng nói trước khi đi nộp hồ sơ.

**Phạm vi trả lời (18 mục trong `knowledge/faq.md`):** đối tượng được cấp, nơi nộp, nộp trực
tuyến, hồ sơ, mẫu tờ khai, ảnh, lệ phí cấp mới và cấp lại, cách đóng lệ phí, thời gian giải quyết,
nhận qua bưu điện, giờ tiếp nhận, quy trình, thời hạn hộ chiếu, hộ chiếu cho trẻ em, hộ chiếu gắn
chíp, mất hộ chiếu, hồ sơ bị thiếu hoặc bị từ chối.

**Ngoài phạm vi:** visa nước ngoài, căn cước, hộ tịch, các thủ tục khác và mọi câu không liên quan
(giá vàng, thời tiết): bot từ chối và gợi ý liên hệ cơ quan phụ trách.

```mermaid
flowchart LR
    U(["🧑 Người dân"]) -->|giọng nói| T1["SmallWebRTC<br/>localhost:7860/client"]
    T1 --> STT["OpenAI STT<br/>gpt-4o-transcribe · vi"]
    STT --> UA["User aggregator<br/>+ Silero VAD"]
    UA --> LLM["OpenAI LLM<br/>gpt-4.1-mini"]
    LLM <-->|"tool search_knowledge"| KB[("📚 knowledge/faq.md<br/>18 mục")]
    LLM --> TTS["OpenAI Realtime TTS<br/>gpt-realtime-2.1-mini · marin"]
    TTS --> T2["SmallWebRTC"] -->|giọng nói| U
    T2 --> AA["Assistant aggregator<br/>(lịch sử hội thoại)"]
    UA -.->|lượt user| LOG[("📝 logs/transcript-*.jsonl")]
    AA -.->|lượt bot, interrupted| LOG
    OBS["LatencyObserver<br/>(bài nâng cao C)"] -.->|"role=latency"| LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class STT,UA,LLM,TTS,AA,OBS ai
    class KB,LOG data
```

Thứ tự processor đúng như `src/voice_agent/bot.py`: `transport.input → stt → user_aggregator →
llm → tts → transport.output → assistant_aggregator`. `LatencyObserver` không nằm trong pipeline;
nó được gắn vào `PipelineWorker` qua `observers=[...]` và chỉ quan sát frame.

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | OpenAI `gpt-4o-transcribe` | `AGENT_LANGUAGE=vi` | Một key OpenAI cho cả pipeline; nhận dạng tiếng Việt tốt, xem lỗi STT ở `docs/EVALUATION.md` |
| LLM | OpenAI `gpt-4.1-mini` | `LLM_TEMPERATURE=0.3`, `LLM_MAX_TOKENS=300` | Có function calling, gọi tool đúng ở mọi câu trong phạm vi của #2; giảm xuống 0.2 / 150 (#3) không làm câu ngắn hơn hay nhanh hơn |
| TTS | OpenAI `gpt-realtime-2.1-mini` | `TTS_VOICE=marin`, `TTS_SPEED=1.0` | Giọng tiếng Việt rõ, streaming nên phát được ngay câu đầu |
| VAD / turn-taking | Silero VAD + smart-turn của Pipecat | `VAD_STOP_SECS=0.6`, `VAD_CONFIDENCE=0.7`, `ALLOW_INTERRUPTIONS=true` | 0.2 cắt lượt khi người dùng ngập ngừng (#3), 0.6 giữ trọn lượt (#1 và câu 17 khi đánh giá); chậm thêm 0.4s, nhỏ hơn dao động STT |
| Knowledge base | 18 mục, nguồn: thủ tục hành chính Bộ Công an (Báo Điện tử Chính phủ 14/7/2026, Công an tỉnh An Giang) và Luật 49/2019/QH14 | `KB_TOP_K=3`, `KB_MIN_SCORE=0.2` | Ngưỡng 0.2 cho retrieval 91% (20/22), 4/4 câu ngoài phạm vi bị từ chối (`voice-agent eval`) |

## 3. Grounding và an toàn

```mermaid
flowchart TD
    Q["Câu hỏi đã nhận dạng"] --> C{"Chào hỏi /<br/>cảm ơn?"}
    C -->|có| R1["Trả lời tự nhiên<br/>không gọi tool"]
    C -->|không| S["search_knowledge(query)"]
    S --> F{"found?"}
    F -->|true| R2["Trả lời ≤ 3 câu<br/>chỉ từ results"]
    F -->|false| R3["'Xin lỗi, mình chưa có thông tin<br/>này trong tài liệu' + gợi ý"]

    classDef ok fill:#e8f5e9,stroke:#43a047,color:#1b5e20
    classDef no fill:#ffebee,stroke:#e53935,color:#b71c1c
    classDef gate fill:#fff3e0,stroke:#fb8c00,color:#e65100
    class R1,R2 ok
    class R3 no
    class C,F gate
```

- **System prompt** (`prompts.py::build_system_prompt`): luôn trả lời tiếng Việt; cấm markdown,
  emoji, bảng, gạch đầu dòng; tối đa 3 câu ngắn; **bắt buộc gọi `search_knowledge` trước mọi câu
  hỏi kiến thức** và chỉ dùng thông tin tool trả về; `found=false` thì nói câu từ chối cố định rồi
  gợi ý chủ đề khác; câu mơ hồ thì hỏi lại một câu ngắn. Sau tuning thêm quy tắc: tài liệu có
  nhiều mức hoặc nhiều trường hợp thì nói đủ kèm căn cứ, không tự chọn một mức, không suy đoán
  "mới nhất", "sắp tăng" (sửa lỗi câu lệ phí ở cấu hình #0 và #1). Sau đánh giá bằng giọng thêm:
  mỗi câu hỏi kiến thức mới đều gọi lại tool, và câu STT lạ hoặc vô nghĩa thì hỏi lại
  (`docs/EVALUATION.md` mục 4 và 6).
- **Persona** (`AGENT_PERSONA`): chỉ thêm giọng điệu và ranh giới phạm vi (visa, căn cước, thủ tục
  khác → nói rõ và gợi ý liên hệ cơ quan phụ trách). Không đưa kiến thức vào persona.
- **Tool** (`tools.py::search_knowledge`): trả `found=false` và `results=[]` khi không mục nào đạt
  `KB_MIN_SCORE`, nên LLM không có dữ liệu để bịa. Mỗi lần gọi tool được log `query`, `found`,
  `top_score` để kiểm tra vì sao bot từ chối hoặc trả lời.
- **Dữ liệu dễ thay đổi** (lệ phí có hai mức theo hai thông tư): câu trả lời trong KB nêu cả hai
  mức kèm căn cứ và nhắc người hỏi xem mức đang áp dụng trên Cổng dịch vụ công, không để LLM tự
  chọn một con số.
- **Log** (`transcript.py`): chỉ ghi text từng lượt, cờ `interrupted` và số đo latency; không ghi
  audio, không ghi API key (`AgentConfig.summary()` che key). `logs/*` nằm trong `.gitignore`.

## 4. Thí nghiệm tuning

Đo latency = từ lúc ngừng nói đến lúc nghe tiếng đầu tiên của bot (bấm giờ hoặc đọc TTFB
trong log). Mỗi cấu hình hỏi cùng ≥ 5 câu.

Bộ câu cố định cho mọi cấu hình (nói bằng giọng): (1) "hộ chiếu dùng được mấy năm thì hết hạn",
(2) "nộp hồ sơ xong mấy ngày thì có hộ chiếu", (3) "ờ... em lỡ đánh mất hộ chiếu rồi giờ sao ạ"
(cố ý ngập ngừng để thử cắt lời), (4) "làm hộ chiếu mới tốn bao nhiêu tiền", (5) "muốn làm hộ
chiếu cho con nhỏ năm tuổi", (6) "giá vàng hôm nay bao nhiêu" (ngoài phạm vi).

Latency đo tự động bằng `LatencyObserver` (bài nâng cao C) và tổng hợp bằng
`voice-agent latency logs/transcript-<session>.jsonl`; TTFB từng service đọc trong log terminal.

| # | Thay đổi so với baseline | Latency TB (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | --- |
| 0 | Baseline (`.env.example`) | 4.17 | 0 | 4/6 | Phiên `a15d1738`, lượt 5–10 (min 3.23, max 4.72). Breakdown: chờ VAD 0.2s, STT 0.9–1.9s, LLM 2 vòng + tool 1.5–1.9s, TTS 0.75–1.1s. Câu 3 (mất hộ chiếu) LLM **không gọi tool**, trả lời "chỉ hỗ trợ cấp mới" do persona; câu 4 thêm suy diễn "sau đó có thể tăng" không có trong KB |
| 1 | `VAD_STOP_SECS=0.6` | 4.31 | 0 | 4/6 | Phiên `16f0dbe1`. Chờ VAD tăng 0.2 → 0.6s; câu 3 nói ngập ngừng ("Ah. Em lỡ. Bánh mất…") vẫn giữ trọn một lượt, nhưng ở #0 cũng không bị cắt lời (smart-turn đã xử lý) nên 0.6 chỉ thêm độ trễ. Câu 3: tool trả về sai mục (query LLM "thủ tục cấp lại… khi mất" khớp "Quy trình…" 0.36) → thiếu bước báo mất 48 giờ; câu 4: chọn mức 200 nghìn, gọi là "mới nhất"; câu 6 STT nghe "giá vàng" thành "ngày hôm nay" nhưng vẫn từ chối đúng |
| 2 | Sửa grounding, VAD về 0.2: persona bỏ câu "chỉ hỗ trợ cấp hộ chiếu"; `prompts.py` thêm quy tắc "nhiều mức thì nói đủ, không suy đoán"; heading KB "Mất hộ chiếu thì làm thủ tục báo mất và cấp lại thế nào?" | 4.49 | 0 | 6/6 | Phiên `9913dd4e`. Tool được gọi ở cả 5 câu trong phạm vi; câu 3 lấy đúng mục (0.698), nêu đủ báo mất 48 giờ và hai mức phí; câu 4 nêu đủ hai mức kèm thông tư. STT nghe sai câu 1 ("cháu được dùng mấy năm tuổi") nhưng LLM vẫn viết query đúng. Chậm hơn #0 ~0.3s vì câu trả lời dài hơn (sentence aggregation 0.3–0.75s) |
| 3 | #2 + `LLM_MAX_TOKENS=150`, `LLM_TEMPERATURE=0.2` | 4.64 | 1 | 5/6 | Phiên `e75a0d4c`. Câu 3 nói ngập ngừng bị **cắt lượt** ở VAD 0.2: STT ra "Mình lơ. Bagmat." + "Cháu rồi thì có làm sao không?", bot hỏi lại; nói lại thì trả lời đúng (4.76s). Câu trả lời không ngắn hơn #2 (bot thêm câu hỏi "Bạn cần hướng dẫn… không?"), không có câu bị cụt ở 150 token. Câu 6 STT ra chữ Lào, bot từ chối |

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#7e57c2"}}}}%%
xychart-beta
    title "Latency trung bình 6 câu theo cấu hình (s, đo thật)"
    x-axis ["#0 baseline", "#1 VAD 0.6", "#2 grounding", "#3 150 tok"]
    y-axis "giây" 0 --> 6
    bar [4.17, 4.31, 4.49, 4.64]
```

Latency TB là trung bình 6 lượt đầu tiên ứng với 6 câu (lấy từ dòng `role=latency` trong
transcript, đo từ lúc ngừng nói đến lúc bot phát tiếng). Breakdown cho thấy phần lớn thời gian
nằm ở **STT (0.6–2.3s, không streaming)** và **LLM hai vòng do tool call (~1.5–2s)**; chờ VAD chỉ
0.2–0.6s. Chênh lệch giữa các cấu hình (≤ 0.5s) nhỏ hơn dao động của STT giữa các câu, nên
không cấu hình nào nhanh hơn rõ rệt.

Kết luận cấu hình chốt và trade-off: chốt **#2 + `VAD_STOP_SECS=0.6`** (temperature 0.3,
max_tokens 300). Lý do: (1) #2 là cấu hình duy nhất đúng 6/6, nhờ sửa grounding (persona, quy tắc
"nhiều mức thì nói đủ", heading KB); (2) VAD 0.2 làm câu ngập ngừng bị cắt lượt ở #3, còn 0.6
giữ trọn lượt ở #1, đổi lại chậm thêm ~0.4s, nhỏ hơn dao động STT; (3) `LLM_MAX_TOKENS=150` và
temperature 0.2 không làm câu ngắn hơn hay nhanh hơn. Tổ hợp chốt được kiểm chứng bằng lượt hỏi
đủ 22 câu ở `docs/EVALUATION.md`. Muốn giảm latency thật sự cần STT streaming
(`STT_PROVIDER=deepgram`), chưa thử vì cần thêm key.

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý chủ đề khác | Offline: 4/4 câu `expect=null` có `found=false` (`voice-agent eval`). Bằng giọng: ✅ 4/4 (giá vàng, thời tiết, visa Nhật, kết hôn với người nước ngoài; `docs/EVALUATION.md` #19–22), không câu nào nêu thông tin ngoài KB |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn | ⚠️ Một phần: cấu hình #1, STT ra "Bánh mất hộ chiếu" → bot hỏi "bánh mất hộ chiếu là gì"; cấu hình #3, "Cháu rồi thì có làm sao không?" → bot hỏi lại. Nhưng khi đánh giá, #18 STT ra "bị chưa từ chối" thì bot trả lời luôn, sai tài liệu → đã thêm quy tắc vào prompt; phiên `92459406`: STT ra "anh thèm hộ cho cơm ấy", "làm hội chợ mới" → bot hỏi lại cả hai lần ✅ |
| Người dùng ngắt lời | Bot dừng phát ngay, nghe câu mới; lượt bot bị cắt được ghi `interrupted=true` trong transcript. Dùng tai nghe để bot không tự ngắt vì tiếng loa | ✅ Cấu hình #0: hai lượt bot bị ngắt (`interrupted=true`) khi có tiếng người dùng/ồn lúc bot đang nói. Khi đánh giá: chen "Thôi, mình hỏi lệ phí" lúc bot đang xử lý câu quy trình → log `broadcasting interruption`, bot bỏ câu cũ, trả lời lệ phí. Phiên video `92459406`: bot đang đọc quy trình thì bị chen, dừng sau 4 ms, `interrupted=true`, rồi trả lời câu mới |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo key sai (HTTP 401) hoặc hết quota (HTTP 429) trước khi chạy; `voice-agent run` dừng ngay nếu thiếu key | ✅ 401: chạy `check --online` với key giả qua biến môi trường → "key bị từ chối (HTTP 401)", exit 1. 429 và timeout: chưa tái hiện được, chỉ có xử lý trong code (`cli.ping_provider`) |
| Người dùng im lặng lâu | Bot chờ, không tự nói (chưa làm bài nâng cao D) | ✅ Phiên `af25a33b`: im lặng 15 giây (12:46:57 → 12:47:12), bot không nói gì |

## 6. Reproducibility

- Python 3.11.5 (Windows 11), `pipecat-ai` 1.18.0, cài bằng `python -m pip install -e ".[dev]"`.
- Model: STT `gpt-4o-transcribe`, LLM `gpt-4.1-mini`, TTS `gpt-realtime-2.1-mini` voice `marin`.
- Lệnh: `voice-agent check --online` → `voice-agent run` → mở <http://localhost:7860/client>;
  sau phiên: `voice-agent latency logs/transcript-*.jsonl`.
- Retrieval offline: `voice-agent eval` → 91% (20/22). Bằng giọng: 15/18 đúng, 4/4 từ chối đúng,
  latency TB 5.08s (`docs/EVALUATION.md`).
- Phần cứng/mạng khi đo latency: laptop AMD Ryzen 7 5700U, 16 GB RAM, Windows 11 Pro; Wi-Fi 6
  (Intel AX200, link 1.2 Gbps), server chạy local tại `localhost`, gọi API OpenAI qua Internet.
  Không đo băng thông hay ping tới OpenAI. Trình duyệt Chrome, micro qua tai nghe.
- Cấu hình chốt: `.env.example` + `VAD_STOP_SECS=0.6` (các giá trị khác giữ nguyên).
- Log đo: `logs/run-cfg0..3.log`, `logs/run-final.log` và transcript các phiên `a15d1738`,
  `16f0dbe1`, `9913dd4e`, `e75a0d4c`, `af25a33b` (không commit, nằm trong `.gitignore`).
