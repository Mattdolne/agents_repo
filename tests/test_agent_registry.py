import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from agent_registry.validator import RegistryError, validate


REPO = Path(__file__).resolve().parents[1]
SCHEMA = REPO / "schemas" / "agent-registry-v1.schema.json"


class RepositoryTests(unittest.TestCase):
    def test_real_catalog_covers_markdown(self):
        validate(REPO)
        data = json.loads((REPO / "registry.json").read_text(encoding="utf-8"))
        for category, pattern in (
            ("roles", "agents/*.md"),
            ("skills", "skills/*/SKILL.md"),
            ("workflows", "workflows/*.md"),
        ):
            with self.subTest(category=category):
                expected = {path.relative_to(REPO).as_posix() for path in REPO.glob(pattern)}
                self.assertEqual({entry["definition"] for entry in data[category]}, expected)
                self.assertEqual(len(data[category]), len(expected))
        auditor = next(role for role in data["roles"] if role["id"] == "security-auditor")
        workflow = next(flow for flow in data["workflows"] if flow["id"] == "on-demand-audit")
        self.assertEqual(auditor["skills"], ["review-code-security"])
        self.assertIn("explicit-owner-request", auditor["requirements"])
        self.assertIn("explicit-owner-request", workflow["requirements"])
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        self.assertEqual(schema["$schema"], "https://json-schema.org/draft/2020-12/schema")
        self.assertEqual(schema["properties"]["schema_version"]["const"], data["schema_version"])


class FixtureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.outside = Path(temp.name) / "outside"
        self.root = Path(temp.name) / "repo"
        self.path = self.root / "registry.json"
        self.data = {
            "schema_version": "1",
            "roles": [
                {"id": "one", "definition": "agents/one.md", "skills": ["one"]},
                {"id": "two", "definition": "agents/two.md", "depends_on": ["one"]},
            ],
            "skills": [{"id": "one", "definition": "skills/one/SKILL.md"}],
            "workflows": [{"id": "flow", "definition": "workflows/flow.md"}],
        }
        for category in ("roles", "skills", "workflows"):
            for entry in self.data[category]:
                path = self.root / entry["definition"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("# Definição\n", encoding="utf-8")

    def save(self):
        self.path.write_text(json.dumps(self.data), encoding="utf-8")

    def rejects(self, message):
        self.save()
        with self.assertRaisesRegex(RegistryError, message):
            validate(self.root)

    def test_same_id_in_different_categories_and_valid_dependency(self):
        self.save()
        validate(self.root)

    def test_malformed_and_ambiguous_json(self):
        for raw in ("{", '{"roles": [], "roles": []}', '{"schema_version": NaN}'):
            with self.subTest(raw=raw):
                self.path.write_text(raw, encoding="utf-8")
                with self.assertRaisesRegex(RegistryError, "registry.json"):
                    validate(self.root)

    def test_unknown_version(self):
        for version in ("2", 1, True, None):
            with self.subTest(version=version):
                self.data["schema_version"] = version
                self.rejects("schema_version")

    def test_invalid_registry_shape(self):
        for obj, message in (
            ([], "registry: esperado objeto"),
            ({"schema_version": "1"}, r"registry\.roles"),
            ({**self.data, "roles": {}}, "roles: esperado array"),
            ({**self.data, "extra": []}, "campo desconhecido: 'extra'"),
        ):
            with self.subTest(message=message):
                self.data = obj
                self.rejects(message)

    def test_invalid_entry_shape(self):
        role = self.data["roles"][0]
        for entry, field in (
            (False, r"roles\[0\]"),
            ({"id": "one"}, r"roles\[0\]\.definition"),
            ({**role, "id": True}, r"roles\[0\]\.id"),
            ({**role, "id": "one\n"}, r"roles\[0\]\.id"),
            ({**role, "definition": 23}, r"roles\[one\]\.definition"),
            ({**role, "skills": "one"}, r"roles\[one\]\.skills"),
            ({**role, "description": "extra"}, "campo desconhecido: 'description'"),
            ({**role, "requirements": [True]}, r"requirements\[0\]"),
            ({**role, "restrictions": ["stop", "stop"]}, r"restrictions\[1\]"),
        ):
            with self.subTest(field=field):
                self.data["roles"][0] = entry
                self.rejects(field)

    def test_duplicate_entry_id_each_category(self):
        for category in ("roles", "skills", "workflows"):
            with self.subTest(category=category):
                self.data[category].append(self.data[category][0])
                self.rejects(f"ID já cadastrado em {category}")
                self.data[category].pop()

    def test_missing_or_cross_category_dependencies(self):
        for dependency in ("missing", "flow"):
            with self.subTest(dependency=dependency):
                self.data["roles"][1]["depends_on"] = [dependency]
                self.rejects(rf"roles\[two\]\.depends_on:.*{dependency}")

    def test_dependency_cycle_and_self_dependency(self):
        for dependency in ("two", "one"):
            with self.subTest(dependency=dependency):
                self.data["roles"][0]["depends_on"] = [dependency]
                self.rejects(r"roles\.depends_on: ciclo:.*one")

    def test_invalid_skill_association(self):
        for skill in ("missing", "two"):
            with self.subTest(skill=skill):
                self.data["roles"][0]["skills"] = [skill]
                self.rejects(rf"roles\[one\]\.skills:.*{skill}")
        self.data["skills"][0]["skills"] = ["one"]
        self.rejects(r"skills\[0\]: campo desconhecido: 'skills'")

    def test_invalid_definition_paths(self):
        for path in (
            "/agents/one.md", "C:/agents/one.md", r"\\host\share\one.md",
            "https://example.invalid/one.md", "../agents/one.md", "agents/../one.md",
            "workflows/flow.md", "agents-extra/one.md", r"agents\one.md",
            "agents//one.md", "agents/./one.md", "agents/one.md\n", "agents/one.txt",
        ):
            with self.subTest(path=path):
                self.data["roles"][0]["definition"] = path
                self.rejects(r"roles\[one\]\.definition: caminho inválido")

    def test_definition_patterns_match_validator_for_reserved_names(self):
        schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
        reserved = {"con", "prn", "aux", "nul"} | {
            f"{prefix}{digit}" for prefix in ("com", "lpt") for digit in range(10)
        }
        allowed = ("com", "lpt", "con-x", "prn2", "auxiliary", "null", "com10", "lpt0_x", "x-nul")
        for category, kind, template in (
            ("roles", "role", "agents/{}.md"),
            ("skills", "skill", "skills/{}/SKILL.md"),
            ("workflows", "workflow", "workflows/{}.md"),
        ):
            pattern = schema["$defs"][kind]["properties"]["definition"]["pattern"]
            entry = self.data[category][0]
            original = entry["definition"]
            for slug in (*sorted(reserved), *allowed):
                with self.subTest(category=category, slug=slug):
                    definition = entry["definition"] = template.format(slug)
                    match = re.search(pattern, definition)
                    if slug in reserved:
                        self.assertIsNone(match)
                        self.rejects(r"\.definition: segmento reservado")
                    else:
                        self.assertIsNotNone(match)
                        path = self.root / definition
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_text("# Definição\n", encoding="utf-8")
                        self.save()
                        validate(self.root)
            entry["definition"] = original

    def test_missing_definition_and_non_regular_target(self):
        target = self.root / "agents" / "one.md"
        target.unlink()
        self.rejects(r"roles\[one\]\.definition: caminho inexistente")
        target.mkdir()
        self.rejects(r"roles\[one\]\.definition: esperado arquivo regular")

    def symlink(self, link, target, directory=False):
        try:
            link.symlink_to(target, target_is_directory=directory)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"link simbólico indisponível: {exc}")

    def test_definition_file_symlink_escape(self):
        link = self.root / "agents" / "one.md"
        link.rename(self.outside)
        self.symlink(link, self.outside)
        self.rejects(r"roles\[one\]\.definition: link .* 'agents/one\.md'")

    def test_category_symlink_escape(self):
        link = self.root / "agents"
        link.rename(self.outside)
        self.symlink(link, self.outside, directory=True)
        self.rejects(r"roles\[one\]\.definition: link .* 'agents'")

    @unittest.skipUnless(os.name == "nt", "junções são específicas do Windows")
    def test_category_junction_escape(self):
        link = self.root / "agents"
        link.rename(self.outside)
        result = subprocess.run(
            ["cmd.exe", "/d", "/c", "mklink", "/J", str(link), str(self.outside)],
            capture_output=True,
        )
        if result.returncode:
            self.skipTest(f"mklink /J indisponível (código {result.returncode})")
        self.addCleanup(link.rmdir)
        self.rejects(r"roles\[one\]\.definition: link .* 'agents'")
