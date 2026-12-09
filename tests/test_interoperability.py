import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from agent_registry import discover, list_components, resolve
from integrations.compatibility import evaluate, load_document


REPO = Path(__file__).resolve().parents[1]
EXAMPLES = REPO / "templates/interop"


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.profile = load_document(EXAMPLES / "profile.synthetic.json")
        self.retrieval = load_document(EXAMPLES / "scenario.retrieve.json")
        self.review = load_document(EXAMPLES / "scenario.independent-review.json")

    def test_cen_06_missing_required_and_optional_are_distinct(self):
        self.profile["capabilities"].pop("query_catalog")
        self.retrieval["required"].append("mcp_stdio")
        self.retrieval["optional"].remove("mcp_stdio")
        result = evaluate(self.profile, self.retrieval)
        self.assertEqual(result["status"], "incomplete")
        self.assertEqual(result["missing_required"], {"mcp_stdio": "unavailable", "query_catalog": "unknown"})
        self.assertEqual(result["optional"], {"skill_discovery": "unknown"})
        self.assertEqual(result["authorization"], "not_evaluated")

    def test_retrieval_rejects_routes_that_are_only_optional(self):
        scenario = dict(self.retrieval, required=["supervised_dispatch"],
                        optional=["read_definitions", "query_catalog", "mcp_stdio"])
        with self.assertRaisesRegex(ValueError, "Retrieval requires"):
            evaluate(self.profile, scenario)

    def test_retrieval_accepts_each_route_as_the_only_requirement(self):
        for route in ("read_definitions", "query_catalog", "mcp_stdio"):
            with self.subTest(route=route):
                scenario = dict(self.retrieval, required=[route], optional=[])
                profile = dict(self.profile, capabilities={
                    route: {"state": "demonstrated", "evidence": "Synthetic route observation"},
                })
                result = evaluate(profile, scenario)
                self.assertEqual(result["status"], "synthetic_match")
                self.assertEqual(result["required"], {route: "demonstrated"})

    def test_retrieval_without_evidence_is_incomplete(self):
        for route in ("read_definitions", "query_catalog", "mcp_stdio"):
            with self.subTest(route=route):
                scenario = dict(self.retrieval, required=[route], optional=[])
                profile = dict(self.profile, capabilities={})
                result = evaluate(profile, scenario)
                self.assertEqual(result["status"], "incomplete")
                self.assertEqual(result["missing_required"], {route: "unknown"})
                profile["capabilities"][route] = {"state": "demonstrated"}
                with self.assertRaisesRegex(ValueError, "require evidence"):
                    evaluate(profile, scenario)

    def test_cen_07_independence_cannot_be_weakened_or_inferred(self):
        self.profile["capabilities"].update({
            key: {"state": "demonstrated", "evidence": "fixture, not an actual observation"}
            for key in self.review["required"]
        })
        for key in ("separate_session", "separate_checkout", "pinned_revision"):
            with self.subTest(key=key):
                observed = self.profile["capabilities"].pop(key)
                self.assertEqual(evaluate(self.profile, self.review)["missing_required"], {key: "unknown"})
                weakened = dict(self.review, required=[x for x in self.review["required"] if x != key])
                with self.assertRaises(ValueError):
                    evaluate(self.profile, weakened)
                self.profile["capabilities"][key] = observed
        self.assertEqual(evaluate(self.profile, self.review)["status"], "synthetic_match")

    def test_cen_13_new_environment_is_only_a_profile(self):
        original = evaluate(self.profile, self.retrieval)
        self.assertEqual(original["status"], "synthetic_match")
        self.assertEqual(original["optional"], {"mcp_stdio": "unavailable", "skill_discovery": "unknown"})
        new_profile = dict(self.profile, id="another-fictional-reader")
        changed = evaluate(new_profile, dict(self.retrieval, required=list(reversed(self.retrieval["required"]))))
        self.assertEqual(json.dumps(changed), json.dumps(dict(original, profile=new_profile["id"])))

    def test_malformed_contracts_fail_without_guessing(self):
        for profile, scenario in (
            (dict(self.profile, contract_version="2"), self.retrieval),
            (dict(self.profile, authorization="allow"), self.retrieval),
            (dict(self.profile, capabilities={"role_session": {"state": "demonstrated"}}), self.retrieval),
            (dict(self.profile, capabilities={"not_in_contract": {"state": "unknown"}}), self.retrieval),
            (self.profile, dict(self.retrieval, required=["mcp_stdio"])),
            (self.profile, dict(self.retrieval, required=["query_catalog", "query_catalog"])),
        ):
            with self.subTest(profile=profile, scenario=scenario), self.assertRaises(ValueError):
                evaluate(profile, scenario)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicates.json"
            path.write_text('{"id": "one", "id": "two"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                load_document(path)


class ConsumptionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.consumer = Path(temp.name)
        self.instructions = self.consumer / "AGENTS.md"
        self.local = b"\xef\xbb\xbf# Consumer\r\nUse local format and do not edit.\r\n"
        self.instructions.write_bytes(self.local)
        self.env = dict(os.environ, PYTHONPATH=str(REPO))

    def cli(self, *args, root=REPO, structured=True, check=True):
        command = [sys.executable, "-B", "-m", "agent_registry", "--root", str(root)]
        if structured:
            command.append("--json")
        return subprocess.run(command + list(args), cwd=self.consumer, env=self.env,
                              capture_output=True, check=check, timeout=30)

    def test_cen_01_to_05_and_08_and_12_core_cli_without_mcp(self):
        for category, component in (
            ("roles", "implementer"), ("skills", "review-code-security"),
            ("workflows", "spec-driven-delivery"),
        ):
            with self.subTest(category=category):
                self.assertEqual(json.loads(self.cli("list", category).stdout), list_components(REPO, category))
                definition = resolve(REPO, category, component, include_markdown=True)
                self.assertEqual(json.loads(self.cli("show", category, component).stdout), definition)
                path = definition["component"]["definition"]
                self.assertEqual(self.cli("show", category, component, structured=False).stdout,
                                 (REPO / path).read_bytes())
        associated = json.loads(self.cli("resolve", "security-auditor").stdout)
        self.assertEqual(associated, resolve(REPO, "roles", "security-auditor"))
        self.assertEqual(self.instructions.read_bytes(), self.local)
        self.assertEqual(list(self.consumer.iterdir()), [self.instructions])

    def test_cen_09_distinguishes_fixed_bytes_working_copy_and_unavailable(self):
        source = self.consumer / "catalog"
        source.mkdir()
        for name in ("agents", "skills", "workflows"):
            shutil.copytree(REPO / name, source / name)
        shutil.copyfile(REPO / "registry.json", source / "registry.json")
        observed = json.loads(self.cli("show", "roles", "implementer", root=source).stdout)
        self.assertEqual(observed["provenance"], {"state": "unavailable", "commit": None})
        git = shutil.which("git")
        self.assertIsNotNone(git, "Proving immutable source requires Git.")
        self.env = {key: value for key, value in self.env.items() if not key.upper().startswith("GIT_")}
        self.env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="")

        def local_git(*args):
            return subprocess.run([git, "-c", "core.autocrlf=false", *args], cwd=source,
                                  env=self.env, capture_output=True, check=True, timeout=20).stdout

        local_git("init", "--template=")
        local_git("add", ".")
        local_git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                  "-c", "commit.gpgsign=false", "commit", "-m", "Synthetic catalog")
        sha = local_git("rev-parse", "HEAD").decode("ascii").strip()
        matched = json.loads(self.cli("show", "roles", "implementer", root=source).stdout)
        self.assertEqual(matched["provenance"], {"state": "matches_commit", "commit": sha})
        (source / "agents/implementer.md").write_bytes(b"# Local synthetic definition")
        changed = json.loads(self.cli("show", "roles", "implementer", root=source).stdout)
        self.assertEqual(changed["provenance"], {"state": "working_copy", "commit": sha})
        self.assertEqual(changed, resolve(source, "roles", "implementer", include_markdown=True))
        self.assertEqual(json.loads(self.cli("version", root=source).stdout)["provenance"],
                         discover(source)["provenance"])
        self.env["PATH"] = ""
        observed = json.loads(self.cli("show", "roles", "implementer", root=source).stdout)
        self.assertEqual(observed["provenance"], {"state": "unavailable", "commit": None})
        self.assertEqual(observed["markdown"], changed["markdown"])

    def test_cen_10_component_error_and_recovery(self):
        failed = self.cli("show", "roles", "missing-example", check=False)
        self.assertEqual(failed.returncode, 1)
        self.assertEqual(failed.stdout, b"")
        self.assertIn(b"not_found", failed.stderr)
        self.assertEqual(self.cli("list", "roles").returncode, 0)

    def test_cen_11_auditor_retrieval_is_not_execution(self):
        found = json.loads(self.cli("show", "roles", "security-auditor").stdout)
        self.assertEqual(found, resolve(REPO, "roles", "security-auditor", include_markdown=True))
        self.assertIn("explicit-owner-request", found["component"]["requirements"])
        self.assertEqual(list(self.consumer.iterdir()), [self.instructions])

    @unittest.skipUnless(shutil.which("pwsh"), "Orca template smoke test requires PowerShell 7.3+")
    def test_cen_14_orca_dry_run_and_audit_gate(self):
        version = subprocess.check_output(
            ["pwsh", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"], timeout=30,
        ).strip().split(b".", 2)
        if tuple(map(int, version[:2])) < (7, 3):
            self.skipTest("Orca template smoke test requires PowerShell 7.3+")
        brief = self.consumer / "brief.md"
        brief.write_text("Synthetic brief; do not launch.", encoding="utf-8")
        adapter = REPO / "templates/orca/Start-Role.ps1"
        command = ["pwsh", "-NoProfile", "-File", str(adapter), "-Worktree", "current",
                   "-ConfigPath", str(adapter.with_name("roles.example.json")), "-DryRun"]
        env = dict(self.env, ORCA_CLI_COMMAND=str(self.consumer / "must-not-invoke"))
        planned = subprocess.run(command + ["-Role", "implementer", "-BriefFile", str(brief)],
                                 cwd=self.consumer, env=env, capture_output=True, check=True, timeout=30)
        preview = json.loads(planned.stdout)
        self.assertEqual(preview["arguments"][:2], ["orchestration", "worker-start"])
        self.assertFalse(Path(preview["arguments"][preview["arguments"].index("--spec-file") + 1]).exists())
        rejected = subprocess.run(command + ["-Role", "security-auditor", "-BriefFile", str(brief)],
                                  cwd=self.consumer, env=env, capture_output=True, timeout=30)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertIn(b"pedido expl", rejected.stderr)
