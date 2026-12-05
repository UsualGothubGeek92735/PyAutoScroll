import contextlib
import io
import sys
import unittest
from unittest.mock import patch

from main import parse_args


class ParseArgsTests(unittest.TestCase):
    def test_accepts_positive_finite_interval(self):
        with patch.object(sys, "argv", ["main.py", "--interval", "0.25"]):
            self.assertEqual(parse_args().interval, 0.25)

    def test_rejects_non_positive_or_non_finite_interval(self):
        for interval in ("0", "-1", "nan", "inf"):
            with self.subTest(interval=interval):
                with (
                    patch.object(sys, "argv", ["main.py", "--interval", interval]),
                    contextlib.redirect_stderr(io.StringIO()),
                    self.assertRaises(SystemExit) as error,
                ):
                    parse_args()
                self.assertEqual(error.exception.code, 2)


if __name__ == "__main__":
    unittest.main()
