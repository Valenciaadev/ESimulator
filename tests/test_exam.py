from collections import Counter
from contextlib import closing
from pathlib import Path
import random
import sqlite3
import tempfile
import unittest

from esimulator.catalog import DATABASE, TOPICS
from esimulator.exam import Bank, Profile


class ExamTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = Bank()

    def test_database_and_question_shape(self):
        with closing(sqlite3.connect(DATABASE)) as db:
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
            self.assertEqual(db.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertGreaterEqual(len(self.bank.questions), 400)
        for question in self.bank.questions.values():
            self.assertEqual(len(set(question.options)), 3)
            self.assertTrue(question.explanation and question.source and question.url)

    def test_exam_blueprint_and_shared_readings(self):
        quotas = {code: quota for code, _, _, quota, _ in TOPICS}
        for seed in range(12):
            attempt = self.bank.new_exam(True, random.Random(seed))
            ids = [question_id for question_id, _ in attempt.items]
            self.assertEqual(len(ids), 203)
            self.assertEqual(len(set(ids)), 203)
            self.assertEqual([b["end"] - b["start"] for b in attempt.blocks], [92, 51, 60])
            self.assertEqual([b["seconds"] // 60 for b in attempt.blocks], [270, 150, 120])
            questions = [self.bank.questions[question_id] for question_id in ids]
            self.assertEqual(Counter(q.topic for q in questions), quotas)
            self.assertEqual(Counter(q.area for q in questions[143:]), {"L": 30, "R": 30})
            for index in range(143, 173, 3):
                group = questions[index:index + 3]
                self.assertIsNotNone(group[0].passage)
                self.assertEqual(len({q.passage for q in group}), 1)
                self.assertEqual([q.skill for q in group], ["Identificación", "Interpretación", "Evaluación"])

    def test_timed_pause_expiry_and_block_boundaries(self):
        attempt = self.bank.new_exam(True)
        self.assertFalse(attempt.select(0, now=100))
        self.assertTrue(attempt.start_block(now=100))
        self.assertFalse(attempt.go(92, now=108))
        self.assertTrue(attempt.select(0, now=108))
        self.assertTrue(attempt.pause(now=110))
        self.assertEqual(attempt.remaining(now=900), 16190)
        self.assertFalse(attempt.select(1, now=900))
        self.assertFalse(attempt.skip(now=900))
        self.assertFalse(attempt.toggle_mark(now=900))
        self.assertFalse(attempt.go(1, now=900))
        self.assertTrue(attempt.resume(now=1000))
        self.assertEqual(attempt.remaining(now=1000), 16190)
        self.assertFalse(attempt.select(2, now=17190))
        self.assertTrue(attempt.close_block(now=17190))
        self.assertEqual(attempt.state, "break")
        self.assertFalse(attempt.select(2, now=17201))
        self.assertTrue(attempt.start_block(now=17202))
        self.assertEqual(attempt.position, 92)
        self.assertFalse(attempt.go(91, now=17205))
        self.assertEqual(attempt.remaining(now=17202), 9000)
        self.assertTrue(attempt.close_block(now=17220))
        self.assertTrue(attempt.start_block(now=17225))
        self.assertEqual(attempt.remaining(now=17225), 7200)
        self.assertTrue(attempt.close_block(now=17230))
        self.assertEqual(attempt.state, "done")

    def test_practice_feedback_result_and_profile_reload(self):
        attempt = self.bank.new_practice(area="R")
        self.assertTrue(attempt.start_block(now=10))
        self.assertIsNone(attempt.remaining(now=300))
        first, second = (order for _, order in attempt.items[:2])
        self.assertTrue(attempt.select(first.index(0), now=300))
        self.assertTrue(attempt.check(now=300))
        self.assertFalse(attempt.select(first.index(1), now=300))
        self.assertTrue(attempt.go(1, now=300))
        self.assertTrue(attempt.select(second.index(1), now=300))
        self.assertFalse(attempt.pause(now=302))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "profile.json"
            profile = Profile(path)
            profile.active = attempt
            profile.save()
            profile = Profile(path)
            self.assertEqual(profile.active.state, "running")
            self.assertEqual(profile.active.position, 1)
            self.assertEqual(profile.active.status(0), "Correcta")
            self.assertEqual(profile.active.status(1), "Errónea")
            self.assertFalse(profile.active.resume(now=350))
            self.assertTrue(profile.active.close_block(now=400))
            profile.finish()
            profile = Profile(path)
            self.assertIsNone(profile.active)
            total, areas, _ = profile.history[0].report(self.bank)
            self.assertEqual(total, {"Correcta": 1, "Errónea": 1, "Omitida": 4})
            self.assertEqual(areas["R"], total)

    def test_untimed_full_exam_has_no_pause_and_keeps_feedback_until_delivery(self):
        attempt = self.bank.new_exam(False)
        self.assertTrue(attempt.start_block(now=10))
        self.assertFalse(attempt.pausable)
        self.assertFalse(attempt.pause(now=12))
        self.assertTrue(attempt.select(0, now=15))
        self.assertFalse(attempt.check(now=16))
        self.assertEqual(attempt.revealed, [])


if __name__ == "__main__":
    unittest.main()
