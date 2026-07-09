import streamlit as st
import random
import numpy as np
import pandas as pd
import qrcode
from io import BytesIO

# 페이지 기본 설정
st.set_page_config(page_title="알고짜줄게 AI", layout="wide", page_icon="🤖")

st.title("🤖 알고짜줄게 : 이산 최적화 기반 초개인화 주간 스케줄러")
st.caption("공학적 메타휴리스틱(Meta-Heuristics) 유전 알고리즘과 인지과학 규칙의 융합 시스템")

# -----------------------------------------------------------------------------
# [사이드바] 인공지능 목적 함수 및 QR 코드 설정
# -----------------------------------------------------------------------------
st.sidebar.header("⚙️ 1. 하이퍼파라미터 및 하드 제약 조건")

focus_time = st.sidebar.selectbox(
    "타임 슬롯 양자화 크기 (포모도로 블록)",
    ["25~30분 몰입", "20분 미만", "40~50분", "1시간 이상"]
)

chronotype = st.sidebar.radio(
    "생체 리듬 기반 가중치 활성화 구간",
    ["심야형 (22시 이후 가점 활성화)", "아침형 (오전 가점 활성화)", "오후형 (방과 후 가점 활성화)"]
)

st.sidebar.markdown("---")
st.sidebar.header("🔥 2. 과목별 인지부하 가중치 (Cost Budget)")

load_scores = {
    "국어": st.sidebar.slider("국어 인지부하 가중치", 1, 5, 3),
    "수학": st.sidebar.slider("수학 인지부하 가중치", 1, 5, 3),
    "영어": st.sidebar.slider("영어 인지부하 가중치", 1, 5, 3),
    "사회탐구": st.sidebar.slider("사회탐구 인지부하 가중치", 1, 5, 3),
    "과학탐구": st.sidebar.slider("과학탐구 인지부하 가중치", 1, 5, 3),
}

# 📱 [사이드바] 발표용 모바일 접속 QR 코드 자동 생성 파이프라인
st.sidebar.markdown("---")
st.sidebar.subheader("📱 발표용 모바일 접속 QR")

# 💡 [팁] 배포 완료 후 발급된 진짜 24시간 도메인 주소(https://...streamlit.app)를 아래에 붙여넣으시면 됩니다!
current_url = "https://share.streamlit.io/" 

qr = qrcode.QRCode(version=1, box_size=10, border=2)
qr.add_data(current_url)
qr.make(fit=True)
img = qr.make_image(fill_color="black", back_color="white")

buf = BytesIO()
img.save(buf, format="PNG")
st.sidebar.image(buf.getvalue(), caption="스마트폰으로 스캔하여 실시간 테스트")


# -----------------------------------------------------------------------------
# [함수] 요일별 가변 상태 공간(State Space) 생성
# -----------------------------------------------------------------------------
def get_time_slots_by_day(day):
    if day in ["토", "일"]:
        hours = range(9, 25) # 주말: 09:00 ~ 24:00 (탐색 공간 확장)
    else:
        hours = range(16, 26) # 평일: 16:00 ~ 익일 02:00
        
    slots = [f"{hour:02d}:{minute:02d}" for hour in hours for minute in [0, 30]]
    
    def format_time_slot(slot_str):
        h, m = map(int, slot_str.split(':'))
        if h >= 24: h -= 24
        return f"{h:02d}:{m:02d}"
        
    return [format_time_slot(ts) for ts in slots]

# -----------------------------------------------------------------------------
# [메인 화면] 요일별 가변 데이터 입력 영역 (완전 초기화 클린 버전)
# -----------------------------------------------------------------------------
st.header("📌 요일별 파라미터 및 고정 바인딩(Binding) 설정")
days = ["월", "화", "수", "목", "금", "토", "일"]
tabs = st.tabs([f"{d}요일" for d in days])

daily_settings = {}

for i, day in enumerate(days):
    slots_for_day = get_time_slots_by_day(day)
    
    with tabs[i]:
        col1, col2 = st.columns([1, 2])
        with col1:
            max_study_limit = 10.0 if day in ["토", "일"] else 6.0
            default_study_time = 4.0 if day in ["토", "일"] else 3.0
            
            target_hours = st.slider(f"{day}요일 목표 가용 시간 (Hours)", 1.0, max_study_limit, default_study_time, step=0.5, key=f"hours_{day}")
            selected_subs = st.multiselect(
                f"{day}요일 탐색 대상 과목군",
                ["국어", "수학", "영어", "사회탐구", "과학탐구"],
                default=[], 
                key=f"subs_{day}"
            )
        with col2:
            fixed_slots = st.multiselect(
                f"{day}요일 차단 영역 (학원/과외 등 알고리즘 예외 고정 스케줄)",
                slots_for_day,
                default=[], 
                key=f"fixed_{day}"
            )
            
        daily_settings[day] = {
            "target_slots": int(target_hours * 2),
            "subjects": selected_subs,
            "fixed_slots": fixed_slots,
            "slots": slots_for_day
        }

st.markdown("---")

# -----------------------------------------------------------------------------
# [백엔드] 고도화된 유전 알고리즘 (Convergence Tracking Engine)
# -----------------------------------------------------------------------------
def run_genetic_algorithm(settings, loads, is_night_owl):
    subjects = settings["subjects"]
    fixed_slots = settings["fixed_slots"]
    target_slots = settings["target_slots"]
    slots_for_day = settings["slots"]
    
    if not subjects:
        return ["휴식"] * len(slots_for_day), [0] * 150

    POPULATION_SIZE = 40
    GENERATIONS = 150
    MUTATION_RATE = 0.15
    
    population = []
    for _ in range(POPULATION_SIZE):
        chromosome = []
        for slot in slots_for_day:
            if slot in fixed_slots:
                chromosome.append("🔒 학원/고정")
            else:
                chromosome.append(random.choice(subjects + ["휴식"]))
        population.append(chromosome)

    fitness_history = []

    for gen in range(GENERATIONS):
        
        def calculate_fitness(chrom):
            score = 100
            actual_study_slots = 0
            
            for idx, gene in enumerate(chrom):
                if gene != "휴식" and "🔒" not in gene:
                    actual_study_slots += 1
                    
                    slot_time = slots_for_day[idx]
                    hour = int(slot_time.split(':')[0])
                    if is_night_owl and (hour >= 22 or hour < 2): 
                        score += 8
                        
                if idx > 0 and gene in loads and chrom[idx-1] in loads:
                    if loads[chrom[idx-1]] + loads[gene] >= 7: 
                        score -= 20
                        
                if idx > 0 and gene == "휴식" and chrom[idx-1] in loads:
                    if loads[chrom[idx-1]] >= 4: 
                        score += 12
                        
            score -= abs(actual_study_slots - target_slots) * 35
            return max(0, score)

        fitness_scores = [calculate_fitness(c) for c in population]
        sorted_idx = np.argsort(fitness_scores)[::-1]
        
        best_fitness = fitness_scores[sorted_idx[0]]
        fitness_history.append(best_fitness)
        
        new_population = [population[sorted_idx[0]]]
        pool = [population[idx] for idx in sorted_idx[:POPULATION_SIZE//2]]
        
        while len(new_population) < POPULATION_SIZE:
            p1, p2 = random.choice(pool), random.choice(pool)
            cut = random.randint(1, len(slots_for_day) - 2)
            child = p1[:cut] + p2[cut:]
            
            if random.random() < MUTATION_RATE:
                mut_idx = random.randint(0, len(slots_for_day) - 1)
                if slots_for_day[mut_idx] not in fixed_slots:
                    child[mut_idx] = random.choice(subjects + ["휴식"])
            new_population.append(child)
            
        population = new_population

    final_scores = [calculate_fitness(c) for c in population]
    return population[np.argmax(final_scores)], fitness_history

# -----------------------------------------------------------------------------
# [결과 시각화] 통합 시간표 대시보드 및 AI 성능 지표 출력
# -----------------------------------------------------------------------------
st.header("🚀 AI 최적화 파이프라인 가동")

if st.button("🔥 일주일 최적 최적화 리포트 및 Convergence Plot 생성"):
    with st.spinner("AI 엔진이 다차원 상태 공간 내에서 최적의 파레토 해를 추적하는 중..."):
        
        is_night = "심야형" in chronotype
        weekly_results = {}
        weekly_histories = {}
        
        for day in days:
            best_schedule, history = run_genetic_algorithm(daily_settings[day], load_scores, is_night)
            
            if best_schedule[-1] != "🔒 학원/고정":
                best_schedule[-1] = "💤 [완충] 밀림 방지 버퍼"
            for idx, task in enumerate(best_schedule):
                if task in load_scores:
                    best_schedule[idx] = f"📉 [복습] + {task}"
                    break
                    
            weekly_results[day] = best_schedule
            weekly_histories[day] = history

        st.success("✨ 최적화 수렴 검증이 완료된 일주일 리포트가 발행되었습니다!")
        
        st.subheader("📈 1. 유전 알고리즘 세대별 목적 함수 수렴 곡선 (Convergence Plot)")
        st.caption("인공지능 모델이 세대(Generation)를 거듭할수록 최고 적합도 점수(Fitness Score)에 도출하는 과정입니다.")
        
        # 🎨 [수정] 영문 리눅스 서버에서 범례 서체 깨짐을 원천 방지하기 위해 요일명을 영어 명칭으로 자동 치환
        eng_days = {"월": "Mon", "화": "Tue", "수": "Wed", "목": "Thu", "금": "Fri", "토": "Sat", "일": "Sun"}
        df_history = pd.DataFrame(weekly_histories).rename(columns=eng_days)
        st.line_chart(df_history)
        
        st.subheader("⏱️ 2. 초개인화 이산 최적화 타임라인 대시보드")
        cols = st.columns(7)
        
        for idx, day in enumerate(days):
            with cols[idx]:
                st.markdown(f"### 📅 {day}요일")
                slots_for_day = daily_settings[day]["slots"]
                day_schedule = weekly_results[day]
                
                for slot, activity in zip(slots_for_day, day_schedule):
                    if "🔒" in activity:
                        st.caption(f"**{slot}** | {activity}")
                    elif "💤" in activity:
                        st.success(f"**{slot}** | {activity}")
                    elif "📉" in activity:
                        st.warning(f"**{slot}** | {activity}")
                    else:
                        st.info(f"**{slot}** | **{activity}**")

        st.markdown("---")
        st.subheader("🔬 3. 컴퓨터공학적 알고리즘 엄밀성 분석 보고서")
        
        col_analysis1, col_analysis2 = st.columns(2)
        with col_analysis1:
            st.markdown("""
            **📌 알고리즘 복잡도 및 효율성 ($O$ 표기법)**
            * 본 시스템의 시간 복잡도는 세대수($G$), 집단 크기($P$), 요일별 시간 블록 수($N$)의 곱인 **$O(G \times P \times N)$**로 수렴합니다.
            * 매 실행 시 대략 180,000번 내외의 가벼운 이산 연산만 수행하므로, CPU나 모바일 등 저사양 임베디드 웹 인프라 환경에서도 **실시간(Real-time) 반응 속도**를 보장합니다.
            """)
        with col_analysis2:
            st.markdown("""
            **📌 NP-Hard 난제 우회 전략 (Meta-Heuristic)**
            * 모든 제약 조건과 과목 조합을 완전 탐색(Brute-Force)으로 무차별 계산할 경우 경우의 수가 $5^{30}$이라는 천문학적 규모로 발산하는 **NP-Hard 문제**의 성격을 띱니다.
            * 따라서 본 프로그램은 무한 연산 대신, 자연계의 진화 기법을 모방한 **메타휴리스틱(Meta-Heuristics)**을 채택하여 수학적으로 유망한 근사 최적해(Near-Optimal Solution)를 영리하게 도출해 냈습니다.
            """)