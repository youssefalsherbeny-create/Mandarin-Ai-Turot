"""Quiz generation and scoring helpers."""
from __future__ import annotations

import random
from typing import Iterable


def generate_questions(
    vocabulary: list[dict],
    count: int = 10,
    mode: str = "mixed",
    rng: random.Random | None = None,
    option_pool: list[dict] | None = None,
) -> list[dict]:
    """Generate unique-word multiple-choice questions.

    Modes: 'zh_to_en', 'en_to_zh', or 'mixed'. Each question contains four
    options when the dataset has at least four entries.
    """
    if mode not in {"zh_to_en", "en_to_zh", "mixed"}:
        raise ValueError("mode must be 'zh_to_en', 'en_to_zh', or 'mixed'")
    if not vocabulary:
        raise ValueError("At least one vocabulary entry is required")
    choices = option_pool if option_pool is not None else vocabulary
    if len(choices) < 2:
        raise ValueError("At least two entries are required in the option pool")
    randomizer = rng or random.Random()
    selected = randomizer.sample(vocabulary, k=min(max(count, 1), len(vocabulary)))
    questions: list[dict] = []

    for word in selected:
        question_mode = (
            randomizer.choice(["zh_to_en", "en_to_zh"]) if mode == "mixed" else mode
        )
        if question_mode == "zh_to_en":
            prompt = word["hanzi"]
            correct = word["english"]
            option_key = "english"
        else:
            prompt = word["english"]
            correct = word["hanzi"]
            option_key = "hanzi"

        distractors = [
            item[option_key] for item in choices
            if item["hanzi"] != word["hanzi"] and item[option_key] != correct
        ]
        options = randomizer.sample(distractors, k=min(3, len(distractors))) + [correct]
        randomizer.shuffle(options)
        questions.append(
            {
                "hanzi": word["hanzi"],
                "mode": question_mode,
                "prompt": prompt,
                "correct_answer": correct,
                "options": options,
            }
        )
    return questions


def calculate_score(answers: Iterable[bool]) -> tuple[int, int, float]:
    """Return correct count, total count, and percentage score."""
    results = list(answers)
    total = len(results)
    correct = sum(bool(answer) for answer in results)
    score = (correct / total * 100) if total else 0.0
    return correct, total, score
