"""Explainable performance analysis and adaptive revision ranking."""
from __future__ import annotations


def analyze_word(correct_count: int, incorrect_count: int, learned: bool = False) -> dict:
    """Calculate a smoothed mastery score and revision priority.

    Mastery uses a simple Laplace-smoothed accuracy estimate:
    (correct + 1) / (attempts + 2). It avoids treating one answer as certainty.
    Revision priority increases with low mastery and repeated incorrect answers.
    """
    correct = max(0, int(correct_count))
    incorrect = max(0, int(incorrect_count))
    attempts = correct + incorrect
    mastery = ((correct + 1) / (attempts + 2)) * 100
    repeated_mistakes = max(0, incorrect - 1)
    priority = (100 - mastery) + min(repeated_mistakes, 5) * 5
    if learned:
        priority *= 0.65
    return {
        "attempts": attempts,
        "mastery_score": round(mastery, 1),
        "repeated_mistakes": repeated_mistakes,
        "revision_priority": round(priority, 1),
        "needs_revision": attempts > 0 and (mastery < 75 or incorrect >= 2),
    }


def build_performance_report(vocabulary: list[dict], progress_rows: list[dict]) -> list[dict]:
    """Join vocabulary with saved statistics and rank items by revision priority."""
    progress_by_word = {row["hanzi"]: row for row in progress_rows}
    report = []
    for word in vocabulary:
        stats = progress_by_word.get(
            word["hanzi"],
            {"correct_count": 0, "incorrect_count": 0, "learned": 0},
        )
        analysis = analyze_word(
            stats.get("correct_count", 0),
            stats.get("incorrect_count", 0),
            bool(stats.get("learned", 0)),
        )
        report.append({**word, **stats, **analysis})
    return sorted(report, key=lambda item: item["revision_priority"], reverse=True)


def recommend_revision(report: list[dict], limit: int = 8) -> list[dict]:
    """Recommend words with evidence of difficulty, highest priority first."""
    candidates = [
        item for item in report
        if item["attempts"] > 0 and item["needs_revision"]
    ]
    return candidates[: max(0, limit)]
