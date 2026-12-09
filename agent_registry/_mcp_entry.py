"""Entrada da distribuição; não carrega o SDK no Core nem na CLI."""

import sys


def main():
    try:
        from .mcp_server import main as serve
    except ModuleNotFoundError:
        print(
            'agents-mcp: dependências MCP ausentes; reinstale a mesma wheel com '
            'o extra "mcp" (python -m pip install "CAMINHO_DA_WHEEL[mcp]") no mesmo venv.',
            file=sys.stderr,
        )
        return 1
    return serve()
