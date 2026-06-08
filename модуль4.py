import sqlite3
import json
import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

st.set_page_config(page_title="IT_DASHBOARD - Аналитика ИТ-вакансий", page_icon="📊", layout="wide")

# --- Вспомогательные функции и кэширование ---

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
    """
    Кэшируем векторизатор и матрицу для всего корпуса вакансий.
    Это кардинально ускоряет поиск, так как расчет для тысяч строк не выполняется при каждом вводе.
    """
    documents = df['description'].fillna("").tolist()
    vectorizer = TfidfVectorizer()
    tfidf_matrix = vectorizer.fit_transform(documents)
    return vectorizer, tfidf_matrix

def format_salary(row):
    """Безопасное извлечение вилки доходов, адаптированное под разные форматы БД."""
    # Если в базе есть готовая строка с зарплатой
    if 'salary' in row and pd.notna(row['salary']) and str(row['salary']).strip():
        return f"💰 {row['salary']}"
    
    # Если зарплата разбита на столбцы
    s_from = row.get('salary_from')
    s_to = row.get('salary_to')
    curr = row.get('currency', '₽')
    
    has_from = pd.notna(s_from)
    has_to = pd.notna(s_to)
    
    if has_from and has_to:
        return f"💰 {int(s_from):,} - {int(s_to):,} {curr}".replace(',', ' ')
    elif has_from:
        return f"💰 от {int(s_from):,} {curr}".replace(',', ' ')
    elif has_to:
        return f"💰 до {int(s_to):,} {curr}".replace(',', ' ')
    
    return "💰 Уровень дохода не указан"

# --- Загрузка данных ---
df_vacancies = get_total_stats()
dashboard_summary = load_generalized_data()
professions_list = list(dashboard_summary.keys())
vectorizer, tfidf_matrix = prepare_tfidf_matrix(df_vacancies)

# --- Боковая панель ---
with st.sidebar:
    st.header("⚙️ Настройки дашборда")
    selected_prof = st.selectbox("Выберите профессию:", professions_list)
    
    st.divider()
    st.info(f"**Всего вакансий в БД:** {len(df_vacancies)}")
    st.success("Категория 7: Управление, аналитика, сопровождение")

# --- Основной интерфейс ---
st.title("📊 Дашборд системного аналитика")
st.markdown("---")

tab1, tab2 = st.tabs(["📈 Анализ по профессиям", "🔍 Умный поиск (Match-система)"])

# ==========================================
# Вкладка 1: Общая аналитика
# ==========================================
with tab1:
    col1, col2 = st.columns(2, gap="large")
    
    with col1:
        st.subheader(f"💼 Типовая вакансия: {selected_prof}")
        sample_df = df_vacancies[df_vacancies['name'].str.contains(selected_prof.split()[0], case=False, na=False)]
        
        if not sample_df.empty:
            sample_vacancy = sample_df.iloc[0]
            salary_str = format_salary(sample_vacancy)
            
            st.markdown(f"**📌 Название:** {sample_vacancy['name']}")
            st.markdown(f"**🏢 Работодатель:** {sample_vacancy['employer']}")
            st.markdown(f"**{salary_str}**")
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

# ==========================================
# Вкладка 2: Оптимизированный поиск
# ==========================================
with tab2:
    st.subheader("💡 Подбор вакансий по навыкам")
    st.write("Введите свои навыки, и система моментально подберет 5 наиболее релевантных вакансий.")
    
    user_skills = st.text_input("Ваши навыки (например: SQL, Python, REST API, Agile, Jira):", placeholder="Начните вводить навыки...")
    
    if user_skills:
        # Векторизуем ТОЛЬКО запрос пользователя
        query_vec = vectorizer.transform([user_skills])
        
        # Сравниваем запрос с кэшированной матрицей корпуса
        cosine_similarities = cosine_similarity(query_vec, tfidf_matrix).flatten()
        top_5_indices = cosine_similarities.argsort()[-5:][::-1]
        
        st.markdown("### 🏆 Топ-5 подходящих вакансий:")
        for idx in top_5_indices:
            match_score = cosine_similarities[idx]
            if match_score > 0:
                match_row = df_vacancies.iloc[idx]
                salary_str = format_salary(match_row)
                
                with st.container(border=True):
                    st.markdown(f"#### {match_row['name']} @ {match_row['employer']}")
                    st.markdown(f"**{salary_str}**")
                    st.progress(float(match_score), text=f"Совпадение: {match_score:.2%}")
                    st.link_button("Посмотреть вакансию", match_row['url'])
            else:
                st.info("Больше нет релевантных вакансий по вашему запросу.")
                break
