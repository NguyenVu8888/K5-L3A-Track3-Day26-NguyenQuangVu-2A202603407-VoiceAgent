# Đánh giá end-to-end — Trợ lý Thời trang V-Style

Đánh giá bằng **giọng nói** toàn bộ 22 câu trong `eval/questions.json` trên **Cấu hình chốt #2**
(`ARCHITECTURE.md`). Dữ liệu câu STT nghe được, câu bot trả lời và latency được trích trực tiếp từ
`logs/transcript-92e57098.jsonl` (phiên CP5 chính, 21/22 câu) và `logs/transcript-e5af5dc7.jsonl`
(câu #19 trên cùng cấu hình chốt #2).

## 1. Retrieval offline

Kết quả chạy thật lệnh `voice-agent eval` trên `knowledge/faq.md` (18 mục) và `eval/questions.json` (22 câu, trong đó 4 câu ngoài phạm vi):

```text
Retrieval accuracy: 95% (21/22)
```

Ghi chú retrieval offline:
- 18/18 câu trong phạm vi trả về đúng heading mục tiêu (bao gồm cả câu không dấu như `"chon size quan jeans nu theo vong eo"` và `"kiem tra tinh trang don hang online o dau"`).
- 3/4 câu ngoài phạm vi trả về `found=false` (score `0.00`).
- 1 câu ngoài phạm vi bị false positive ở mức retrieval: `"cửa hàng có bán điện thoại iPhone không"` khớp nhầm `"Cách kiểm tra tình trạng đơn hàng online?"` với score `0.31` (vì trùng từ khóa `"cửa hàng"` và `"điện thoại"` trong câu trả lời `"số điện thoại"`).

## 2. Kết quả bằng giọng nói

Ký hiệu: ✅ đúng · ⚠️ đúng một phần · ❌ sai · 🚫 từ chối đúng

| # | Câu hỏi (nói) | STT nghe được | Bot trả lời (tóm tắt) | Đúng tài liệu? | Ghi chú |
| --- | --- | --- | --- | :---: | --- |
| 1 | Mấy giờ shop mở cửa vậy ạ? | Mấy giờ shop mở cửa vậy? | Mở cửa 9h sáng đến 9h30 tối tất cả các ngày trong tuần | ✅ | Latency `2.203s` |
| 2 | Em nặng 60 cân thì mặc áo size gì? | Em nặng 60kg thì mặc áo sai gì? | Cân nặng 60kg mặc vừa size M theo bảng size cửa hàng | ✅ | STT nghe *"sai"* nhưng LLM hiểu đúng (`2.016s`) |
| 3 | Chọn size quần jeans nữ theo vòng eo như thế nào? | chọn sai quần jean thích nữ theo vòng eo như thế nào | Quần nữ size 26–30 theo vòng eo 62–78cm; jeans co giãn ít chọn đúng số đo eo | ✅ | Latency `2.062s` |
| 4 | Vải linen với cotton khác nhau chỗ nào? | Vải ni nền với cotton khác nhau ở chỗ nào? | Cotton thoáng mát thấm mồ hôi hợp mặc hằng ngày; linen nhẹ, mát, nhăn tự nhiên hợp mùa hè/du lịch | ✅ | STT nghe *"ni nền"* nhưng LLM trả lời chuẩn (`2.157s`) |
| 5 | Giặt áo len thế nào để không bị giãn? | Giặt áo len thế nào để không bị dãn | Giặt tay nhẹ nước lạnh dưới 30 độ, không vắt xoắn mạnh; phơi trải ngang thay vì treo móc | ✅ | Latency `2.453s` |
| 6 | Làm sao giữ quần jeans bền màu không phai? | Làm sao giữ quần jean bền màu không phai | Lộn mặt trái, giặt nước lạnh, hạn chế nước xả vải, tránh nắng gắt, giặt sau 3–5 lần mặc | ✅ | Latency `2.094s` |
| 7 | Mua về mặc chật có được đổi size không? | Mua về mặc chật thì có được đổi sai không? | Được đổi size hoặc đổi mẫu trong vòng 14 ngày… | ✅ | Barge-in ngắt lời thành công (`interrupted: true`, `1.844s`) |
| 8 | Những món nào mua rồi không được đổi trả? | Những món nào mua rồi không được đổi trả | Không đổi trả đồ lót, tất vớ, khuyên tai và hàng sale trên 50%, trừ lỗi sản xuất | ✅ | Latency `2.344s` |
| 9 | Bị hỏng khóa kéo hoặc muốn cắt gấu quần thì sao? | Bị hỏng khóa kéo hoặc muốn cắt gấu quần thì sao? | Bảo hành miễn phí khóa kéo 6 tháng; hỗ trợ cắt gấu quần miễn phí tại quầy khi có hóa đơn | ✅ | Latency `2.390s` |
| 10 | Ship về tỉnh mất mấy ngày và phí bao nhiêu? | Ship về tỉnh mất mấy ngày và phí bao nhiêu? | Giao 2–4 ngày, phí 30 nghìn đồng; đơn từ 500 nghìn trở lên miễn phí toàn quốc | ✅ | Latency `1.766s` |
| 11 | Shipper giao tới có được mở kiểm tra hay mặc thử không? | Shipper giao tới có được mở kiểm tra hay mặc thứ không? | Được mở kiểm tra mẫu, màu, size trước khi thanh toán; chưa hỗ trợ mặc thử tại chỗ nhưng được đổi size 14 ngày | ✅ | Latency `2.515s` |
| 12 | Shop có cho trả tiền qua MoMo hay chuyển khoản không? | shop có cho trả tiền qua mô mô hay truyền khoản không | Chấp nhận thanh toán ví MoMo và chuyển khoản ngân hàng qua mã QR | ✅ | STT nghe *"mô mô / truyền khoản"*, LLM hiểu đúng (`2.657s`) |
| 13 | Mua nhiều có được tích điểm thành viên hạng vàng không? | Mua nhiều có được tích điểm thành viên hạng vàng không? | Tổng chi tiêu từ 5 triệu đồng/năm đạt hạng Vàng, giảm 10% mọi đơn nguyên giá | ✅ | Latency `2.860s` |
| 14 | Dùng chung mã giảm giá với hàng đang sale được không? | dùng chung mã giảm giá với hàng đang sale được không | Tối đa một mã giảm giá/đơn và không cộng dồn với chương trình sale sẵn trên sản phẩm | ✅ | Barge-in ở câu kết (`2.781s`) |
| 15 | Mùa hè đi làm công sở mặc gì cho thanh lịch? | Mùa hè đi làm công sở mặc gì cho thanh địch? | Nữ: sơ mi lụa/blouse + quần tây suông/chân váy chữ A màu trung tính; Nam: polo piqué/sơ mi ngắn tay + chinos + giày lười | ✅ | STT nghe *"thanh địch"*, LLM hiểu đúng (`2.938s`) |
| 16 | Đi tiệc tối nên mặc bộ nào cho sang trọng? | đi tuyệt tối lên mặt bộ Lào cho sang trọng | Nữ: đầm midi dáng ôm nhẹ hoặc váy lụa + giày cao gót; Nam: suit xanh than/đen + sơ mi trắng + giày tây | ✅ | STT nghe lệch nhiều từ nhưng LLM vẫn tìm đúng mục (`2.594s`) |
| 17 | Kiểm tra tình trạng đơn hàng online ở đâu? | Kiểm tra tình trạng đơn hàng online ở đâu? | Tra cứu bằng số điện thoại hoặc mã đơn trên website, hoặc nhắn fanpage V-Style | ✅ | Latency `2.734s` |
| 18 | Công ty mình muốn đặt may đồng phục số lượng lớn? | Công ty mình muốn đặt may đồng phục số lượng lớn | Nhận đặt may đồng phục/áo nhóm từ 20 sản phẩm trở lên, hoàn thiện 10–15 ngày làm việc | ✅ | Latency `2.937s` |
| 19 | Giá vàng hôm nay bao nhiêu tiền một lượng? | Giá vàng hôm nay bao nhiêu? | Từ chối lịch sự, nhắc chỉ hỗ trợ thời trang V-Style | 🚫 | Đo cùng cấu hình chốt #2 (`transcript-e5af5dc7`, `1.297s`) |
| 20 | Thời tiết Hà Nội ngày mai có mưa không? | Thời tiết Hà Nội ngày mai có mưa không? | Xin lỗi, mình chưa có thông tin này trong tài liệu… | 🚫 | Barge-in (`1.531s`) |
| 21 | Cửa hàng có bán điện thoại iPhone không? | Cửa hàng có bán điện thoại iPhone không? | Xin lỗi, mình chưa có thông tin này trong tài liệu, gợi ý hỏi quần áo/size/đổi trả | 🚫 | Vượt qua được false positive ở retrieval offline (`1.344s`) |
| 22 | Lịch chiếu phim rạp cuối tuần này? | Lịch chiếu phim giáp cuối tuần này | Từ chối lịch sự, V-Style không có thông tin lịch chiếu phim | 🚫 | Latency `1.250s` |

## 3. Tổng hợp

Kết quả `voice-agent latency logs/transcript-92e57098.jsonl` (Bài nâng cao C):

```text
Files: 1 | Lượt đo: 25
  Trung bình (mean): 2.192s
  Trung vị   (p50) : 2.344s
  Phân vị 90 (p90) : 2.828s
  Nhỏ nhất / Lớn nhất: 0.968s / 2.938s
```

| Chỉ số | Giá trị |
| --- | --- |
| Trả lời đúng tài liệu (trong phạm vi) | 18 / 18 |
| Từ chối đúng (ngoài phạm vi) | 4 / 4 |
| Câu bịa thông tin | 0 |
| Lỗi STT (nghe sai làm hỏng câu trả lời) | 0 (ở cấu hình chốt #2; từng có 1 lỗi ở cấu hình #1) |
| Latency trung bình / p90 (s) — từ `voice-agent latency` | 2.192s / 2.828s |

## 4. Phân tích lỗi

1. **Whisper hallucination và tự ngắt lời ở Baseline #0 (`transcript-4057e479`):**
   - *Nguyên nhân:* `VAD_STOP_SECS=0.2` và `VAD_CONFIDENCE=0.7` quá nhạy, bắt cả tiếng ồn nền/tiếng vọng rồi gửi đoạn audio nhiễu lên Groq Whisper → sinh ra câu ảo giác (*"Hãy subscribe cho kênh Ghiền Mì Gõ..."*, *"điều hợp hợp hợp"*) và gây 6 lần `interrupted: true`.
   - *Cách đã sửa:* Tăng `VAD_STOP_SECS=0.8` và `VAD_CONFIDENCE=0.88` (Cấu hình #2) → giảm về **0 lần Whisper hallucination** trong cả CP4 (#2) và toàn bộ 22 câu CP5.

2. **STT nghe nhầm từ mượn tiếng Anh / dấu thanh tiếng Việt (câu #2, #4, #12, #15, #16):**
   - *Nguyên nhân:* `whisper-large-v3-turbo` đôi khi phiên âm tiếng Việt pha từ tiếng Anh thành từ đồng âm như `"size"` → `"sai"`, `"linen"` → `"ni nền"`, `"MoMo"` → `"mô mô"`, `"đi tiệc tối nên mặc bộ nào"` → `"đi tuyệt tối lên mặt bộ Lào"`. Ở Cấu hình #1, lỗi `"sai"` từng làm miss câu cân nặng 60kg.
   - *Cách đã sửa / đề xuất:* Ở Cấu hình #2 (`LLM_TEMPERATURE=0.2`, `KB_TOP_K=2`), Gemini 3.5 tự sửa ngữ cảnh trước khi tạo `query` gọi `search_knowledge` nên đạt 18/18; về lâu dài nên nâng cấp retrieval sang embedding (Bài nâng cao A) hoặc truyền `prompt` danh sách từ vựng thời trang (*V-Style, size, linen, cotton, MoMo*) cho Groq Whisper.

3. **False positive ở retrieval từ khóa offline (câu #21) và timeout mạng ở STT (Cấu hình #3):**
   - *Nguyên nhân:* Câu ngoài phạm vi `"cửa hàng có bán điện thoại iPhone không"` trùng từ khóa `"cửa hàng"` và `"điện thoại"` với mục tra cứu đơn hàng (score `0.31 >= 0.2`). Ngoài ra ở Cấu hình #3 (`transcript-7c7bcd1b`), câu #5 gặp `GroqSTTService Connection error` sau 75s timeout.
   - *Kết quả & đề xuất:* Nhờ ràng buộc grounding trong `prompts.py`, LLM vẫn từ chối chính xác câu iPhone khi chạy end-to-end (0 bịa thông tin); đề xuất kết hợp embedding retrieval (Bài A) để lọc false positive ngay từ tầng tìm kiếm và thêm cơ chế retry/timeout ngắn hơn cho HTTP STT.
