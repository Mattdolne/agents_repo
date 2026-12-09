import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import asynccontextmanager
from importlib.metadata import version
from importlib.util import find_spec
from pathlib import Path

from agent_registry import discover, list_components, resolve, validate_catalog
from agent_registry._version import __version__


REPO = Path(__file__).resolve().parents[1]
MODULE = ("-B", "-m", "agent_registry.mcp_server")
ROLE = "agents/target.md"
SKILL = "skills/one/SKILL.md"
WORKFLOW = "workflows/flow.md"
MARKDOWN = "\ufeff---\r\nname: exemplo\r\n---\n# Definição\r\nfim"


def load_tests(loader, tests, pattern):
    # Preserve a descoberta padrão sem o extra; a seleção explícita exige o SDK.
    if pattern == "test*.py" and find_spec("mcp") is None:
        return unittest.TestSuite()
    return tests


class MCPServerTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name).resolve()
        self.root = self.base / "catálogo local"
        self.catalog = {
            "schema_version": "1",
            "roles": [
                {"id": "target", "definition": ROLE, "depends_on": ["base"], "skills": ["one"],
                 "requirements": ["owner"], "restrictions": ["read-only"]},
                {"id": "base", "definition": "agents/base.md"},
            ],
            "skills": [{"id": "one", "definition": SKILL}],
            "workflows": [{"id": "flow", "definition": WORKFLOW}],
        }
        for category in ("roles", "skills", "workflows"):
            for entry in self.catalog[category]:
                path = self.root / entry["definition"]
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((MARKDOWN + "\n" + entry["id"]).encode("utf-8"))
        self.save()

    def save(self):
        (self.root / "registry.json").write_text(json.dumps(self.catalog), encoding="utf-8")

    def snapshot(self):
        return {
            path.relative_to(self.root): None if path.is_dir() else (path.read_bytes(), path.stat().st_mtime_ns)
            for path in self.root.rglob("*")
        }

    def commit_fixture(self):
        git = shutil.which("git")
        self.assertIsNotNone(git, "A prova de proveniência exige Git local no PATH.")
        env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
        env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="")

        def run(*args):
            return subprocess.run(
                [git, "-c", "core.autocrlf=false", *args], cwd=self.root, env=env, check=True,
                capture_output=True, timeout=15,
            ).stdout

        run("init", "--template=")
        run("add", ".")
        run("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-m", "Local fixture")
        return run("rev-parse", "HEAD").decode("ascii").strip()

    @asynccontextmanager
    async def session(self, *, without_git=False):
        from mcp import ClientSession, StdioServerParameters, stdio_client

        env = {"PYTHONPATH": str(REPO)}
        if without_git:
            env["PATH"] = ""
        params = StdioServerParameters(
            command=sys.executable, args=[*MODULE, "--root", str(self.root)], cwd=self.base, env=env,
        )
        unexpected = []

        async def record(message):
            unexpected.append(message)

        with tempfile.TemporaryFile(mode="w+b", dir=self.base) as stderr:
            async with stdio_client(params, errlog=stderr) as (read, write):
                async with ClientSession(read, write, read_timeout_seconds=45, message_handler=record) as client:
                    yield client, await client.initialize()
            # O transporte do SDK entrega linhas stdout que não são JSON-RPC como exceções.
            self.assertEqual(unexpected, [])
            stderr.seek(0)
            self.assertEqual(stderr.read(), b"")

    def assert_payload(self, response, expected, *, is_error=False):
        self.assertIs(response.is_error, is_error)
        self.assertEqual(response.structured_content, expected)
        self.assertEqual(len(response.content), 1)
        self.assertEqual(response.content[0].type, "text")
        self.assertEqual(json.loads(response.content[0].text), expected)

    async def test_all_tools_match_core_and_preserve_local_revision_without_writes(self):
        revision = self.commit_fixture()
        before = self.snapshot()
        entries = {
            "list_agents": (None, list_components(self.root, "roles")),
            "get_agent": ("target", resolve(self.root, "roles", "target", include_markdown=True)),
            "resolve_agent": ("target", resolve(self.root, "roles", "target")),
            "list_skills": (None, list_components(self.root, "skills")),
            "get_skill": ("one", resolve(self.root, "skills", "one", include_markdown=True)),
            "list_workflows": (None, list_components(self.root, "workflows")),
            "get_workflow": ("flow", resolve(self.root, "workflows", "flow", include_markdown=True)),
            "validate_registry": (None, validate_catalog(self.root)),
        }
        async with self.session() as (client, initialized):
            self.assertEqual(initialized.protocol_version, "2025-11-25")
            self.assertEqual(initialized.server_info.name, "agent-registry")
            self.assertEqual(initialized.server_info.version, __version__)
            self.assertEqual(set(initialized.capabilities.model_dump(exclude_none=True)), {"tools"})
            self.assertFalse(initialized.capabilities.tools.list_changed)
            catalog = discover(self.root)
            entries["get_version"] = (None, {
                "version": __version__, "schema_version": catalog["schema_version"],
                "provenance": catalog["provenance"], "mcp_sdk_version": version("mcp"),
                "mcp_protocol_version": initialized.protocol_version,
            })
            self.assertEqual(version("mcp"), "2.3.0")
            listing = await client.list_tools()
            self.assertIsNone(listing.next_cursor)
            self.assertCountEqual([tool.name for tool in listing.tools], entries.keys())
            for tool in listing.tools:
                with self.subTest(tool=tool.name):
                    component_id, expected = entries[tool.name]
                    schema = {"type": "object", "properties": {}, "additionalProperties": False}
                    if component_id is not None:
                        schema["properties"] = {"id": {"type": "string", "description": "ID cadastrado no catálogo."}}
                        schema["required"] = ["id"]
                    self.assertEqual(tool.input_schema, schema)
                    self.assertIsNone(tool.output_schema)
                    response = await client.call_tool(tool.name, None if component_id is None else {"id": component_id})
                    self.assert_payload(response, expected)
                    if tool.name == "validate_registry":
                        self.assertNotIn("provenance", response.structured_content)
                    else:
                        self.assertEqual(response.structured_content["provenance"],
                                         {"state": "matches_commit", "commit": revision})
                    self.assertEqual("markdown" in response.structured_content,
                                     tool.name in {"get_agent", "get_skill", "get_workflow"})
        self.assertEqual(self.snapshot(), before)

    async def test_definition_scope_and_provenance_of_only_read_bytes(self):
        revision = self.commit_fixture()
        (self.root / SKILL).write_bytes(b"\xff")
        async with self.session() as (client, _):
            matched = {"state": "matches_commit", "commit": revision}
            role = await client.call_tool("get_agent", {"id": "target"})
            self.assertFalse(role.is_error)
            self.assertEqual(role.structured_content["provenance"], matched)
            self.assertEqual(role.structured_content["markdown"], MARKDOWN + "\ntarget")
            (self.root / ROLE).write_bytes(b"\xff")
            metadata = await client.call_tool("resolve_agent", {"id": "target"})
            self.assertEqual(metadata.structured_content, resolve(self.root, "roles", "target"))
            self.assertNotIn("markdown", metadata.structured_content)
            self.assertEqual(metadata.structured_content["provenance"], matched)
            failed = await client.call_tool("get_skill", {"id": "one"})
            self.assertTrue(failed.is_error)
            self.assertEqual(failed.structured_content["code"], "content_unavailable")
            (self.root / ROLE).write_bytes(b"# Changed")
            changed = await client.call_tool("get_agent", {"id": "target"})
            self.assertEqual(changed.structured_content["provenance"],
                             {"state": "working_copy", "commit": revision})
        before = self.snapshot()
        async with self.session(without_git=True) as (client, _):
            fallback = await client.call_tool("get_agent", {"id": "target"})
            self.assertFalse(fallback.is_error)
            self.assertEqual(fallback.structured_content["provenance"], {"state": "unavailable", "commit": None})
        self.assertEqual(self.snapshot(), before)

    async def test_errors_are_sanitized_and_session_survives(self):
        from mcp import MCPError
        from mcp_types import INVALID_PARAMS, CallToolResult, Request

        secret = "private-token"
        (self.base / f"{secret}.md").write_text(secret, encoding="utf-8")
        async with self.session() as (client, _):
            for name, arguments in (
                ("get_agent", {"id": False}),
                ("get_agent", {"id": {"path": str(self.base)}}),
                ("get_agent", {}),
                ("get_agent", {"id": "target", "root": str(self.base)}),
                ("resolve_agent", {"id": "target", "include_markdown": True}),
                ("validate_registry", {"path": f"../{secret}.md"}),
                (secret, {}),
            ):
                with self.subTest(tool=name, arguments=arguments):
                    with self.assertRaises(MCPError) as caught:
                        await client.call_tool(name, arguments)
                    self.assertEqual(caught.exception.code, INVALID_PARAMS)
                    self.assertNotIn(secret, str(caught.exception))
                    self.assertNotIn(str(self.base), str(caught.exception))
            with self.assertRaises(MCPError) as caught:
                await client.send_request(
                    Request[dict, str](method="tools/call", params={"name": "get_agent", "arguments": [secret]}),
                    CallToolResult,
                )
            self.assertEqual(caught.exception.code, INVALID_PARAMS)
            self.assertNotIn(secret, str(caught.exception))

            for component_id, code in ((f"../{secret}.md", "invalid_input"),
                                       (str(self.base / f"{secret}.md"), "invalid_input"),
                                       (secret, "not_found")):
                response = await client.call_tool("get_agent", {"id": component_id})
                data = response.structured_content
                self.assertEqual(set(data), {"code", "message"})
                self.assertEqual(data["code"], code)
                self.assert_payload(response, data, is_error=True)
                self.assertNotIn(secret, response.content[0].text)

            self.catalog["roles"][0]["definition"] = f"../{secret}.md"
            self.save()
            failed = await client.call_tool("validate_registry")
            self.assertTrue(failed.is_error)
            self.assertEqual(failed.structured_content["code"], "invalid_catalog")
            self.assertNotIn(secret, failed.content[0].text)
            self.catalog["roles"][0]["definition"] = ROLE
            self.save()
            self.assert_payload(await client.call_tool("validate_registry", {}), validate_catalog(self.root))

    async def test_non_object_params_are_rejected_on_the_wire_before_dispatch(self):
        # O cliente tipado não consegue emitir o envelope inválido. O middleware
        # do subprocesso falha se algum desses IDs chegar ao dispatcher do SDK.
        launcher = """
from agent_registry import mcp_server

original = mcp_server._server

def watched(root):
    server = original(root)

    async def observe(ctx, next_handler):
        if ctx.method == "tools/call" and ctx.request_id not in (None, "valid-tool"):
            raise AssertionError("Envelope inválido chegou ao dispatcher.")
        return await next_handler(ctx)

    server.middleware.append(observe)
    return server

mcp_server._server = watched
raise SystemExit(mcp_server.main())
"""
        proc = await asyncio.create_subprocess_exec(
            sys.executable, "-B", "-c", launcher, "--root", str(self.root), cwd=REPO,
            stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
        )

        async def send(method, params, **fields):
            frame = {"jsonrpc": "2.0", "method": method, "params": params, **fields}
            proc.stdin.write((json.dumps(frame) + "\n").encode("utf-8"))
            await proc.stdin.drain()

        async def response():
            line = await asyncio.wait_for(proc.stdout.readline(), timeout=10)
            self.assertTrue(line, "stdout fechou antes da resposta JSON-RPC")
            return json.loads(line)

        try:
            await send("initialize", {
                "protocolVersion": "2025-11-25", "capabilities": {},
                "clientInfo": {"name": "wire-test", "version": "1"},
            }, id=1)
            initialized = await response()
            self.assertEqual(initialized["id"], 1)
            self.assertEqual(initialized["result"]["protocolVersion"], "2025-11-25")
            await send("notifications/initialized", {})

            for request_id, params in ((2, ["private-token"]), ("wire-id", "private-token"),
                                       (3, 123), (4, False), (5, None)):
                with self.subTest(params=params):
                    await send("tools/call", params, id=request_id)
                    self.assertEqual(await response(), {
                        "jsonrpc": "2.0", "id": request_id,
                        "error": {"code": -32602, "message": "params deve ser um objeto."},
                    })

            await send("tools/call", ["private-token"])
            await send("tools/call", {"name": "validate_registry"}, id="valid-tool")
            valid = await response()
            self.assertEqual(valid["id"], "valid-tool")
            self.assertEqual(valid["result"]["structuredContent"], validate_catalog(self.root))
            proc.stdin.close()
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=10)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(stdout, b"")
            self.assertEqual(stderr, b"")
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.communicate()

    def test_root_is_required_and_startup_diagnostics_are_not_on_stdout(self):
        from mcp import ClientSession  # Exige o SDK também nesta seleção explícita.

        self.assertIsNotNone(ClientSession)
        failed = subprocess.run([sys.executable, *MODULE], cwd=REPO, capture_output=True, timeout=30)
        self.assertEqual(failed.returncode, 2)
        self.assertEqual(failed.stdout, b"")
        self.assertIn(b"--root", failed.stderr)
