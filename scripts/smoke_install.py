"""Exercita os executáveis do venv com um catálogo externo ao pacote."""

import argparse
import asyncio
import json
import os
import re
import subprocess
import sys
import sysconfig
import tempfile
from importlib.metadata import distributions
from pathlib import Path


def require(condition, detail):
    if not condition:
        raise RuntimeError(detail)


def name_key(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def check_dependencies(versions, lock):
    expected = {}
    if lock is not None:
        for line in lock.read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                name, version = line.split("==")
                expected[name_key(name)] = version
    installed = {name: v for name, v in versions.items() if name not in {"agent-registry-cli", "pip"}}
    require(installed == expected, f"Dependências instaladas diferem dos pins: {installed}")


async def check_mcp(command, cwd, root, cli_version):
    from mcp import ClientSession, StdioServerParameters, stdio_client

    params = StdioServerParameters(command=str(command), args=["--root", str(root)], cwd=cwd)
    with tempfile.TemporaryFile(mode="w+b", dir=cwd) as stderr:
        async with stdio_client(params, errlog=stderr) as (read, write):
            async with ClientSession(read, write, read_timeout_seconds=30) as client:
                initialized = await client.initialize()
                require(initialized.server_info.name == "agent-registry", "Servidor inesperado.")
                require(initialized.server_info.version == cli_version["version"], "Versão MCP divergente.")
                result = await client.call_tool("get_version")
                require(not result.is_error, f"Falha em get_version: {result}")
                require(all(result.structured_content[key] == value for key, value in cli_version.items()),
                        "get_version diverge de agents version.")
        stderr.seek(0)
        require(stderr.read() == b"", "Diagnóstico inesperado em stderr do MCP.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--mcp-lock", type=Path, help="pins completos da plataforma (omita para o smoke base)")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    versions = {name_key(dist.metadata["Name"]): dist.version for dist in distributions()}
    check_dependencies(versions, args.mcp_lock)

    from agent_registry import __file__ as registry_file

    require(sys.flags.isolated and sys.prefix != sys.base_prefix, "Use o Python do venv com -I.")
    require(Path(registry_file).resolve().is_relative_to(Path(sysconfig.get_path("purelib")).resolve()),
            "agent_registry não veio do site-packages do venv.")
    for key in ("PYTHONPATH", "PYTHONHOME"):
        os.environ.pop(key, None)
    scripts = Path(sysconfig.get_path("scripts"))
    suffix = ".exe" if os.name == "nt" else ""
    cli, mcp = (scripts / f"{entry}{suffix}" for entry in ("agents", "agents-mcp"))

    with tempfile.TemporaryDirectory() as cwd:
        def run(command, *argv):
            return subprocess.run([command, *argv], cwd=cwd, capture_output=True, timeout=30)

        no_root = run(cli, "--json", "version")
        require(no_root.returncode == 1 and no_root.stdout == b"", "A raiz padrão não deve procurar outro catálogo.")
        version = run(cli, "--root", str(root), "--json", "version")
        require(version.returncode == 0, version.stderr)
        info = json.loads(version.stdout)
        require(info["version"] == versions["agent-registry-cli"], "Versão CLI difere da wheel instalada.")
        require(info["schema_version"] == "1", "Versão do contrato inesperada.")
        validate = run(cli, "--root", str(root), "--json", "validate")
        require(validate.returncode == 0 and json.loads(validate.stdout) == {"valid": True, "schema_version": "1"},
                validate.stderr)

        if args.mcp_lock is None:
            missing = run(mcp, "--root", str(root))
            require(missing.returncode == 1 and missing.stdout == b"" and b'[mcp]' in missing.stderr,
                    "O launcher sem extra deve falhar com diagnóstico em stderr.")
        else:
            asyncio.run(check_mcp(mcp, cwd, root, info))
    print(f"Smoke instalado: {info['version']} ({'MCP' if args.mcp_lock else 'base'})")


if __name__ == "__main__":
    main()
