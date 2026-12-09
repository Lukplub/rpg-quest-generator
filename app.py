import streamlit as st
import pandas as pd
from pydantic import BaseModel, Field
from google import genai
from google.genai import types


st.set_page_config(
    page_title="RPG Quest & NPC Generator",
    page_icon="⚔️",
    layout="wide"
)

st.markdown(
    """
    <style>
    [data-testid="stSidebar"] {
        background-color: #E3F2FD;
    }

    div.stButton > button[kind="primary"] {
        background-color: #1565C0;
        border-color: #1565C0;
        border-radius: 8px;
        font-weight: bold;
    }
    div.stButton > button[kind="primary"]:hover {
        background-color: #0D47A1;
        border-color: #0D47A1;
    }

    textarea {
        border-radius: 8px !important;
        border: 1px solid #CFD8DC !important;
    }
    </style>
    """,
    unsafe_allow_html=True
)

with st.sidebar:
    st.header("ตั้งค่า")
    
    st.info("จัดทำโดย: ธนภัทร ทองสุข \n\nรหัสนิสิต 6641054722)")
    st.divider()

    genre = st.selectbox(
        "**แนวของเนื้อเรื่อง**",
        ["Dark Fantasy", "High Fantasy", "Sci-Fi", "Cosmic Horror", "Steampunk", "Post-Apocalyptic", "Urban Fantasy", "Mystery/Thriller"]
    )
    tone = st.selectbox(
        "**บรรยากาศของการเล่น**",
        ["จริงจังเกมมิ่ง", "สบาย ๆ คลายเครียด", "ผจญภัยแบบคลาสสิก", "หักมุม"]
    )
    party_level = st.slider("**ระดับเลเวลของผู้เล่น**", min_value=1, max_value=20, value=5)
    num_quests = st.slider("**จำนวนภารกิจที่ต้องการสร้าง**", min_value=3, max_value=10, value=5)

class QuestItem(BaseModel):
    quest_name: str = Field(description="ชื่อเควสต์ที่น่าสนใจ")
    quest_type: str = Field(description="ประเภทภารกิจ เช่น ต่อสู้, สืบสวน, ผจญภัย, ไขปริศนา")
    recommended_level: str = Field(description="เลเวลที่แนะนำสำหรับทำภารกิจนี้ เช่น เลเวล 3-5")
    difficulty: str = Field(description="ระดับความยาก เช่น ง่าย, ปานกลาง, ยาก, ท้าทายสูง")
    synopsis: str = Field(description="บทเนื้อเรื่องย่อและที่มาที่ไปของภารกิจนี้")
    key_npc: str = Field(description="ชื่อตัวละคร NPC สำคัญ ลักษณะเด่น และตำแหน่ง")
    npc_motivation: str = Field(description="แรงจูงใจที่แท้จริงหรือความลับของ NPC")
    conflict_or_puzzle: str = Field(description="ปมปัญหา อุปสรรค หรือปริศนาหลักที่ผู้เล่นต้องเจอ")
    success_condition: str = Field(description="เงื่อนไขการผ่านภารกิจ (รองรับวิธีแก้ปัญหาหลากหลาย)")
    rewards: str = Field(description="ของรางวัล ไอเทม หรือผลกระทบต่อเนื้อเรื่องหลังจบเควสต์")

class QuestBoard(BaseModel):
    quests: list[QuestItem]


def generate_rpg_quests(lore_text: str, genre: str, tone: str, level: int, count: int) -> pd.DataFrame:
    client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

    system_instruction = (
        "คุณคือผู้ออกแบบเนื้อเรื่องของเกมระดับมืออาชีพ "
        "หน้าที่ของคุณคือวิเคราะห์ข้อมูลภูมิหลังเนื้อเรื่องโลกที่ผู้ใช้ป้อนให้ "
        "สกัดเอาสถานที่ กลุ่มผู้คน หรือปมขัดแย้งจากข้อความนั้น มาสร้างเป็นภารกิจย่อยที่น่าสนใจ "
        "ไม่ซ้ำซาก มีความเชื่อมโยงกับบริบทเนื้อเรื่องของผู้ใช้ และเปิดโอกาสให้ผู้เล่นแก้ปัญหาได้มากกว่าแค่การต่อสู้ "
        "ตอบกลับเป็นภาษาไทยทั้งหมดด้วยสำนวนที่เหมาะกับเกม RPG"
    )

    user_prompt = f"""
    ข้อมูลตั้งต้นของแคมเปญ:
    - แนวเกม (Genre): {genre}
    - บรรยากาศ (Tone): {tone}
    - เลเวลเฉลี่ยปาร์ตี้: {level}
    - จำนวนภารกิจที่ต้องการ: {count} ภารกิจ

    ข้อมูลภูมิหลังเนื้อเรื่องโลก / สถานการณ์ปัจจุบัน (Lore Input):
    \"\"\"{lore_text}\"\"\"

    คำสั่ง: วิเคราะห์ข้อความภูมิหลังโลกด้านบน แล้วสร้างภารกิจจำนวน {count} ภารกิจที่สอดคล้องกับสถานที่ เหตุการณ์ หรือกลุ่มตัวละครในเนื้อเรื่อง
    """

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=user_prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json",
            response_schema=QuestBoard,
            temperature=0.8,
        ),
    )

    parsed_data = QuestBoard.model_validate_json(response.text)
    df = pd.DataFrame([q.model_dump() for q in parsed_data.quests])

    df.columns = [
        "ชื่อภารกิจ",
        "ประเภทภารกิจ",
        "เลเวลที่แนะนำ",
        "ความยาก",
        "บทเนื้อเรื่องย่อ",
        "NPC สำคัญ",
        "แรงจูงใจของ NPC",
        "ปมปัญหาหลัก",
        "เงื่อนไขสำเร็จ",
        "ของรางวัลและผลกระทบ"
    ]
    return df

st.title("⚔️ RPG Quest & Encounter Generator ⚔️")
st.markdown("AI สำหรับสร้างภารกิจและเหตุการณ์ในเกม RPG สำหรับการผจญภัยในเกมสวมบทบาทของของคุณ \n\nป้อนข้อมูลภูมิหลังเนื้อเรื่องโลกของคุณ หรือสถานการณ์ที่เกิดขึ้นเพื่อให้ AI วิเคราะห์และสร้างบอร์ดภารกิจพร้อมตารางข้อมูลสำหรับผู้เล่น")

if "quest_df" not in st.session_state:
    st.session_state.quest_df = None

default_lore = (
    "เมืองหลวงจุฬาฯ ภายในอาณาจักรกรุงเทพฯ กำลังเผชิญกับโรคระบาดประหลาดที่ทำให้ชาวเมืองนอนหลับไม่ตื่น "
    "สมาคมพ่อค้าบอกว่าเป็นฝีมือของพวกพ่อมดนอกรีต ขณะที่นักวิชาการวังหลวงบอกว่าเป็นเพียงโรคระบาดธรรมชาติ "
    "นอกจากนี้ยังมีข่าวลือว่ามีขบวนการลึกลับที่ลักลอบขโมยตำราเวทมนตร์จากหอสมุดเทวาลัยที่วังหลวง"
)

lore_input = st.text_area(
    "**ข้อมูลเนื้อเรื่องภูมิหลังโลก / เรื่องย่อเหตุการณ์:**",
    value=default_lore,
    height=150,
    help="ยิ่งใส่รายละเอียดเกี่ยวกับเมือง กลุ่มผู้คนที่เกี่ยวข้อง หรือความปมขัดแย้งมากเท่าไร AI จะยิ่งสกัดข้อมูลมาสร้างภารกิจได้สมจริงมากขึ้น"
)

if st.button("สร้างภารกิจ", type="primary"):
    if not lore_input.strip():
        st.warning("กรุณากรอกข้อมูลภูมิหลังเนื้อเรื่องก่อนกดสร้างภารกิจ")
    elif "GEMINI_API_KEY" not in st.secrets:
        st.error("ไม่พบ GEMINI_API_KEY ใน Streamlit Secrets กรุณาตั้งค่าก่อนใช้งาน")
    else:
        with st.spinner("กำลังวิเคราะห์บริบทโลกและออกแบบภารกิจ..."):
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

if st.session_state.quest_df is not None:
    df = st.session_state.quest_df
    st.divider()

    m1, m2, m3 = st.columns(3)
    m1.metric("จำนวนภารกิจที่สร้าง", f"{len(df)} เควสต์")
    m2.metric("แนวโลก (Genre)", genre)
    m3.metric("เลเวลเฉลี่ยปาร์ตี้", f"Lv. {party_level}")

    col1, col2 = st.columns([3, 1])
    with col1:
        st.subheader("ตารางสรุปภารกิจทั้งหมด")
    with col2:
        csv_data = df.to_csv(index=False).encode("utf-8-sig")
        st.download_button(
            label="ดาวน์โหลดเป็นไฟล์ CSV",
            data=csv_data,
            file_name="rpg_quests.csv",
            mime="text/csv",
            use_container_width=True
        )

    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("รายละเอียดภารกิจสำหรับผู้เล่น")
    for idx, row in df.iterrows():
        with st.expander(f"**{idx + 1}. {row['ชื่อภารกิจ']}** — `[{row['ประเภทภารกิจ']}]`"):
            st.markdown(f"**เลเวลที่แนะนำ:** {row['เลเวลที่แนะนำ']}")
            st.markdown(f"**ความยาก:** {row['ความยาก']}")
            st.markdown(f"**บทเนื้อเรื่องย่อ:** {row['บทเนื้อเรื่องย่อ']}")
            st.markdown(f"**NPC สำคัญ:** {row['NPC สำคัญ']}")
            st.markdown(f"**แรงจูงใจของ NPC:** {row['แรงจูงใจของ NPC']}")
            st.markdown(f"**ปมปัญหาหลัก:** {row['ปมปัญหาหลัก']}")
            st.markdown(f"**เงื่อนไขสำเร็จ:** {row['เงื่อนไขสำเร็จ']}")
            st.markdown(f"**ของรางวัลและผลกระทบ:** {row['ของรางวัลและผลกระทบ']}")