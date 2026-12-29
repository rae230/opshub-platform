"""Exercise the launcher without opening a Docker connection."""

import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import opshub


class LauncherTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.store = Path(temp.name)
        self.commands = []
        self.volume = True

    def docker(self, cmd, **kwargs):
        if cmd[1] == "context":
            return subprocess.CompletedProcess(cmd, 0, "unix:///var/run/docker.sock")
        if cmd[1] == "volume":
            return subprocess.CompletedProcess(cmd, 0 if self.volume else 1, cmd[3])
        if cmd[1:3] != ["compose", "version"]:
            self.commands.append((cmd, kwargs["env"].copy()))
        return subprocess.CompletedProcess(cmd, 0)

    def launch(self, *args):
        with (
            patch.object(opshub, "STORE", self.store),
            patch.object(opshub.subprocess, "run", self.docker),
            patch("sys.argv", ["opshub.py", *args]),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            opshub.main()

    def test_resume_and_isolation(self):
        self.launch("--port", "8123", "--name", "Orbit")
        first = self.commands[-1][1]
        self.assertEqual(first["DELIVERY_ENABLED"], "false")
        self.assertEqual(first["REGISTRATION_OPEN"], "false")
        self.assertTrue(any("app.local_admin" in cmd for cmd, _ in self.commands))
        self.assertTrue(
            all(
                first["POSTGRES_PASSWORD"] not in " ".join(cmd)
                for cmd, _ in self.commands
            )
        )
        if os.name == "posix":
            self.assertEqual((self.store / "local.json").stat().st_mode & 0o077, 0)
        self.commands.clear()
        self.launch("start", "--registration", "open")
        second = self.commands[-1][1]
        self.assertFalse(any("build" in cmd for cmd, _ in self.commands))
        self.assertTrue(first["JWT_SECRET"] == second["JWT_SECRET"])
        self.assertEqual(second["WEB_PORT"], "8123")
        self.assertEqual(second["REGISTRATION_OPEN"], "true")
        self.launch("--instance", "other")
        self.assertTrue(first["JWT_SECRET"] != self.commands[-1][1]["JWT_SECRET"])

    def test_missing_volume_blocks_start(self):
        self.launch()
        self.commands.clear()
        self.volume = False
        with self.assertRaisesRegex(SystemExit, "volume not found"):
            self.launch()
        self.assertFalse(any("up" in cmd for cmd, _ in self.commands))

    def test_invalid_input(self):
        for args in (
            ("--instance", "../other"),
            ("--port", "0"),
            ("--repository", "https://example.org"),
            ("--name", " "),
        ):
            with self.assertRaises(SystemExit):
                self.launch(*args)
        self.assertFalse(self.commands)
