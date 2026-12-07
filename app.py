import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL_ID = "openai/gpt-oss-120b"

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("AI Quiz Generator")
st.caption(f"Powered by Groq API (`{MODEL_ID}`)")

# Get API key from environment or user input
env_api_key = os.getenv("GROQ_API_KEY", "")
api_key = st.sidebar.text_input(
    "Groq API Key",
    value=env_api_key,
    type="password",
    help="Get a free API key from console.groq.com",
)
model_name = st.sidebar.selectbox(
    "Model",
    options=[MODEL_ID, "llama-3.3-70b-versatile", "llama-3.1-8b-instant"],
    index=0,
)

topic = st.text_input("Quiz Topic", placeholder="e.g., Operating Systems, Python Lists, World History")
col1, col2 = st.columns(2)
with col1:
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"])
with col2:
    num_questions = st.slider("Number of Questions", min_value=3, max_value=10, value=5)

if "quiz_data" not in st.session_state:
    st.session_state.quiz_data = None
if "submitted" not in st.session_state:
    st.session_state.submitted = False


def generate_quiz(client: Groq, topic_str: str, diff: str, count: int, model: str) -> list[dict]:
    prompt = f"""Create {count} multiple-choice quiz questions on the topic "{topic_str}" with "{diff}" difficulty.
Return ONLY valid JSON matching this exact structure:
{{
  "questions": [
    {{
      "question": "Question text?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A",
      "explanation": "Brief explanation of why this option is correct."
    }}
  ]
}}
Rules:
- Each question must have exactly 4 options.
- "answer" must exactly match one of the strings in "options".
"""
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful quiz generator that outputs strict JSON."},
            {"role": "user", "content": prompt},
        ],
        response_format={"type": "json_object"},
        temperature=0.5,
    )
    raw_content = response.choices[0].message.content or "{}"
    parsed = json.loads(raw_content)
    questions = parsed.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or invalid question list.")
    return questions


if st.button("Generate Quiz", type="primary"):
    if not api_key.strip():
        st.error("Please enter your Groq API key in the sidebar or set `GROQ_API_KEY` in your `.env` file.")
    elif not topic.strip():
        st.warning("Please enter a quiz topic.")
    else:
        try:
            with st.spinner("Generating questions..."):
                groq_client = Groq(api_key=api_key.strip())
                st.session_state.quiz_data = generate_quiz(
                    groq_client, topic.strip(), difficulty, num_questions, model_name
                )
                st.session_state.submitted = False
        except Exception as exc:
            st.error(f"Failed to generate quiz: {exc}")

if st.session_state.quiz_data:
    st.divider()
    user_answers = {}

    with st.form("quiz_form"):
        for idx, item in enumerate(st.session_state.quiz_data):
            q_text = item.get("question", f"Question {idx + 1}")
            options = item.get("options", [])
            user_answers[idx] = st.radio(
                f"**Q{idx + 1}. {q_text}**",
                options=options,
                key=f"q_{idx}",
                index=None,
            )

        submit_btn = st.form_submit_button("Submit Answers")
        if submit_btn:
            st.session_state.submitted = True

    if st.session_state.submitted:
        score = 0
        total = len(st.session_state.quiz_data)
        st.subheader("Results")

        for idx, item in enumerate(st.session_state.quiz_data):
            correct_ans = item.get("answer")
            explanation = item.get("explanation", "")
            chosen = user_answers.get(idx)

            if chosen == correct_ans:
                score += 1
                st.success(f"Q{idx + 1}: Correct! ({chosen})")
            else:
                st.error(f"Q{idx + 1}: Your answer: `{chosen or 'None'}` | Correct answer: `{correct_ans}`")
            if explanation:
                st.caption(f"Explanation: {explanation}")

        st.info(f"**Final Score: {score} / {total}**")
