
import streamlit as st
import google.generativeai as genai
from datetime import datetime

# ==========================================
# 1. 페이지 설정
# ==========================================

st.set_page_config(
    page_title="AI 소감문 작성소",
    page_icon="✍️",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background-color: #F7F8FC;
}

.main-title {
    font-size: 36px;
    font-weight: 800;
    color: #25324A;
    text-align: center;
    margin-bottom: 5px;
}

.sub-title {
    text-align: center;
    color: #7B8495;
    font-size: 16px;
    margin-bottom: 30px;
}

.stButton > button {
    border-radius: 10px;
    font-weight: 600;
    min-height: 42px;
}

div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 12px;
    border: 1px solid #E7EAF0;
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="main-title">✍️ AI 소감문 작성소</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="sub-title">나의 경험과 생각을 멋진 글로 완성해 보세요.</div>',
    unsafe_allow_html=True
)


# ==========================================
# 2. Gemini API 설정
# ==========================================

def get_api_key():

    try:
        return st.secrets["gamini_api"]["api"]

    except Exception:
        st.error(
            "Gemini API 키를 찾을 수 없습니다.\n\n"
            "Streamlit Secrets에서 "
            "gamini_api 아래 api 항목을 확인해 주세요."
        )
        return None


def generate_review(request, regenerate=False):

    api_key = get_api_key()

    if not api_key:
        return None

    try:

        # Gemini API 연결
        genai.configure(api_key=api_key)

        # Gemini 모델 설정
        model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            generation_config={
                "temperature": 0.8,
                "max_output_tokens": 4096
            }
        )

        education = request["education"]
        length = request["length"]
        words = request["words"]
        opinion = request["opinion"]

        word_text = ", ".join(words)

        if opinion.strip():
            opinion_text = opinion
        else:
            opinion_text = (
                "사용자가 개인 소감을 입력하지 않았습니다. "
                "교육명과 핵심 단어를 바탕으로 작성하되 "
                "실제로 경험하지 않은 구체적인 사실은 만들지 마세요."
            )

        regenerate_text = ""

        if regenerate:
            regenerate_text = """
            이전에 작성한 결과와 문장 구조 및 표현을 다르게 작성해 주세요.
            """

        prompt = f"""
너는 학생들의 교육 활동 소감문을 전문적으로 작성하는 작문 도우미야.

다음 정보를 활용해서 자연스럽고 진정성 있는
한국어 소감문을 작성해 줘.

[교육명]
{education}

[목표 글자 수]
약 {length}자 (공백 포함)

[반드시 활용할 핵심 단어]
{word_text}

[학생이 입력한 개인 소감]
{opinion_text}

[작성 조건]

1. 학생의 입장에서 1인칭으로 작성해 줘.
2. 교육을 통해 무엇을 배웠는지 구체적으로 표현해 줘.
3. 선택한 핵심 단어를 모두 자연스럽게 포함해 줘.
4. 단어를 억지로 나열하지 말고 문장에 녹여 줘.
5. 개인 소감이 있다면 가장 중요하게 반영해 줘.
6. 입력하지 않은 구체적인 경험은 지어내지 마.
7. 배운 점, 느낀 점, 성장한 점을 강조해 줘.
8. 마지막에는 앞으로의 다짐을 작성해 줘.
9. 학생다운 자연스러운 문체를 사용해 줘.
10. 지나치게 어려운 표현은 사용하지 마.
11. 목표 글자 수인 {length}자에 최대한 가깝게 작성해 줘.
12. 제목이나 작성 안내 없이 소감문 본문만 작성해 줘.

{regenerate_text}
"""

        with st.spinner("✨ Gemini가 소감문을 작성하고 있어요..."):

            response = model.generate_content(prompt)

        result = response.text.strip()

        if not result:
            st.error("AI가 소감문을 생성하지 못했습니다.")
            return None

        return result

    except Exception as e:

        st.error("소감문 작성 중 오류가 발생했습니다.")
        st.error(str(e))

        return None


# ==========================================
# 3. 핵심 단어 30개
# ==========================================

word_categories = {

    "📚 배움과 깨달음": {
        "통찰": "사물이나 현상을 꿰뚫어 보는 깊은 이해",
        "깨달음": "몰랐던 사실이나 이치를 새롭게 알게 된 순간",
        "성장": "이전보다 한 단계 더 발전한 자신의 모습",
        "시야": "세상을 바라보는 관점이나 생각이 넓어진 상태",
        "내실": "실력과 내면이 단단하게 채워진 상태",
        "재발견": "이미 알고 있던 대상의 새로운 가치를 찾아냄"
    },

    "❤️ 감정과 태도": {
        "감명": "깊은 감동을 받아 마음에 오래 남는 상태",
        "벅차오름": "기쁨이나 감동이 마음속에 가득 차오르는 느낌",
        "경외감": "대단한 대상 앞에서 느끼는 존경과 두려움",
        "열정": "온 마음을 다해 몰두하는 뜨거운 태도",
        "진정성": "꾸밈없이 진실하고 성실한 마음",
        "공감": "타인의 감정이나 상황을 깊이 이해하는 것"
    },

    "🤝 협력과 관계": {
        "연대": "여럿이 함께 뜻을 모아 서로 돕는 관계",
        "시너지": "함께할 때 더 큰 효과를 만들어 내는 경험",
        "조화": "서로 다른 생각이나 개성이 잘 어우러진 상태",
        "소통": "서로의 의견을 주고받으며 이해하는 과정",
        "동행": "같은 목표를 향해 함께 나아가는 관계",
        "배려": "상대를 먼저 생각하고 마음을 써 주는 태도"
    },

    "🔥 과정과 극복": {
        "시행착오": "실패와 도전을 반복하며 정답을 찾아가는 과정",
        "인내": "힘든 상황을 참고 견뎌내는 끈기",
        "전환점": "생각이나 태도가 크게 바뀌는 결정적 계기",
        "도약": "더 높은 단계로 발전하는 순간",
        "성찰": "자신의 행동이나 마음을 깊이 되돌아보는 태도",
        "극복": "눈앞에 닥친 어려움이나 한계를 이겨내는 것"
    },

    "🚀 다짐과 미래": {
        "밑거름": "앞으로의 성공을 위한 기초가 되는 경험",
        "원동력": "앞으로 나아가게 만드는 힘의 근원",
        "이정표": "앞으로 나아갈 방향을 알려주는 기준점",
        "실천": "배운 것을 실제 행동으로 옮기는 것",
        "기약": "다음 만남이나 새로운 도전을 약속하는 것",
        "발판": "더 높은 곳으로 나아가기 위해 딛는 기회"
    }
}


# ==========================================
# 4. 세션 상태 초기화
# ==========================================

if "draft_text" not in st.session_state:
    st.session_state.draft_text = ""

if "editor_text" not in st.session_state:
    st.session_state.editor_text = ""

if "history" not in st.session_state:
    st.session_state.history = []

if "last_request" not in st.session_state:
    st.session_state.last_request = None


# ==========================================
# 5. 교육명 입력
# ==========================================

st.subheader("📝 1. 교육 정보 입력")

education_name = st.text_input(
    "교육명",
    placeholder="예: 조리 실습 특강, 진로 교육, 해외탐방"
)


# ==========================================
# 6. 글자 수 설정
# ==========================================

st.subheader("🔢 2. 소감문 글자 수 설정")

length_mode = st.radio(
    "글자 수 설정 방식",
    ["기본 글자 수 선택", "직접 입력"],
    horizontal=True
)

if length_mode == "기본 글자 수 선택":

    target_length = st.selectbox(
        "원하는 글자 수",
        [300, 500, 800, 1000],
        index=1,
        format_func=lambda x: f"{x:,}자"
    )

else:

    target_length = st.number_input(
        "원하는 글자 수",
        min_value=100,
        max_value=5000,
        value=500,
        step=50
    )


# ==========================================
# 7. 개인 소감 입력
# ==========================================

st.subheader("💭 3. 나의 경험과 느낀 점")

personal_opinion = st.text_area(
    "자신의 소감을 간단하게 입력해 보세요. (선택사항)",
    placeholder=(
        "예: 평소 관심이 있던 분야에 대해 자세히 배울 수 있어서 좋았다. "
        "특히 직접 체험했던 활동이 기억에 남았다."
    ),
    height=130
)

st.caption(
    "자기 소감을 입력하지 않아도 AI가 작성할 수 있습니다."
)


# ==========================================
# 8. 핵심 단어 선택
# ==========================================

st.subheader("💡 4. 소감문에 들어갈 핵심 단어 선택")

st.write(
    "5개 카테고리에서 원하는 단어를 선택하세요."
)

st.info("최소 5개부터 최대 20개까지 선택할 수 있습니다.")

# 현재 선택된 단어 수 확인
def count_selected():

    count = 0

    for category, words in word_categories.items():

        for word in words:

            if st.session_state.get(f"word_{word}", False):
                count += 1

    return count


for category, words in word_categories.items():

    with st.expander(category, expanded=True):

        for word, description in words.items():

            current_count = count_selected()

            is_checked = st.session_state.get(
                f"word_{word}", False
            )

            disabled = current_count >= 20 and not is_checked

            st.checkbox(
                word,
                key=f"word_{word}",
                disabled=disabled
            )

            st.caption(description)


selected_words = []

for category, words in word_categories.items():

    for word in words:

        if st.session_state.get(f"word_{word}", False):
            selected_words.append(word)


st.markdown("---")

st.markdown(
    f"### 선택한 단어: {len(selected_words)} / 20개"
)

if len(selected_words) < 5:

    st.warning(
        f"최소 5개가 필요합니다. "
        f"{5 - len(selected_words)}개 더 선택해 주세요."
    )

else:

    st.success("단어 선택이 완료되었습니다!")


# ==========================================
# 9. 소감문 생성 및 재작성
# ==========================================

st.markdown("---")

col1, col2 = st.columns(2)

with col1:

    generate_button = st.button(
        "✨ 소감문 작성하기",
        type="primary",
        use_container_width=True
    )

with col2:

    regenerate_button = st.button(
        "🔄 다른 표현으로 다시 작성",
        disabled=st.session_state.last_request is None,
        use_container_width=True
    )


if generate_button:

    if not education_name.strip():

        st.error("교육명을 입력해 주세요.")

    elif len(selected_words) < 5:

        st.error("핵심 단어를 최소 5개 선택해 주세요.")

    elif len(selected_words) > 20:

        st.error("핵심 단어는 최대 20개까지 선택할 수 있습니다.")

    else:

        request_data = {
            "education": education_name,
            "length": int(target_length),
            "words": selected_words.copy(),
            "opinion": personal_opinion
        }

        result = generate_review(request_data)

        if result:

            st.session_state.last_request = request_data
            st.session_state.draft_text = result
            st.session_state.editor_text = result

            st.session_state.history.insert(
                0,
                {
                    "education": education_name,
                    "text": result,
                    "date": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    "length": int(target_length)
                }
            )

            st.success("소감문 작성이 완료되었습니다!")


if regenerate_button:

    request_data = st.session_state.last_request

    if request_data:

        result = generate_review(
            request_data,
            regenerate=True
        )

        if result:

            st.session_state.draft_text = result
            st.session_state.editor_text = result

            st.session_state.history.insert(
                0,
                {
                    "education": request_data["education"],
                    "text": result,
                    "date": datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    "length": request_data["length"]
                }
            )

            st.success("새로운 소감문을 작성했습니다!")


# ==========================================
# 10. 이전 기록 불러오기
# ==========================================

if st.session_state.history:

    st.markdown("---")

    st.subheader("🗂️ 5. 이전 작성 기록")

    history_options = [
        f"{item['education']} | {item['date']}"
        for item in st.session_state.history
    ]

    selected_history = st.selectbox(
        "불러올 소감문 선택",
        range(len(history_options)),
        format_func=lambda x: history_options[x]
    )

    if st.button("📂 선택한 소감문 불러오기"):

        selected_item = st.session_state.history[
            selected_history
        ]

        st.session_state.draft_text = selected_item["text"]
        st.session_state.editor_text = selected_item["text"]

        st.rerun()


# ==========================================
# 11. 결과 출력 및 수정
# ==========================================

if st.session_state.draft_text:

    st.markdown("---")

    st.subheader("📄 6. 완성된 소감문")

    st.caption(
        "아래 입력창에서 소감문을 자유롭게 수정할 수 있습니다."
    )

    edited_text = st.text_area(
        "소감문 편집",
        key="editor_text",
        height=350
    )

    actual_length = len(edited_text)

    if st.session_state.last_request:

        target = st.session_state.last_request["length"]

    else:

        target = 500

    st.markdown("### 📊 글자 수 확인")

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "현재 글자 수",
            f"{actual_length:,}자"
        )

    with col2:

        st.metric(
            "목표 글자 수",
            f"{target:,}자"
        )

    with col3:

        difference = actual_length - target

        st.metric(
            "목표와 차이",
            f"{difference:+,}자"
        )

    st.caption(
        "공백과 줄바꿈을 포함하여 계산합니다."
    )

    st.markdown("### 📋 소감문 복사")

    st.code(
        edited_text,
        language=None,
        wrap_lines=True
    )

    st.download_button(
        label="📥 TXT 파일 다운로드",
        data=edited_text.encode("utf-8-sig"),
        file_name="소감문.txt",
        mime="text/plain",
        use_container_width=True
    )


# ==========================================
# 12. 하단 안내
# ==========================================

st.markdown("---")

st.markdown(
    """
    <div style="
        text-align:center;
        color:#929AAA;
        padding:20px;
    ">
        ✍️ AI 소감문 작성소<br>
        나의 배움과 경험을 글로 기록하세요.
    </div>
    """,
    unsafe_allow_html=True
)
