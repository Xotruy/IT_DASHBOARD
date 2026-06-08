import re
import sqlite3
import json
import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="IT_DASHBOARD - Аналитика", page_icon="📊", layout="wide")

@st.cache_data
def load_generalized_data():
    with open('dashboard_data.json', 'r', encoding='utf-8') as f:
        return json.load(f)

@st.cache_data
def get_total_stats():
    with sqlite3.connect('vacancies.db') as conn:
        return pd.read_sql_query("SELECT * FROM vacancies", conn)

@st.cache_resource
def prepare_tfidf_matrix(df):
    documents = df['description'].fillna("").tolist()
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(documents)
    return vectorizer, tfidf_matrix

<<<<<<< HEAD
def clean_number(val):
    if pd.isna(val) or val is None:
        return None
    cleaned = re.sub(r'[^\d]', '', str(val))
    if cleaned:
        return int(cleaned)
    return None

=======
def format_salary(row):
    if 'salary' in row and pd.notna(row['salary']) and str(row['salary']).strip() and str(row['salary']).lower() not in ('nan', 'none'):
        return f"💰 {row['salary']}"
    
<<<<<<< HEAD
    s_from = clean_number(row.get('salary_from'))
    s_to = clean_number(row.get('salary_to'))
    
    curr = row.get('currency', '₽')
    if pd.isna(curr) or not str(curr).strip() or str(curr).lower() == 'nan':
        curr = '₽'
    
    if s_from and s_to:
        return f"💰 {s_from:,} - {s_to:,} {curr}".replace(',', ' ')
    elif s_from:
        return f"💰 от {s_from:,} {curr}".replace(',', ' ')
    elif s_to:
        return f"💰 до {s_to:,} {curr}".replace(',', ' ')
=======
    s_from = row.get('salary_from')
    s_to = row.get('salary_to')
    curr = row.get('currency', '₽')
    if pd.isna(curr) or not str(curr).strip():
        curr = '₽'
    
    def is_valid(val):
        return pd.notna(val) and str(val).strip() != "" and str(val).lower() not in ('nan', 'none')
    
    has_from = is_valid(s_from)
    has_to = is_valid(s_to)
    
    if has_from and has_to:
        return f"💰 {int(float(s_from)):,} - {int(float(s_to)):,} {curr}".replace(',', ' ')
    elif has_from:
        return f"💰 от {int(float(s_from)):,} {curr}".replace(',', ' ')
    elif has_to:
        return f"💰 до {int(float(s_to)):,} {curr}".replace(',', ' ')
>>>>>>> 48f18c90f3c7ff6ca9c09ae364b94df93c40666a
    
    return "💰 Уровень дохода не указан"

df_vacancies = get_total_stats()

st.warning(f"Всего вакансий в базе: {len(df_vacancies)}")


df_with_salary = df_vacancies[df_vacancies['salary_from'].notna() | df_vacancies['salary_to'].notna()]

st.success(f"Вакансий с известной зарплатой: {len(df_with_salary)}")
st.dataframe(df_with_salary.head(10)) 
# -----------------------------------
st.write(df_vacancies.head())
dashboard_summary = load_generalized_data()
professions_list = list(dashboard_summary.keys())
vectorizer, tfidf_matrix = prepare_tfidf_matrix(df_vacancies)

with st.sidebar:
    st.header("⚙️ Настройки")
    selected_prof = st.selectbox("Выберите профессию:", professions_list)
    st.divider()
    st.info(f"**Всего вакансий в БД:** {len(df_vacancies)}")
    st.success("Категория 7: Управление, аналитика, сопровождение")

st.title("📊 Дашборд системного аналитика")
st.markdown("---")

tab1, tab2 = st.tabs(["📈 Анализ по профессиям", "🔍 Умный поиск (Match-система)"])

with tab1:
    col1, col2 = st.columns(2, gap="large")
    
    with col1:
        st.subheader(f"💼 Типовая вакансия: {selected_prof}")
        sample_df = df_vacancies[df_vacancies['name'].str.contains(selected_prof.split()[0], case=False, na=False)]
        
        if not sample_df.empty:
            sample_vacancy = sample_df.iloc[0]
            st.markdown(f"**📌 Название:** {sample_vacancy['name']}")
            st.markdown(f"**🏢 Работодатель:** {sample_vacancy['employer']}")
            st.markdown(f"**{format_salary(sample_vacancy)}**")
            st.link_button("🔗 Открыть вакансию", sample_vacancy['url'])
            with st.expander("📄 Показать полное описание"):
                st.html(sample_vacancy['description'])
        else:
            st.warning("Нет точного совпадения для вывода.")
            
    with col2:
        st.subheader("🎯 Обобщенный профиль")
        st.caption(f"Частые требования для: **{selected_prof}**")
        skills = dashboard_summary.get(selected_prof, [])
        if skills:
            for skill in skills:
                st.markdown(f"✅ {skill.capitalize()}")
        else:
            st.info("Нет данных по навыкам.")

with tab2:
    st.subheader("💡 Подбор вакансий по навыкам")
    user_skills = st.text_input("Ваши навыки (например: SQL, Python, REST API):", placeholder="Введите навыки...")
    
    if user_skills:
        query_vec = vectorizer.transform([user_skills])
        cosine_similarities = cosine_similarity(query_vec, tfidf_matrix).flatten()
        top_5_indices = cosine_similarities.argsort()[-5:][::-1]
        
        st.markdown("### 🏆 Топ-5 подходящих вакансий:")
        for idx in top_5_indices:
            match_score = cosine_similarities[idx]
            if match_score > 0:
                match_row = df_vacancies.iloc[idx]
                with st.container(border=True):
                    st.markdown(f"#### {match_row['name']} @ {match_row['employer']}")
                    st.markdown(f"**{format_salary(match_row)}**")
                    st.progress(float(match_score), text=f"Совпадение: {match_score:.2%}")
                    st.link_button("Посмотреть вакансию", match_row['url'])
            else:
                st.info("Нет релевантных вакансий по вашему запросу.")
                break
