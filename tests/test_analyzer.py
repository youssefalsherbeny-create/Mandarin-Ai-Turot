import unittest

from analyzer import analyze_word, build_performance_report, recommend_revision


class AnalyzerTests(unittest.TestCase):
    def test_mastery_and_priority_reflect_mistakes(self):
        strong = analyze_word(8, 0)
        weak = analyze_word(1, 5)
        self.assertGreater(strong["mastery_score"], weak["mastery_score"])
        self.assertGreater(weak["revision_priority"], strong["revision_priority"])
        self.assertTrue(weak["needs_revision"])

    def test_learned_flag_reduces_priority(self):
        normal = analyze_word(2, 2, learned=False)
        learned = analyze_word(2, 2, learned=True)
        self.assertLess(learned["revision_priority"], normal["revision_priority"])

    def test_report_ranks_difficult_words(self):
        vocabulary = [
            {"hanzi": "你好", "english": "hello"},
            {"hanzi": "谢谢", "english": "thank you"},
        ]
        progress = [
            {"hanzi": "你好", "correct_count": 1, "incorrect_count": 4, "learned": 0},
            {"hanzi": "谢谢", "correct_count": 8, "incorrect_count": 0, "learned": 1},
        ]
        report = build_performance_report(vocabulary, progress)
        self.assertEqual(report[0]["hanzi"], "你好")
        self.assertEqual(recommend_revision(report, limit=1)[0]["hanzi"], "你好")


if __name__ == "__main__":
    unittest.main()
