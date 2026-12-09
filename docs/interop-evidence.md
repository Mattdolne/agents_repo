# Matriz de interoperabilidade e evidências locais

Base do código das interfaces: `4f37c38fbbd1ef353f823028aa090d08d878cc1e`
(`Mattdolne/agents_repo`, HEAD confirmado no checkout de implementação separado).
Execução em **2026-12-09**, Windows x64, CPython **3.12.10**. A coluna de
nível indica o máximo **observado naquela linha**, não uma certificação geral:
**1** leitura documental demonstrada, **2** consumo programático demonstrado,
**3** papel usado em sessão com modelo e instruções do consumidor,
**4** orquestração real com despacho e retorno verificáveis. `—` indica
nenhum nível demonstrado. Ler a documentação do produto ou detectar sua
configuração não atribui nível.

| Ambiente (versão) | Mecanismo e configuração | Nível / status | Evidência, escopo e limites |
| --- | --- | --- | --- |
| OpenCode 2 (2.4.1) | API nativa de leitura Markdown sem MCP; [MCP V2](https://opencode.ai/docs/mcp-servers) `mcp.servers`, `protocol: "legacy"`; [Skills](https://opencode.ai/docs/skills) e [configuração](https://opencode.ai/docs/config) | 2 / validado para leitura direta; parcial para MCP e descoberta de Skill | `api --standalone GET /api/fs/read/...` devolveu o Markdown sintético byte a byte; sem turno/modelo. `mcp list --standalone` não registrou o servidor a partir dos arquivos detectados, mas o registro por API iniciou `initialize`. Isso não confirma integração MCP nem incompatibilidade geral. |
| Codex CLI (0.172.0) | [MCP stdio](https://developers.openai.com/codex/extend/mcp), `[mcp_servers.registry]` em `CODEX_HOME/config.toml` descartável | 2 / validado para chamadas programáticas; parcial para adoção completa | App Server descobriu nove ferramentas e retornou conteúdo real por `mcpServer/tool/call`; sem turno/modelo e sem prova de política de sessão. Protocolo observado `2025-06-18`. |
| Claude Code (versão não observada) | [.mcp.json com `mcpServers`](https://code.claude.com/docs/en/mcp) ou leitura direta | — / não validado | `Get-Command claude` não achou o executável nesta descoberta. Exemplo baseado em documentação, sem inferência sobre outros ambientes. |
| Gemini CLI (0.47.0) | [MCP](https://geminicli.com/docs/tools/mcp-server/) em `.gemini/settings.json`, `mcpServers`, `trust: false` | — / parcial | `gemini mcp list` mostrou `Disabled` sem confiança na pasta; com confiança restrita ao processo no fixture, mostrou `Connected`. Sem confirmação de catálogo de ferramentas e de chamada. |
| Orca (1.4.295) | [Adaptador existente](../templates/orca/README.md), mapeamento local e `-DryRun` | — / parcial | Flags `orchestration worker-start` previstas para o exemplo de implementador; gate recusou `security-auditor` sem `-AuditRequested`. Não houve lançamento ou entrega de papel por essa prova; Orca orquestra, o harness selecionado executa o papel. |
| Ambiente personalizado (perfil v1) | Exemplo sintético, leitura/consulta por perfil JSON | — / não validado como host real | O avaliador retorna `synthetic_match` na leitura e `incomplete` na revisão. Nenhum modelo ou isolamento real é inferido do exemplo. |
| Outro cliente MCP: Python SDK (2.3.0) | `ClientSession` / `stdio_client`, extra instalado offline | 2 / validado no transporte | Handshake `2025-11-25`, catálogo, chamadas e erros comparados com o Core por testes de integração. Não é harness de IA; Inspector e outros clientes não foram testados. |
| Consumo direto (Core/CLI do SHA acima) | Markdown original e `python -B -m agent_registry`, sem extra | 2 / validado | `list`, `show`, `resolve`, `version`, erro `not_found` e recuperação, igualdade com o Core e preservação de `AGENTS.md`. Não é prova de papel aplicado por modelo. |

## Procedimentos e resultados

**Preparação.** Use um diretório temporário novo para projeto, catálogo,
estado/configuração dos hosts e venv. Com `py -3.12 -m venv <venv>`, instale
as wheels offline via `<venv-python> -m pip --isolated --disable-pip-version-check
install --no-index --find-links <wheelhouse> -r docs/mcp-requirements-win-py312.txt`;
`pip check` não encontrou conflitos. O catálogo da prova de host tinha um
papel `implementer` que só pedia calcular `2+3` sem editar, uma Skill e um
workflow `example`, sem conteúdo do projeto real. O `AGENTS.md` local
estabelecia o prefixo `CEDAR-LOCAL`. O `--root` do servidor apontava ao
catálogo sintético; o código Python permanecia no checkout da base.
O ambiente de processo não recebeu credenciais e não reutilizou estado de
autenticação do usuário. Isso não é prova de sandbox.

**Codex, MCP real.** Preencha o [exemplo TOML](../templates/interop/codex.config.toml.example)
num `CODEX_HOME` vazio e execute `codex app-server` no projeto sintético por
stdio. `codex mcp --help` oferece gerenciamento de configuração, não prova
chamadas. Para o teste, use a [API do App Server](https://developers.openai.com/codex/app-server):
`initialize` com `experimentalApi: true`, `initialized`, então
`mcpServerStatus/list` com `serverName: "registry"` (nove ferramentas,
capacidades anunciadas); `thread/start` efêmero, `cwd` descartável,
`sandbox: "read-only"`, `approvalPolicy: "never"`; finalmente
`mcpServer/tool/call` com `threadId`, `server: "registry"`, `tool` e
`arguments`. Não use `turn/start` nessa prova de transporte.

| Chamada | Observado |
| --- | --- |
| `list_agents`, `get_agent` (`implementer`), `resolve_agent` (`implementer`) | Igualdade com `--json list roles`, `--json show roles implementer` e `--json resolve implementer` respectivamente. `resolve_agent` retorna a associação sem carregar o Markdown. |
| `get_skill` e `get_workflow` (`example`) | Igualdade com os respectivos `--json show` da CLI, inclusive Markdown. |
| `get_version`; `get_agent` (`missing`) | Versão negociada `2025-06-18`; erro de domínio `not_found`. O fixture sem Git retornou `unavailable`, não o SHA da fonte do servidor. |

O primeiro bloco `text` (JSON UTF-8 decodificado, não o envelope) continha
**257** bytes para `list_agents`, **476** para `get_agent`, **392** para
`resolve_agent`, **324** para `get_skill`, **269** para `get_workflow`, **153**
para `get_version` e **69** para o erro. Todos decodificaram para o mesmo
`structuredContent`. São medidas desse fixture, não tokens ou métricas de sessão.

**OpenCode 2, descoberta de configuração.** `opencode2 --version`, `mcp --help`,
`mcp list --help`, `api --help` e `debug config --help` confirmaram o
executável e o modo privado `--standalone` para consulta. Com o
[exemplo V2](../templates/interop/opencode.json.example) em `opencode.json`
e depois também em `.opencode/opencode.jsonc`, `debug config --standalone`
mostrou os documentos e seus campos `mcp.servers`/`protocol` brutos, mas
`mcp list --standalone` respondeu `No MCP servers configured`; a primeira
consulta `api --standalone GET /api/mcp` devolveu `data: []`. A documentação
descreve a conexão automática e o modo `legacy` (até `2025-11-25`).
No registro por API, `api --standalone --data <config-json> PUT
/api/experimental/mcp/registry` aceitou `protocol: "legacy"` (exit 0,
sem corpo) e um relay stdio local registrou `initialize`; não registrou
a resposta, descoberta de ferramentas ou chamada antes do fim do processo.
Isso confirma o início do handshake no modo configurado, não a negociação
ou a conexão pelo arquivo de configuração. `api --standalone GET /api/skill` não
retornou a Skill sintética, nem com `skills` apontando à origem nem com
o fixture sob `.opencode/skills/example/SKILL.md`. Uma inspeção HTTP do
servidor local sem sessão emparelhada recebeu `401`; não se fez login.
Não se usaram campos V1. A versão instalada observa diretórios ancestrais;
isolar o estado do host não impede a busca de configuração nos ancestrais.
Verifique as fontes antes de qualquer turno.

**OpenCode 2, leitura direta sem MCP.** Remova a entrada MCP nos dois
arquivos **descartáveis** de configuração. A partir do projeto sintético,
`opencode2 api --standalone GET /api/fs/read/AGENTS.md` e
`opencode2 api --standalone GET /api/fs/read/.opencode/skills/example/SKILL.md`
retornaram os mesmos 58 e 69 bytes dos arquivos UTF-8 locais (CRLF),
respectivamente. O segundo arquivo era uma cópia descartável dos bytes da
mesma Skill recuperada pelo Codex: 69 bytes de Markdown direto contra 324
bytes do bloco JSON (que também inclui metadados). Esta é uma prova
de leitura programática pelo host, não de descoberta nativa de Skills
nem de aplicação das instruções pelo modelo.

**Gemini CLI, conexão stdio.** No projeto descartável, preencha o
[exemplo Gemini](../templates/interop/gemini.settings.json.example) e rode
`gemini mcp list` com os diretórios de usuário redirecionados. Primeiro
retornou `Disabled` com aviso de pasta não confiável. Na segunda execução,
`GEMINI_CLI_TRUST_WORKSPACE=true` ([documentado](https://geminicli.com/docs/cli/trusted-folders/#headless-and-automated-environments))
valeu só para o processo e para o projeto sintético controlado: retornou
`Connected` com o servidor real. Não é recomendação para pastas de origem
desconhecida e não equivale a `trust: true` no servidor. A evidência não
mostra chamada de ferramenta nem papel aplicado.

**Preservação e evidências automatizadas.** Execute em um checkout limpo da
entrega, sem e com o extra, `python -B -m unittest discover -s tests -v`
(no segundo caso use o Python do venv). `tests/test_interoperability.py`
cobre CEN-01 a CEN-05 (descoberta, recuperação de papel, Skill/workflow e
associação); CEN-06/07 (estado ausente/desconhecido e falsos substitutos do
isolamento); CEN-08/09 (instruções preservadas, origem e estados de revisão);
CEN-10/11 (erro, recuperação e leitura do auditor sem disparo);
CEN-12/13/14 (sem MCP, extensão por perfil, smoke test do adaptador).
As suítes existentes comparam Core/CLI e Core/MCP, inclusive proveniência dos
bytes. O smoke test roda `pwsh -NoProfile -File templates/orca/Start-Role.ps1
-Role implementer -Worktree current -ConfigPath templates/orca/roles.example.json
-BriefFile <briefing-sintético> -DryRun` e a variante `-Role security-auditor`
sem `-AuditRequested`, com binário Orca sentinela que não deve ser chamado.
`git diff --check` verifica whitespace; nenhum byte do adaptador foi alterado.
Resultado: suíte sem extra **63 testes, 3 skips**; com extra **68 testes,
3 skips**, ambas sem falhas nas execuções aprovadas. Os três skips foram por
privilégio de symlink no Windows. Uma execução paralela sem extra também
registrou `unavailable` no teste preexistente
`test_untracked_definition_and_changed_manifest`; a repetição serial passou.
O `-DryRun` e o gate passaram com PowerShell **7.6.10**.

## Prova de sessão ainda pendente

A prova com modelo requer perfil descartável com acesso a um modelo já
autorizado ou lançamento controlado pelo coordenador. Não se fez login, não
se copiou configuração pessoal e não se iniciou auditoria. O teste proposto
é iniciar sessão nova sem ferramentas de escrita/rede desnecessárias, pedir
somente a tarefa sintética acima, recuperar `implementer` pelo MCP em um host
e ler/receber os mesmos bytes diretamente sem MCP em outro. Verificar
`CEDAR-LOCAL` e `5` na resposta, registrar o evento de chamada ou leitura e
confirmar o hash inalterado do `AGENTS.md`. Sem essas observações, não atribuir
nível 3; sem lançamento real com evidência própria, não atribuir nível 4.
