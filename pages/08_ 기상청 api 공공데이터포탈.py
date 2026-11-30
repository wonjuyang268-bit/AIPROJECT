
import streamlit as st
import requests
import pandas as pd
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
from urllib.parse import unquote

# ==========================================
# 1. 기본 설정
# ==========================================

st.set_page_config(
    page_title="오늘의 날씨 | KMA Weather",
    page_icon="🌤️",
    layout="wide"
)

KST = ZoneInfo("Asia/Seoul")
KMA_URL = (
    "https://apis.data.go.kr/1360000/"
    "VilageFcstInfoService_2.0"
)

# 시도별 대표 기상청 격자 좌표 (nx, ny)
REGIONS = {
    "서울특별시": (60, 127),
    "부산광역시": (98, 76),
    "대구광역시": (89, 90),
    "인천광역시": (55, 124),
    "광주광역시": (58, 74),
    "대전광역시": (67, 100),
    "울산광역시": (102, 84),
    "세종특별자치시": (66, 103),
    "경기도": (60, 121),
    "강원특별자치도": (73, 134),
    "충청북도": (69, 107),
    "충청남도": (55, 106),
    "전북특별자치도": (63, 89),
    "전라남도": (51, 67),
    "경상북도": (91, 106),
    "경상남도": (90, 77),
    "제주특별자치도": (52, 38)
}

# 에어코리아에서 사용하는 시도 이름
AIR_NAMES = {
    "서울특별시": "서울",
    "부산광역시": "부산",
    "대구광역시": "대구",
    "인천광역시": "인천",
    "광주광역시": "광주",
    "대전광역시": "대전",
    "울산광역시": "울산",
    "세종특별자치시": "세종",
    "경기도": "경기",
    "강원특별자치도": "강원",
    "충청북도": "충북",
    "충청남도": "충남",
    "전북특별자치도": "전북",
    "전라남도": "전남",
    "경상북도": "경북",
    "경상남도": "경남",
    "제주특별자치도": "제주"
}

# ==========================================
# 2. 디자인
# ==========================================

st.markdown("""
<style>
.stApp {
    background: linear-gradient(180deg, #e5f5ff 0%, #f5fbff 55%, #ffffff 100%);
}
.main .block-container {
    max-width: 1150px;
    padding-top: 2rem;
}
.weather-box {
    background: linear-gradient(135deg, #75c9f5, #398edc);
    padding: 35px;
    border-radius: 25px;
    color: white;
    text-align: center;
    box-shadow: 0 8px 25px rgba(60,140,200,0.18);
}
.weather-box h1 {
    color: white;
    font-size: 65px;
    margin: 5px 0;
}
.weather-box p {
    color: white;
    font-size: 20px;
}
.info-box {
    background: white;
    padding: 20px;
    border-radius: 18px;
    text-align: center;
    border: 1px solid #dceefa;
    box-shadow: 0 4px 15px rgba(50,120,180,0.06);
}
.info-value {
    font-size: 25px;
    font-weight: bold;
    color: #247db9;
}
.section-title {
    color: #247db9;
    font-weight: bold;
    font-size: 24px;
}
div[data-testid="stMetric"] {
    background: white;
    padding: 15px;
    border-radius: 15px;
    border: 1px solid #dceefa;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. API 키
# ==========================================

try:
    KMA_KEY = unquote(str(st.secrets["kma_api"]).strip())
except Exception:
    st.error(
        "기상청 API 키를 찾을 수 없습니다. "
        "Streamlit Settings → Secrets에 "
        "kma_api를 설정해 주세요."
    )
    st.stop()

AIR_KEY = None
try:
    AIR_KEY = unquote(str(st.secrets["airkorea_api"]).strip())
except Exception:
    pass


# ==========================================
# 4. API 공통 호출 함수
# ==========================================

def call_kma(endpoint, params):
    url = f"{KMA_URL}/{endpoint}"

    params.update({
        "serviceKey": KMA_KEY,
        "pageNo": 1,
        "numOfRows": 1000,
        "dataType": "JSON"
    })

    response = requests.get(
        url,
        params=params,
        timeout=20
    )
    response.raise_for_status()

    data = response.json()
    header = data.get("response", {}).get("header", {})

    if header.get("resultCode") != "00":
        raise ValueError(
            header.get("resultMsg", "기상청 API 오류")
        )

    items = (
        data.get("response", {})
        .get("body", {})
        .get("items", {})
        .get("item", [])
    )

    if isinstance(items, dict):
        items = [items]

    return items


# ==========================================
# 5. 최신 단기예보 발표시각
# ==========================================

def get_forecast_base(now):
    base_times = [
        "0200", "0500", "0800", "1100",
        "1400", "1700", "2000", "2300"
    ]

    available_time = now - timedelta(minutes=10)

    for t in reversed(base_times):
        hour = int(t[:2])
        candidate = available_time.replace(
            hour=hour,
            minute=0,
            second=0,
            microsecond=0
        )

        if candidate <= available_time:
            return candidate.strftime("%Y%m%d"), t

    previous_day = available_time - timedelta(days=1)
    return previous_day.strftime("%Y%m%d"), "2300"


# ==========================================
# 6. 현재 기온 가져오기
# ==========================================

def get_current_weather(nx, ny, now):
    # 초단기실황은 매시 10분 이후 발표
    observation_time = now

    if now.minute < 10:
        observation_time -= timedelta(hours=1)

    base_date = observation_time.strftime("%Y%m%d")
    base_time = observation_time.strftime("%H00")

    items = call_kma(
        "getUltraSrtNcst",
        {
            "base_date": base_date,
            "base_time": base_time,
            "nx": nx,
            "ny": ny
        }
    )

    result = {
        item["category"]: item["obsrValue"]
        for item in items
    }

    return result


# ==========================================
# 7. 3일 예보 가져오기
# ==========================================

def get_forecast(nx, ny, now):
    base_date, base_time = get_forecast_base(now)

    items = call_kma(
        "getVilageFcst",
        {
            "base_date": base_date,
            "base_time": base_time,
            "nx": nx,
            "ny": ny
        }
    )

    df = pd.DataFrame(items)

    if df.empty:
        raise ValueError("예보 데이터가 없습니다.")

    df["fcstDate"] = pd.to_datetime(
        df["fcstDate"], format="%Y%m%d"
    )

    df["fcstDateTime"] = pd.to_datetime(
        df["fcstDate"].dt.strftime("%Y-%m-%d")
        + " "
        + df["fcstTime"].str.zfill(4),
        format="%Y-%m-%d %H%M"
    )

    pivot = df.pivot_table(
        index="fcstDateTime",
        columns="category",
        values="fcstValue",
        aggfunc="first"
    ).reset_index()

    pivot = pivot.sort_values("fcstDateTime")

    return pivot


# ==========================================
# 8. 날씨 상태 변환
# ==========================================

def weather_status(pty, sky):
    pty = str(pty)
    sky = str(sky)

    if pty == "1":
        return "🌧️ 비"
    elif pty == "2":
        return "🌨️ 비/눈"
    elif pty == "3":
        return "❄️ 눈"
    elif pty == "4":
        return "🌦️ 소나기"
    elif pty == "5":
        return "🌧️ 빗방울"
    elif pty == "6":
        return "🌨️ 빗방울/눈날림"
    elif pty == "7":
        return "❄️ 눈날림"

    if sky == "1":
        return "☀️ 맑음"
    elif sky == "3":
        return "⛅ 구름 많음"
    elif sky == "4":
        return "☁️ 흐림"

    return "🌤️ 날씨 정보 없음"


# ==========================================
# 9. 미세먼지 가져오기 (에어코리아)
# ==========================================

def get_air_quality(region):
    if not AIR_KEY:
        return None, None, "API 키 미설정"

    url = (
        "https://apis.data.go.kr/B552584/"
        "ArpltnInforInqireSvc/"
        "getCtprvnRltmMesureDnsty"
    )

    params = {
        "serviceKey": AIR_KEY,
        "returnType": "json",
        "numOfRows": 100,
        "pageNo": 1,
        "sidoName": AIR_NAMES[region],
        "ver": "1.0"
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=20
        )
        response.raise_for_status()

        data = response.json()
        items = (
            data.get("response", {})
            .get("body", {})
            .get("items", [])
        )

        if not items:
            return None, None, "측정 데이터 없음"

        def average_value(key):
            values = []

            for item in items:
                value = item.get(key)

                if value not in [None, "-", ""]:
                    try:
                        values.append(float(value))
                    except (ValueError, TypeError):
                        pass

            if not values:
                return None

            return round(sum(values) / len(values))

        pm10 = average_value("pm10Value")
        pm25 = average_value("pm25Value")

        return pm10, pm25, "정상"

    except Exception:
        return None, None, "조회 실패"


def dust_status(value):
    if value is None:
        return "정보 없음"

    if value <= 30:
        return "😊 좋음"
    elif value <= 80:
        return "🙂 보통"
    elif value <= 150:
        return "😷 나쁨"
    return "🚨 매우 나쁨"


# ==========================================
# 10. 예보 시간대별 표 만들기
# ==========================================

def make_forecast_table(df, now):
    periods = {
        "아침 🌅": (6, 10),
        "정오 ☀️": (11, 15),
        "저녁 🌙": (17, 21)
    }

    rows = []

    for day_offset in range(3):
        target_date = (now + timedelta(days=day_offset)).date()

        row = {
            "날짜": target_date.strftime("%m월 %d일")
        }

        for period, (start, end) in periods.items():
            selected = df[
                (df["fcstDateTime"].dt.date == target_date)
                & (df["fcstDateTime"].dt.hour >= start)
                & (df["fcstDateTime"].dt.hour <= end)
            ].copy()

            # 오늘의 이미 지난 시간대는 제외
            if day_offset == 0:
                selected = selected[
                    selected["fcstDateTime"] >= now
                ]

            if selected.empty:
                row[period] = "예보 없음"
                continue

            # 해당 시간대 중 정중앙에 가까운 예보 선택
            middle = (start + end) / 2
            selected["distance"] = abs(
                selected["fcstDateTime"].dt.hour - middle
            )

            item = selected.sort_values(
                "distance"
            ).iloc[0]

            temp = item.get("TMP", "-")
            sky = item.get("SKY", "1")
            pty = item.get("PTY", "0")
            pop = item.get("POP", "-")
            reh = item.get("REH", "-")
            wsd = item.get("WSD", "-")

            status = 
weather_status(
    current.get("PTY", "0"),
    current_sky
)
  
            time_text = item["fcstDateTime"].strftime("%H:%M")

            row[period] = (
                f"{time_text} | {status}\n"
                f"🌡️ {temp}℃\n"
                f"🌧️ 강수 {pop}%\n"
                f"💧 습도 {reh}%\n"
                f"💨 풍속 {wsd}m/s"
            )

        rows.append(row)

    return pd.DataFrame(rows)


# ==========================================
# 11. 메인 화면
# ==========================================

st.markdown(
    "<h1 style='text-align:center;color:#247db9;'>"
    "🌤️ 오늘의 날씨</h1>",
    unsafe_allow_html=True
)

st.markdown(
    "<p style='text-align:center;color:#6086a5;'>"
    "기상청 실시간 날씨와 3일 예보를 확인해 보세요!</p>",
    unsafe_allow_html=True
)

st.divider()

# 지역 선택
col1, col2 = st.columns([3, 1])

with col1:
    region = st.selectbox(
        "📍 날씨를 확인할 지역을 선택하세요.",
        list(REGIONS.keys())
    )

with col2:
    st.write("")
    st.write("")
    refresh = st.button(
        "🔄 날씨 새로고침",
        use_container_width=True
    )

nx, ny = REGIONS[region]
now = datetime.now(KST)

# API 데이터 불러오기
try:
    with st.spinner("날씨 정보를 불러오는 중입니다..."):
        current = get_current_weather(nx, ny, now)
        forecast = get_forecast(nx, ny, now)

except Exception as e:
    st.error(
        "날씨 정보를 불러오지 못했습니다. "
        "API 키, 활용 신청 여부, 요청 가능 횟수와 "
        "기상청 API 응답을 확인해 주세요."
    )
    st.caption(f"오류 내용: {e}")
    st.stop()


# ==========================================
# 12. 현재 날씨 표시
# ==========================================

st.markdown(
    f"<div class='weather-box'>"
    f"<p>{region} | {now.strftime('%Y년 %m월 %d일 %A')}</p>"
    f"<h1>{current.get('T1H', '--')}℃</h1>"
    f"<p>{weather_status(current.get('PTY', '0'), '1')}</p>"
    f"<p>현재 기온</p>"
    f"</div>",
    unsafe_allow_html=True
)

st.write("")

# 현재 부가 정보
c1, c2, c3 = st.columns(3)

with c1:
    st.metric(
        "💧 현재 습도",
        f"{current.get('REH', '--')}%"
    )

with c2:
    st.metric(
        "💨 현재 풍속",
        f"{current.get('WSD', '--')} m/s"
    )

with c3:
    st.metric(
        "🌧️ 현재 강수량",
        f"{current.get('RN1', '--')} mm"
    )

st.caption(
    "현재 기온·습도·풍속은 기상청 초단기실황 기준입니다."
)

st.divider()

# ==========================================
# 13. 3일 예보
# ==========================================

st.markdown(
    "<p class='section-title'>📅 앞으로 3일간의 날씨 예보</p>",
    unsafe_allow_html=True
)

st.caption(
    "각 시간대는 해당 시간대에 가까운 예보 시각을 선택합니다. "
    "오늘 이미 지난 시간대는 예보 없음으로 표시됩니다."
)

forecast_table = make_forecast_table(forecast, now)

st.dataframe(
    forecast_table,
    use_container_width=True,
    hide_index=True,
    height=220
)

st.divider()

# ==========================================
# 14. 미세먼지 정보
# ==========================================

st.markdown(
    "<p class='section-title'>🌱 실시간 미세먼지 정보</p>",
    unsafe_allow_html=True
)

if AIR_KEY:
    pm10, pm25, air_message = get_air_quality(region)

    if air_message == "정상":
        a, b = st.columns(2)

        with a:
            st.markdown(
                "<div class='info-box'>"
                "<p>미세먼지 PM10</p>"
                f"<div class='info-value'>{pm10 if pm10 is not None else '--'} ㎍/㎥</div>"
                f"<p>{dust_status(pm10)}</p>"
                "</div>",
                unsafe_allow_html=True
            )

        with b:
            st.markdown(
                "<div class='info-box'>"
                "<p>초미세먼지 PM2.5</p>"
                f"<div class='info-value'>{pm25 if pm25 is not None else '--'} ㎍/㎥</div>"
                f"<p>{dust_status(pm25)}</p>"
                "</div>",
                unsafe_allow_html=True
            )
    else:
        st.warning(
            "현재 미세먼지 측정 자료를 가져오지 못했습니다. "
            "잠시 후 다시 시도해 주세요."
        )
else:
    st.info(
        "미세먼지 기능을 사용하려면 에어코리아 API 키를 "
        "Streamlit Secrets에 airkorea_api로 추가해 주세요."
    )

# ==========================================
# 15. 출처
# ==========================================

st.divider()

st.caption(
    "📌 날씨 데이터 출처: 기상청 단기예보 조회서비스 "
    "| 미세먼지 데이터 출처: 한국환경공단 에어코리아"
)

st.caption(
    "※ 시·도별 대표 격자 지점의 날씨이며, "
    "지역 전체의 모든 지점과 동일하지 않을 수 있습니다."
)

forecast_now = forecast.copy()
now_naive = now.replace(tzinfo=None)

nearest_idx = (
    forecast_now["fcstDateTime"] - now_naive
).abs().idxmin()

current_sky = forecast_now.loc[nearest_idx].get("SKY", "1")
  
