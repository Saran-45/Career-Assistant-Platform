import os
import json
import re
from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent
from langchain_core.messages import SystemMessage, HumanMessage

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("⚠️ Missing GEMINI_API_KEY")

# ---------------------------------------------------
# Setup LLM
# ---------------------------------------------------
llm = ChatGoogleGenerativeAI(
    model="gemini-2.5-flash-lite",
    google_api_key=api_key,
    temperature=0.2,
    convert_system_message_to_human=True   # REQUIRED for LangGraph
)

# ---------------------------------------------------
# Setup memory
# ---------------------------------------------------
memory = MemorySaver()

# ---------------------------------------------------
# Create agent (no tools needed)
# ---------------------------------------------------
resume_agent = create_react_agent(
    model=llm,
    tools=[],         # No tools for resume analysis
    checkpointer=memory
)

THREAD_ID = "resume-analysis-001"


# ---------------------------------------------------
# Resume Analysis Function
# ---------------------------------------------------
def analyze_resume_langgraph(resume_text: str, role: str):
    MAX_CHARS = 10000
    if len(resume_text) > MAX_CHARS:
        resume_text = resume_text[:MAX_CHARS]

    system_prompt = """
    You are an expert resume reviewer. Analyze the resume strictly and return clean JSON.

    Rules:
    - Follow the exact JSON schema.
    - Do NOT add explanations.
    - Do NOT write outside JSON.
    """

    human_prompt = f"""
    Target Role: {role}

    Resume:
    {resume_text}

    Return JSON in the exact format:

    {{
        "Overall_Score": <score out of 100>,
        "Category_Scores": {{
            "Presentation & Format": <score>,
            "Skills": <score>,
            "Projects": <score>,
            "Education": <score>,
            "Experience": <score>,
            "Certifications": <score>,
            "Achievements": <score>
        }},
        "Strengths": [],
        "Weaknesses": {{
            "Critical": [],
            "Medium": [],
            "Low": []
        }},
        "Suggestions": {{
            "Critical": [],
            "Medium": [],
            "Low": []
        }}
    }}
    """

    stream = resume_agent.stream(
        {"messages": [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_prompt)
        ]},
        {"configurable": {"thread_id": THREAD_ID}}
    )

    # Get response message
    final_message = None
    for chunk in stream:
        if "agent" in chunk:
            final_message = chunk["agent"]["messages"][0].content

    if final_message is None:
        return {"error": "No response from model."}

    # Clean JSON formatting
    cleaned = re.sub(r"```json|```", "", final_message).strip()

    # Convert to Python dict
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {
            "error": "JSON parsing failed",
            "raw_output": final_message
        }