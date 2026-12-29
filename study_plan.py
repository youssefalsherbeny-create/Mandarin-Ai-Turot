"""Personalized study-plan recommendations from saved quiz performance."""
from __future__ import annotations


def build_learning_profile(report: list[dict]) -> dict:
    """Summarize only categories and words that the learner has actually attempted."""
    attempted = [word for word in report if int(word.get("attempts", 0)) > 0]
    if not attempted:
        return {
            "has_history": False,
            "overall_mastery": None,
            "category_scores": [],
            "strengths": [],
            "focus_areas": [],
            "priority_words": [],
        }

    grouped: dict[str, list[dict]] = {}
    for word in attempted:
        grouped.setdefault(word.get("category", "Other"), []).append(word)

    category_scores = []
    for category, words in grouped.items():
        average = sum(float(word["mastery_score"]) for word in words) / len(words)
        category_scores.append({
            "category": category,
            "mastery": round(average, 1),
            "attempted_words": len(words),
        })
    category_scores.sort(key=lambda item: item["mastery"], reverse=True)

    strengths = [item for item in category_scores if item["mastery"] >= 75]
    focus_areas = sorted(
        [item for item in category_scores if item["mastery"] < 75],
        key=lambda item: item["mastery"],
    )
    priority_words = sorted(
        attempted,
        key=lambda word: float(word.get("revision_priority", 0)),
        reverse=True,
    )
    overall = sum(float(word["mastery_score"]) for word in attempted) / len(attempted)

    return {
        "has_history": True,
        "overall_mastery": round(overall, 1),
        "category_scores": category_scores,
        "strengths": strengths,
        "focus_areas": focus_areas,
        "priority_words": priority_words,
    }


def generate_study_plan(profile: dict, days: int = 5) -> list[dict]:
    """Create a short, explainable plan that adapts to the learner's quiz history."""
    if days < 1:
        raise ValueError("days must be at least 1")

    focus_areas = profile.get("focus_areas", [])
    strengths = profile.get("strengths", [])
    priority_words = profile.get("priority_words", [])

    if not profile.get("has_history"):
        return [
            {
                "day": day,
                "title": "Build your learning baseline" if day == 1 else "Learn and practice new words",
                "tasks": [
                    "Study a small group of vocabulary words.",
                    "Complete a short quiz to record your first results.",
                    "Use the results to create a personalized learning profile.",
                ],
                "words": [],
            }
            for day in range(1, days + 1)
        ]

    focus_categories = [item["category"] for item in focus_areas]
    if not focus_categories:
        focus_categories = [item["category"] for item in profile.get("category_scores", [])]
    if not focus_categories:
        focus_categories = [item["category"] for item in strengths]

    plans = []
    for day in range(1, days + 1):
        category = focus_categories[(day - 1) % len(focus_categories)] if focus_categories else None
        category_words = [
            word for word in priority_words
            if category is not None and word.get("category") == category
        ]
        selected_words = category_words[:4]
        if not selected_words:
            selected_words = priority_words[:4]

        if day == 1:
            tasks = [
                f"Review the {category} category." if category else "Review your practiced vocabulary.",
                "Study the recommended words and their example sentences.",
                "Finish with a short quiz.",
            ]
            title = "Focus on your main improvement area"
        elif day == 2:
            tasks = [
                "Review words you answered incorrectly.",
                "Read each example sentence aloud.",
                "Take a short quiz in the opposite translation direction.",
            ]
            title = "Review previous mistakes"
        elif day == 3:
            tasks = [
                f"Practice the {category} category again." if category else "Practice your priority words.",
                "Mix familiar words with words that need more practice.",
                "Check whether your quiz accuracy has improved.",
            ]
            title = "Practice and check progress"
        elif day == 4:
            tasks = [
                "Review your strongest practiced category briefly.",
                "Spend more time on words with the highest revision priority.",
                "Complete a mixed quiz.",
            ]
            title = "Combine review and practice"
        else:
            tasks = [
                "Complete a mixed quiz covering the words you have studied.",
                "Review any incorrect answers.",
                "Let the latest results update your next study recommendations.",
            ]
            title = "Check your progress"
        plans.append({
            "day": day,
            "title": title,
            "category": category,
            "tasks": tasks,
            "words": selected_words,
        })
    return plans
