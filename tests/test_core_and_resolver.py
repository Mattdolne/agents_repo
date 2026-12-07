import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from agent_registry import ResolverError, discover, list_components, locate, resolve
from agent_registry import resolver


REPO = Path(__file__).resolve().parents[1]
ROLE = "agents/target.md"
SKILL = "skills/one/SKILL.md"
TEXT = b"\xef\xbb\xbf---\r\nname: one\r\n---\n# Defini\xc3\xa7\xc3\xa3o\r\nfim"


class CatalogFixture:
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.manifest = self.root / "registry.json"
        self.data = {
            "schema_version": "1",
            "roles": [
                {"id": "target", "definition": ROLE, "skills": ["one"],
                 "depends_on": ["zeta", "gamma", "beta"],
                 "requirements": ["owner"], "restrictions": ["read-only"]},
                {"id": "gamma", "definition": "agents/gamma.md", "depends_on": ["alpha"]},
                {"id": "zeta", "definition": "agents/zeta.md"},
                {"id": "beta", "definition": "agents/beta.md", "depends_on": ["alpha"]},
                {"id": "alpha", "definition": "agents/alpha.md", "skills": ["two"]},
            ],
            "skills": [
                {"id": "two", "definition": "skills/two/SKILL.md"},
                {"id": "one", "definition": SKILL, "requirements": ["owner"], "depends_on": ["two"]},
            ],
            "workflows": [{"id": "flow", "definition": "workflows/flow.md"}],
        }
        for category in ("roles", "skills", "workflows"):
            for entry in self.data[category]:
                path = self.root / entry["definition"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(TEXT)
        self.save()

    def save(self):
        self.manifest.write_bytes(json.dumps(self.data).encode("utf-8"))


class ResolverTests(CatalogFixture, unittest.TestCase):
    def assert_error(self, code, call, *args, **kwargs):
        with self.assertRaises(ResolverError) as caught:
            call(*args, **kwargs)
        self.assertEqual(caught.exception.code, code)
        self.assertNotIn(str(self.root), str(caught.exception))
        self.assertNotIn("private-token", str(caught.exception))
        self.assertIsNone(caught.exception.__context__)

    def test_api_sorted_metadata_and_json(self):
        discovered = discover(self.root)
        self.assertEqual(list(discovered["components"]), ["roles", "skills", "workflows"])
        listed = list_components(self.root, "roles")
        self.assertEqual(listed["category"], "roles")
        self.assertEqual(listed["components"], discovered["components"]["roles"])
        self.assertEqual([entry["id"] for entry in listed["components"]],
                         ["alpha", "beta", "gamma", "target", "zeta"])
        item = locate(self.root, "roles", "target")
        self.assertEqual(item["component"], {
            "category": "roles", "id": "target", "definition": ROLE, "skills": ["one"],
            "depends_on": ["zeta", "gamma", "beta"],
            "requirements": ["owner"], "restrictions": ["read-only"],
        })
        self.assertNotIn("dependencies", item)
        self.assertNotIn("markdown", item)
        for value in (discovered, listed, item, resolve(self.root, "roles", "target")):
            serialized = json.dumps(value)
            self.assertEqual(json.loads(serialized), value)
            self.assertNotIn(str(self.root), serialized)
            self.assertEqual(value["schema_version"], "1")

    def test_metadata_never_opens_definitions_and_role_reads_only_itself(self):
        original_open = Path.open
        opened = []

        def record(path, *args, **kwargs):
            opened.append(path.relative_to(self.root).as_posix())
            return original_open(path, *args, **kwargs)

        with patch.object(Path, "open", record):
            discover(self.root)
            list_components(self.root, "skills")
            locate(self.root, "roles", "target")
            value = resolve(self.root, "roles", "target")
            self.assertNotIn("markdown", value)
            self.assertEqual(opened, ["registry.json"] * 4)
            opened.clear()
            value = resolve(self.root, "roles", "target", include_markdown=True)
            self.assertEqual(opened, ["registry.json", ROLE])
        self.assertEqual(value["markdown"].encode("utf-8"), TEXT)
        self.assertEqual([skill["id"] for skill in value["skills"]], ["one"])
        self.assertEqual(value["skills"][0]["definition"], SKILL)
        self.assertEqual(value["skills"][0]["requirements"], ["owner"])
        self.assertNotIn("markdown", value["skills"][0])

    def test_individual_skill_and_workflow_markdown(self):
        for category, key in (("skills", "one"), ("workflows", "flow")):
            with self.subTest(category=category):
                result = resolve(self.root, category, key, include_markdown=True)
                self.assertEqual(result["markdown"].encode("utf-8"), TEXT)
                self.assertNotIn("skills", result)
        self.assertEqual([entry["id"] for entry in resolve(self.root, "skills", "one")["dependencies"]],
                         ["two"])

    def test_chain_diamond_and_newly_ready_id_tiebreak(self):
        result = resolve(self.root, "roles", "target")
        self.assertEqual([item["id"] for item in result["dependencies"]], ["alpha", "beta", "gamma", "zeta"])
        self.assertEqual([item["id"] for item in result["skills"]], ["one"])
        self.assertEqual(result["dependencies"][0]["skills"], ["two"])
        self.assertEqual([item["id"] for item in resolve(self.root, "roles", "gamma")["dependencies"]],
                         ["alpha"])

    def test_invalid_inputs_and_missing_id(self):
        self.assert_error("invalid_input", discover, "")
        self.assert_error("invalid_input", discover, self.root / "private-token")
        self.assert_error("invalid_category", list_components, self.root, [])
        self.assert_error("invalid_category", locate, self.root, "agents", "target")
        self.assert_error("invalid_input", locate, self.root, "roles", "private-token\n")
        self.assert_error("invalid_input", resolve, self.root, "roles", "target", include_markdown=1)
        self.assert_error("not_found", locate, self.root, "roles", "private-token")

    def test_version_json_catalog_and_graph_failures(self):
        self.data["schema_version"] = "private-token"
        self.save()
        self.assert_error("incompatible_version", discover, self.root)
        self.data["schema_version"] = "1"
        self.data["roles"][-1]["depends_on"] = ["target"]
        self.save()
        self.assert_error("invalid_catalog", resolve, self.root, "roles", "target")
        self.data["roles"][-1]["depends_on"] = ["two"]
        self.save()
        self.assert_error("invalid_catalog", discover, self.root)
        self.manifest.write_bytes(b'{"private-token": tru')
        self.assert_error("invalid_catalog", discover, self.root)

    def test_limits_at_read_boundary(self):
        text = self.root / ROLE
        text.write_bytes(b"x" * resolver.DEFINITION_MAX_BYTES)
        raw = self.manifest.read_bytes()
        padded = raw.ljust(resolver.MANIFEST_MAX_BYTES)
        self.manifest.write_bytes(padded)
        result = resolve(self.root, "roles", "target", include_markdown=True)
        self.assertEqual(len(result["markdown"]), resolver.DEFINITION_MAX_BYTES)
        with text.open("ab") as stream:
            stream.write(b"x")
        locate(self.root, "roles", "target")
        self.assert_error("size_limit", resolve, self.root, "roles", "target", include_markdown=True)
        self.manifest.write_bytes(padded + b" ")
        self.assert_error("size_limit", discover, self.root)

    def test_content_errors_and_path_confinement(self):
        path = self.root / ROLE
        path.write_bytes(b"\xffprivate-token")
        locate(self.root, "roles", "target")
        self.assert_error("content_unavailable", resolve, self.root, "roles", "target", include_markdown=True)
        path.unlink()
        self.assert_error("content_unavailable", locate, self.root, "roles", "target")
        self.data["roles"][0]["definition"] = "../private-token.md"
        self.save()
        self.assert_error("invalid_catalog", discover, self.root)

    def test_path_is_checked_again_at_definition_read(self):
        original_load = resolver._load
        target = self.root / ROLE

        def load_and_replace(*args):
            loaded = original_load(*args)
            target.unlink()
            target.mkdir()
            return loaded

        with patch.object(resolver, "_load", load_and_replace):
            self.assert_error("content_unavailable", resolve, self.root, "roles", "target", include_markdown=True)

    def test_link_from_catalog_is_rejected_even_for_metadata(self):
        link = self.root / ROLE
        link.unlink()
        try:
            link.symlink_to(self.root / SKILL)
        except (OSError, NotImplementedError):
            self.skipTest("link simbólico indisponível")
        self.assert_error("content_unavailable", locate, self.root, "roles", "target")

    def test_no_git_directory(self):
        self.assertEqual(discover(self.root)["provenance"], {"commit": None, "state": "unavailable"})

    def test_real_catalog(self):
        role = resolve(REPO, "roles", "security-auditor")
        self.assertIn("explicit-owner-request", role["component"]["requirements"])
        self.assertEqual(role["skills"][0]["definition"], "skills/review-code-security/SKILL.md")
        self.assertIn("no-intrusive-tests", role["component"]["restrictions"])


class GitTests(CatalogFixture, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.exe = shutil.which("git.exe" if os.name == "nt" else "git")
        if not self.exe:
            self.skipTest("Git indisponível")
        self.env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
        self.env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        try:
            self.git("--no-lazy-fetch", "--version")
        except subprocess.CalledProcessError:
            self.skipTest("Git sem --no-lazy-fetch")
        self.git("init", "--quiet", "--template=", "--initial-branch=fixture")
        self.git("config", "core.autocrlf", "false")
        self.git("config", "user.name", "Fixture")
        self.git("config", "user.email", "fixture@example.invalid")
        self.git("add", "--", "registry.json", "agents", SKILL, "workflows")
        self.git("commit", "--quiet", "-m", "fixture")
        self.commit = self.git("rev-parse", "HEAD").strip().decode("ascii")

    def git(self, *args):
        return subprocess.run([self.exe, *args], cwd=self.root, env=self.env, check=True,
                              capture_output=True, timeout=10).stdout

    def check_state(self, state, include_markdown=False, category="roles", key="target"):
        result = resolve(self.root, category, key, include_markdown=include_markdown)
        self.assertEqual(result["provenance"], {"commit": self.commit, "state": state})

    def test_verified_sha_local_edit_and_index_is_not_authoritative(self):
        original = (self.root / ROLE).read_bytes()
        self.check_state("matches_commit", True)
        (self.root / ROLE).write_bytes(b"local edit")
        self.check_state("working_copy", True)
        self.check_state("matches_commit")
        self.git("add", "--", ROLE)
        self.check_state("working_copy", True)
        (self.root / ROLE).write_bytes(original)
        self.check_state("matches_commit", True)

    def test_untracked_definition_and_changed_manifest(self):
        self.check_state("matches_commit", category="skills", key="two")
        self.check_state("working_copy", True, category="skills", key="two")
        self.manifest.write_bytes(self.manifest.read_bytes() + b"\n")
        self.check_state("working_copy")
        self.check_state("working_copy", True)

    def test_eol_conversion_is_a_byte_change(self):
        (self.root / ".gitattributes").write_bytes(f"{ROLE} text eol=crlf\n".encode("ascii"))
        normalized = TEXT.replace(b"\r\n", b"\n")
        (self.root / ROLE).write_bytes(normalized)
        self.git("add", "--", ".gitattributes", ROLE)
        self.git("commit", "--quiet", "-m", "normaliza a definição na fixture")
        self.commit = self.git("rev-parse", "HEAD").strip().decode("ascii")
        self.check_state("matches_commit", True)
        (self.root / ROLE).write_bytes(normalized.replace(b"\n", b"\r\n"))
        self.git("diff", "--quiet")
        self.check_state("working_copy", True)
        self.check_state("matches_commit")

    def test_missing_git_executable_does_not_prevent_resolution(self):
        with patch("agent_registry._provenance.shutil.which", return_value=None):
            result = resolve(self.root, "roles", "target", include_markdown=True)
        self.assertEqual(result["markdown"].encode("utf-8"), TEXT)
        self.assertEqual(result["provenance"], {"commit": None, "state": "unavailable"})

    def test_missing_blob_preserves_observable_sha_without_claiming_match(self):
        oid = self.git("rev-parse", f"HEAD:{ROLE}").strip().decode("ascii")
        blob = self.root / ".git" / "objects" / oid[:2] / oid[2:]
        blob.chmod(stat.S_IREAD | stat.S_IWRITE)
        blob.unlink()
        self.check_state("unavailable", True)
        self.check_state("matches_commit")

    def test_ambient_git_redirects_are_ignored(self):
        with patch.dict(os.environ, {
            "GIT_DIR": str(self.root / "absent"),
            "GIT_WORK_TREE": str(self.root.parent),
            "GIT_OBJECT_DIRECTORY": str(self.root / "absent"),
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": "core.worktree",
            "GIT_CONFIG_VALUE_0": str(self.root.parent),
        }):
            self.check_state("matches_commit", True)

    def test_inherited_repository_and_redirected_worktree_are_not_evidence(self):
        nested = self.root / "nested"
        nested.mkdir()
        for name in ("agents", "skills", "workflows"):
            shutil.copytree(self.root / name, nested / name)
        shutil.copyfile(self.manifest, nested / "registry.json")
        for root in (nested, self.root):
            if root == self.root:
                self.git("config", "core.worktree", str(nested))
            result = discover(root)
            self.assertEqual(result["provenance"], {"commit": None, "state": "unavailable"})
