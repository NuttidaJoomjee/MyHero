# ระบบศาลจำลอง (Mock Trial) ด้วย Multi-Agent System

โปรเจกต์นี้คือการพัฒนาระบบ Multi-Agent ด้วย Google Agent Development Kit (ADK) เพื่อวิเคราะห์บุคคลหรือเหตุการณ์ในประวัติศาสตร์ในรูปแบบของ "ศาลจำลอง" โดยมีเป้าหมายเพื่อสร้างรายงานสรุปที่เป็นกลางที่สุดจากการสืบค้นข้อมูลที่มีมุมมองขัดแย้งกัน

## โครงสร้างและสถาปัตยกรรม (Architecture)

ระบบทำงานตามลำดับขั้นตอน (Sequential) โดยมี Agent หลัก (Root Agent) ชื่อ `mock_trial_court` ทำหน้าที่ควบคุมการทำงานของ Agent ย่อยต่างๆ ดังนี้:

```
mock_trial_court (Sequential)
│
├── 1. inquiry_agent (LlmAgent)
│
├── 2. investigation_agent (Parallel)
│    ├── admirer_agent (LlmAgent)
│    └── critic_agent (LlmAgent)
│
├── 3. trial_agent (Loop)
│    └── judge_agent (LlmAgent)
│
└── 4. verdict_agent (LlmAgent)
```

### ขั้นตอนการทำงาน

1.  **The Inquiry (ซักถาม)**
    *   **Agent:** `inquiry_agent`
    *   **ประเภท:** `LlmAgent`
    *   **หน้าที่:** เริ่มต้นการสนทนาและรับชื่อหัวข้อ (บุคคลหรือเหตุการณ์) จากผู้ใช้ จากนั้นบันทึกหัวข้อลงใน State ด้วย Key `topic`

2.  **The Investigation (สืบสวน)**
    *   **Agent:** `investigation_agent`
    *   **ประเภท:** `ParallelAgent`
    *   **หน้าที่:** ดำเนินการค้นหาข้อมูลแบบขนาน โดยมี Agent ย่อย 2 ตัว:
        *   `admirer_agent`: ใช้ `wikipedia_search` tool เพื่อค้นหาข้อมูลเกี่ยวกับ "ความสำเร็จและด้านบวก" ของหัวข้อ (`{topic?} achievements`) และบันทึกผลลัพธ์ลงใน State ด้วย Key `pos_data`
        *   `critic_agent`: ใช้ `wikipedia_search` tool เพื่อค้นหาข้อมูลเกี่ยวกับ "ข้อผิดพลาด, ด้านลบ, และข้อโต้แย้ง" (`{topic?} controversy`) และบันทึกผลลัพธ์ลงใน State ด้วย Key `neg_data`

3.  **The Trial & Review (พิจารณาคดี)**
    *   **Agent:** `trial_agent`
    *   **ประเภท:** `LoopAgent`
    *   **หน้าที่:** ทำการตรวจสอบข้อมูลที่รวบรวมมาซ้ำๆ จนกว่าจะสมบูรณ์ โดยมี `judge_agent` เป็นผู้ประเมิน
        *   `judge_agent`: ตรวจสอบข้อมูลใน State (`pos_data` และ `neg_data`)
        *   **Loop Logic:** หากข้อมูลฝั่งใดฝั่งหนึ่งมีน้อยเกินไปหรือไม่สมดุล Agent จะสั่งให้ `investigation_agent` กลับไปค้นหาข้อมูลเพิ่มเติมด้วย Keyword ที่เจาะจงขึ้น
        *   **Exit Condition:** เมื่อ `judge_agent` เห็นว่าข้อมูลทั้งสองฝั่งมีความสมดุลและเพียงพอแล้ว จะเรียกใช้ `exit_loop` tool เพื่อจบการทำงานในขั้นตอนนี้

4.  **The Verdict (ตัดสิน)**
    *   **Agent:** `verdict_agent`
    *   **ประเภท:** `LlmAgent`
    *   **หน้าที่:**
        *   รับข้อมูล `pos_data` และ `neg_data` จาก State
        *   สรุปรายงานเปรียบเทียบข้อเท็จจริงจากทั้งสองมุมมองอย่างเป็นกลาง
        *   ใช้ `save_report_to_file` tool เพื่อบันทึกรายงานฉบับสมบูรณ์เป็นไฟล์ `.txt`

### การจัดการ State (State Management)

ระบบใช้ Session State ของ ADK ในการส่งต่อข้อมูลระหว่าง Agent โดยมี Key ที่สำคัญดังนี้:
*   `topic`: หัวข้อที่ได้รับจากผู้ใช้
*   `pos_data`: ข้อมูลด้านบวกที่รวบรวมโดย `admirer_agent`
*   `neg_data`: ข้อมูลด้านลบที่รวบรวมโดย `critic_agent`

Agent ต่างๆ จะเข้าถึงข้อมูลเหล่านี้ผ่านการใช้ Templating (`{key?}`) ใน `instruction` ของตนเอง