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
| OpenCode 2 (2.4.1) | Leitura direta de Markdown sem MCP; sessão `reviewer` por despacho nativo Orca; [MCP V2](https://opencode.ai/docs/mcp-servers) e [Skills](https://opencode.ai/docs/skills) | 3 / validado para o papel sintético sem MCP (CEN-05/CEN-08); parcial para MCP e descoberta de Skill | O revisor aplicou o papel e a convenção `CEDAR-LOCAL` em sessão separada, com referência confirmada e checkout limpo. A prova de API anterior recuperou Markdown byte a byte. A prova MCP separada só observou o início de `initialize`, sem chamada. |
| Codex CLI (0.172.0) | [MCP stdio](https://developers.openai.com/codex/extend/mcp), `[mcp_servers.registry]` em `CODEX_HOME/config.toml` descartável | 2 / validado para chamadas programáticas; parcial para adoção completa | App Server descobriu nove ferramentas e retornou conteúdo real por `mcpServer/tool/call`; sem turno/modelo e sem prova de política de sessão. Protocolo observado `2025-06-18`. |
| Claude Code (versão não observada) | [.mcp.json com `mcpServers`](https://code.claude.com/docs/en/mcp) ou leitura direta | — / não validado | `Get-Command claude` não achou o executável nesta descoberta. Exemplo baseado em documentação, sem inferência sobre outros ambientes. |
| Gemini CLI (0.47.0) | [MCP](https://geminicli.com/docs/tools/mcp-server/) em `.gemini/settings.json`, `mcpServers`, `trust: false` | — / parcial | `gemini mcp list` mostrou `Disabled` sem confiança na pasta; com confiança restrita ao processo no fixture, mostrou `Connected`. Sem confirmação de catálogo de ferramentas e de chamada. |
| Orca (1.4.295) | Despacho e retorno nativos; teste separado do [adaptador existente](../templates/orca/README.md) com `-DryRun` | — como harness (nível 3 no OpenCode 2) / parcial para orquestração | O despacho nativo `ctx_dfd3c159f479` entregou o briefing a uma sessão do OpenCode 2 e recebeu `worker_done`. Separadamente, o adaptador exibiu as flags e recusou o auditor sem `-AuditRequested`, sem lançar nada. Não é prova de nível 4 nem de lançamento real pelo adaptador. |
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

**OpenCode 2, papel em sessão sem MCP (CEN-05 e CEN-08).** Em 2026-12-09,
o despacho nativo Orca `ctx_dfd3c159f479` abriu a sessão OpenCode 2.4.1
`spec-005-role-proof`, separada da coordenação. O worker confirmou com
`git rev-parse HEAD` a base `4f37c38fbbd1ef353f823028aa090d08d878cc1e` e com
`git rev-parse HEAD:agents/reviewer.md` o blob
`155e9305d5fca2c9dd7ade47efde7f28aeb46540`. Leu a definição original do
`reviewer` por `git show HEAD:agents/reviewer.md`, sem MCP, e leu o
`AGENTS.md` do consumidor antes de abrir os dois artefatos sintéticos.
O `worker_done` começou com `CEDAR-LOCAL` e concluiu **aprovado**:
a quantidade mudou de **4 para 5** e a unidade permaneceu **itens**.
O worker usou `Get-FileHash` nos artefatos; o coordenador confirmou os
mesmos SHA-256 antes e depois e verificou o checkout separado e limpo.

| Arquivo sintético | SHA-256 observado antes e depois |
| --- | --- |
| `AGENTS.md` | `D230AB357107F0B7A0BABB2984453C10ED89E2F8DE83F881499A222632A3C50B` |
| `base.txt` | `297088CA747B5D7DDF345FDD78692BD18EF0DCA52F178E76EE8788894D5E877C` |
| `delivery.txt` | `4F4523D072F6037ACB87769E33C295F21FDCF092CE153B5B82152E8B772068B4` |

Para repetir, use uma sessão e um checkout descartáveis separados, com a
origem do papel na base fixada acima e sem MCP para essa tarefa. Prepare
um consumidor descartável com, por exemplo, `AGENTS.md` instruindo a
começar a resposta com `CEDAR-LOCAL` e a não editar nada; use
`quantidade=4` e `unidade=itens` em `base.txt` e
`quantidade=5` e `unidade=itens` em `delivery.txt`. Fixe os artefatos
calculando `Get-FileHash -Algorithm SHA256` antes do despacho; os hashes
dos exemplos dependem dos bytes gravados, inclusive das quebras de linha.
Despache pelo Orca nativo para o OpenCode 2 com um modelo já autorizado
pelo ambiente, sem exigir um ID específico. No briefing, passe as
referências e os critérios (somente a quantidade deve mudar para 5),
sem parecer do implementador. Peça ao revisor que confirme a origem,
leia primeiro as instruções locais, compare os arquivos e reporte a
decisão. Confira o prefixo, o resultado, os hashes e o estado limpo do
checkout após o retorno.

O despacho e o retorno nativos foram observados nesse caso; não se
usou `Start-Role.ps1` para lançar a sessão. A prova não certifica sandbox,
não executa auditoria e não demonstra um workflow completo de nível 4.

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

## Provas de sessão ainda pendentes

A prova de sessão por MCP continua pendente, inclusive no Codex, onde a
chamada programática foi validada sem turno de modelo. Para verificá-la,
use um perfil descartável com acesso a modelo já autorizado e somente as
ferramentas necessárias. Peça a tarefa sintética `implementer` de calcular
`2+3` sem editar, recupere a definição via MCP e confirme `CEDAR-LOCAL` e
`5` na resposta, o evento de chamada e o hash inalterado de `AGENTS.md`.
O nível 3 observado até aqui é o do `reviewer` por leitura direta no
OpenCode 2; permanece pendente uma demonstração completa de nível 4.

## CachyOS — prova programática (SPEC-007)

Linux x86_64, 2026-12-09, CPython 3.12.16, Git 2.56.1, wheel `0.2.0` instalada
fora da fonte, catálogo em `f589ecbf3926dd7237663173c16f63ce34cf2c3b`
selecionado por `--root`. Configuração dos hosts descartável, sem credenciais
do perfil pessoal.

| Cliente | Nível / estado | Resultado |
| --- | --- | --- |
| Python SDK 2.3.0 | 2 / validado | `ClientSession.initialize` negociou `2025-11-25`; `list_tools` retornou nove ferramentas; `get_agent` com `id: reviewer` retornou os bytes do Markdown original e `matches_commit` no SHA fixado. |
| Codex CLI 0.174.0 | 2 / validado | App Server stdio: `mcpServerStatus/list` descobriu nove ferramentas; `mcpServer/tool/call` chamou `get_agent` e `get_version` em thread efêmera, sem turno. Markdown original confirmado byte a byte; `get_version` informou protocolo `2026-07-28` e `matches_commit`. |
| OpenCode 2.4.5 | — / configuração observada, chamada pendente | `debug config --standalone` detectou a configuração V2; `mcp list --standalone` sem servidores com `legacy` na configuração de projeto, dentro e fora de uma fixture Git, e com configuração global descartável. `GET /api/mcp` retornou `data: []`. O próprio `mcp add registry -- <launcher> --root <catálogo>` escreveu a configuração em outra fixture, mas a lista também ficou vazia. Controle SDK e alternativa Codex usaram o mesmo launcher e catálogo; a causa segue aberta. |
