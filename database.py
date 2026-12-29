"""SQLite persistence for Mandarin AI Tutor."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "mandarin_tutor.db"


def get_connection(db_path: str | Path = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection and return rows by column name."""
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database(db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Create the progress and quiz-history tables when they do not exist."""
    with get_connection(db_path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS word_progress (
                hanzi TEXT PRIMARY KEY,
                correct_count INTEGER NOT NULL DEFAULT 0,
                incorrect_count INTEGER NOT NULL DEFAULT 0,
                learned INTEGER NOT NULL DEFAULT 0,
                last_seen TEXT
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mode TEXT NOT NULL,
                total_questions INTEGER NOT NULL,
                correct_answers INTEGER NOT NULL,
                score_percent REAL NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def ensure_vocabulary_rows(words: Iterable[str], db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Ensure every vocabulary item has a progress row without overwriting history."""
    with get_connection(db_path) as connection:
        connection.executemany(
            "INSERT OR IGNORE INTO word_progress (hanzi) VALUES (?)",
            [(word,) for word in words],
        )


def record_answer(hanzi: str, is_correct: bool, db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Record one answer for a vocabulary item."""
    column = "correct_count" if is_correct else "incorrect_count"
    with get_connection(db_path) as connection:
        connection.execute(
            f"""
            INSERT INTO word_progress (hanzi, {column}, last_seen)
            VALUES (?, 1, CURRENT_TIMESTAMP)
            ON CONFLICT(hanzi) DO UPDATE SET
                {column} = {column} + 1,
                last_seen = CURRENT_TIMESTAMP
            """,
            (hanzi,),
        )


def set_word_learned(hanzi: str, learned: bool, db_path: str | Path = DEFAULT_DB_PATH) -> None:
    """Set the learner's manual learned flag for a word."""
    with get_connection(db_path) as connection:
        connection.execute(
            """
            INSERT INTO word_progress (hanzi, learned)
            VALUES (?, ?)
            ON CONFLICT(hanzi) DO UPDATE SET learned = excluded.learned
            """,
            (hanzi, int(learned)),
        )


def save_quiz_result(
    mode: str, total_questions: int, correct_answers: int, db_path: str | Path = DEFAULT_DB_PATH
) -> None:
    """Save a completed quiz summary."""
    score = (correct_answers / total_questions * 100) if total_questions else 0.0
    with get_connection(db_path) as connection:
        connection.execute(
            """
            INSERT INTO quiz_attempts (mode, total_questions, correct_answers, score_percent)
            VALUES (?, ?, ?, ?)
            """,
            (mode, total_questions, correct_answers, score),
        )


def get_progress(db_path: str | Path = DEFAULT_DB_PATH) -> list[dict]:
    """Return per-word learning statistics."""
    with get_connection(db_path) as connection:
        rows = connection.execute(
            """
            SELECT hanzi, correct_count, incorrect_count, learned, last_seen
            FROM word_progress ORDER BY hanzi
            """
        ).fetchall()
    return [dict(row) for row in rows]


def get_quiz_history(limit: int = 20, db_path: str | Path = DEFAULT_DB_PATH) -> list[dict]:
    """Return the most recent quiz summaries."""
    with get_connection(db_path) as connection:
        rows = connection.execute(
            """
            SELECT id, mode, total_questions, correct_answers, score_percent, created_at
            FROM quiz_attempts ORDER BY id DESC LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]
