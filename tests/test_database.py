import tempfile
import unittest
from pathlib import Path

from database import (
    ensure_vocabulary_rows,
    get_progress,
    get_quiz_history,
    initialize_database,
    record_answer,
    save_quiz_result,
    set_word_learned,
)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        initialize_database(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_progress_persists_and_updates(self):
        ensure_vocabulary_rows(["你好"], self.db_path)
        record_answer("你好", True, self.db_path)
        record_answer("你好", False, self.db_path)
        set_word_learned("你好", True, self.db_path)
        row = get_progress(self.db_path)[0]
        self.assertEqual(row["correct_count"], 1)
        self.assertEqual(row["incorrect_count"], 1)
        self.assertEqual(row["learned"], 1)

    def test_quiz_result_is_saved(self):
        save_quiz_result("mixed", 4, 3, self.db_path)
        history = get_quiz_history(db_path=self.db_path)
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["correct_answers"], 3)
        self.assertEqual(history[0]["score_percent"], 75.0)


if __name__ == "__main__":
    unittest.main()
