# Mandarin AI Tutor

A beginner-friendly Mandarin Chinese learning application built with Python and Streamlit. It combines vocabulary study, randomized quizzes, persistent progress tracking, explainable performance analysis, and personalized revision recommendations.

## Objectives
- Help beginners study and practice Mandarin vocabulary.
- Provide immediate feedback through interactive quizzes.
- Track learner performance across sessions.
- Use transparent calculations to prioritize revision.

## Features
- **Dashboard:** vocabulary totals, learned words, revision needs, average quiz score, and quiz history.
- **Vocabulary library:** exactly 30 beginner entries across five categories, searchable and filterable.
- **Quizzes:** Chinese-to-English, English-to-Chinese, and mixed multiple-choice questions.
- **Performance analyzer:** per-word correct/incorrect counts, smoothed mastery estimates, repeated-mistake counts, and revision priority.
- **Personalized revision:** recommends attempted words with low mastery or repeated mistakes.
- **SQLite persistence:** stores word progress and quiz summaries between restarts.

## Technology
Python, Streamlit, Pandas, SQLite (Python standard library), Matplotlib (mastery chart), and unittest.

Scikit-learn is intentionally not included. The current analyzer uses transparent statistical rules rather than a trained machine-learning model.

## Project structure
```text
Mandarin-AI-Tutor/
├── app.py
├── vocabulary.csv
├── quiz.py
├── analyzer.py
├── database.py
├── requirements.txt
├── README.md
└── tests/
    ├── test_quiz.py
    └── test_analyzer.py
```

## Installation
Python 3.10 or newer is recommended.

```bash
git clone https://github.com/youssefalsherbeny-create/Mandarin-Ai-Turot.git
cd Mandarin-Ai-Turot
python -m venv .venv
```

Activate the environment:
- Windows PowerShell: `.venv\\Scripts\\Activate.ps1`
- macOS/Linux: `source .venv/bin/activate`

Install dependencies:
```bash
pip install -r requirements.txt
```

## Run the application
```bash
streamlit run app.py
```

The app creates `mandarin_tutor.db` locally on first launch. This learner-specific database is not intended to be committed to GitHub.

## Performance analyzer
For each vocabulary item, the analyzer calculates a smoothed mastery estimate:

```text
mastery = (correct answers + 1) / (total attempts + 2) * 100
```

Smoothing avoids treating a very small number of answers as absolute certainty. Revision priority increases when mastery is low and repeated errors occur. Marking a word as learned modestly reduces its revision priority without erasing answer history.

This is an explainable performance-analysis and adaptive-learning algorithm. It is **not** a trained AI or machine-learning model.

## Revision system
The revision page ranks previously attempted words by revision priority. Words are recommended when mastery is below the configured threshold or repeated errors have occurred. New quiz attempts update the stored counts and influence future recommendations.

## Tests
Run:
```bash
python -m unittest discover -s tests -v
```

Tests cover quiz generation, answer options, score calculations, targeted revision quizzes, analyzer ranking, learned-state behavior, and SQLite persistence. GitHub Actions also checks Python compilation, application import, server startup, and the 30-row dataset on pushes and pull requests. Test results must be run in the target environment before the project is considered verified.

## Vocabulary dataset
The CSV contains exactly 30 entries: six words in each of five categories. Every row includes Hanzi, tone-marked Pinyin, English meaning, a Chinese example, example Pinyin, English translation, category, and beginner difficulty.

This is a beginner study set, not an officially certified HSK vocabulary list. The content has been prepared for the application but should receive a final review from a qualified Mandarin instructor before formal educational publication.

## Known limitations
- The quiz uses multiple-choice answers and does not assess spoken pronunciation.
- The analyzer is rule-based/statistical, not a trained predictive model.
- The vocabulary is a compact starter set, not a complete Mandarin course.
- Progress is local to the machine hosting the app; multi-user authentication and cloud synchronization are not included.
- The app has not been independently evaluated as a language-teaching product.

## Future improvements
- Add vocabulary after validating the initial 30 entries.
- Add spaced review intervals and learner-selected goals.
- Add pronunciation practice.
- Evaluate semantic answer grading on a curated dataset before adding free-text assessment.
- Add verified deployment instructions and screenshots.

## Project owner
GitHub: [youssefalsherbeny-create](https://github.com/youssefalsherbeny-create)
