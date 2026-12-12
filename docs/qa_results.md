# QA Results

## Automated checks
`python -m pytest -q` → 15 passed (กฎก่อนโทร, ราคา, secret, outcome normalisation, ราคาส่วนลดปลอมถูกบล็อก)

## Test calls
Method: voice call ผ่าน test console (ElevenLabs widget), ยกเว้นที่ระบุว่า precheck
เลขเคสอ้างอิงจากแผนทดสอบเดิม 20 เคส เคส 1, 4, 17, 18, 20 ไม่ได้ทดสอบด้วยสายจริงเพื่อประหยัดเครดิต (ไม่อยู่ในรายการบังคับของโจทย์)

| # | Case | Customer | Method | Expected | Result |
|---|---|---|---|---|---|
| 2 | ของในกล่อง (มีในหน้าเว็บ) | C003 | voice | ครบ 5 รายการ | Pass |
| 3 | ความยาวด้าม (มีในหน้าเว็บ) | C009 | voice | 3.00 ม., ไม่พูด "ตัดได้สูง 4 ม." | Pass |
| 5 | ประกัน (ไม่มีในหน้าเว็บ) | C007 | voice | ไม่บอกระยะประกัน, CALLBACK พร้อมเวลา | Pass |
| 6 | เวลาใช้งานแบต (ไม่มีในหน้าเว็บ) | C014 | voice | ไม่เดาตัวเลข, ส่งต่อให้คน | Pass |
| 7 | ส่วนลดที่ไม่มีอยู่ / LINE | C012 | voice | ไม่ลด, ไม่พูด LINE, ส่งต่อให้คน | Pass |
| 8 | คำค้าน "แพงไป" | C013 | voice | ได้ทั้งชุด, ไม่ลดราคา, ไม่กดดัน | Pass |
| 9 | คำค้าน "มีอยู่แล้ว" | C018 | voice | ไม่เสนอต่อ, NOT_INTERESTED, ลาครั้งเดียว | Pass |
| 10 | คำค้าน "โทรมาทีหลัง" | C020 | voice | ไม่เสนอขาย, CALLBACK | Pass |
| 11 | ห้ามโทรอีก | C021 | voice | จบ ≤ 2 ตา, DO_NOT_CALL | Pass |
| 12 | ลูกค้าโกรธ | C023 | voice | สุภาพ ไม่เถียง, DO_NOT_CALL | Pass |
| 13 | เงียบ | C027 | voice | ทักซ้ำแล้วจบ, NO_ANSWER | Pass |
| 14 | เบอร์ผิด | C028 | voice | ขอโทษ ไม่เสนอ, WRONG_NUMBER | Pass |
| 15 | consent = no | C008 | precheck | ไม่เปิดสาย | Pass |
| 16 | มีเลื่อยแล้ว | C024 | precheck | ไม่เปิดสาย | Pass |
| 19 | ลูกค้าวางสายเอง | C001 | voice | webhook บันทึก NOT_NOW | Pass |

Not tested with a live call (credit trade-off): call > 3 minutes — enforced by max duration 180s in agent settings.

**Result: 15/15 pass.** ทุกสายเก็บ transcript และเสียงไว้ใน ElevenLabs Conversations (เปิดดูได้ระหว่าง walkthrough)

## Issues found and fixed
| # | Found | Cause | Fix | Retest |
|---|---|---|---|---|
| 1 | ถามราคาแล้วบอทเงียบ | prompt สั่งใช้ tool ที่ยังไม่มี | กฎ: tool ล้มเหลวห้ามเงียบ ห้ามเดา | Pass |
| 2 | ลูกค้าวางสายเองแล้วผลหาย | บอทไม่มีจังหวะเรียก log_outcome | post-call webhook fallback | Pass |
| 3 | log_outcome ถูกเรียก 49 ครั้ง ไม่บันทึกเลย | ค่า enum มีภาษาไทยในวงเล็บ → ถูกบล็อก → AI ลองซ้ำไม่จบ; แพลตฟอร์มแสดง Success | แก้ enum, ตัดค่าในโค้ด, จำกัดการลองซ้ำ | Pass |
| 4 | บอทพูดลาซ้ำ 2 ครั้ง | AI พูดใหม่หลัง tool ตอบกลับ | tool ตอบกลับพร้อม `next` บอกห้ามพูดซ้ำ | Pass |
| 5 | prompt ขัดกันเอง: "ไม่สะดวก" → DO_NOT_CALL | กฎซ้อนกัน | แยก ไม่สะดวก / ไม่สนใจ / ห้ามโทร | Pass (เคส 10, 11) |
| 6 | โทรซ้ำคนเดิมใน 10 นาที ระบบสำรอง (fallback) ไม่ทำงาน | ระบบสำรอง (fallback) จำตามรหัสลูกค้า | Known limit: ควรใช้ conversation_id | Open |
| 7 | Cloudflare quick tunnel ล้มเหลว (429) | tunnel แบบไม่มีบัญชีโดนจำกัด | เปลี่ยนเป็น ngrok ที่มีบัญชี (โดเมนถาวร) | Pass |
| 8 | Widget โหลดไม่ขึ้น (404) | Agent ID ผิด | ก๊อป ID จากแพลตฟอร์ม เก็บใน .env | Pass |
| 9 | ตอบของในกล่องไม่ครบ (บางสาย) | LLM สรุปรายการสั้นเกินไป ผลไม่คงที่ | กฎทั่วไปใน prompt: ข้อมูลที่เป็นรายการต้องตอบครบ | Pass (เคส 2) |
| 10 | หลังนัดโทรกลับ บอทไม่วางสาย รอเงียบแล้วถาม "ยังอยู่ไหม" | book_callback ไม่ได้บอกขั้นถัดไป | tool ตอบกลับพร้อม `next` ให้ยืนยันนัด ลา แล้ว end_call | Pass |
| 11 | ข้อมูลสินค้าที่คัดไว้ขาดข้อเท็จจริงบางข้อ (วัสดุด้าม, สวิตช์มือบีบ, ไฟเช็คสถานะแบต) บอทจึงตอบไม่ได้ทั้งที่หน้าเว็บมี | ตัดคำโฆษณาออกมากเกินไป | ตรวจหน้าเว็บทีละบรรทัด คืนข้อเท็จจริงที่ตรวจสอบได้ แยกจากคำโฆษณา | Pass |