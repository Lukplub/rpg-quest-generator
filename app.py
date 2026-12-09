import streamlit as st
import pandas as pd
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

# ==========================================
# 1. ตั้งค่าหน้าเว็บและข้อมูลผู้จัดทำ
# ==========================================
st.set_page_config(
    page_title="RPG Quest & NPC Generator",
    page_icon="⚔️",
    layout="wide"
)

# ส่วน Sidebar: รับข้อมูลตั้งค่าและแสดงชื่อนิสิตตามเงื่อนไขงาน
with st.sidebar:
    st.header("⚙️ ตั้งค่าแคมเปญเกม")
    
    # ⚠️ อย่าลืมเปลี่ยนเป็นชื่อ-นามสกุลและรหัสนิสิตของตัวเอง
    st.info("👤 **จัดทำโดย:** ชื่อ-นามสกุล (รหัสนิสิต)")
    st.divider()

    genre = st.selectbox(
        "แนวของโลก (Genre)",
        ["Dark Fantasy", "High Fantasy", "Cyberpunk / Sci-Fi", "Cosmic Horror", "Steampunk", "ไทยแฟนตาซี / พีเรียด"]
    )
    tone = st.selectbox(
        "บรรยากาศเรื่อง (Tone)",
        ["จริงจังและกดดัน (Gritty & Serious)", "ลึกลับชวนสืบสวน (Mystery & Intrigue)", "ผจญภัยแฟนตาซีคลาสสิก (Heroic)", "ตลกร้าย (Dark Comedy)"]
    )
    party_level = st.slider("ระดับเลเวลของผู้เล่น (Party Level)", min_value=1, max_value=20, value=5)
    num_quests = st.slider("จำนวนเควสต์ที่ต้องการสร้าง", min_value=3, max_value=10, value=5)

# ==========================================
# 2. กำหนดโครงสร้าง Output (Structured Schema)
# ==========================================
class QuestItem(BaseModel):
    quest_name: str = Field(description="ชื่อเควสต์ที่น่าดึงดูด")
    quest_type: str = Field(description="ประเภทภารกิจ เช่น ต่อสู้, สืบสวน, เจรจา, ลอบเร้น, ไขปริศนา")
    key_npc: str = Field(description="ชื่อตัวละคร NPC สำคัญ ลักษณะเด่น และตำแหน่ง")
    npc_motivation: str = Field(description="แรงจูงใจที่แท้จริงหรือความลับของ NPC")
    conflict_or_puzzle: str = Field(description="ปมปัญหา อุปสรรค หรือปริศนาหลักที่ผู้เล่นต้องเจอ")
    success_condition: str = Field(description="เงื่อนไขการผ่านเควสต์ (รองรับวิธีแก้ปัญหาหลากหลาย)")
    rewards: str = Field(description="ของรางวัล ไอเทม หรือผลกระทบต่อเนื้อเรื่องหลังจบเควสต์")

class QuestBoard(BaseModel):
    quests: list[QuestItem]

# ==========================================
# 3. ฟังก์ชันเรียกใช้ Google Gemini API
# ==========================================
def generate_rpg_quests(lore_text: str, genre: str, tone: str, level: int, count: int) -> pd.DataFrame:
    # ดึง API Key จาก Streamlit Secrets
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

    system_instruction = (
        "คุณคือ Lead Narrative Designer และ Game Master มืออาชีพ "
        "หน้าที่ของคุณคือวิเคราะห์ข้อมูลภูมิหลังโลก (World Lore) ที่ผู้ใช้ป้อนให้ "
        "สกัดเอาสถานที่ กลุ่มอำนาจ หรือปมขัดแย้งจากข้อความนั้น มาสร้างเป็นเควสต์ย่อยที่มีมิติ "
        "ไม่ซ้ำซาก มีความเชื่อมโยงกับบริบทโลก และเปิดโอกาสให้ผู้เล่นแก้ปัญหาได้มากกว่าแค่การต่อสู้ "
        "ตอบกลับเป็นภาษาไทยทั้งหมดด้วยสำนวนที่เหมาะกับเกม RPG"
    )

    user_prompt = f"""
    ข้อมูลตั้งต้นของแคมเปญ:
    - แนวเกม (Genre): {genre}
    - บรรยากาศ (Tone): {tone}
    - เลเวลเฉลี่ยปาร์ตี้: {level}
    - จำนวนเควสต์ที่ต้องการ: {count} เควสต์

    ข้อมูลภูมิหลังโลก / สถานการณ์ปัจจุบัน (World Lore Input):
    \"\"\"{lore_text}\"\"\"

    คำสั่ง: วิเคราะห์ข้อความภูมิหลังโลกด้านบน แล้วสร้างเควสต์จำนวน {count} เควสต์ที่สอดคล้องกับสถานที่ เหตุการณ์ หรือกลุ่มตัวละครในเนื้อเรื่อง
    """

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=QuestBoard,
            temperature=0.8,
        ),
    )

    # แปลงผลลัพธ์ JSON ผ่าน Pydantic และสร้างเป็น Pandas DataFrame
    parsed_data = QuestBoard.model_validate_json(response.text)
    df = pd.DataFrame([q.model_dump() for q in parsed_data.quests])

    # เปลี่ยนชื่อคอลัมน์ให้อ่านง่ายบนหน้าเว็บและในไฟล์ CSV
    df.columns = [
        "ชื่อเควสต์",
        "ประเภทภารกิจ",
        "NPC สำคัญ",
        "แรงจูงใจ/ความลับ NPC",
        "ปมปัญหา/ปริศนา",
        "เงื่อนไขสำเร็จ",
        "ของรางวัลและผลกระทบ"
    ]
    return df

# ==========================================
# 4. ส่วนแสดงผลหลัก (Main UI)
# ==========================================
st.title("⚔️ RPG Quest & Encounter Generator")
st.markdown("ป้อนข้อมูลภูมิหลังโลก (World Lore) หรือสถานการณ์ในเมืองเพื่อให้ AI วิเคราะห์และสร้างบอร์ดภารกิจพร้อมตารางข้อมูลสำหรับ Game Master")

# เก็บข้อมูลใน session_state เพื่อไม่ให้ตารางหายเวลากดปุ่มดาวน์โหลด
if "quest_df" not in st.session_state:
    st.session_state.quest_df = None

# ช่องรับ Input ข้อความยาวจากผู้ใช้
default_lore = (
    "เมืองท่าโอเรเลียกำลังเผชิญกับโรคระบาดประหลาดที่ทำให้ชาวเมืองนอนหลับไม่ตื่น "
    "สภาพ่อค้ากล่าวโทษว่าเป็นฝีมือของสมาคมนักเล่นแร่แปรธาตุใต้ดิน ขณะที่วิหารแห่งแสงกลับปิดประตูไม่ยอมรักษาคนนอกศาสนา "
    "นอกจากนี้ยังมีข่าวลือว่าเรือสินค้าลำล่าสุดที่เทียบท่ามาจากเกาะต้องห้ามได้ขนวัตถุโบราณบางอย่างเข้ามา"
)

lore_input = st.text_area(
    "📜 ข้อมูลภูมิหลังโลก / เรื่องย่อเหตุการณ์ (World Lore & Context):",
    value=default_lore,
    height=150,
    help="ยิ่งใส่รายละเอียดเกี่ยวกับเมือง กลุ่มอำนาจ หรือความขัดแย้งมากเท่าไร AI จะยิ่งสกัดข้อมูลมาสร้างเควสต์ได้สมจริงมากขึ้น"
)

if st.button("🎲 สร้างบอร์ดเควสต์ (Generate Quests)", type="primary"):
    if not lore_input.strip():
        st.warning("กรุณากรอกข้อมูลภูมิหลังโลกก่อนกดสร้างเควสต์")
    elif "GEMINI_API_KEY" not in st.secrets:
        st.error("ไม่พบ GEMINI_API_KEY ใน Streamlit Secrets กรุณาตั้งค่าก่อนใช้งาน")
    else:
        with st.spinner("กำลังวิเคราะห์บริบทโลกและออกแบบเควสต์..."):
            try:
                st.session_state.quest_df = generate_rpg_quests(
                    lore_text=lore_input,
                    genre=genre,
                    tone=tone,
                    level=party_level,
                    count=num_quests
                )
            except Exception as e:
                st.error(f"เกิดข้อผิดพลาดในการเชื่อมต่อ API: {e}")

# แสดงผลลัพธ์เมื่อมีข้อมูลอยู่ใน session_state
if st.session_state.quest_df is not None:
    df = st.session_state.quest_df
    st.divider()
    
    # ส่วนหัวและปุ่มดาวน์โหลด CSV
    col1, col2 = st.columns([3, 1])
    with col1:
        st.subheader("📋 ตารางสรุปเควสต์ (Quest DataFrame)")
    with col2:
        # ใช้ utf-8-sig เพื่อให้เปิดไฟล์ CSV ใน Microsoft Excel แล้วภาษาไทยไม่เพี้ยน
        csv_data = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="📥 ดาวน์โหลดเป็นไฟล์ CSV",
            data=csv_data,
            file_name="rpg_quests.csv",
            mime="text/csv",
            use_container_width=True
        )

    # แสดงผลรูปแบบตาราง Pandas DataFrame
    st.dataframe(df, use_container_width=True, hide_index=True)

    # แสดงผลรูปแบบการ์ดอ่านง่ายสำหรับ GM ใช้งานจริง
    st.subheader("📖 รายละเอียดเควสต์สำหรับ Game Master")
    for idx, row in df.iterrows():
        with st.expander(f"**{idx + 1}. {row['ชื่อเควสต์']}** — `[{row['ประเภทภารกิจ']}]`"):
            st.markdown(f"**👤 NPC สำคัญ:** {row['NPC สำคัญ']}")
            st.markdown(f"**🎭 แรงจูงใจ/ความลับ:** {row['แรงจูงใจ/ความลับ NPC']}")
            st.markdown(f"**🧩 ปมปัญหา/ปริศนา:** {row['ปมปัญหา/ปริศนา']}")
            st.markdown(f"**✅ เงื่อนไขสำเร็จ:** {row['เงื่อนไขสำเร็จ']}")
            st.markdown(f"**🎁 ของรางวัลและผลกระทบ:** {row['ของรางวัลและผลกระทบ']}")