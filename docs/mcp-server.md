# Servidor MCP local do Agent Registry

O servidor consulta o [Core](core-and-resolver.md) pelo transporte MCP
**stdio**, em Python 3.12+. É opcional: o Core e a [CLI](cli.md) continuam
usando somente a biblioteca padrão em execução. Não há servidor HTTP, OAuth,
hospedagem, memória persistente, serviços externos em runtime nem instalação
de configuração no consumidor.

## Instalação e lançamento

Siga o [guia de distribuição](distribution.md) para construir a wheel
fixada e instalar o extra `mcp` em um ambiente virtual separado do consumidor
e do catálogo. O extra fixa o SDK Python MCP `2.3.0`, `mcp-types 2.3.0`,
`jsonschema 4.26.0` e `anyio 4.16.0`. Inspector, utilitário `mcp` e servidor
HTTP não são necessários. A partir da versão proposta `0.2.0`, execute
`agents-mcp` do venv (no Windows, `Scripts\agents-mcp.exe`; no POSIX,
`bin/agents-mcp`). Sem o extra, o launcher informa em `stderr` como
instalá-lo; isso não afeta o Core ou a CLI.

O processo espera mensagens MCP em `stdin`; `stdout` é exclusivo do
protocolo e os diagnósticos de lançamento vão para `stderr`. A raiz é
obrigatória, informada pelo operador no lançamento, e não é selecionável
nas chamadas. Um caminho relativo parte do diretório de trabalho do
processo. Prefira o caminho absoluto de um catálogo **local e confiável**.

Configuração stdio genérica (não específica de um host, exemplo Windows):

```json
{
  "command": "C:\\venv\\Scripts\\agents-mcp.exe",
  "args": ["--root", "C:\\caminho\\catalogo"]
}
```

Adapte esses campos ao formato do seu cliente. Não é necessário configurar
`PYTHONPATH`. O catálogo e o checkout com o código podem ser diretórios
distintos. O comando `python -m agent_registry.mcp_server` continua
disponível e é o lançamento para a wheel `0.1.0`, que não instala
`agents-mcp`.

## Ferramentas

IDs consultam somente o catálogo; nenhuma ferramenta recebe raiz, caminho,
URI, comando ou ref Git. Todas as ferramentas rejeitam campos adicionais.

| Ferramenta | Argumentos | Resultado | Markdown |
| --- | --- | --- | --- |
| `list_agents` | nenhum | Metadados de `roles`, por ID. | Não |
| `get_agent` | `id` (string) | Papel, dependências, Skills associadas e definição. | Só do papel solicitado |
| `resolve_agent` | `id` (string) | Papel, dependências e Skills associadas, com seus requisitos e restrições. | Não lê o papel nem Skills |
| `list_skills` | nenhum | Metadados de `skills`, por ID. | Não |
| `get_skill` | `id` (string) | Skill, dependências e definição. | Só da Skill solicitada |
| `list_workflows` | nenhum | Metadados de `workflows`, por ID. | Não |
| `get_workflow` | `id` (string) | Workflow, dependências e definição. | Só do workflow solicitado |
| `validate_registry` | nenhum | `valid: true` e `schema_version` se válido, sem proveniência. | Não |
| `get_version` | nenhum | Versões e proveniência referente aos bytes do manifesto. | Não |

As listagens delegam a `list_components`; as consultas por ID delegam a
`resolve`. O resultado estruturado (`structuredContent`) preserva os
objetos do Core, incluindo `schema_version` e `provenance` onde aplicável.
`tools/list` anuncia `inputSchema`, mas não anuncia `outputSchema`: o
contrato de saída é o do Core, não um segundo schema mantido pelo servidor.
`validate_registry` delega a `validate_catalog`, sem descoberta, leitura de
Markdown ou consulta ao Git. `get_version` usa `discover` para obter
`schema_version` e `provenance`, a versão do software (`version`, também em
`serverInfo.version`) da mesma fonte da CLI, `mcp_sdk_version` do pacote
instalado e `mcp_protocol_version` do contexto efetivo da chamada
(negociado no `initialize` para clientes com handshake).

Clientes que só leem `content` recebem um único bloco `text` com o mesmo
objeto como JSON, inclusive o campo `markdown` nos `get_*` de definição.
Decodificar esse JSON recupera o texto original; ele não é renderizado nem
executado pelo servidor. Não é necessário interpretar texto livre para
obter metadados ou códigos de erro.

Tipos, campos obrigatórios e chaves extras dos argumentos seguem o
`inputSchema` anunciado. Um nome de ferramenta desconhecido em
`tools/call` ou argumentos incompatíveis são erros JSON-RPC `-32602`
(`Invalid params`). Uma requisição `tools/call` com ID de protocolo válido
e `params` presente mas não objeto recebe o mesmo erro com seu ID, sem
chegar à ferramenta. Notificações não recebem resposta. IDs de catálogo
bem tipados são conferidos pelo Core: por exemplo,
um ID com sintaxe inválida produz `invalid_input` e um ID válido ausente
produz `not_found`. Falhas de domínio são resultados MCP com `isError: true`
e objeto com `code` e `message` sanitizados, sem devolver entrada bruta ou
traceback. Uma chamada que falha não encerra uma sessão válida.

Valem os [limites e premissas do Core](core-and-resolver.md#erros-e-limites):
o filesystem deve ser estável, e a validação verifica os caminhos do
catálogo mesmo nas operações sem leitura de Markdown. Quando aplicável, só
o Core consulta Git local, sem ref selecionável pelo cliente. Sem Git ou
sem dados locais suficientes, a consulta pode continuar com proveniência
`unavailable`. `matches_commit` atesta só os bytes lidos; não confere
autenticidade ou limpeza do checkout. Não há gravação no consumidor.
Markdown, requisitos e restrições são dados; o servidor não executa
agentes, Skills, workflows, auditorias ou comandos do cliente.

## Resources, Prompts e compatibilidade

**Resources** poderiam expor definições por URIs estáveis para hosts que
oferecem navegação, seleção e anexação de conteúdo. **Prompts** poderiam
oferecer modelos explicitamente selecionáveis para compor um briefing. Em
ambos os casos, a utilidade dependeria de suporte e UX comprovados nos
hosts-alvo. As ferramentas cobrem descoberta, leitura pontual, resolução,
validação e versão sem depender desse suporte, nem confundir o Markdown
catalogado com um prompt executável. O servidor não implementa ou anuncia
capabilities de Resources ou Prompts.

A integração verificada foi com `ClientSession` e `stdio_client` do SDK
Python **2.3.0**, por subprocesso, negociando o protocolo **2025-11-25**
em `initialize` sob Windows x64 / CPython 3.12.10. Isso exercita o
protocolo que um Inspector usaria, não o próprio Inspector ou outro host.

## Testes locais

Sem o extra, `python -B -m unittest discover -s tests` executa a suíte
do Core e da CLI. Com as wheels instaladas no venv, execute a suíte MCP
explicitamente (sem SDK ela falha, em vez de pular testes):

```powershell
& $python -B -m unittest discover -s tests -p test_mcp_server.py -v
& $python -B -m unittest discover -s tests
git diff --check
```

Os testes MCP usam fixtures descartáveis, requerem Git local com suporte a
`--no-lazy-fetch` para comprovar revisão e testam também o fallback com Git
ausente do `PATH`. Não exigem acesso à rede.
