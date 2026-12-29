import unittest

from study_plan import build_learning_profile, generate_study_plan


class StudyPlanTests(unittest.TestCase):
    def test_no_attempts_does_not_invent_a_profile(self):
        profile = build_learning_profile([
            {"hanzi": "你好", "category": "Greetings", "attempts": 0,
             "mastery_score": 50, "revision_priority": 50}
        ])
        self.assertFalse(profile["has_history"])
        self.assertIsNone(profile["overall_mastery"])
        self.assertEqual(profile["category_scores"], [])
        self.assertEqual(len(generate_study_plan(profile)), 5)

    def test_profile_uses_only_attempted_words(self):
        profile = build_learning_profile([
            {"hanzi": "你好", "category": "Greetings", "attempts": 3,
             "mastery_score": 90, "revision_priority": 10},
            {"hanzi": "谢谢", "category": "Greetings", "attempts": 2,
             "mastery_score": 80, "revision_priority": 20},
            {"hanzi": "一", "category": "Numbers", "attempts": 4,
             "mastery_score": 40, "revision_priority": 80},
            {"hanzi": "二", "category": "Numbers", "attempts": 0,
             "mastery_score": 50, "revision_priority": 50},
        ])
        self.assertEqual(len(profile["category_scores"]), 2)
        self.assertEqual(profile["strengths"][0]["category"], "Greetings")
        self.assertEqual(profile["focus_areas"][0]["category"], "Numbers")
        self.assertEqual(len(profile["priority_words"]), 3)

    def test_plan_has_five_days_and_uses_weak_category(self):
        profile = build_learning_profile([
            {"hanzi": "你好", "category": "Greetings", "attempts": 3,
             "mastery_score": 90, "revision_priority": 10},
            {"hanzi": "一", "category": "Numbers", "attempts": 4,
             "mastery_score": 40, "revision_priority": 80},
        ])
        plan = generate_study_plan(profile)
        self.assertEqual(len(plan), 5)
        self.assertEqual(plan[0]["category"], "Numbers")
        self.assertTrue(plan[0]["words"])

    def test_plan_length_must_be_positive(self):
        with self.assertRaises(ValueError):
            generate_study_plan({"has_history": False}, days=0)


if __name__ == "__main__":
    unittest.main()
