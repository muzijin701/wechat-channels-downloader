import base64
import contextlib
import io
import os
import sys
import unittest
from unittest.mock import patch

import main
from downloader.launcher import launch, restore_streams, show_startup_error


@unittest.skipUnless(sys.platform == "win32", "Windows console and Windows Terminal entry")
class WindowsStartupTests(unittest.TestCase):
    def test_detached_entry_relaunches_itself_and_prefers_powershell_seven(self):
        with (patch.object(sys, "executable", "D:/归档;tools' test/wechat-channels-downloader.exe"),
              patch.object(sys, "argv", ["program.exe", "--terminal-smoke-test"]),
              patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=0),
              patch("ctypes.windll.kernel32.AttachConsole", return_value=0),
              patch("shutil.which", side_effect=lambda name: {"wt.exe": "wt.exe", "pwsh.exe": "pwsh.exe"}.get(name)),
              patch("subprocess.run") as started):
            self.assertFalse(launch())
            arguments = started.call_args.args[0]
            self.assertEqual(arguments[:3], ["wt.exe", "-w", "new"])
            self.assertIn("pwsh.exe", arguments)
            command = base64.b64decode(arguments[-1]).decode("utf-16-le")
            self.assertIn("wechat-channels-downloader.exe", command)
            self.assertNotIn("-cli.exe", command)
            self.assertIn("归档;tools'' test", command)
            self.assertIn("--terminal-child", command)
            self.assertIn("--terminal-smoke-test", command)

    def test_direct_cli_flags_stay_in_place_without_launching_wt(self):
        for args in (
            ["--version"],
            ["-v"],
            ["--help"],
            ["-h"],
            ["--paths"],
            ["--data-dir", "./custom", "--paths"],
            ["--data-dir=./custom", "--paths"],
        ):
            with self.subTest(args=args):
                with (patch.object(sys, "argv", ["program.exe", *args]),
                      patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=0),
                      patch("ctypes.windll.kernel32.AttachConsole", return_value=0),
                      patch("ctypes.windll.kernel32.AllocConsole") as allocated,
                      patch("subprocess.run") as started):
                    self.assertTrue(launch())
                    allocated.assert_not_called()
                    started.assert_not_called()

    def test_relative_data_dir_is_resolved_from_cwd_before_wt_handoff(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            cwd = Path(tmp)
            expected = os.path.abspath(os.path.join(str(cwd), "./sub;dir's/data"))
            with (patch.object(sys, "executable", "D:/tools/wechat-channels-downloader.exe"),
                  patch.object(sys, "argv", ["program.exe", "--data-dir", "./sub;dir's/data"]),
                  patch("pathlib.Path.cwd", return_value=cwd),
                  patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=0),
                  patch("ctypes.windll.kernel32.AttachConsole", return_value=0),
                  patch("shutil.which", side_effect=lambda name: {"wt.exe": "wt.exe", "pwsh.exe": "pwsh.exe"}.get(name)),
                  patch("subprocess.run") as started):
                self.assertFalse(launch())
                arguments = started.call_args.args[0]
                command = base64.b64decode(arguments[-1]).decode("utf-16-le")
                self.assertIn("--terminal-child", command)
                self.assertIn("--data-dir", command)
                self.assertIn(expected.replace("'", "''"), command)

    def test_direct_cli_flags_allocate_console_when_streams_are_missing(self):
        with contextlib.ExitStack() as stack:
            for name in ("stdin", "stdout", "stderr", "__stdin__", "__stdout__", "__stderr__"):
                stack.enter_context(patch.object(sys, name, None))
            stack.enter_context(patch.object(sys, "argv", ["program.exe", "--help"]))
            stack.enter_context(patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=0))
            stack.enter_context(patch("ctypes.windll.kernel32.AttachConsole", return_value=0))
            allocated = stack.enter_context(patch("ctypes.windll.kernel32.AllocConsole", return_value=1))
            streams = [io.StringIO() for _ in range(3)]
            opened = stack.enter_context(patch("builtins.open", side_effect=streams))

            self.assertTrue(launch())
            allocated.assert_called_once()
            self.assertEqual([call.args[0] for call in opened.call_args_list], ["CONIN$", "CONOUT$", "CONOUT$"])

    def test_direct_cli_flags_preserve_redirected_streams(self):
        for flag in ("--version", "--help", "-h"):
            with self.subTest(flag=flag):
                stdout = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
                stderr = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
                try:
                    with (patch.object(sys, "argv", ["program.exe", flag]),
                          patch.object(sys, "stdout", stdout),
                          patch.object(sys, "stderr", stderr),
                          patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=2),
                          patch("ctypes.windll.kernel32.AttachConsole") as attached,
                          patch("builtins.open") as opened):
                        self.assertTrue(launch())
                        self.assertIs(sys.stdout, stdout)
                        self.assertIs(sys.stderr, stderr)
                        self.assertEqual(stdout.encoding, "utf-8")
                        self.assertEqual(stderr.encoding, "utf-8")
                        attached.assert_not_called()
                        opened.assert_not_called()
                finally:
                    stdout.close()
                    stderr.close()

    def test_help_output_is_utf8_when_stdout_uses_legacy_encoding(self):
        stdout_buffer = io.BytesIO()
        stdout = io.TextIOWrapper(stdout_buffer, encoding="cp1252")
        stderr = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")
        try:
            with (patch.object(sys, "argv", ["program.exe", "--help"]),
                  patch.object(sys, "stdout", stdout),
                  patch.object(sys, "stderr", stderr),
                  patch.object(sys, "frozen", True, create=True),
                  patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=2),
                  patch("ctypes.windll.kernel32.AttachConsole")):
                main.main()
            stdout.flush()
            output = stdout_buffer.getvalue().decode("utf-8").replace("\r\n", "\n")
            self.assertEqual(output, main.USAGE)
        finally:
            stdout.close()
            stderr.close()

    def test_existing_console_and_attached_parent_stay_in_place(self):
        for count, attached in ((2, 0), (0, 1)):
            with self.subTest(count=count, attached=attached):
                with (patch.object(sys, "argv", ["program.exe"]),
                      patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=count),
                      patch("ctypes.windll.kernel32.AttachConsole", return_value=attached),
                      patch("ctypes.windll.kernel32.AllocConsole") as allocated,
                      patch("subprocess.run") as started):
                    self.assertTrue(launch())
                    allocated.assert_not_called()
                    started.assert_not_called()

    def test_legacy_double_click_hands_off_but_terminal_child_does_not_loop(self):
        for child in (False, True):
            with self.subTest(child=child):
                with (patch.object(sys, "argv", ["program.exe", *(["--terminal-child"] if child else [])]),
                      patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=1),
                      patch("ctypes.windll.kernel32.AttachConsole") as attached,
                      patch("shutil.which", return_value="wt.exe"), patch("subprocess.run") as started):
                    self.assertEqual(launch(), child)
                    self.assertEqual(sys.argv, ["program.exe"])
                    attached.assert_not_called()
                    self.assertEqual(started.call_count, 0 if child else 1)

    def test_terminal_unavailable_or_failed_uses_current_or_allocated_console(self):
        for count in (0, 1):
            for terminal in (None, "wt.exe"):
                with self.subTest(count=count, terminal=terminal):
                    with (patch.object(sys, "argv", ["program.exe"]),
                          patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=count),
                          patch("ctypes.windll.kernel32.AttachConsole", return_value=0),
                          patch("ctypes.windll.kernel32.AllocConsole", return_value=1) as allocated,
                          patch("shutil.which", return_value=terminal),
                          patch("subprocess.run", side_effect=OSError("private-path")) as started):
                        self.assertTrue(launch())
                        self.assertEqual(allocated.call_count, 0 if count else 1)
                        self.assertEqual(started.call_count, 1 if terminal else 0)

    def test_shell_fallbacks_keep_encoded_or_delayed_arguments(self):
        for powershell in ("powershell.exe", None):
            with self.subTest(powershell=powershell):
                with (patch.dict(os.environ), patch.object(sys, "argv", ["program.exe"]),
                      patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=0),
                      patch("ctypes.windll.kernel32.AttachConsole", return_value=0),
                      patch("shutil.which", side_effect=lambda name: "wt.exe" if name == "wt.exe" else
                            powershell if name == "powershell.exe" else None), patch("subprocess.run") as started):
                    self.assertFalse(launch())
                    arguments = started.call_args.args[0]
                    self.assertIn(powershell or os.environ["ComSpec"], arguments)
                    if not powershell:
                        self.assertEqual(arguments[-1], "%WCD_LAUNCH_COMMAND%")
                        self.assertIn("--terminal-child", os.environ["WCD_LAUNCH_COMMAND"])

    def test_missing_python_and_textual_streams_are_restored_without_replacing_redirection(self):
        with contextlib.ExitStack() as stack:
            for name in ("stdin", "stdout", "stderr", "__stdin__", "__stdout__", "__stderr__"):
                stack.enter_context(patch.object(sys, name, None))
            streams = [io.StringIO() for _ in range(3)]
            opened = stack.enter_context(patch("builtins.open", side_effect=streams))
            restore_streams()
            self.assertIs(sys.stdin, sys.__stdin__)
            self.assertIs(sys.stdout, sys.__stdout__)
            self.assertIs(sys.stderr, sys.__stderr__)
            self.assertEqual([call.args[0] for call in opened.call_args_list], ["CONIN$", "CONOUT$", "CONOUT$"])
            restore_streams()
            self.assertEqual(opened.call_count, 3)

    def test_startup_failure_has_nonzero_exit_and_does_not_expose_private_paths(self):
        with (patch.object(sys, "argv", ["program.exe"]),
              patch("ctypes.windll.kernel32.GetConsoleProcessList", return_value=0),
              patch("ctypes.windll.kernel32.AttachConsole", return_value=0),
              patch("ctypes.windll.kernel32.AllocConsole", side_effect=OSError("private-path")),
              patch("shutil.which", return_value=None), patch("ctypes.windll.user32.MessageBoxW") as message):
            with self.assertRaises(SystemExit) as error:
                launch()
            self.assertEqual(error.exception.code, 1)
            self.assertNotIn("private-path", message.call_args.args[1])

    def test_show_startup_error_uses_messagebox_when_frozen_without_parent_console(self):
        with (patch.object(sys, "frozen", True, create=True),
              patch("downloader.launcher.has_parent_console", return_value=False),
              patch("ctypes.windll.user32.MessageBoxW") as message):
            show_startup_error("便携数据目录不可写")
            message.assert_called_once()
            self.assertIn("便携数据目录不可写", message.call_args.args[1])

    def test_source_offline_smoke_does_not_open_a_terminal(self):
        output = io.StringIO()
        with (patch.object(sys, "argv", ["program.exe", "--smoke-test"]),
              patch("subprocess.run") as started, contextlib.redirect_stdout(output)):
            main.main()
        self.assertIn("SMOKE_OK", output.getvalue())
        started.assert_not_called()
