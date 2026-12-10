"""B3-CC-H: the title screen redraws itself centered when the terminal is resized."""
import builtins
import contextlib
import io
import signal
import unittest
from unittest import mock

import main

HAS_WINCH = hasattr(signal, "SIGWINCH")


def _redraw(cols, waiting):
    """Call the SIGWINCH handler directly at width `cols` with `waiting` as the waiting prompt."""
    out = io.StringIO()
    with mock.patch.object(main, "terminal_cols", return_value=cols), \
            mock.patch.object(main, "_waiting_prompt", waiting), contextlib.redirect_stdout(out):
        main.redraw_title(signal.SIGWINCH if HAS_WINCH else None, None)
    return out.getvalue()


class RedrawTests(unittest.TestCase):
    def test_mode_prompt_redrawn_for_new_width(self):
        text = _redraw(160, main.MODE_PROMPT)
        self.assertTrue(text.startswith(main.CLEAR_SCREEN))
        body = text[len(main.CLEAR_SCREEN):]
        title = "\n".join(main.title_lines(160)) + "\n"
        self.assertTrue(body.startswith(title))
        prompt = body[len(title):]
        self.assertEqual(prompt, main.centered_prompt(main.MODE_PROMPT, 160))
        question = prompt.split("\n")[0]
        self.assertEqual(question.strip(), main.MODE_PROMPT)
        self.assertEqual(len(question) - len(question.lstrip()), (160 - len(main.MODE_PROMPT)) // 2)

    def test_start_prompt_redrawn_for_new_width(self):
        text = _redraw(160, main.START_PROMPT)
        self.assertTrue(text.startswith(main.CLEAR_SCREEN))
        title = "\n".join(main.title_lines(160)) + "\n"
        self.assertIn(title, text)
        prompt = text[len(main.CLEAR_SCREEN) + len(title):]
        self.assertEqual(prompt, "\n".join(main.center_line(main.START_PROMPT, 160)))
        self.assertEqual(len(prompt) - len(prompt.lstrip()), (160 - len(main.START_PROMPT)) // 2)

    def test_width_used_is_the_new_one(self):
        narrow, wide = _redraw(120, main.MODE_PROMPT), _redraw(180, main.MODE_PROMPT)
        self.assertIn("\n".join(main.title_lines(180)), wide)
        self.assertNotIn("\n".join(main.title_lines(120)), wide)
        self.assertIn("\n".join(main.title_lines(120)), narrow)

    def test_no_waiting_prompt_draws_title_only(self):
        text = _redraw(160, None)
        self.assertEqual(text, main.CLEAR_SCREEN + "\n".join(main.title_lines(160)) + "\n")


class SafeInputWidthTests(unittest.TestCase):
    def test_retry_after_resize_uses_new_width(self):
        widths = iter([120, 160])
        answers = iter(["banana", "auto"])
        prompts = []

        def fake_input(prompt=""):
            prompts.append(prompt)
            return next(answers)

        with mock.patch.object(main, "terminal_cols", lambda: next(widths)), \
                mock.patch.object(builtins, "input", fake_input), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(main.safe_input(main.MODE_PROMPT, "auto", "manual"), "auto")
        self.assertEqual(prompts, [main.centered_prompt(main.MODE_PROMPT, 120),
                                   main.centered_prompt(main.MODE_PROMPT, 160)])


@unittest.skipUnless(HAS_WINCH, "no SIGWINCH on this platform")
class HandlerTests(unittest.TestCase):
    def setUp(self):
        self.sentinel = lambda signum, frame: None
        self.before = signal.signal(signal.SIGWINCH, self.sentinel)

    def tearDown(self):
        signal.signal(signal.SIGWINCH, self.before if self.before is not None else signal.SIG_DFL)

    def _title_screen(self, answers):
        answers = iter(answers)
        seen = []

        def fake_input(prompt=""):
            seen.append((signal.getsignal(signal.SIGWINCH), main._waiting_prompt))
            answer = next(answers)
            if isinstance(answer, BaseException):
                raise answer
            return answer

        size = mock.Mock(columns=120)
        with mock.patch.object(main.os, "system"), \
                mock.patch.object(main.shutil, "get_terminal_size", return_value=size), \
                mock.patch.object(builtins, "input", fake_input), \
                contextlib.redirect_stdout(io.StringIO()):
            return main.title_screen(), seen

    def test_handler_installed_while_waiting_and_restored_after(self):
        mode, seen = self._title_screen(["banana", "auto", ""])
        self.assertEqual(mode, "auto")
        self.assertEqual(seen, [(main.redraw_title, main.MODE_PROMPT),
                                (main.redraw_title, main.MODE_PROMPT),
                                (main.redraw_title, main.START_PROMPT)])
        self.assertIs(signal.getsignal(signal.SIGWINCH), self.sentinel)
        self.assertIsNone(main._waiting_prompt)

    def test_handler_restored_when_title_screen_raises(self):
        with self.assertRaises(KeyboardInterrupt):
            self._title_screen(["auto", KeyboardInterrupt()])
        self.assertIs(signal.getsignal(signal.SIGWINCH), self.sentinel)
        self.assertIsNone(main._waiting_prompt)


if __name__ == "__main__":
    unittest.main()
