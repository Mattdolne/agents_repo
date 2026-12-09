"""Servidor MCP local, somente leitura e somente stdio."""

import argparse
import asyncio
import json
import sys
from contextlib import redirect_stdout
from functools import partial
from importlib.metadata import version

from anyio import wrap_file
from jsonschema import Draft202012Validator
from mcp import MCPError
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.shared.message import SessionMessage
from mcp_types import (
    INTERNAL_ERROR,
    INVALID_PARAMS,
    JSONRPC_VERSION,
    CallToolResult,
    ErrorData,
    JSONRPCError,
    ListToolsResult,
    TextContent,
    Tool,
)

from . import ResolverError, discover, list_components, resolve, validate_catalog
from ._version import __version__


def _input_schema(takes_id):
    schema = {"type": "object", "properties": {}, "additionalProperties": False}
    if takes_id:
        schema["properties"]["id"] = {"type": "string", "description": "ID cadastrado no catálogo."}
        schema["required"] = ["id"]
    return schema


def _server(root):
    sdk_version = version("mcp")

    def get_version():
        catalog = discover(root)
        return {
            "version": __version__,
            "schema_version": catalog["schema_version"],
            "provenance": catalog["provenance"],
        }

    tools = {}
    handlers = {}

    def add(name, description, call, *, takes_id=False):
        schema = _input_schema(takes_id)
        tools[name] = Tool(name=name, description=description, input_schema=schema)
        handlers[name] = (call, Draft202012Validator(schema), takes_id)

    for plural, singular, category in (
        ("agents", "agent", "roles"),
        ("skills", "skill", "skills"),
        ("workflows", "workflow", "workflows"),
    ):
        add(f"list_{plural}", f"Lista metadados em {category}.",
            partial(list_components, root, category))
        add(f"get_{singular}", f"Retorna a entrada em {category} e seu Markdown.",
            partial(resolve, root, category, include_markdown=True), takes_id=True)
    add("resolve_agent", "Resolve as relações de um papel sem ler Markdown.",
        partial(resolve, root, "roles"), takes_id=True)
    add("validate_registry", "Valida o catálogo sem consultar Git.", partial(validate_catalog, root))
    add("get_version", "Informa versões e proveniência do manifesto.", get_version)

    async def list_tools(_ctx, _params):
        return ListToolsResult(tools=list(tools.values()))

    async def call_tool(ctx, params):
        handler = handlers.get(params.name)
        if handler is None:
            # tools/call existe; é o nome em seus parâmetros que é inválido.
            raise MCPError(code=INVALID_PARAMS, message="Ferramenta desconhecida.")
        call, validator, takes_id = handler
        arguments = (ctx.params or {}).get("arguments", {})
        if not validator.is_valid(arguments):
            raise MCPError(code=INVALID_PARAMS, message="Argumentos inválidos para a ferramenta.")
        try:
            data = call(arguments["id"]) if takes_id else call()
            if params.name == "get_version":
                data.update(mcp_sdk_version=sdk_version, mcp_protocol_version=ctx.protocol_version)
            return _result(data)
        except ResolverError as exc:
            data = {"code": exc.code, "message": str(exc)}
            return _result(data, is_error=True)
        except Exception:
            # O dispatcher legado do SDK propagaria a mensagem da exceção.
            raise MCPError(code=INTERNAL_ERROR, message="Falha interna no catálogo.") from None

    server = Server("agent-registry", version=__version__, on_list_tools=list_tools, on_call_tool=call_tool)
    server.middleware.clear()  # Não instala a instrumentação de telemetria do handler.
    return server


def _result(data, *, is_error=False):
    text = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
    return CallToolResult(
        structured_content=data, content=[TextContent(type="text", text=text)], is_error=is_error,
    )


def _invalid_tool_envelope(line):
    try:
        request = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if (
        not isinstance(request, dict)
        or request.get("jsonrpc") != JSONRPC_VERSION
        or request.get("method") != "tools/call"
        or "params" not in request
        or isinstance(request["params"], dict)
        or "result" in request
        or "error" in request
    ):
        return None
    request_id = request.get("id")
    if type(request_id) not in (int, str):
        return None  # Não responde a notificações nem tenta adivinhar IDs inválidos.
    if isinstance(request_id, str):
        try:
            request_id.encode("utf-8")
        except UnicodeEncodeError:
            return None
    return JSONRPCError(
        jsonrpc=JSONRPC_VERSION, id=request_id,
        error=ErrorData(code=INVALID_PARAMS, message="params deve ser um objeto."),
    )


async def _run(root):
    server = _server(root)
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")

    async def input_lines():
        async for line in wrap_file(sys.stdin):
            # O parser stdio do SDK perde a correlação quando rejeita params.
            # Só esse caso é interceptado; o SDK ainda lê e escreve os envelopes.
            error = _invalid_tool_envelope(line)
            if error is None:
                yield line
            else:
                await write.send(SessionMessage(error))

    async with stdio_server(stdin=input_lines()) as (read, write):
        await server.run(read, write, server.create_initialization_options())


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Serve o Agent Registry local, somente leitura, via MCP stdio.",
        allow_abbrev=False,
    )
    parser.add_argument("--root", required=True, metavar="PATH", help="raiz local confiável do catálogo")
    with redirect_stdout(sys.stderr):
        args = parser.parse_args(argv)
    try:
        asyncio.run(_run(args.root))
    except KeyboardInterrupt:
        return 130
    except Exception:
        print("agent-registry: falha no servidor stdio.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
