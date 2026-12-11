# OSUKA Thai Voicebot – Outbound Sales Call (OCPS427-D1)

**Demo video (2–3 min):** [ดูคลิป](https://drive.google.com/file/d/1qf8cmTSZsrT4_pXhVnCl7dPOAyWRog0t/view?usp=sharing)  
**Transcript:** [`docs/demo/transcript.md`](docs/demo/transcript.md)  
**เวลาลงมือทำ:** ~7 ชม. (ดู [`TIMELOG.md`](TIMELOG.md))

บอทเสียงภาษาไทยที่โทรหาลูกค้าเดิม 1 สาย เพื่อแนะนำเลื่อยตัดกิ่งสูงไร้สาย OCPS427-D1
บังคับกฎสำคัญ (consent, ราคา, หยุดเมื่อลูกค้าขอ) ด้วยโค้ดและ settings ไม่ใช่แค่ใน prompt

## Architecture
Browser (test console) → ElevenLabs Agent (STT → LLM → TTS) → webhook tools ผ่าน ngrok
→ FastAPI rule server (localhost:8000) → Mock CRM (localhost:8099)
หลังวางสาย: ElevenLabs post-call webhook → FastAPI → บันทึกแทนถ้าบอทยังไม่ได้บันทึก

| ไฟล์ | หน้าที่ |
|---|---|
| `app/rules.py` | กฎทั้งหมด ไม่มี AI: ตรวจก่อนโทร, ราคาจาก CSV, ตรวจก่อนส่ง CRM |
| `app/server.py` | tools (`get_price`, `log_outcome`, `book_callback`), post-call webhook, test console |
| `app/console.html` | หน้าทดสอบ: เลือกลูกค้า → ผลตรวจก่อนโทร → คุย → ผลใน CRM |
| `agent/prompt_th.md` | system prompt ของ agent |
| `agent/product_facts.json` | ข้อมูลสินค้าที่คัดจากหน้าเว็บ |
| `call.py` | โทรจากลูกค้า 1 แถว: `python call.py C001` |
| `start.bat` | เปิดทุกอย่างในคลิกเดียว (Windows) |
| `tests/` | pytest |

## Requirements
- Python 3.10+, ngrok, บัญชี ElevenLabs
- `pip install fastapi uvicorn httpx python-dotenv pytest`

## Setup
1. `copy .env.example .env` แล้วใส่ค่า:
   - `ELEVENLABS_AGENT_ID` – ID ของ agent
   - `TOOL_SECRET` – ค่าเดียวกับ secret `X-Tool-Secret` ของ tools ใน ElevenLabs
   - `WEBHOOK_SECRET` – secret ของ post-call webhook
   - `CRM_URL=http://127.0.0.1:8099`
2. ElevenLabs agent: ภาษา Thai, ข้อความแรกตายตัว (ปิด Interruptible), เปิด End conversation,
   max duration 180s, webhook tools 3 ตัวชี้ไปที่ URL ของ ngrok (`/tools/...`),
   post-call webhook ชี้ไปที่ `/webhook/post-call`, prompt จาก `agent/prompt_th.md`

## Run
**Windows: ดับเบิลคลิก `start.bat`** (เปิด CRM, rule server, ngrok และหน้าคอนโซลให้ครบ)

หรือรันเองทีละ terminal:
```powershell
# 1. Mock CRM
cd data ; python ssw_mock_crm_server.py
# 2. Rule server
python -m uvicorn app.server:app --port 8000
# 3. Tunnel
ngrok http 8000
```
เปิด http://127.0.0.1:8000/ → เลือกลูกค้า → เริ่มสาย หรือ `python call.py C001`

## Tests
```powershell
python -m pytest -q   # 15 passed
```

## Assumptions
- `product_offered` คือสินค้าของแคมเปญ (OCPS427-D1) CRM บังคับให้กรอกทุกครั้ง
  แม้สายที่ไม่ได้เสนอขาย (ไม่รับสาย, วางสายก่อน, เบอร์ผิด)
- ไม่โทรหาลูกค้าที่มีเลื่อยแล้ว (C024, C029) เพราะมีสินค้าให้เสนอได้ตัวเดียว
- ไม่พูดราคาเดิม 4,250 บาท และส่วนลดผ่าน LINE เพราะไม่มีจำนวนหรือวันหมดเขต
- ข้อมูลในหน้าเว็บที่ขัดกันเอง ยึดตารางสเปก (น้ำหนัก 2.63/3.01 กก., ด้ามยาวสุด 3.00 ม.)
- แบต OCB-204 เสนอเป็นของเสริมเท่านั้น และไม่เสนอให้ลูกค้าที่มีแบตนี้แล้ว

## Docs
- [`docs/design.md`](docs/design.md) – conversation design (1 หน้า)
- [`docs/qa_results.md`](docs/qa_results.md) – ตาราง QA และสิ่งที่เจอและแก้
- [`docs/notes.md`](docs/notes.md) – stack, ต้นทุนต่อสาย, ความเสี่ยง, การใช้ AI
- [`docs/demo/transcript.md`](docs/demo/transcript.md) – transcript ของสายในคลิปเดโม
- [`TIMELOG.md`](TIMELOG.md) – เวลาที่ใช้