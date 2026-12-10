import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent_registry import cli, discover, list_components, resolve, resolver
from agent_registry._version import __version__
from agent_registry.validator import validate


REPO = Path(__file__).resolve().parents[1]
MARKDOWN = "\ufeff---\r\ntítulo: Definição\r\n---\n# Olá\r\nfim".encode("utf-8")


class CliTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "catálogo com espaços"
        self.root.mkdir()
        self.manifest = self.root / "registry.json"
        self.data = {
            "schema_version": "1",
            "roles": [
                {"id": "target", "definition": "agents/target.md", "depends_on": ["base"],
                 "requirements": ["approved"], "restrictions": ["read-only"], "skills": ["guide"]},
                {"id": "base", "definition": "agents/base.md"},
            ],
            "skills": [{"id": "guide", "definition": "skills/guide/SKILL.md"}],
            "workflows": [{"id": "flow", "definition": "workflows/flow.md"}],
        }
        for category in ("roles", "skills", "workflows"):
            for item in self.data[category]:
                path = self.root / item["definition"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(MARKDOWN)
        self.save()

    def save(self):
        self.manifest.write_bytes(json.dumps(self.data).encode("utf-8"))

    def cli(self, *args, cwd=None, stdout=subprocess.PIPE, env=None):
        return subprocess.run(
            [sys.executable, "-B", "-m", "agent_registry", *args],
            cwd=self.root if cwd is None else cwd,
            env={**os.environ, "PYTHONPATH": str(REPO), "PYTHONIOENCODING": "ascii", **(env or {})},
            stdin=subprocess.DEVNULL, stdout=stdout, stderr=subprocess.PIPE, timeout=20,
        )

    def success(self, *args, **kwargs):
        proc = self.cli(*args, **kwargs)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, b"")
        return proc.stdout

    def failure(self, *args, status=1, code=None, cwd=None):
        proc = self.cli(*args, cwd=cwd)
        self.assertEqual(proc.returncode, status, proc.stderr)
        self.assertEqual(proc.stdout, b"")
        message = proc.stderr.decode("utf-8")
        self.assertTrue(message)
        self.assertNotIn("Traceback", message)
        self.assertNotIn("private-token", message)
        self.assertNotIn(str(self.root), message)
        if code:
            self.assertIn(f": {code}:", message)
        return message

    def test_json_matches_public_core_results(self):
        cases = [
            (("list",), discover(self.root)),
            (("resolve", "target"), resolve(self.root, "roles", "target")),
        ]
        for category, entry in (("roles", "target"), ("skills", "guide"), ("workflows", "flow")):
            cases.extend([
                (("list", category), list_components(self.root, category)),
                (("show", category, entry), resolve(self.root, category, entry, include_markdown=True)),
            ])
        for args, expected in cases:
            with self.subTest(args=args):
                raw = self.success("--json", *args)
                self.assertEqual(json.loads(raw.decode("utf-8")), expected)
                if args[0] == "show":
                    self.assertIn("Definição".encode("utf-8"), raw)

    def test_cwd_and_explicit_relative_or_absolute_root(self):
        default = self.success("--json", "list")
        for root in (str(self.root), self.root.name):
            with self.subTest(root=root):
                self.assertEqual(self.success("--root", root, "--json", "list", cwd=self.base), default)
        inner = self.root / "agents"
        self.failure("list", cwd=inner, code="content_unavailable")
        self.failure("--json", "version", cwd=inner, code="content_unavailable")

    def test_human_markdown_redirected_byte_for_byte(self):
        with (self.base / "captured.md").open("w+b") as output:
            self.success("show", "roles", "target", stdout=output)
            output.seek(0)
            self.assertEqual(output.read(), MARKDOWN)

    def test_human_list_and_resolve_metadata_without_markdown(self):
        (self.root / "agents/target.md").write_bytes(b"\xffprivate-token")
        (self.root / "skills/guide/SKILL.md").write_bytes(b"\xffprivate-token")
        listing = self.success("list").decode("utf-8")
        for line in ("roles:", "skills:", "workflows:", "guide — skills/guide/SKILL.md"):
            self.assertIn(line, listing)
        role = self.success("resolve", "target").decode("utf-8")
        for line in (
            "target — agents/target.md", "Requisitos: approved", "Restrições: read-only",
            "Dependências resolvidas:", "base — agents/base.md", "Skills resolvidas:",
            "guide — skills/guide/SKILL.md",
        ):
            self.assertIn(line, role)
        self.assertNotIn("private-token", role)
        self.failure("--json", "show", "roles", "target", code="content_unavailable")

    def test_validate_checks_manifest_graph_not_standalone_schema(self):
        schema = self.root / "schemas/agent-registry-v1.schema.json"
        schema.parent.mkdir()
        schema.write_bytes(b"not a schema")
        self.assertEqual(json.loads(self.success("--json", "validate")),
                         {"valid": True, "schema_version": "1"})
        self.assertIn("Catálogo válido (schema_version: 1).", self.success("validate").decode("utf-8"))
        self.data["roles"][1]["depends_on"] = ["target"]
        self.save()
        self.failure("--json", "validate", code="invalid_catalog")

    def test_validate_only_opens_manifest_without_discovery_or_subprocess(self):
        (self.root / ".git").mkdir()
        original_open = Path.open

        def only_manifest(path, *args, **kwargs):
            self.assertEqual(path, self.manifest)
            return original_open(path, *args, **kwargs)

        with (
            io.TextIOWrapper(io.BytesIO()) as stdout,
            io.TextIOWrapper(io.BytesIO()) as stderr,
            patch.object(sys, "stdout", stdout),
            patch.object(sys, "stderr", stderr),
            patch.object(Path, "open", only_manifest),
            patch.object(cli, "discover", side_effect=AssertionError("descoberta")),
            patch.object(resolver, "provenance", side_effect=AssertionError("proveniência")),
            patch.object(subprocess, "Popen", side_effect=AssertionError("subprocesso")),
        ):
            self.assertEqual(cli.main(["--root", str(self.root), "--json", "validate"]), 0)
            self.assertEqual(json.loads(stdout.buffer.getvalue()), {"valid": True, "schema_version": "1"})
            stderr.flush()
            self.assertEqual(stderr.buffer.getvalue(), b"")

    def test_validate_accepts_large_v1_manifest_but_discover_keeps_limit(self):
        raw = self.manifest.read_bytes()
        self.manifest.write_bytes(raw.ljust(resolver.MANIFEST_MAX_BYTES + 1))
        self.assertIsNone(validate(self.root))
        self.assertEqual(json.loads(self.success("--json", "validate")),
                         {"valid": True, "schema_version": "1"})
        self.failure("--json", "list", code="size_limit")

    def test_validate_rejects_redirected_root(self):
        link = self.base / "private-token"
        if os.name == "nt":
            result = subprocess.run(
                ["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(self.root)],
                capture_output=True, timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.addCleanup(link.rmdir)
        else:
            link.symlink_to(self.root, target_is_directory=True)
        self.failure("--root", str(link), "--json", "validate", code="invalid_input")

    def test_validate_sanitizes_root_and_path_errors(self):
        for root in (self.base / "private-token", self.manifest):
            with self.subTest(root=root):
                self.failure("--root", str(root), "validate", code="invalid_input")
        (self.root / "agents/target.md").unlink()
        self.failure("--json", "validate", code="content_unavailable")
        self.manifest.unlink()
        self.failure("validate", code="content_unavailable")

    def test_version_with_no_git_executable(self):
        (self.root / ".git").mkdir()
        value = json.loads(self.success("--json", "version", env={"PATH": ""}))
        self.assertEqual(value, {
            "version": __version__, "schema_version": "1",
            "provenance": {"commit": None, "state": "unavailable"},
        })
        human = self.success("version", env={"PATH": ""}).decode("utf-8")
        self.assertIn(f"agents {__version__}", human)
        self.assertIn("schema_version: 1", human)
        self.assertIn("Proveniência: unavailable", human)
        self.assertNotIn("HEAD observado:", human)

    def test_help_needs_no_catalog(self):
        help_text = self.success("--root", "nonexistent", "--help", cwd=self.base).decode("utf-8")
        self.assertIn("python -B -m agent_registry", help_text)
        self.assertIn("--root PATH", help_text)
        self.assertIn("--json", help_text)
        for command in ("list", "show", "resolve", "validate", "version"):
            with self.subTest(command=command):
                self.assertIn(command, help_text)
                self.assertIn(f"agent_registry {command}",
                              self.success(command, "--help", cwd=self.base).decode("utf-8"))

    def test_invalid_syntax(self):
        for args in (
            (), ("private-token",), ("--root",), ("--roo", str(self.root), "list"),
            ("list", "agents"), ("list", "private-token"), ("list", "--json"),
            ("show", "private-token", "target"), ("show", "roles"),
            ("resolve",), ("validate", "extra"), ("version", "--root", "."),
        ):
            with self.subTest(args=args):
                self.assertIn("--help", self.failure(*args, status=2))

    def test_core_diagnostics(self):
        self.failure("--json", "resolve", "missing", code="not_found")
        self.failure("show", "workflows", "missing", code="not_found")
        self.failure("resolve", "private-token!", code="invalid_input")
        self.failure("--root", "", "validate", code="invalid_input")
        self.manifest.write_bytes(b'{"private-token": invalid')
        self.failure("--json", "list", code="invalid_catalog")
        self.failure("--json", "validate", code="invalid_catalog")
        self.data["schema_version"] = "private-token"
        self.save()
        self.failure("validate", code="incompatible_version")
        self.failure("--json", "version", code="incompatible_version")

    def test_successful_commands_leave_catalog_untouched(self):
        def snapshot():
            return {
                path.relative_to(self.root): (
                    None if path.is_dir() else (path.read_bytes(), path.stat().st_mtime_ns)
                )
                for path in self.root.rglob("*")
            }

        before = snapshot()
        for args in (("list",), ("show", "roles", "target"), ("resolve", "target"), ("validate",), ("version",)):
            self.success(*args)
        self.assertEqual(snapshot(), before)
