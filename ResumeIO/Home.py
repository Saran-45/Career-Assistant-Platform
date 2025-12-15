import streamlit as st
import pdfplumber
import pandas as pd
import plotly.express as px
from services.ResumeModel import analyze_resume_langgraph

st.set_page_config(
    page_title="AI Resume Analyzer",
    page_icon="📃",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.title("AI Resume Analyzer")
st.markdown("Upload your resume and get AI-powered feedback tailored to your needs!")

if "resume" not in st.session_state:
    st.session_state.resume = None
if "role" not in st.session_state:
    st.session_state.role = None
if "allow_mock" not in st.session_state:
    st.session_state.allow_mock = False
    

uploaded_file = st.file_uploader("Upload your resume (PDF or TXT)", type=["pdf","word","txt"])
job_role = st.text_input("Enter the job role you're targeting")
analyze = st.button("Analyze Resume")

def extract_text_from_pdf(uploaded_resume):
    resume_text = ""
    with pdfplumber.open(uploaded_resume) as pdf:
        for page in pdf.pages:
            resume_text += page.extract_text() + "\n"
    return resume_text

def extract_text_from_file(uploaded_file):
    if uploaded_file.type == "application/pdf":
        return extract_text_from_pdf(uploaded_file)
    else:
        return uploaded_file.read().decode("utf-8")


if analyze:

    if not uploaded_file:
            st.error("⚠️ Please upload a resume file before analyzing.")
            st.stop()

    if not job_role.strip():
        st.error("⚠️ Please enter the job role before analyzing your resume.")
        st.stop()
    
    try:
        file_content = extract_text_from_file(uploaded_file)

        if not file_content.strip():
            st.error("⚠️ File doesn't contain any content.")
            st.stop()

        st.session_state.resume = file_content.strip()
        st.session_state.role = job_role.strip()

        with st.spinner("Analyzing your resume using LangChain..."):
            result = analyze_resume_langgraph(file_content, job_role)

        if "error" in result:
            st.error(f"Error: {result['error']}")
            st.write(result.get("raw_output", "No raw output available"))
        else:

            st.session_state.allow_mock = True
            overall_score = result.get("Overall_Score", 0)
            st.subheader(f"🏆 Overall Score: {overall_score}/100")

            category_scores = result.get("Category_Scores", {})            
            df_scores = pd.DataFrame({
                "Category": list(category_scores.keys()),
                "Score": list(category_scores.values())
            })
 
            fig_radar = px.line_polar(
                df_scores,
                r="Score",
                theta="Category",
                line_close=True,
                title="Radar View",
                color_discrete_sequence=["#0072B2"]
            )
            fig_radar.update_traces(fill="toself", hovertemplate="%{theta}: %{r}")
            fig_radar.update_layout(
                polar=dict(
                    radialaxis=dict(visible=True, range=[0, 100])
                ),
                showlegend=False,
                height=500
            )
            st.plotly_chart(fig_radar, use_container_width=True)
            
            st.subheader("📈 Category-wise Scores")
            st.table(df_scores)

            st.subheader("✅ Strengths")
            strengths = result.get("Strengths", [])
            for p in strengths:
                st.write(f"- {p}")

            st.subheader("⚠️ Weaknesses")
            weaknesses = result.get("Weaknesses", {})
            for importance in ["Critical", "Medium", "Low"]:
                points = weaknesses.get(importance, [])
                if points:
                    st.markdown(f"**{importance}**")
                    for p in points:
                        st.write(f"- {p}")

            st.subheader("💡 Suggestions")
            suggestions = result.get("Suggestions", {})
            for importance in ["Critical", "Medium", "Low"]:
                points = suggestions.get(importance, [])
                if points:
                    st.markdown(f"**{importance}**")
                    for p in points:
                        st.write(f"- {p}")

    except Exception as e:
        st.error(f"An error occurred: {e}")


if st.button("Enter mock interview", disabled = not st.session_state.allow_mock):
    st.switch_page("pages/MockInterview.py")