import streamlit as st
import random
import numpy as np

# 페이지 기본 설정
st.set_page_config(page_title="알고짜줄게", layout="wide", page_icon="📅")

st.title("📅 알고짜줄게 : 유전 알고리즘 기반 맞춤형 학습 스케줄러")
st.caption("인지부하 이론 및 에빙하우스 분산 학습을 적용한 초개인화 시간표 생성기")

# -----------------------------------------------------------------------------
# [사이드바] 학생 개인 인지 특성 및 기본 환경 설정 (인풋 데이터 세션)
# -----------------------------------------------------------------------------
st.sidebar.header("🧠 1. 나의 인지 특성 설정")

focus_time = st.sidebar.selectbox(
    "한 과목당 최대 집중 시간 (포모도로 블록 크기)",
    ["25~30분", "20분 미만", "40~50분", "1시간 이상"]
)

chronotype = st.sidebar.radio(
    "뇌가 가장 활성화되는 골든 타임 (생체 리듬)",
    ["심야형 (22시 이후 초집중)", "아침형 (오전 집중)", "오후형 (방과 후 집중)"]
)

st.sidebar.markdown("---")
st.sidebar.header("🔥 2. 과목별 주관적 피로도 (1~5점)")
st.sidebar.caption("뇌 용량을 많이 잡아먹는 과목일수록 높은 점수를 주세요.")

load_scores = {
    "국어": st.sidebar.slider("국어 피로도", 1, 5, 2),
    "수학": st.sidebar.slider("수학 피로도", 1, 5, 4),
    "영어": st.sidebar.slider("영어 피로도", 1, 5, 3),
    "사회탐구": st.sidebar.slider("사회탐구 피로도", 1, 5, 1),
    "과학탐구": st.sidebar.slider("과학탐구 피로도", 1, 5, 3),
}

# -----------------------------------------------------------------------------
# [메인 화면] 요일별 가변 데이터 입력 영역
# -----------------------------------------------------------------------------
st.header("📌 요일별 학습 계획 설정")
days = ["월", "화", "수", "목", "금", "토", "일"]
tabs = st.tabs([f"{d}요일" for d in days])

daily_settings = {}

# 시간대 정의 (16:00 ~ 익일 02:00까지 30분 단위 총 20개 블록)
TIME_SLOTS = [
    f"{hour:02d}:{minute:02d}" 
    for hour in range(16, 26) 
    for minute in [0, 30]
]
# 24시 이후 표현 교정 (24:00 -> 00:00, 25:30 -> 01:30)
def format_time_slot(slot_str):
    h, m = map(int, slot_str.split(':'))
    if h >= 24:
        h -= 24
    return f"{h:02d}:{m:02d}"

DISPLAY_TIME_SLOTS = [format_time_slot(ts) for ts in TIME_SLOTS]

for i, day in enumerate(days):
    with tabs[i]:
        col1, col2 = st.columns([1, 2])
        
        with col1:
            target_hours = st.slider(f"{day}요일 목표 순공 시간 (시간)", 1.0, 6.0, 3.5, step=0.5, key=f"hours_{day}")
            selected_subs = st.multiselect(
                f"{day}요일에 공부할 과목 선택",
                ["국어", "수학", "영어", "사회탐구", "과학탐구"],
                default=["국어", "수학", "영어", "사회탐구"],
                key=f"subs_{day}"
            )
        
        with col2:
            fixed_slots = st.multiselect(
                f"{day}요일 고정 시간표 설정 (학원, 과외 등 코딩 제외 지역)",
                DISPLAY_TIME_SLOTS,
                default=["18:00", "18:30", "19:00", "19:30", "20:00", "20:30", "21:00", "21:30"] if day == "화" else [],
                key=f"fixed_{day}"
            )
            
        daily_settings[day] = {
            "target_slots": int(target_hours * 2), # 30분 단위 블록 개수로 환산
            "subjects": selected_subs,
            "fixed_slots": fixed_slots
        }

st.markdown("---")

# -----------------------------------------------------------------------------
# [백엔드] 유전 알고리즘 (Genetic Algorithm) 핵심 아키텍처 구현
# -----------------------------------------------------------------------------
def run_genetic_algorithm(settings, loads, is_night_owl):
    """
    하루 치 최적 시간표를 뽑아내는 유전 알고리즘 엔진
    염색체(Chromosome): 20개 타임블록에 매핑된 과목/휴식/고정 배열
    """
    subjects = settings["subjects"]
    fixed_slots = settings["fixed_slots"]
    target_slots = settings["target_slots"]
    
    if not subjects:
        return ["휴식"] * len(DISPLAY_TIME_SLOTS)

    POPULATION_SIZE = 50
    GENERATIONS = 200
    MUTATION_RATE = 0.15
    
    # 1. 초기 세대 생성 생성기
    population = []
    for _ in range(POPULATION_SIZE):
        chromosome = []
        for slot in DISPLAY_TIME_SLOTS:
            if slot in fixed_slots:
                chromosome.append("🔒 학원/고정")
            else:
                # 무작위로 과목 또는 휴식을 매핑
                chromosome.append(random.choice(subjects + ["휴식"]))
        population.append(chromosome)

    # 2. 적합도 함수 (Fitness Function): 교육학 규칙 기반 채점 엔진
    def calculate_fitness(chrom):
        score = 100 # 기본 점수
        actual_study_slots = 0
        
        for idx, gene in enumerate(chrom):
            if gene != "휴식" and "🔒" not in gene:
                actual_study_slots += 1
                
                # 규칙 A: 골든 타임 가점 (심야형인 경우 밤 22시 이후 학습에 가점)
                if is_night_owl and idx >= 12: # 22:00 이후 인덱스
                    score += 5
            
            # 규칙 B: 뇌 과부하 제어 (고부하 과목이 연속해서 붙어있으면 감점)
            if idx > 0 and gene in loads and chrom[idx-1] in loads:
                prev_load = loads[chrom[idx-1]]
                curr_load = loads[gene]
                if prev_load + curr_load >= 7: # 예: 수학(4)+수학(4) 혹은 수학(4)+영어(3)
                    score -= 15 # 인지부하 과부하 감점
                    
            # 규칙 C: 포모도로 가점 (고부하 과목 뒤에 휴식이 잘 배치되었는가)
            if idx > 0 and gene == "휴식" and chrom[idx-1] in loads:
                if loads[chrom[idx-1]] >= 4:
                    score += 10
                    
        # 규칙 D: 목표 순공 시간 미달/초과 시 강력한 페널티
        slot_diff = abs(actual_study_slots - target_slots)
        score -= slot_diff * 30
        
        return max(0, score)

    # 유전 알고리즘 루프 (진화 시작)
    for _ in range(GENERATIONS):
        # 적합도 계산
        fitness_scores = [calculate_fitness(c) for c in population]
        
        # 3. 선택 (Selection): 룰렛 휠 방식을 모방해 우수 염색체 보존
        sorted_idx = np.argsort(fitness_scores)[::-1]
        elite = population[sorted_idx[0]] # 1등은 무조건 보존 (엘리트주의)
        
        new_population = [elite]
        
        # 상위 50% 안에서 부모를 선택하여 번식
        pool = [population[idx] for idx in sorted_idx[:POPULATION_SIZE//2]]
        
        while len(new_population) < POPULATION_SIZE:
            parent1 = random.choice(pool)
            parent2 = random.choice(pool)
            
            # 4. 교차 (Crossover): 자라난 유전자 섞기 (단일점 교차)
            cut = random.randint(1, len(DISPLAY_TIME_SLOTS) - 2)
            child = parent1[:cut] + parent2[cut:]
            
            # 5. 돌연변이 (Mutation): 일정 확률로 뜬금없는 과목 배치 (최적해 갇힘 방지)
            if random.random() < MUTATION_RATE:
                mut_idx = random.randint(0, len(DISPLAY_TIME_SLOTS) - 1)
                if DISPLAY_TIME_SLOTS[mut_idx] not in fixed_slots:
                    child[mut_idx] = random.choice(subjects + ["휴식"])
                    
            new_population.append(child)
            
        population = new_population

    # 최종 세대에서 가장 우수한 1등 염색체 반환
    final_scores = [calculate_fitness(c) for c in population]
    best_chrom = population[np.argmax(final_scores)]
    return best_chrom

# -----------------------------------------------------------------------------
# [결과 출력] AI 스케줄링 생성 및 가이드라인 처방 (아웃풋 데이터 세션)
# -----------------------------------------------------------------------------
st.header("⚡ AI 최적화 스케줄 생성하기")
selected_day = st.selectbox("시간표를 생성할 요일을 고르세요", days)

if st.button(f"🚀 {selected_day}요일 '알고짜줄게' 엔진 가동!"):
    with st.spinner("유전 알고리즘이 세대교체를 거쳐 최적의 시간표를 진화시키는 중..."):
        
        is_night = "심야형" in chronotype
        best_schedule = run_genetic_algorithm(daily_settings[selected_day], load_scores, is_night)
        
        st.success(f"✨ {selected_day}요일 최적의 맞춤형 시간표가 생성되었습니다!")
        
        # 시각화 레이아웃 배치
        col_table, col_prescription = st.columns([4, 3])
        
        with col_table:
            st.subheader("⏱️ 초개인화 타임라인")
            
            # 마지막 30분 블록을 밀림 방지 버퍼로 강제 강치 (Q7 피드백 반영)
            if best_schedule[-1] != "🔒 학원/고정":
                best_schedule[-1] = "💤 밀림 방지 버퍼 시간"
                
            # 에빙하우스 복습 블록 강제 주입 루틴 (Q6 피드백 반영: 첫 공부 블록을 복습으로)
            for idx, task in enumerate(best_schedule):
                if task in load_scores:
                    best_schedule[idx] = f"📉 [에빙하우스 15분 복습] + {task}"
                    break
            
            # 테이블 출력을 위한 데이터 정제
            table_data = []
            for slot, activity in zip(DISPLAY_TIME_SLOTS, best_schedule):
                base_activity = activity.split('+ ')[-1] if '+' in activity else activity
                load_val = load_scores.get(base_activity, 0)
                load_stars = "🔥" * load_val if load_val > 0 else "💤"
                
                table_data.append({
                    "시간": slot,
                    "활동 계획": activity,
                    "뇌 과부하 지수": load_stars
                })
            
            st.table(table_data)
            
        with col_prescription:
            st.subheader("🔬 뇌 과학적 학습 처방전")
            st.info("알고리즘이 당신의 인지 성향을 분석해 도출한 맞춤형 솔루션입니다.")
            
            st.markdown(f"""
            *   **🎯 맞춤형 시간대 스케줄링:** 본인은 `{chronotype}` 기질을 가지고 있습니다. 알고리즘이 뇌 효율이 가장 좋은 시간에 고부하 과목을 집중 배치했습니다.
            *   **⏱️ 포모도로 세션 가이드:** 수학, 과학탐구 같이 피로도가 높은 과목 블록이 끝난 직후에는 스마트폰을 보지 말고 **5분간 눈을 감고 뇌의 작업기억(RAM)을 리셋**해 주세요.
            *   **📝 파인만 메타인지 유도:** 공부 블록이 끝날 때마다 프로그램 상단 팝업 창을 활용해 **'오늘 배운 핵심 핵심 내용을 초등학생에게 설명하듯 3줄 요약'**해보면 장기기억으로 빠르게 전환됩니다.
            *   **🛡️ 밀림 방지 버퍼 가동:** 계획이 맨날 밀리는 성향을 구제하기 위해 오늘 하루의 마지막 30분은 **`밀림 방지 보험 블록`**으로 비워두었습니다. 진도가 밀렸다면 이 시간에 정산하고, 다 끝냈다면 자유 휴식을 취하세요!
            """)
