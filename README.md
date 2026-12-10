# Agent Workflows

Papéis reutilizáveis para planejar, implementar, revisar e auditar projetos. Escolha quais etapas usar e em que ordem, respeitando as entradas de cada etapa. Não há pipeline obrigatório nem publicação automática.

| Papel | Responsabilidade |
| --- | --- |
| [Orquestrador](agents/orchestrator.md) | Especifica a entrega, encaminha tarefas e consolida evidências e decisões. |
| [Implementador](agents/implementer.md) | Faz a alteração dentro do escopo e entrega uma revisão identificável com evidências de teste. |
| [Revisor](agents/reviewer.md) | Compara a entrega com os critérios em uma sessão independente e emite parecer. |
| [Auditor de segurança](agents/security-auditor.md) | Faz avaliação defensiva de escopo explícito, somente a pedido do responsável pelo projeto. |

## Adote em um projeto

1. Mescle o [modelo de AGENTS.md](templates/AGENTS.md) às instruções do projeto. Acrescente as restrições reais, os comandos de teste e quem pode pedir auditorias ou aprovar publicação.
2. Adote ou adapte os exemplos de [entrega por spec](workflows/spec-driven-delivery.md) e [auditoria sob demanda](workflows/on-demand-audit.md). Se pular uma etapa, forneça a entrada equivalente para as etapas que dependem dela.
3. Envie o Markdown de cada papel junto com o respectivo briefing, ou use o [adaptador para Orca](templates/orca/README.md). No Orca, o harness e o modelo de cada papel ficam em um arquivo de configuração local do projeto, não em `agents/`.

Para consultar ou validar o catálogo local, use a [CLI do Agent Registry](docs/cli.md)
ou o [servidor MCP stdio opcional](docs/mcp-server.md). Consulte o
[guia de interoperabilidade](docs/interoperability.md) para escolher e verificar a integração.

## Instale o Agent Registry

Escolha um SHA completo revisado de `Mattdolne/agents_repo`. Siga o
[guia de instalação](docs/distribution.md) para conferir o checkout, gerar
a wheel local e instalá-la em um venv. Depois, de qualquer pasta, use os
executáveis desse venv e indique seu checkout de catálogo. Exemplo POSIX:

```sh
"$venv/bin/agents" --root "$catalog" --json validate
"$venv/bin/agents" --root "$catalog" --json version
# Com a versão proposta 0.2.0 e o extra mcp, lance pelo cliente stdio:
"$venv/bin/agents-mcp" --root "$catalog"
```

No Windows, use os launchers `.exe` em `Scripts\`. Veja o
[changelog](CHANGELOG.md) para mudanças e o guia para pinning,
configuração, diagnóstico, atualização, rollback e release manual.

## Evolução do projeto

O [índice de especificações](docs/specs/README.md) registra as entregas, seus SHAs e o plano de consolidação. As specs não alteram os papéis nem autorizam publicação por si mesmas.
