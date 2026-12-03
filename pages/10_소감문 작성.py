import streamlit as st
import requests
from datetime import datetime

# -----------------------------
# 페이지 설정 및 기본 디자인
# -----------------------------
st.markdown("""
<style>
    .main-title {
        font-size: 36px;
        font-weight: 800;
        color: #6C63FF;
        margin-bottom: 5px;
    }
    .sub-title {
        color: #777777;
        font-size: 16px;
        margin-bottom: 25px;
    }
    div.stButton > button {
        border-radius: 12px;
        font-weight: bold;
        min-height: 45px;
    }
    .word-box {
        padding: 12px;
        border-radius: 10px;
        background-color: #f5f5ff;
        margin-bottom: 8px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="main-title">✍️ AI 소감문 작성소</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">나의 경험과 생각을 담아 특별한 소감문을 만들어 보세요!</div>',
    unsafe_allow_html=True
)

# -----------------------------
# 세션 상태 초기화
# -----------------------------
if "editor_text" not in st.session_state:
    st.session_state.editor_text = ""

if "history" not in st.session_state:
    st.session_state.history = []

if "last_request" not in st.session_state:
    st.session_state.last_request = None

# -----------------------------
# Gemini API 호출 함수
# -----------------------------
def call_gemini(prompt):
    try:
        # Secrets에 gemini_api = "API 키" 형식으로 저장된 경우
        api_key = st.secrets["gemini_api"]

    except Exception:
        st.error(
            "API 키를 찾을 수 없습니다. "
            "Streamlit Cloud의 Settings → Secrets에서 "
            "gemini_api 항목을 확인해 주세요."
        )
        return None

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/gemini-2.5-flash:generateContent"
    )

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key
    }

    data = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.8,
            "maxOutputTokens": 4096
        }
    }

    try:
        response = requests.post(
            url,
            headers=headers,
            json=data,
            timeout=120
        )

        if response.status_code != 200:
            try:
                error_data = response.json()
                error_message = error_data.get("error", {}).get(
                    "message", response.text
                )
            except Exception:
                error_message = response.text

            st.error(f"Gemini API 오류 ({response.status_code})")
            st.code(error_message)
            return None

        result = response.json()

        candidates = result.get("candidates", [])

        if not candidates:
            st.error("AI가 답변을 생성하지 못했어요. 다시 시도해 주세요.")
            return None

        parts = candidates[0].get("content", {}).get("parts", [])
        answer = "\n".join(
            part.get("text", "")
            for part in parts
            if part.get("text")
        ).strip()

        if not answer:
            st.error("AI 응답에서 소감문 내용을 찾지 못했어요.")
            return None

        return answer

    except requests.exceptions.Timeout:
        st.error("응답 시간이 초과되었어요. 잠시 후 다시 시도해 주세요.")
        return None

    except requests.exceptions.RequestException as e:
        st.error(f"인터넷 연결 또는 API 요청 오류가 발생했어요: {e}")
        return None

    except Exception as e:
        st.error(f"예상하지 못한 오류가 발생했어요: {e}")
        return None


# -----------------------------
# 소감문에 활용할 단어 30개
# -----------------------------
word_categories = {
    "🌱 배움과 깨달음": {
        "통찰": "겉으로 드러난 것 너머의 의미를 깊이 이해함",
        "깨달음": "새로운 사실이나 의미를 알게 됨",
        "성장": "경험을 통해 이전보다 발전함",
        "시야": "세상이나 문제를 바라보는 관점",
        "내실": "겉모습보다 내용과 실력을 충실하게 다짐",
        "재발견": "이미 알고 있던 것에서 새로운 가치를 발견함"
    },
    "💗 감정과 태도": {
        "감명": "마음에 깊은 인상이나 감동을 받음",
        "벅차오름": "감정이나 기쁨이 가슴 가득 차오름",
        "경외감": "훌륭하거나 위대한 대상에 존경심을 느낌",
        "열정": "어떤 일에 적극적으로 몰입하는 마음",
        "진정성": "거짓 없이 진실한 마음으로 임하는 태도",
        "공감": "다른 사람의 생각이나 감정을 이해함"
    },
    "🤝 협력과 관계": {
        "연대": "공동의 목표를 위해 서로 힘을 모음",
        "시너지": "함께할 때 더 큰 효과를 만들어 냄",
        "조화": "서로 다른 요소가 균형 있게 어우러짐",
        "소통": "생각과 의견을 서로 주고받음",
        "동행": "같은 목표를 향해 함께 나아감",
        "배려": "상대방의 입장과 마음을 생각함"
    },
    "🔥 과정과 극복": {
        "시행착오": "시도와 실패를 거치며 방법을 찾아감",
        "인내": "어려움 속에서도 참고 견디는 마음",
        "전환점": "상황이나 생각이 크게 달라지는 계기",
        "도약": "한 단계 더 높은 수준으로 발전함",
        "성찰": "자신의 행동과 생각을 되돌아봄",
        "극복": "어려움이나 문제를 이겨 냄"
    },
    "🚀 다짐과 미래": {
        "밑거름": "앞으로의 발전에 도움이 되는 바탕",
        "원동력": "목표를 향해 나아가게 하는 힘",
        "이정표": "앞으로 나아갈 방향을 알려 주는 기준",
        "실천": "생각한 것을 실제 행동으로 옮김",
        "기약": "미래에 이루겠다고 약속하거나 다짐함",
        "발판": "더 높은 목표로 나아가기 위한 기반"
    }
}

# -----------------------------
# 기본 정보 입력
# -----------------------------
st.subheader("📝 1. 활동 정보 입력")

education_name = st.text_input(
    "교육명 또는 활동명",
    placeholder="예: 글로벌 해외탐방, 진로 특강, 요리 실습"
)

st.write("**원하는 소감문 글자 수를 선택해 주세요.**")

length_type = st.radio(
    "글자 수 설정 방식",
    ["기본 글자 수 선택", "직접 입력"],
    horizontal=True
)

if length_type == "기본 글자 수 선택":
    target_length = st.selectbox(
        "목표 글자 수",
        [300, 500, 800, 1000],
        index=1
    )
else:
    target_length = st.number_input(
        "목표 글자 수",
        min_value=100,
        max_value=5000,
        value=500,
        step=100
    )

st.divider()

# -----------------------------
# 단어 선택
# -----------------------------
st.subheader("💡 2. 소감문에 넣을 단어 선택")

st.write(
    "소감문에 담고 싶은 단어를 골라 보세요. "
    "**최소 5개, 최대 20개**까지 선택할 수 있어요."
)

selected_words = []

for category, words in word_categories.items():
    with st.expander(category, expanded=True):
        for word, description in words.items():
            checked = st.checkbox(
                f"**{word}** — {description}",
                key=f"word_{word}"
            )

            if checked:
                selected_words.append(word)

st.caption(f"현재 선택한 단어: {len(selected_words)}개 / 20개")

if len(selected_words) > 20:
    st.warning("단어는 최대 20개까지만 선택할 수 있어요.")

elif len(selected_words) < 5:
    st.info(f"단어를 {5 - len(selected_words)}개 더 선택해 주세요.")

st.divider()

# -----------------------------
# 개인 소감 입력
# -----------------------------
st.subheader("💬 3. 나의 생각과 경험")

personal_opinion = st.text_area(
    "활동하면서 느낀 점이나 기억에 남는 경험을 적어 주세요. (선택)",
    placeholder=(
        "예: 평소에 몰랐던 내용을 새롭게 알게 되었다. "
        "직접 참여해 보니 생각보다 어려웠지만 재미있었다."
    ),
    height=150
)

st.caption("이 항목은 선택 사항이에요. 작성하지 않아도 소감문을 만들 수 있어요.")

st.divider()

# -----------------------------
# 프롬프트 생성 함수
# -----------------------------
def make_prompt(
    education,
    length,
    words,
    opinion,
    previous_text="",
    revision_request=""
):
    prompt = f"""
너는 학생들의 활동 소감문 작성을 도와주는 글쓰기 전문가야.

다음 조건에 맞춰 자연스럽고 진정성 있는 한국어 소감문을 작성해 줘.

[활동 정보]
활동명: {education}

[목표 글자 수]
약 {length}자

[반드시 활용할 단어]
{", ".join(words)}

[학생이 직접 작성한 생각과 경험]
{opinion if opinion.strip() else "학생이 별도의 생각을 입력하지 않았으므로 활동명과 선택 단어를 바탕으로 일반적인 소감문을 작성해 줘."}

[작성 조건]
1. 학생이 직접 경험하고 느낀 것처럼 자연스럽게 작성해 줘.
2. 선택한 단어를 문맥에 맞게 모두 활용해 줘.
3. 단어를 억지로 나열하지 말고 문장 속에 자연스럽게 녹여 줘.
4. 도입, 활동 내용과 배운 점, 느낀 점, 앞으로의 다짐이 자연스럽게 이어지도록 해 줘.
5. 지나치게 과장하거나 거창한 표현은 피하고 학생다운 진솔한 문체를 사용해 줘.
6. 입력하지 않은 구체적인 경험이나 사실을 실제로 있었던 일처럼 만들어 내지 마.
7. 제목은 작성하지 말고 소감문 본문만 출력해 줘.
8. 목표 글자 수에 최대한 가깝게 작성해 줘.
"""

    if previous_text:
        prompt += f"""

[기존 소감문]
{previous_text}

[수정 요청]
{revision_request if revision_request.strip() else "기존 글을 참고하여 더 자연스럽고 완성도 높은 소감문으로 다시 작성해 줘."}

기존 글의 핵심 내용과 학생의 생각은 유지하면서 수정해 줘.
"""

    return prompt


# -----------------------------
# 소감문 생성
# -----------------------------
st.subheader("✨ 4. AI 소감문 만들기")

if st.button("🚀 소감문 작성하기", type="primary", use_container_width=True):

    if not education_name.strip():
        st.warning("교육명 또는 활동명을 입력해 주세요.")

    elif len(selected_words) < 5:
        st.warning("단어를 최소 5개 선택해 주세요.")

    elif len(selected_words) > 20:
        st.warning("단어는 최대 20개까지만 선택할 수 있어요.")

    else:
        prompt = make_prompt(
            education_name,
            target_length,
            selected_words,
            personal_opinion
        )

        with st.spinner("AI가 소감문을 작성하고 있어요... 잠시만 기다려 주세요! ✍️"):
            result = call_gemini(prompt)

        if result:
            st.session_state.editor_text = result

            st.session_state.last_request = {
                "education": education_name,
                "length": target_length,
                "words": selected_words,
                "opinion": personal_opinion
            }

            st.session_state.history.append({
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "education": education_name,
                "text": result
            })

            st.success("소감문 작성이 완료되었어요!")

# -----------------------------
# 결과 편집 및 재작성
# -----------------------------
if st.session_state.editor_text:

    st.divider()
    st.subheader("📄 5. 완성된 소감문")

    st.write("AI가 작성한 내용을 직접 수정할 수 있어요.")

    edited_text = st.text_area(
        "소감문 편집하기",
        value=st.session_state.editor_text,
        height=350,
        key="result_editor"
    )

    st.session_state.editor_text = edited_text

    char_count = len(edited_text)

    col1, col2 = st.columns(2)

    with col1:
        st.metric("현재 글자 수", f"{char_count}자")

    with col2:
        if st.session_state.last_request:
            goal = st.session_state.last_request["length"]
            st.metric("목표 글자 수", f"{goal}자")

    # 복사용 코드 영역
    st.caption("아래 소감문 영역의 복사 아이콘을 누르면 내용을 복사할 수 있어요.")
    st.code(edited_text, language=None)

    # TXT 다운로드
    st.download_button(
        label="📥 소감문 TXT 파일 다운로드",
        data=edited_text.encode("utf-8-sig"),
        file_name="활동_소감문.txt",
        mime="text/plain",
        use_container_width=True
    )

    st.divider()

    # 재작성 기능
    st.subheader("🔄 6. AI에게 다시 수정 요청하기")

    revision_request = st.text_area(
        "어떤 부분을 바꾸고 싶나요?",
        placeholder=(
            "예: 더 진솔한 느낌으로 작성해 줘.\n"
            "예: 배운 점을 더 자세하게 작성해 줘.\n"
            "예: 마지막 다짐을 더 인상적으로 바꿔 줘."
        ),
        height=100
    )

    if st.button("🔄 수정 요청하고 다시 작성하기", use_container_width=True):

        if not st.session_state.last_request:
            st.warning("먼저 소감문을 작성해 주세요.")

        else:
            info = st.session_state.last_request

            prompt = make_prompt(
                info["education"],
                info["length"],
                info["words"],
                info["opinion"],
                previous_text=st.session_state.editor_text,
                revision_request=revision_request
            )

            with st.spinner("요청한 내용을 반영하고 있어요..."):
                result = call_gemini(prompt)

            if result:
                st.session_state.editor_text = result

                st.session_state.history.append({
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "education": info["education"],
                    "text": result
                })

                st.success("수정된 소감문이 완성되었어요!")
                st.rerun()

# -----------------------------
# 작성 기록
# -----------------------------
st.divider()
st.subheader("🗂️ 7. 소감문 작성 기록")

if st.session_state.history:

    for i, item in enumerate(reversed(st.session_state.history)):
        with st.expander(
            f"📌 {item['education']} - {item['time']}"
        ):
            st.write(item["text"])

            if st.button("이 소감문 불러오기", key=f"load_{i}"):
                st.session_state.editor_text = item["text"]
                st.rerun()

    st.caption(
        "작성 기록은 현재 접속 세션에 저장돼요. "
        "페이지를 새로 시작하거나 서버가 재시작되면 사라질 수 있어요."
    )

else:
    st.info("아직 작성한 소감문이 없어요. 첫 소감문을 만들어 보세요!")

# -----------------------------
# 하단 안내
# -----------------------------
st.divider()

st.caption(
    "✍️ AI가 작성한 소감문은 초안이에요. "
    "실제 경험과 다른 내용이 없는지 확인하고 나만의 표현으로 수정해 주세요."
)
