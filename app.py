"""Mandarin AI Tutor — Streamlit application."""
from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from analyzer import build_performance_report, recommend_revision
from database import (
    DEFAULT_DB_PATH,
    ensure_vocabulary_rows,
    get_progress,
    get_quiz_history,
    initialize_database,
    record_answer,
    save_quiz_result,
    set_word_learned,
)
from quiz import calculate_score, generate_questions
from study_plan import build_learning_profile, generate_study_plan

BASE_DIR = Path(__file__).resolve().parent
VOCAB_PATH = BASE_DIR / "vocabulary.csv"
REQUIRED_COLUMNS = [
    "hanzi", "pinyin", "english", "example_hanzi", "example_pinyin",
    "example_english", "category", "difficulty",
]


@st.cache_data
def load_vocabulary() -> pd.DataFrame:
    """Load and validate the project's fixed beginner vocabulary dataset."""
    data = pd.read_csv(VOCAB_PATH, encoding="utf-8")
    missing = set(REQUIRED_COLUMNS) - set(data.columns)
    if missing:
        raise ValueError(f"Vocabulary dataset is missing columns: {sorted(missing)}")
    if len(data) != 30:
        raise ValueError(f"Expected exactly 30 vocabulary rows, found {len(data)}.")
    if data["hanzi"].duplicated().any():
        raise ValueError("Vocabulary contains duplicate Hanzi entries.")
    if data[REQUIRED_COLUMNS].isnull().any().any():
        raise ValueError("Vocabulary contains empty required fields.")
    return data


def as_records(data: pd.DataFrame) -> list[dict]:
    return data.to_dict(orient="records")


def initialize_app() -> tuple[pd.DataFrame, list[dict]]:
    initialize_database()
    vocabulary = load_vocabulary()
    ensure_vocabulary_rows(vocabulary["hanzi"].tolist())
    records = as_records(vocabulary)
    return vocabulary, records


def render_sidebar() -> str:
    st.sidebar.title("Mandarin AI Tutor")
    st.sidebar.caption("Learn Mandarin, one word at a time.")
    return st.sidebar.radio(
        "Navigation",
        ["Dashboard", "Vocabulary", "Practice Quiz", "Smart Revision", "Performance", "AI Study Plan"],
        key="navigation",
    )


def render_dashboard(vocabulary: pd.DataFrame, report: list[dict]) -> None:
    st.title("Your Learning Dashboard")
    st.write("A clear view of your Mandarin learning journey.")
    progress = get_progress()
    learned = sum(bool(row["learned"]) for row in progress)
    attempted = sum(row["attempts"] > 0 for row in report)
    needs_revision = sum(row["needs_revision"] for row in report)
    history = get_quiz_history(limit=1000)
    avg_score = (
        sum(row["score_percent"] for row in history) / len(history) if history else 0
    )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Vocabulary words", len(vocabulary))
    col2.metric("Words learned", learned)
    col3.metric("Need revision", needs_revision)
    col4.metric("Average quiz score", f"{avg_score:.0f}%")

    st.subheader("Learning progress")
    st.progress(learned / len(vocabulary) if len(vocabulary) else 0)
    st.caption(f"{learned} of {len(vocabulary)} words marked as learned.")

    if history:
        chart_data = pd.DataFrame(history)
        chart_data = chart_data.sort_values("id")
        st.subheader("Recent quiz performance")
        st.line_chart(chart_data.set_index("created_at")["score_percent"])
    else:
        st.info("Complete a quiz to see your performance chart.")

    st.subheader("Learning activity")
    st.write(f"You have practiced {attempted} of {len(vocabulary)} vocabulary words.")


def render_vocabulary(vocabulary: pd.DataFrame) -> None:
    st.title("Vocabulary Library")
    search = st.text_input("Search by Chinese, Pinyin, or English")
    categories = ["All categories"] + sorted(vocabulary["category"].unique().tolist())
    category = st.selectbox("Filter by category", categories)
    filtered = vocabulary.copy()
    if search.strip():
        term = search.strip().casefold()
        mask = filtered[["hanzi", "pinyin", "english"]].apply(
            lambda column: column.astype(str).str.casefold().str.contains(term, regex=False)
        ).any(axis=1)
        filtered = filtered[mask]
    if category != "All categories":
        filtered = filtered[filtered["category"] == category]
    st.caption(f"Showing {len(filtered)} of {len(vocabulary)} words")

    progress_map = {row["hanzi"]: row for row in get_progress()}
    for _, word in filtered.iterrows():
        stats = progress_map.get(word["hanzi"], {})
        with st.container(border=True):
            left, right = st.columns([4, 1])
            with left:
                st.subheader(f"{word['hanzi']}  ·  {word['pinyin']}")
                st.write(f"**Meaning:** {word['english']}")
                st.write(f"**Example:** {word['example_hanzi']}")
                st.caption(f"{word['example_pinyin']} — {word['example_english']}")
                st.caption(f"{word['category']} · {word['difficulty']}")
            with right:
                learned = bool(stats.get("learned", 0))
                new_value = st.checkbox(
                    "Learned",
                    value=learned,
                    key=f"learned_{word['hanzi']}",
                )
                if new_value != learned:
                    set_word_learned(word["hanzi"], new_value)
                    st.rerun()


def render_quiz(vocabulary: list[dict]) -> None:
    st.title("Practice Quiz")
    st.write("Check your understanding with randomized multiple-choice questions.")
    if "quiz_questions" not in st.session_state:
        st.session_state.quiz_questions = None
    if "quiz_answers" not in st.session_state:
        st.session_state.quiz_answers = {}
    if "quiz_saved" not in st.session_state:
        st.session_state.quiz_saved = False

    if st.session_state.quiz_questions is None:
        mode_label = st.selectbox(
            "Question direction",
            ["Mixed directions", "Chinese to English", "English to Chinese"],
        )
        mode = {
            "Mixed directions": "mixed",
            "Chinese to English": "zh_to_en",
            "English to Chinese": "en_to_zh",
        }[mode_label]
        count = st.slider("Number of questions", 5, 20, 10)
        if st.button("Start quiz", type="primary"):
            question_pool = st.session_state.get("revision_pool") or vocabulary
            st.session_state.quiz_questions = generate_questions(
                question_pool, count, mode, option_pool=vocabulary
            )
            st.session_state.quiz_answers = {}
            st.session_state.quiz_saved = False
            st.rerun()
        return

    questions = st.session_state.quiz_questions
    with st.form("quiz_form"):
        for index, question in enumerate(questions):
            st.markdown(f"**Question {index + 1} of {len(questions)}**")
            prompt_label = "Translate into English" if question["mode"] == "zh_to_en" else "Choose the Chinese word"
            st.write(f"{prompt_label}: **{question['prompt']}**")
            st.radio(
                "Your answer",
                question["options"],
                key=f"quiz_answer_{index}",
                index=None,
            )
        submitted = st.form_submit_button("Submit answers", type="primary")

    if submitted and not st.session_state.quiz_saved:
        answers = []
        for index, question in enumerate(questions):
            chosen = st.session_state.get(f"quiz_answer_{index}")
            correct = chosen == question["correct_answer"]
            answers.append(correct)
            record_answer(question["hanzi"], correct)
            st.session_state.quiz_answers[index] = chosen
        correct_count, total, score = calculate_score(answers)
        save_quiz_result("mixed_or_selected", total, correct_count)
        st.session_state.quiz_saved = True
        st.session_state.quiz_score = (correct_count, total, score)
        st.rerun()

    if st.session_state.quiz_saved:
        correct_count, total, score = st.session_state.quiz_score
        st.success(f"Quiz complete: {correct_count}/{total} correct ({score:.1f}%).")
        for index, question in enumerate(questions):
            chosen = st.session_state.quiz_answers.get(index)
            is_correct = chosen == question["correct_answer"]
            st.write(
                f"{'✓' if is_correct else '✗'} **{question['prompt']}** — "
                f"Your answer: {chosen or 'No answer'} · Correct: {question['correct_answer']}"
            )
        if st.button("Start a new quiz", type="primary"):
            st.session_state.quiz_questions = None
            st.session_state.quiz_answers = {}
            st.session_state.quiz_saved = False
            st.session_state.revision_pool = None
            for index in range(len(questions)):
                st.session_state.pop(f"quiz_answer_{index}", None)
            st.rerun()


def render_revision(report: list[dict], vocabulary: list[dict]) -> None:
    st.title("Smart Revision")
    st.write("Practice words that your answer history suggests need more attention.")
    recommendations = recommend_revision(report, limit=10)
    if not recommendations:
        st.success("No revision recommendations yet. Complete some quizzes to build your learning profile.")
        st.info("Words with repeated mistakes or lower mastery will appear here.")
        return
    st.subheader("Recommended words")
    for word in recommendations:
        with st.container(border=True):
            st.subheader(f"{word['hanzi']} · {word['pinyin']}")
            st.write(f"**Meaning:** {word['english']}")
            st.caption(
                f"Mastery: {word['mastery_score']:.1f}% · "
                f"Incorrect answers: {word.get('incorrect_count', 0)} · "
                f"Priority: {word['revision_priority']:.1f}"
            )
    if st.button("Practice recommended words", type="primary"):
        selected = {item["hanzi"] for item in recommendations}
        st.session_state.revision_pool = [word for word in vocabulary if word["hanzi"] in selected]
        st.session_state.quiz_questions = None
        st.session_state.quiz_answers = {}
        st.session_state.quiz_saved = False
        st.session_state.page_override = "Practice Quiz"
        st.rerun()



def render_ai_study_plan(report: list[dict]) -> None:
    st.title("AI Study Plan")
    st.write(
        "A personalized learning guide based on your saved quiz results. "
        "Your recommendations refresh automatically when you complete another quiz."
    )
    profile = build_learning_profile(report)

    if not profile["has_history"]:
        st.info(
            "Complete at least one quiz to build your learning profile. "
            "Until then, the plan below is a general starting guide, not a personal analysis."
        )
    else:
        first, second = st.columns(2)
        first.metric("Overall learning estimate", f'{profile["overall_mastery"]:.1f}%')
        second.metric("Practiced categories", len(profile["category_scores"]))

        st.subheader("Your learning strengths")
        if profile["strengths"]:
            for item in profile["strengths"]:
                st.write(f'• **{item["category"]}** — {item["mastery"]:.1f}% average mastery')
        else:
            st.write("Your results are still developing. Keep practicing to identify strong areas.")

        st.subheader("Areas that need more practice")
        if profile["focus_areas"]:
            for item in profile["focus_areas"]:
                st.write(
                    f'• **{item["category"]}** — {item["mastery"]:.1f}% average mastery '
                    f'({item["attempted_words"]} practiced words)'
                )
        else:
            st.success("Your practiced categories are currently above the review threshold.")

        st.subheader("Category performance")
        category_frame = pd.DataFrame(profile["category_scores"])
        if not category_frame.empty:
            st.bar_chart(category_frame.set_index("category")["mastery"])

        st.subheader("Words to review first")
        for word in profile["priority_words"][:5]:
            st.write(
                f'• **{word["hanzi"]} · {word["pinyin"]}** — {word["english"]} '
                f'(priority: {word["revision_priority"]:.1f})'
            )

    st.subheader("Your 5-Day Study Plan")
    for item in generate_study_plan(profile, days=5):
        with st.container(border=True):
            st.markdown(f'**Day {item["day"]}: {item["title"]}**')
            if item.get("category"):
                st.caption(f'Focus category: {item["category"]}')
            for task in item["tasks"]:
                st.write(f"• {task}")
            if item.get("words"):
                st.caption(
                    "Suggested words: "
                    + ", ".join(word["hanzi"] for word in item["words"])
                )

    st.caption(
        "How the recommendations work: the app compares saved correct and incorrect answers, "
        "estimates mastery for practiced words, finds categories needing more practice, "
        "and builds a study schedule using clear Python rules. It does not use a trained "
        "machine-learning model."
    )


def render_performance(report: list[dict]) -> None:
    st.title("Performance Analyzer")
    st.write(
        "This explainable analyzer uses answer history and a smoothed accuracy estimate. "
        "It is an adaptive learning algorithm, not a trained machine-learning model."
    )
    frame = pd.DataFrame(report)
    if frame.empty:
        st.info("No vocabulary data available.")
        return
    view = frame[[
        "hanzi", "pinyin", "english", "correct_count", "incorrect_count",
        "mastery_score", "repeated_mistakes", "revision_priority",
    ]].copy()
    view.columns = [
        "Hanzi", "Pinyin", "Meaning", "Correct", "Incorrect",
        "Mastery (%)", "Repeated mistakes", "Revision priority",
    ]
    st.dataframe(view, use_container_width=True, hide_index=True)
    st.subheader("Mastery by vocabulary word")
    chart = frame.set_index("hanzi")[["mastery_score"]].sort_values("mastery_score")
    figure, axis = plt.subplots(figsize=(10, 4))
    axis.bar(chart.index, chart["mastery_score"])
    axis.set_ylabel("Mastery (%)")
    axis.set_xlabel("Vocabulary word")
    axis.set_ylim(0, 100)
    axis.set_title("Estimated mastery by word")
    figure.tight_layout()
    st.pyplot(figure)
    plt.close(figure)
    st.caption(
        "Mastery uses Laplace-smoothed accuracy: (correct answers + 1) / "
        "(all attempts + 2). Revision priority rises when mastery is low "
        "and repeated errors occur."
    )


def main() -> None:
    st.set_page_config(
        page_title="Mandarin AI Tutor",
        page_icon="📚",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(
        """
        <style>
        .block-container {padding-top: 2rem; padding-bottom: 3rem; max-width: 1180px;}
        [data-testid="stMetric"] {
            background: #252525;
            color: #ffffff;
            padding: 1rem;
            border: 1px solid #3a3a3a;
            border-radius: 12px;
        }
        [data-testid="stMetricLabel"],
        [data-testid="stMetricLabel"] p {
            color: #c7c7c7 !important;
        }
        [data-testid="stMetricValue"],
        [data-testid="stMetricValue"] div {
            color: #ffffff !important;
        }
        [data-testid="stMetricDelta"] {
            color: #ffffff !important;
        }
        h1, h2, h3 {letter-spacing: -0.02em;}
        </style>
        """,
        unsafe_allow_html=True,
    )
    try:
        vocabulary_df, vocabulary = initialize_app()
    except Exception as error:
        st.error(f"Application setup error: {error}")
        st.stop()

    if "page_override" in st.session_state:
        st.session_state["navigation"] = st.session_state.pop("page_override")
    page = render_sidebar()
    report = build_performance_report(vocabulary, get_progress())

    if page == "Dashboard":
        render_dashboard(vocabulary_df, report)
    elif page == "Vocabulary":
        render_vocabulary(vocabulary_df)
    elif page == "Practice Quiz":
        render_quiz(vocabulary)
    elif page == "Smart Revision":
        render_revision(report, vocabulary)
    elif page == "Performance":
        render_performance(report)
    elif page == "AI Study Plan":
        render_ai_study_plan(report)


if __name__ == "__main__":
    main()
