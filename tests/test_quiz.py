import random
import unittest

from quiz import calculate_score, generate_questions


class QuizTests(unittest.TestCase):
    def setUp(self):
        self.words = [
            {"hanzi": "你好", "english": "hello"},
            {"hanzi": "谢谢", "english": "thank you"},
            {"hanzi": "再见", "english": "goodbye"},
            {"hanzi": "请", "english": "please"},
            {"hanzi": "水", "english": "water"},
        ]

    def test_generates_requested_unique_questions(self):
        questions = generate_questions(self.words, count=4, rng=random.Random(7))
        self.assertEqual(len(questions), 4)
        self.assertEqual(len({q["hanzi"] for q in questions}), 4)

    def test_question_options_include_correct_answer(self):
        for mode in ("zh_to_en", "en_to_zh", "mixed"):
            questions = generate_questions(self.words, count=5, mode=mode, rng=random.Random(2))
            for question in questions:
                self.assertIn(question["correct_answer"], question["options"])
                self.assertLessEqual(len(question["options"]), 4)

    def test_score_calculation(self):
        self.assertEqual(calculate_score([True, False, True]), (2, 3, 66.66666666666666))
        self.assertEqual(calculate_score([]), (0, 0, 0.0))

    def test_invalid_mode_rejected(self):
        with self.assertRaises(ValueError):
            generate_questions(self.words, mode="unsupported")


if __name__ == "__main__":
    unittest.main()
