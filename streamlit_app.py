import pandas as pd
import streamlit as st
import altair as alt
from pathlib import Path

st.set_page_config(page_title="경제활동 통합 대시보드", layout="wide")

DATA_PATH = Path(__file__).with_name("경제활동_통합.csv")
REGION_COLUMN = "지역"
YEAR_COLUMN = "년도"
NUMERIC_LABELS = [
    "경제활동인구 (천명)",
    "취업자 (천명)",
    "실업자 (천명)",
]


@st.cache_data
def load_data(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path, encoding="utf-8-sig")
    df.columns = df.columns.str.strip()
    numeric_columns = [col for col in df.columns if "천명" in col]
    df[numeric_columns] = df[numeric_columns].apply(pd.to_numeric, errors="coerce")
    return df


df = load_data(DATA_PATH)

if df.empty:
    st.warning("CSV 파일에 데이터가 없습니다.")
    st.stop()

st.title("경제활동 통합 데이터 대시보드")
st.caption("`경제활동_통합.csv` 파일을 기반으로 지역별 경제활동 지표를 살펴볼 수 있습니다.")

available_years = sorted(df[YEAR_COLUMN].dropna().unique())
if available_years:
    default_year = max(available_years)
    selected_year = st.sidebar.selectbox(
        "년도 선택",
        available_years,
        index=available_years.index(default_year),
    )
else:
    st.error("년도 정보가 존재하지 않습니다.")
    st.dataframe(df)
    st.stop()

regional_df = df[df[REGION_COLUMN] != "계"].copy()
total_df = df[df[REGION_COLUMN] == "계"].copy()

if regional_df.empty:
    st.error("지역별 데이터가 존재하지 않습니다. CSV 파일을 확인해 주세요.")
    st.dataframe(df)
    st.stop()

regions = sorted(regional_df[REGION_COLUMN].dropna().unique())
selected_regions = st.sidebar.multiselect(
    "지역 선택",
    options=regions,
    default=regions,
)

filtered = regional_df[regional_df[YEAR_COLUMN] == selected_year]
if selected_regions:
    filtered = filtered[filtered[REGION_COLUMN].isin(selected_regions)]
else:
    st.info("좌측에서 지역을 하나 이상 선택하면 데이터가 표시됩니다.")
    st.stop()

if filtered.empty:
    st.warning("선택한 조건에 해당하는 데이터가 없습니다.")
    st.stop()

st.subheader(f"{selected_year}년 지역별 경제활동 현황")

st.dataframe(
    filtered.set_index(REGION_COLUMN)[NUMERIC_LABELS]
)

total_row = total_df[total_df[YEAR_COLUMN] == selected_year]
if not total_row.empty:
    totals = total_row.iloc[0]
else:
    totals = filtered[NUMERIC_LABELS].sum()

total_population = totals.get(NUMERIC_LABELS[0], 0)
employed = totals.get(NUMERIC_LABELS[1], 0)
unemployed = totals.get(NUMERIC_LABELS[2], 0)

employment_rate = (employed / total_population * 100) if total_population else None
unemployment_rate = (unemployed / total_population * 100) if total_population else None

metric_cols = st.columns(4)
metric_cols[0].metric("경제활동인구(천명)", f"{total_population:,.0f}")
metric_cols[1].metric("취업자(천명)", f"{employed:,.0f}")
metric_cols[2].metric("실업자(천명)", f"{unemployed:,.0f}")
if unemployment_rate is not None:
    metric_cols[3].metric("실업률(%)", f"{unemployment_rate:.2f}")
else:
    metric_cols[3].metric("실업률(%)", "-")

st.caption("※ '계' 항목은 지역 합계로 간주되어 상단 지표에 반영되며, 지역 선택 목록에서는 제외됩니다.")

st.markdown("### 지역별 비교 차트")
chart_source = (
    filtered[[REGION_COLUMN, *NUMERIC_LABELS]]
    .sort_values(REGION_COLUMN)
    .melt(id_vars=REGION_COLUMN, var_name="지표", value_name="천명")
)
chart = (
    alt.Chart(chart_source)
    .mark_bar()
    .encode(
        x=alt.X(f"{REGION_COLUMN}:N", sort=selected_regions, title="지역"),
        y=alt.Y("천명:Q", title="값(천명)"),
        color="지표:N",
        tooltip=[REGION_COLUMN, "지표", alt.Tooltip("천명:Q", format=",.0f")],
    )
)
st.altair_chart(chart, use_container_width=True)

st.download_button(
    label="현재 필터 적용 데이터를 CSV로 내려받기",
    data=filtered.to_csv(index=False, encoding="utf-8-sig"),
    file_name=f"경제활동_통합_{selected_year}.csv",
    mime="text/csv",
)

with st.expander("원본 데이터 전체 보기"):
    st.dataframe(df.sort_values([YEAR_COLUMN, REGION_COLUMN]).set_index([YEAR_COLUMN, REGION_COLUMN]))
