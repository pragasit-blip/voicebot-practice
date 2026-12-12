# Conversation Design – OSUKA OCPS427-D1 Outbound Call

## 1. Call flow
```
precheck (code) ─ consent=no / owns saw ──► ไม่โทร (ไม่มีเสียงบอทเลย)
      │ ok
      ▼
ข้อความแรก (settings, พูดแทรกไม่ได้): "สวัสดีค่ะ คุณ{ชื่อ} ดิฉันเป็นผู้ช่วย AI จาก OSUKA ค่ะ ขอเวลาสักครู่ สะดวกคุยไหมคะ"
      │
      ├─ ไม่ใช่คนนี้ ──────────► WRONG_NUMBER → จบ
      ├─ ขอให้หยุด / โกรธ ──────► DO_NOT_CALL → จบภายใน 2 ตา
      ├─ ไม่สะดวกตอนนี้ ────────► ถามเวลา → CALLBACK / NOT_NOW → จบ
      ▼ สะดวก
consent=unknown? → ขออนุญาตก่อนเสนอ (ไม่อนุญาต → NOT_INTERESTED)
      ▼
แนะนำเลื่อย 1-2 ประโยค (ตามอาชีพ) → ถาม-ตอบจาก facts → ราคาจาก get_price
      │
      ├─ ถามเรื่องที่ไม่มีข้อมูล / ขอส่วนลด → book_callback (CALLBACK)
      ├─ คำค้าน → ตอบตามแบบด้านล่าง (เสนอได้ไม่เกิน 2 ครั้ง)
      ▼
log_outcome → คำลาครั้งเดียว → end_call   (max 180s ใน settings)
ลูกค้าวางสายเอง → post-call webhook บันทึกแทน (NOT_NOW / NO_ANSWER)
```

## 2. Where product knowledge lives
- `agent/product_facts.json` คัดจากหน้าเว็บด้วยมือ ใส่ใน system prompt ทั้งไฟล์ (หน้าเว็บสั้น จึงไม่ใช้ RAG ตอบเร็วกว่า)
- แบ่ง 3 กลุ่ม: **พูดได้** (ของในกล่อง, สเปก, ความยาวด้าม, วัสดุด้าม, แบตที่ใช้ได้, การใช้งาน, ความปลอดภัย),
  **ส่งต่อให้คน** (ประกัน, เวลาใช้งาน/ชาร์จ/อายุแบต, การส่ง, การจ่ายเงิน, ส่วนลด, ราคาแบตเมื่อซื้อแยก),
  **ห้ามพูด** (ยอดขาย/คนกำลังดู, ราคาเดิม 4,250, ส่วนลด LINE, คำโฆษณาที่ขัดกับสเปก เช่น น้ำหนัก 1.9-2.7 กก., "ตัดได้สูง 4 ม.", "4IN1", คำสัญญาเรื่องอนาคต "70+ สินค้า")
- ราคาไม่อยู่ใน prompt: อยู่ใน `ssw_price_list_synthetic.csv` อ่านผ่าน tool `get_price` เท่านั้น

## 3. How rules are enforced (not only in the prompt)
| Rule | Code / settings | Prompt | Check |
|---|---|---|---|
| 1. AI disclosure + good time | ข้อความแรกตายตัว, Interruptible ปิด | – | QA (เปิดดู transcript) |
| 2. Consent no / unknown | `rules.precheck()` ไม่เปิดสาย; ตัวแปร `consent` | ขออนุญาตก่อนเสนอ | pytest, CRM 409 |
| 3. Real prices & facts only | `get_price` อ่าน CSV; `validate_outcome` บล็อกราคาที่ไม่ตรงไฟล์ | facts + follow-up list | pytest, QA |
| 4. Stop → end ≤ 2 turns, DO_NOT_CALL | system tool `end_call`; enum outcome | กฎ "ขอให้หยุด" | QA |
| 5. Offer ≤ 2, call < 3 min | max duration 180s | นับการเสนอ | QA |
| Log every call | `log_outcome` + post-call webhook fallback | – | CRM, audit/ |
| Data integrity | `customer_id` = dynamic variable (AI แก้ไม่ได้), `X-Tool-Secret`, outcome normalisation | – | pytest |

## 4. Objection replies (Thai)
1. **"แพงไป"** – "เข้าใจค่ะ ราคานี้ได้ทั้งชุด มีแบตเตอรี่ 20V และสายชาร์จมาให้ด้วยค่ะ" (+ ถ้ามีแบต 20V: "และใช้กับแบต OSUKA 20V ที่มีอยู่แล้วได้เลยค่ะ") ไม่ลดราคา ถ้าขอส่วนลดให้เจ้าหน้าที่ติดต่อกลับ
2. **"มีอยู่แล้ว"** – "ขอบคุณค่ะ ถ้ามีอยู่แล้วก็ไม่รบกวนเรื่องนี้นะคะ" ไม่เสนอต่อ → NOT_INTERESTED
3. **"โทรมาทีหลัง"** – "ได้ค่ะ สะดวกให้ติดต่อกลับวันไหน เวลากี่โมงคะ" → CALLBACK (มีเวลา) / NOT_NOW (ไม่มีเวลา)

## 5. Known limits
- "เสนอไม่เกิน 2 ครั้ง" บังคับด้วย prompt อย่างเดียว ตรวจด้วยการทดสอบ QA ยังไม่มีตัวตรวจ transcript อัตโนมัติ
- ระหว่างสาย AI ยังพูดข้อมูลผิดได้ ป้องกันด้วย facts ที่คัดแล้ว + tool + การทดสอบ QA แต่ป้องกันไม่ได้ 100%
- post-call webhook ยังไม่ได้ตรวจลายเซ็น HMAC (ElevenLabs ส่งมาให้แล้ว) ต้องเพิ่มก่อนใช้งานจริง