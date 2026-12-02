from pathlib import Path
import tempfile
import tkinter as tk
import unittest

from esimulator.exam import Profile
from esimulator.ui import App


class PracticeInteractionTest(unittest.TestCase):
    def test_double_click_checks_the_option_after_a_single_click_keeps_it_mounted(self):
        try:
            root = tk.Tk()
        except tk.TclError as error:
            self.skipTest(f"Interfaz gráfica no disponible: {error}")
        self.addCleanup(root.destroy)
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        profile = Profile(Path(temp.name) / "profile.json")
        app = App(root, profile=profile)
        root.update()
        app.begin_practice()
        root.update()
        question_id = app.active.question_id
        option = app.answer_buttons[1][1]
        option.event_generate("<Enter>", x=12, y=12)
        option.event_generate("<ButtonPress-1>", x=12, y=12, time=1000)
        option.event_generate("<ButtonRelease-1>", x=12, y=12, time=1030)
        root.update()
        self.assertTrue(option.winfo_exists())
        self.assertEqual(app.active.answers[question_id], 1)
        self.assertEqual(app.active.revealed, [])
        option.event_generate("<ButtonPress-1>", x=12, y=12, time=1110)
        root.update()
        self.assertEqual(app.active.revealed, [question_id])
        self.assertIsNone(app.timer)


if __name__ == "__main__":
    unittest.main()
