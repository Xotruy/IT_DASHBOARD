import sqlite3
import json
import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="Аналитика ИТ-вакансий", page_icon="📊", layout="wide")

@st.cache_data
def load_generalized_data():
    with open('dashboard_data.json', 'r', encoding='utf-8') as f:
        return json.load(f)

@st.cache_data
def get_total_stats():
    with sqlite3.connect('vacancies.db') as conn:
        return pd.read_sql_query("SELECT * FROM vacancies", conn)

df_vacancies = get_total_stats()
dashboard_summary = load_generalized_data()
professions_list = list(dashboard_summary.keys())

with st.sidebar:
    st.header("⚙️ Настройки дашборда")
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
            st.link_button("🔗 Открыть вакансию", sample_vacancy['url'])
            
            with st.expander("📄 Показать полное описание"):
                st.html(sample_vacancy['description'])
        else:
            st.warning("В базе нет точного совпадения для вывода типовой вакансии.")
            
    with col2:
        st.subheader("🎯 Обобщенный профиль")
        st.caption(f"Наиболее часто встречающиеся требования для: **{selected_prof}**")
        
        skills = dashboard_summary.get(selected_prof, [])
        if skills:
            for skill in skills:
                st.markdown(f"✅ {skill.capitalize()}")
        else:
            st.info("Нет данных по навыкам для данной профессии.")

with tab2:
    st.subheader("💡 Подбор вакансий по навыкам")
    st.write("Введите свои навыки, и система подберет 5 наиболее релевантных вакансий.")
    
    user_skills = st.text_input("Ваши навыки (например: SQL, Python, REST API, Agile, Jira):", placeholder="Начните вводить навыки...")
    
    if user_skills:
        documents = df_vacancies['description'].fillna("").tolist()
        documents.append(user_skills)
        
        vectorizer = TfidfVectorizer()
        tfidf_matrix = vectorizer.fit_transform(documents)
        
        cosine_similarities = cosine_similarity(tfidf_matrix[-1], tfidf_matrix[:-1]).flatten()
        top_5_indices = cosine_similarities.argsort()[-5:][::-1]
        
        st.markdown("### 🏆 Топ-5 подходящих вакансий:")
        for idx in top_5_indices:
            match_score = cosine_similarities[idx]
            if match_score > 0:
                match_row = df_vacancies.iloc[idx]
                with st.container(border=True):
                    st.markdown(f"#### {match_row['name']} @ {match_row['employer']}")
                    st.progress(float(match_score), text=f"Совпадение: {match_score:.2%}")
                    st.link_button("Посмотреть вакансию", match_row['url'])
            else:
                st.info("Больше нет релевантных вакансий по вашему запросу.")
                break
