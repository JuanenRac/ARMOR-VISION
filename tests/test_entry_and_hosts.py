# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
"""`python -m armor_vision` hands the command line to the same function as the installed command, and the check of the listening address knows a loopback address from a name or a mistake."""
import runpy
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from armor_vision import cli, service  # noqa: E402


class EntryPoint(unittest.TestCase):
    def test_the_module_exits_with_the_code_of_the_command_line(self) -> None:
        for code in (0, 2):
            with self.subTest(code=code), mock.patch.object(cli, "main", return_value=code), self.assertRaises(SystemExit) as caught:
                runpy.run_module("armor_vision", run_name="__main__")
            self.assertEqual(caught.exception.code, code)


class Loopback(unittest.TestCase):
    def test_only_the_machine_itself_is_loopback(self) -> None:
        for host in ("localhost", "127.0.0.1", "127.9.9.9", "::1"):
            with self.subTest(host=host):
                self.assertTrue(service._is_loopback(host))
        for host in ("", "0.0.0.0", "192.168.0.10", "8.8.8.8", "::", "example.lan", "LOCALHOST", "127.0.0.1 ", "127.0.0", "not a host"):
            with self.subTest(host=host):
                self.assertFalse(service._is_loopback(host))


if __name__ == "__main__":
    unittest.main()
