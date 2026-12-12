# Voice Agent Architecture Record — Trợ lý Thời trang V-Style

Tài liệu kiến trúc cho Voice Agent hỏi đáp thông tin thời trang (bài cá nhân — Nguyễn Quang Vũ, MSSV 2A202603407, L3A). Toàn bộ số liệu latency và kết quả đánh giá trong tài liệu này được đo thực tế qua `TurnLatencyObserver` và `logs/transcript-*.jsonl`.

## 1. System overview

- **Domain:** Hỏi đáp thông tin thời trang cho cửa hàng **V-Style** (trang phục công sở và dạo phố nam nữ).
- **Người dùng mục tiêu:** Khách hàng mua sắm trực tiếp hoặc online cần hỏi nhanh bằng giọng nói về size, chất liệu, cách bảo quản, đổi trả, giao hàng, thanh toán, tích điểm và gợi ý phối đồ.
- **Phạm vi trả lời:** 18 mục trong `knowledge/faq.md` (giờ mở cửa, địa chỉ, bảng size áo/quần, chất liệu cotton/linen/lụa, giặt bảo quản áo len/dạ/jeans, chính sách đổi trả & ngoại lệ, bảo hành đường may/khóa kéo/sửa gấu, giao hàng & phí ship, kiểm tra hàng trước thanh toán, phương thức thanh toán, thẻ thành viên/tích điểm, mã giảm giá, phối đồ công sở & tiệc tối, tra cứu đơn hàng, đặt may đồng phục).
- **Ngoài phạm vi:** Giá vàng, thời tiết, sản phẩm không thuộc thời trang (điện thoại iPhone…), lịch chiếu phim… → từ chối lịch sự và gợi ý hỏi các chủ đề thời trang của V-Style.

```mermaid
flowchart LR
    U(["🧑 Khách hàng"]) -->|giọng nói| T1["WebRTC<br/>localhost:7860/client"]
    T1 --> VAD["Silero VAD<br/>stop 0.8s · conf 0.88"]
    VAD --> STT["Groq STT<br/>whisper-large-v3-turbo · vi"]
    STT --> LLM["Google LLM<br/>gemini-3.5-flash-lite · temp 0.2"]
    LLM <-->|"tool: search_knowledge"| KB[("📚 knowledge/faq.md<br/>18 mục · top_k=2")]
    LLM --> TTS["Cartesia TTS<br/>Ngoc (vi) · speed 1.0"]
    TTS --> T2["WebRTC"] -->|giọng nói| U
    LLM -.->|"user/assistant turns"| LOG[("📝 logs/transcript-*.jsonl")]
    VAD -.->|"TurnLatencyObserver<br/>(Bài nâng cao C)"| LOG
    TTS -.->|"BotStartedSpeakingFrame"| LOG

    classDef io fill:#e3f2fd,stroke:#1e88e5,color:#0d47a1
    classDef ai fill:#ede7f6,stroke:#5e35b1,color:#311b92
    classDef data fill:#fff8e1,stroke:#f9a825,color:#5d4037
    class T1,T2 io
    class VAD,STT,LLM,TTS ai
    class KB,LOG data
```

### Bài nâng cao C — Đo latency tự động
- Thêm `TurnLatencyObserver` (`src/voice_agent/observer.py`, kế thừa `pipecat.observers.base_observer.BaseObserver`) gắn vào `PipelineWorker(..., observers=[TurnLatencyObserver(transcript)])` trong `src/voice_agent/bot.py`.
- Observer bắt mốc `UserStoppedSpeakingFrame` (fallback `VADUserStoppedSpeakingFrame`) và `BotStartedSpeakingFrame` cho từng lượt (bỏ qua lời chào ban đầu, chống trùng lặp frame theo `frame.id`, reset khi người dùng bắt đầu nói lại), tính `latency_secs` và ghi bản ghi `role="latency"` vào `logs/transcript-<session>.jsonl`.
- Thêm lệnh CLI `voice-agent latency logs/transcript-*.jsonl` (`src/voice_agent/latency.py`, `src/voice_agent/cli.py`) hỗ trợ mở rộng glob trên Windows PowerShell để tính **mean, p50, p90, min, max**.
- Bổ sung 5 unit test trong `tests/test_latency.py` (toàn bộ 59/59 test pass).

## 2. Thành phần và cấu hình chốt

| Thành phần | Provider / model | Tham số chính | Lý do chọn |
| --- | --- | --- | --- |
| STT | Groq `whisper-large-v3-turbo` (`STT_PROVIDER=groq`) | `AGENT_LANGUAGE=vi` | Miễn phí, nhận dạng tiếng Việt tốt, dễ tích hợp qua `GroqSTTService` trong `services.py` |
| LLM | Google native `gemini-3.5-flash-lite` (`LLM_PROVIDER=google`) | `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=300` | Dùng `GoogleLLMService` xử lý chuẩn `thought_signature` khi gọi tool (tránh lỗi 400 của endpoint OpenAI-compat) và tự đặt `thinking_level=minimal` cho độ trễ thấp |
| TTS | Cartesia (`TTS_PROVIDER=cartesia`) | `TTS_VOICE=097283b8-f785-42e2-bbf0-83738e0be65a` (*Ngoc*, `vi`), `TTS_SPEED=1.0` | Giọng tiếng Việt tự nhiên, TTFB nhanh (~0.20–0.32s theo log Pipecat) |
| VAD / turn-taking | Silero VAD | `VAD_STOP_SECS=0.8`, `VAD_CONFIDENCE=0.88`, `ALLOW_INTERRUPTIONS=true` | Baseline `0.2s / 0.7` quá nhạy gây Whisper hallucination và cắt câu; nâng lên `0.8s / 0.88` loại bỏ nhiễu nền và giữ barge-in mượt |
| Knowledge base | 18 mục trong `knowledge/faq.md` (thời trang V-Style) | `KB_TOP_K=2`, `KB_MIN_SCORE=0.2` | Đạt 95% (21/22) retrieval offline; `KB_TOP_K=2` rút gọn ngữ cảnh gửi LLM giúp giảm latency từ 2.426s (#1) xuống 2.112s (#2) |
| Latency Observer (Bonus C) | `TurnLatencyObserver` (`src/voice_agent/observer.py`) | Tự động ghi `role="latency"` vào `logs/transcript-*.jsonl` | Đo latency thực tế chính xác từng lượt, thống kê mean/p50/p90 tự động bằng `voice-agent latency` |

## 3. Grounding và an toàn

- **System prompt (`src/voice_agent/prompts.py`):**
  - Bắt buộc trả lời bằng tiếng Việt dạng văn nói ngắn gọn (tối đa 3 câu), cấm markdown (`*`, `-`, `#`), emoji và URL.
  - Bắt buộc gọi tool `search_knowledge(query)` trước mọi câu hỏi kiến thức (chỉ bỏ qua câu chào hỏi/cảm ơn đơn giản).
  - Cấm suy đoán hoặc bịa thêm chi tiết ngoài kết quả tool trả về.
- **Xử lý `found=false` (`src/voice_agent/tools.py` & `knowledge.py`):**
  - `KnowledgeBase.search()` chuẩn hóa bỏ dấu tiếng Việt, tách unigram + bigram và tính điểm IDF trong `[0, 1]` (trọng số heading `1.0`, answer `0.6`).
  - Khi không có mục nào đạt `score >= KB_MIN_SCORE`, tool trả về `{"found": false, "results": []}` và LLM từ chối lịch sự (*"Xin lỗi, mình chưa có thông tin này trong tài liệu."*) kèm gợi ý chủ đề thời trang V-Style.
  - Kể cả khi retrieval trả nhầm ngữ cảnh (câu #21 iPhone đạt `0.31` ở offline eval), LLM vẫn đối chiếu nội dung tool và từ chối chính xác khi chạy end-to-end.
- **An toàn dữ liệu & log (`src/voice_agent/transcript.py` & `.gitignore`):**
  - `logs/transcript-*.jsonl` chỉ lưu văn bản hội thoại và số đo latency (`ts`, `session`, `role`, `text`, `latency_secs`); không lưu audio, không lưu API key.
  - `.env` và `logs/*` nằm trong `.gitignore` và được kiểm tra tự động bởi `tests/test_release_safety.py`.

## 4. Thí nghiệm tuning

Đo latency tự động bằng `TurnLatencyObserver` + lệnh `voice-agent latency logs/transcript-<id>.jsonl`.
Mỗi cấu hình hỏi cùng bộ 5 câu mẫu (giờ mở cửa, size áo 60kg, đổi size, ship tỉnh, giá vàng).

| # | Thay đổi so với baseline | Latency TB (s) | p90 (s) | Số lần bị cắt lời | Đúng / tổng | Nhận xét |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 0 | Baseline (`VAD_STOP_SECS=0.2`, `VAD_CONFIDENCE=0.7`, `LLM_TEMPERATURE=0.3`, `KB_TOP_K=3`, `TTS_SPEED=1.0`) — `transcript-4057e479` | 1.138 | 1.797 | 6 | 1/5 | VAD quá nhạy bắt tạp âm gây Whisper hallucination (*"Ghiền Mì Gõ"*, *"Cảm ơn"*), cắt câu và tự ngắt lời liên tục |
| 1 | `VAD_STOP_SECS=0.8`, `VAD_CONFIDENCE=0.88` — `transcript-3e4eeffa` | 2.426 | 3.992 | 2 | 4/5 | Giảm mạnh nhiễu và cắt lời; 1 câu size áo bị STT nghe nhầm *"sai"* |
| 2 | #1 + `LLM_TEMPERATURE=0.2`, `KB_TOP_K=2` — `transcript-e5af5dc7` | 2.112 | 2.891 | 1 | 5/5 | **Cấu hình chốt:** 0 Whisper hallucination, latency giảm 0.31s và p90 giảm 1.10s so với #1, 1 lần barge-in tự nhiên |
| 3 | #2 + `VAD_STOP_SECS=0.5`, `TTS_SPEED=1.1` — `transcript-7c7bcd1b` | 4.508 | 9.025 | 0 | 4/5 | Trung vị p50 là 2.196s (lượt 2–4: 1.81–2.49s), nhưng lượt 1 dính cold spike LLM 9.03s và câu 5 bị `GroqSTTService Connection error` sau 75s timeout |

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#5e35b1"}}}}%%
xychart-beta
    title "Latency trung bình (mean) theo cấu hình (s)"
    x-axis ["#0 baseline", "#1 VAD 0.8", "#2 chốt", "#3 VAD 0.5"]
    y-axis "giây" 0 --> 5
    bar [1.138, 2.426, 2.112, 4.508]
```

**Kết luận cấu hình chốt và trade-off:** Chốt **Cấu hình #2** (`VAD_STOP_SECS=0.8`, `VAD_CONFIDENCE=0.88`, `LLM_TEMPERATURE=0.2`, `KB_TOP_K=2`, `TTS_SPEED=1.0`). Dù latency trung bình cao hơn baseline #0 khoảng 0.97s (do chờ im lặng 0.8s thay vì 0.2s), sự đánh đổi này là bắt buộc để loại bỏ hoàn toàn hiện tượng Whisper hallucination do nhiễu nền và đạt độ chính xác **5/5** (và **22/22** khi chạy full CP5 với `mean = 2.192s`, `p90 = 2.828s`).

## 5. Failure policy

| Tình huống | Hành vi mong muốn | Đã kiểm tra? |
| --- | --- | --- |
| Câu hỏi ngoài tài liệu | Từ chối lịch sự, gợi ý hỏi chủ đề thời trang V-Style | Đã kiểm tra: 3/4 offline eval, 4/4 từ chối đúng khi chạy giọng nói end-to-end (giá vàng, thời tiết, iPhone, lịch chiếu phim) |
| STT nghe sai / câu mơ hồ | Hỏi lại một câu ngắn để làm rõ | Đã kiểm tra trong `transcript-4057e479`: khi STT nhận đoạn cụt `"Điều này là"`, bot lịch sự hỏi lại và gợi ý chủ đề |
| Người dùng ngắt lời (barge-in) | Bot dừng phát ngay và lắng nghe câu mới (`ALLOW_INTERRUPTIONS=true`) | Đã kiểm tra trong `transcript-92e57098` (câu #7, #14, #20 đều `interrupted: true`) và ghi hình trong video demo |
| Provider lỗi 401/429/timeout | `voice-agent check --online` báo lỗi rõ trước khi chạy; runtime đẩy `ErrorFrame` không crash server | Đã kiểm tra thực tế: phát hiện Deepgram 401 (`Deactivated token`) qua `check --online`, và `GroqSTTService Connection error` ở #3 không làm sập server |
| Người dùng im lặng lâu | Bot giữ im lặng chờ lượt tiếp theo, không tự phát tiếng | Đã kiểm tra ở cấu hình chốt #2 (`VAD_CONFIDENCE=0.88`): không còn tự kích hoạt khi im lặng |

## 6. Reproducibility

- **Môi trường đã kiểm chứng:** Python `3.12.10`, `pipecat-ai 1.18.0`, `google-genai 3.9.0`, Windows 10/11 64-bit, trình duyệt Chrome (WebRTC local `http://localhost:7860/client`), kết nối Wi-Fi gia đình tại Hà Nội.
- **Cấu hình chốt (`.env`):** `LLM_PROVIDER=google`, `LLM_MODEL=gemini-3.5-flash-lite`, `LLM_TEMPERATURE=0.2`, `LLM_MAX_TOKENS=300`, `STT_PROVIDER=groq`, `STT_MODEL=whisper-large-v3-turbo`, `TTS_PROVIDER=cartesia`, `TTS_VOICE=097283b8-f785-42e2-bbf0-83738e0be65a`, `TTS_SPEED=1.0`, `VAD_STOP_SECS=0.8`, `VAD_CONFIDENCE=0.88`, `KB_TOP_K=2`, `KB_MIN_SCORE=0.2`, `ALLOW_INTERRUPTIONS=true`.
- **Lệnh kiểm tra & tái lập:**
  ```powershell
  ruff check .
  pytest -q
  voice-agent eval
  voice-agent check --online
  voice-agent run
  voice-agent latency logs/transcript-*.jsonl
  ```
