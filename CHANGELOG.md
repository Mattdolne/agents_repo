# Changelog

## 0.2.0 — proposta, não publicada

- A wheel `agent-registry-cli` mantém `agents` e passa a instalar o launcher
  `agents-mcp`. O launcher MCP precisa do extra `mcp`; sem ele, falha com
  instruções em `stderr`, sem afetar a CLI nem o Core.
- Documenta instalação e rollback por commit completo, verificação de
  compatibilidade e release manual. Não empacota o catálogo nem muda `--root`.
- Inclui CI de qualidade para Python 3.12 no Windows x64: schema estrutural,
  validação pelo Core, testes, instalação e chamada MCP stdio pela wheel.
- O contrato do catálogo continua em `schema_version: "1"`; a API publicada
  e os comandos existentes são preservados.

## 0.1.0 — base das SPECS 001–005

- Catálogo v1, API local do Core, CLI `agents`, integração opcional MCP
  por `python -m agent_registry.mcp_server` e adaptador Orca.
- Referência: [`f3c5f726844a0f3ca3a8ce95a988e9e09b3231d6`](https://github.com/Mattdolne/agents_repo/commit/f3c5f726844a0f3ca3a8ce95a988e9e09b3231d6).
