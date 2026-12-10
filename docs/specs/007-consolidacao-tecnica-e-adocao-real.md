# SPEC-007 — Consolidação técnica e adoção real

**Estado:** concluída e aceita pelo responsável. Validação local, CI Linux/Windows
e piloto real concluídos; PR aberto sem merge. Veja o [checkpoint atual](#checkpoint-atual--cachyos).

**Base:** [`9a341d6335e6b547341d69251cc5c53ff8ee5c36`](https://github.com/Mattdolne/agents_repo/commit/9a341d6335e6b547341d69251cc5c53ff8ee5c36), `main` local e remota observadas, com as SPECS 001–006 integradas.

## Objetivo, escopo e dependências

Comprovar utilidade prática do catálogo em um host MCP, em Linux, em um workflow multiagente e em um projeto consumidor real autorizado. Investigar as lacunas da entrega anterior e corrigir apenas o que impedir os cenários ou violar um contrato existente. Dependências: SPECS 001–006; host e modelo já autorizados para a prova de sessão; ambiente Linux autorizado; autorização específica e escopo definido para adoção em projeto real.

**Fora de escopo:** servidor HTTP ou remoto, plataforma nova, orquestrador próprio, adaptadores ou formatos novos sem necessidade, fixação de harness/modelo/fornecedor, mudança de papéis, auditoria de segurança e publicação de tags/releases. Não modifique consumidor, seu `AGENTS.md`, configurações pessoais ou permissões sem autorização própria.

## Evidência anterior à implementação

| Observado | O que ainda não demonstra |
| --- | --- |
| [Matriz da SPEC-005](../interop-evidence.md): no OpenCode 2.4.1, o arquivo de configuração foi detectado, mas o servidor MCP não apareceu na lista. Um registro experimental iniciou `initialize` sem confirmar resposta, negociação ou chamadas. A leitura sem MCP e um papel em sessão foram demonstrados. | Não há causa confirmada do problema MCP, nem prova de papel aplicado a partir de uma chamada MCP nesse host. |
| Codex CLI 0.172.0 descobriu e chamou ferramentas reais por stdio; `get_version` observou `2025-06-18`. O cliente Python SDK 2.3.0 negociou `2025-11-25`. | As chamadas do Codex não ocorreram em turno de modelo. Conexão, descoberta, chamada e aplicação são provas diferentes. |
| O despacho nativo Orca entregou um papel a uma sessão e recebeu `worker_done`; o adaptador foi verificado separadamente em `-DryRun`. | Não comprova um workflow completo de implementação e revisão independente nem lançamento pelo adaptador. |
| O [CI Windows](https://github.com/Mattdolne/agents_repo/actions/runs/48405565026) passou para a SPEC-006. O workflow atual tem só job Windows. No host usado no planejamento, a consulta ao WSL informou que o subsistema não está instalado; Docker e Podman não foram encontrados no `PATH`. | Não há evidência de execução Linux. O responsável determinou que essa validação seja feita no computador dele, não no host de planejamento. |
| A matriz registra um `unavailable` em `test_untracked_definition_and_changed_manifest` numa execução paralela; a repetição serial passou. | Um evento isolado não estabelece causa, frequência ou erro nas regras de classificação. |
| No código atual, consultas limitam o manifesto a 1 MiB e o Markdown solicitado a 2 MiB. `validate_catalog` usa a semântica v1 sem o limite das consultas. `_local_file` verifica o caminho antes de uma abertura separada. | O caso de leitura sem teto e a janela entre checagem e uso precisam ser classificados no modelo de raiz confiável e filesystem estável; ainda não há demonstração de escape ou de atomicidade. |
| O Registry usa etiquetas declarativas; o contrato de capacidades avalia requisitos do cenário e observações do ambiente. A instalação por wheel usa catálogo externo selecionado por `--root`. | Não implica equivalência de vocabulário, autorização de execução ou necessidade de empacotar definições duplicadas. |

## Frentes, decisões propostas e critérios de aceite

| Frente | Decisão de implementação e verificação | Evidência exigida |
| --- | --- | --- |
| OpenCode MCP | Reproduzir em fixture descartável com configuração V2, sem mexer no perfil pessoal. Comparar descoberta da configuração, início do subprocesso, negociação stdio, `tools/list` e `tools/call`. Usar cliente SDK ou Codex como controle com o mesmo servidor. Verificar diferenças entre versões ou modos documentados antes de propor mudança. | Chamada real no OpenCode **ou** causa localizada com evidência que a distingue de hipóteses concorrentes e alternativa realmente verificada. Um arquivo detectado, conexão iniciada ou timeout não basta. |
| Papel aplicado por MCP | Em sessão real com modelo já autorizado, usar tarefa benigna e registrar chamada do próprio host a `get_agent` — ou recuperação equivalente — e aplicação observável do papel original. Verificar também as instruções `AGENTS.md` do consumidor. Se OpenCode falhar, testar a sessão em outro host com MCP demonstrado. | Versão do host/protocolo, ferramenta e ID, origem fixada, trecho sanitizado da chamada/retorno e resultado verificável do papel. Não fornecer o papel previamente por Markdown nessa prova. Um cliente SDK isolado ou inspeção só do transcript textual não basta. |
| Linux, CI e instalação | Usar Linux real, Python 3.12, venv limpo e wheel instalada fora da fonte sem `PYTHONPATH`, com catálogo fixado por SHA e `--root` explícito. Cobrir Core, CLI, schema, MCP stdio, permissão/links e instalação. Adicionar um job Linux ao workflow atual, preservando a cobertura Windows, os gatilhos, permissões mínimas e a ausência de publicação. Reutilizar scripts quando isso reduzir duplicação; não aplicar pins específicos de Windows ao Linux. | Logs de ambos os jobs ou de Linux autorizado, comandos, versões, escopo dos skips e prova de pacote importado de `site-packages`. Registrar separadamente se o job remoto ainda não executou no SHA. Avaliar instalação por checkout fixo e venv com/sem extra, quantidade de passos e requisitos offline, adotando atalho só se preservar pinning, rollback e provenance. |
| Workflow multiagente completo | Usar o fluxo existente em um repo descartável: orquestrador fixa a spec/base; implementador recebe briefing e entrega alteração mínima com testes e SHA; revisor recebe spec, base e entrega, **sem** o parecer do implementador, em outra sessão e checkout; orquestrador consolida os resultados. Usar o mecanismo nativo disponível, sem criar executor próprio. | IDs de despacho e retorno, identidade de sessões e checkouts distintos, base/entrega, testes e parecer amarrados ao SHA. Distinguir o que foi demonstrado pelo Orca nativo, adaptador ou harness. `-DryRun` ou mock não substitui workflow real. |
| Projeto consumidor real | Após autorização específica, escolher projeto, responsável, revisão, caminho permitido e tarefa sem dados sensíveis. Começar em leitura, preservar instruções locais e usar catálogo fixado; configuração ou commits no consumidor só se incluídos no escopo autorizado. Ter rota sem MCP e procedimento de rollback. | Projeto e revisão identificáveis no nível autorizado, passos reproduzíveis, resultado real e comprovação de que as instruções foram preservadas. Fixture é ensaio, não adoção real. Sem autorização, registrar esta frente como pendente, sem fingir aceite pleno. |
| Proveniência | Reproduzir de forma serial e sob concorrência controlada em fixtures separadas; registrar taxa de ocorrência, plataforma, Git, isolamento, duração e classe sanitizada de falha. Comparar os mesmos bytes e blobs; distinguir timeout, objeto ausente, raiz, conversão EOL e divergência real. | Evidência da causa ou tentativas delimitadas com classificação e próximos passos. Não aumentar timeout nem relaxar asserções às cegas. Se houver correção, regressões preservam os três estados e a precedência de divergência comprovada. |
| Registry e capacidades | Inventariar etiquetas v1 e capacidades por papel/workflow, confrontar cenários e evidências. Classificar cada requisito como política/autorização, capacidade técnica, identidade de artefato ou lacuna. Manter explícitos pedido do responsável e escopo de auditoria, mesmo quando a capacidade é demonstrada. | Matriz de correspondências e divergências; testes quando houver ajuste, incluindo revisão incompatível se faltar isolamento e auditor sem autorização. Não criar um segundo manifesto ou inferir permissão de metadados. |
| Limites e acesso ao catálogo | Inventariar chamadas e tetos de leitura/decodificação de manifesto, Markdown e blobs e examinar separação checagem/abertura. Medir efeitos com arquivos sintéticos limitados, leitura instrumentada e simulação controlada de mudança de estado; não acessar arquivos privados, alvos externos ou produzir PoC de exploração. Decidir se basta documentar a premissa ou se há uma correção defensiva proporcional nas duas plataformas. | Classificação com premissas, impacto, prioridade, evidência e decisão para cada ponto. Não alegar proteção atômica sem evidência, nem impor um limite incompatível à validação v1 sem decisão explícita de contrato. |

## Sequência e limites de autorização

1. Validar o plano e fixar a base. Confirmar ambiente Linux no computador do responsável e acesso ao host/modelo antes dos testes reais. Não instalar WSL, provisionar outra máquina ou abrir branch remota de ensaio por conta própria. O job Linux do CI é uma verificação adicional, não substitui a prova local solicitada; a `main` continua sujeita a revisão e aceite.
2. Investigar OpenCode, Linux/instalação e os três pontos técnicos antes de propor mudanças. Criar subtarefas isoladas por domínio, sem editar o mesmo caminho em paralelo; nenhuma correção que altere contrato é implícita. Provas de papel e workflow só avançam com fixtures seguras e acesso autorizado.
3. Fazer o piloto real apenas depois de delimitar autorização e rota; sem ler dados ou alterar o projeto antes disso. Consolidar decisões, evidências por frente e matriz atualizada.
4. Fixar SHA, executar os testes existentes e os novos casos pertinentes em cada plataforma, comparar schema/Core, Core/CLI e Core/MCP. Enviar o SHA, base e spec a revisor independente. Não modificar ou substituir o parecer, nem publicar release. O aceite da entrega e a decisão sobre riscos residuais ficam com o responsável.

## Instrução de retomada no computador do responsável

### Referências e ponto de parada

| Item | Referência |
| --- | --- |
| Repositório e branch de referência | `Mattdolne/agents_repo`, `main` / `origin/main`. Não foi criada branch de implementação da SPEC-007. |
| Base técnica | `9a341d6335e6b547341d69251cc5c53ff8ee5c36`: última mudança funcional, entrega da SPEC-006. |
| Último SHA de trabalho fixado **antes deste adendo** | `d0e768a6e5e312ee5e0550e42f51a806e0dd2624`, commit documental publicado na `main`. Pai: base técnica. Este adendo não adivinha o hash do commit que o contém; descubra-o no checkout. |
| Mudanças feitas | No commit `d0e768a`, link no `README.md`, índice `docs/specs/README.md` e specs numeradas 001–007 em `docs/specs/`. Este adendo altera somente este documento e o índice. Nenhum código, teste, catálogo, adaptador, CI ou projeto consumidor foi alterado pela SPEC-007. |
| Última atividade | Confirmada a `main` local/remota em `d0e768a` e árvore limpa antes do adendo. Em seguida, preparado o handoff para CachyOS, sem iniciar provas Linux, sessões ou jobs remotos. |

O planejamento conferiu os SHAs de 001–006 no histórico e os links da documentação. A última prova funcional reaproveitável é a [SPEC-006](006-distribuicao-e-manutencao.md): build, instalação limpa e rollback no Windows, 63 testes aprovados sem extra e 68 com extra, com três skips de symlink por execução; seleção MCP 5/5. O [CI Windows publicado](https://github.com/Mattdolne/agents_repo/actions/runs/48405565026) passou para a base técnica. Use a [matriz da SPEC-005](../interop-evidence.md) para as provas de host. Não repita instalação Windows, rollback ou a sessão OpenCode sem MCP só para reconstituir histórico; repita quando houver mudança relevante, regressão, comparação multiplataforma ou exigência do SHA candidato.

### Estado das frentes ao transferir

Os estados abaixo são da SPEC-007; resultados das specs anteriores são evidências de partida, não aceite de uma frente nova.

| Frente | Estado | Evidência, dependência ou hipótese aberta | Para concluir |
| --- | --- | --- | --- |
| Planejamento e passagem de contexto | **Concluída** | Base e lacunas registradas; links para entregas e matriz disponíveis no repositório. Não equivale a aceite da implementação. | Adendo revisável com referências, comandos e pontos de parada. |
| OpenCode MCP | **Em andamento** | Triagem documental feita. Configuração detectada sem servidor listado no teste anterior; modo de descoberta, resolução do executável/cwd e negociação ainda são hipóteses distintas. | Chamada confirmada no OpenCode, ou causa localizada por comparação controlada mais alternativa validada e documentada. |
| Papel aplicado por MCP | **Pendente** | Há chamadas reais no Codex e uma sessão OpenCode **sem** MCP. Falta sessão MCP com modelo e tarefa sintética autorizados. | Evidência da ferramenta usada na sessão, proveniência do papel e resultado observável conforme o papel e o `AGENTS.md` local. |
| Instalação e execução local Linux | **Bloqueada** | Aguarda retomada no CachyOS do responsável e confirmação de Python 3.12, Git, wheels e venv. Não foi rodada neste host. | Wheel instalada fora do checkout, Core/CLI/schema e MCP stdio reais verificados no CachyOS, com versões, SHA e skips registrados. |
| Job Linux no CI | **Pendente** | [Workflow atual](../../.github/workflows/quality.yml) só Windows; não há alteração candidata nem execução Linux. | Job Linux com cobertura efetiva e Windows preservado, sem duplicação de gatilhos. Registrar execuções remotas para o SHA autorizado; CI não substitui CachyOS. |
| Workflow multiagente completo | **Pendente** | Há despacho/retorno Orca de um papel e `-DryRun`; não há prova de ciclo completo para a spec. | Despacho, implementação testada, revisão em sessão e checkout independentes sobre SHA fixado, retorno e consolidação verificáveis. |
| Piloto em projeto consumidor real | **Bloqueada** | Nenhum projeto, revisão, dado permitido ou escopo de acesso/modificação foi autorizado. | Autorização explícita, uso real com revisão identificada, instruções preservadas e procedimento reproduzível/rollback; fixture não basta. |
| Simplificação da instalação | **Pendente** | Existe wheel com catálogo externo por `--root`; não foi medido se há passo removível no CachyOS. | Comparação de passos, resultado e pré-requisitos. Manter o fluxo atual se a simplificação não preservar origem, versão e rollback. |
| Proveniência intermitente | **Em andamento** | Triagem do caso `test_untracked_definition_and_changed_manifest`. O único `unavailable` em paralelo não atribui causa a timeout, EOL, objeto ou raiz. | Repetições isoladas serial/concorrente, contagens e estados registrados; causa confirmada ou não reprodução delimitada. Se corrigir, testar sem relaxar a semântica. |
| Registry × capacidades | **Em andamento** | Inspeção inicial confirmou políticas declarativas separadas das observações técnicas, sem comprovar consistência de todos os papéis/workflows. | Correspondência por requisito com lacunas e decisão documentadas, mais teste se mudar comportamento. Nenhuma autorização inferida. |
| Limites e corrida de leitura | **Em andamento** | Inspeção por leitura localizou os limites e a abertura separada das checagens. Exposição prática e mitigação proporcional ainda não demonstradas. | Inventário e testes defensivos delimitados, classificação por risco, decisão sobre contrato e regressões quando aplicáveis. Sem PoC ou alegação de atomicidade. |
| Consolidação e revisão independente | **Pendente** | Não há SHA de implementação, parecer 007 ou matriz atualizada com provas novas. | Evidências vinculadas à base e ao SHA candidato, limitações explícitas e parecer de outro agente em sessão e checkout separados. |

Decisões já tomadas: **CachyOS local primeiro**; stdio e interfaces existentes antes de adaptador novo; catálogo externo explicitamente fixado; preservação de Windows/schema v1/Markdown original; revisão independente sem parecer do implementador. As decisões de correção dependem da investigação. Não contorne a ausência de evidência mudando timeouts, aumentando limites ou reduzindo requisitos de revisão.

### Próxima ação: conferir o checkout e rodar a linha de base no CachyOS

Execute de uma shell POSIX (`sh`) a partir do repositório, no computador do responsável. Primeiro leia o estado real; **não** use `reset`, `clean`, restauração de arquivos ou troca forçada de branch. Se houver mudanças locais, preserve-as, identifique o que se sobrepõe e trabalhe em checkout separado. Se houver trabalho posterior, leia-o antes de escolher o SHA. Não use uma branch antiga só porque esta seção a menciona.

```sh
git status --short --branch --untracked-files=all
git remote get-url origin
git log -5 --oneline --decorate
git log -1 --format='%H %s' -- docs/specs/007-consolidacao-tecnica-e-adocao-real.md
git worktree list --porcelain
git rev-parse HEAD
git rev-parse --verify refs/remotes/origin/main
uname -s
git --version
```

Se a referência estiver desatualizada, `git fetch origin` atualiza referências sem mesclar ou trocar o checkout; confirme primeiro o remoto esperado. O bloco seguinte usa `d0e768a…` como padrão reproduzível para a linha de base; após revisão do estado real, defina `CANDIDATE_SHA` com o **SHA completo** do candidato a verificar. `PYTHON312` pode apontar para um executável Python 3.12 já autorizado (não instale nem use o Python de sistema com `pip` global).

```sh
set -eu
repo=$(git rev-parse --show-toplevel)
baseline=d0e768a6e5e312ee5e0550e42f51a806e0dd2624
sha=${CANDIDATE_SHA:-$baseline}
py=${PYTHON312:-python3.12}
test "$(uname -s)" = Linux
test -r /etc/os-release
grep -E '^(ID|VERSION_ID|PRETTY_NAME)=' /etc/os-release
"$py" -I -c 'import sys; assert sys.version_info[:2] == (3, 12), sys.version'
"$py" --version
git merge-base --is-ancestor "$baseline" "$sha"
test "$(git rev-parse --verify "$sha^{commit}")" = "$sha"

scratch=$(mktemp -d "${TMPDIR:-/tmp}/agents-spec007.XXXXXXXX")
src="$scratch/checkout"
git -C "$repo" -c core.autocrlf=false worktree add --detach "$src" "$sha"
test "$(git -C "$src" rev-parse HEAD)" = "$sha"
test -z "$(git -C "$src" status --porcelain=v1 --untracked-files=all)"
mkdir "$scratch/source" "$scratch/dist" "$scratch/outside" "$scratch/deps"
cp "$src/pyproject.toml" "$scratch/source/"
cp -R "$src/agent_registry" "$scratch/source/"
unset PYTHONPATH PYTHONHOME
export PYTHONDONTWRITEBYTECODE=1 PIP_CONFIG_FILE=/dev/null
printf 'SHA=%s\nAmbiente de evidência: %s\n' "$sha" "$scratch"
```

Continue na **mesma shell**. Use `WHEELHOUSE` com caminho absoluto para uma coleção local confiável de wheels para Linux/Python 3.12 (incluindo `setuptools==80.9.0`). Se ela não existir, somente após autorização para aquisição pública defina `ALLOW_PUBLIC_PYPI=1`. Os downloads ficam em área temporária; o build, instalação e testes seguintes usam apenas a wheelhouse. Não use o snapshot transitivo Windows.

```sh
deps=${WHEELHOUSE:-"$scratch/deps"}
allow_public=${ALLOW_PUBLIC_PYPI:-0}
if [ -z "${WHEELHOUSE:-}" ] && [ "$allow_public" != 1 ]; then
    printf '%s\n' 'Informe WHEELHOUSE local ou obtenha autorização para aquisição pública.' >&2
    exit 1
fi
case "$deps" in /*) ;; *) printf '%s\n' 'Use caminho absoluto para WHEELHOUSE.' >&2; exit 1 ;; esac
test -d "$deps"
"$py" -I -m venv "$scratch/build"
build="$scratch/build/bin/python"
if [ -z "${WHEELHOUSE:-}" ]; then
    "$build" -I -m pip --isolated --disable-pip-version-check download \
        --index-url https://pypi.org/simple --only-binary=:all: --dest "$deps" setuptools==80.9.0
fi
"$build" -I -m pip --isolated --disable-pip-version-check install \
    --no-index --find-links "$deps" setuptools==80.9.0
"$build" -I -m pip --disable-pip-version-check check
"$build" -I -m pip --isolated --disable-pip-version-check wheel \
    --no-index --no-deps --no-build-isolation --wheel-dir "$scratch/dist" "$scratch/source"
set -- "$scratch/dist"/agent_registry_cli-*.whl
test "$#" -eq 1 && test -f "$1" || { printf '%s\n' 'Wheel esperada não encontrada.' >&2; exit 1; }
wheel=$1
sha256sum "$wheel"
if [ -z "${WHEELHOUSE:-}" ]; then
    "$build" -I -m pip --isolated --disable-pip-version-check download \
        --index-url https://pypi.org/simple --only-binary=:all: --dest "$deps" "${wheel}[mcp]"
fi

"$py" -I -m venv "$scratch/base"
"$py" -I -m venv "$scratch/mcp"
base_python="$scratch/base/bin/python"
mcp_python="$scratch/mcp/bin/python"
cd "$scratch/outside"
"$base_python" -I -m pip --isolated --disable-pip-version-check install --no-index --no-deps "$wheel"
"$base_python" -I -m pip --disable-pip-version-check check
"$base_python" -I "$src/scripts/smoke_install.py" --root "$src"
"$scratch/base/bin/agents" --root "$src" --json list roles
"$scratch/base/bin/agents" --root "$src" --json version
"$scratch/base/bin/agents" --root "$src" show roles reviewer > "$scratch/reviewer.md"
cmp "$scratch/reviewer.md" "$src/agents/reviewer.md"

"$mcp_python" -I -m pip --isolated --disable-pip-version-check install \
    --no-index --only-binary=:all: --find-links "$deps" "${wheel}[mcp]"
"$mcp_python" -I -m pip --disable-pip-version-check check
"$mcp_python" -I -m pip --disable-pip-version-check freeze \
    --exclude agent-registry-cli --exclude pip > "$scratch/mcp-linux-observed.txt"
"$mcp_python" -I "$src/scripts/smoke_install.py" \
    --root "$src" --mcp-lock "$scratch/mcp-linux-observed.txt"
"$mcp_python" -I "$src/scripts/check_catalog_schema.py"
"$scratch/base/bin/agents" --root "$src" --json validate

# Suítes na fonte, separadas dos smokes do pacote instalado acima.
cd "$src"
"$base_python" -B -m unittest discover -s tests -v
"$mcp_python" -B -m unittest discover -s tests -p test_mcp_server.py -v
test -z "$(git status --porcelain=v1 --untracked-files=all)"
```

O smoke MCP inicializa `agents-mcp` via stdio e chama `get_version`; o script confirma que o pacote veio de `site-packages`. A lista Linux observada registra a resolução da fixture, **não** é lock publicado nem reproduzibilidade bit a bit; guarde as wheels e seus hashes para reusar exatamente a mesma resolução. Preserve a saída e o código de saída de cada etapa, inclusive quando o bloco parar num erro. Registre skips como skips (por exemplo, a prova opcional do adaptador se não houver `pwsh`); não é preciso instalar PowerShell para rodar o fluxo Linux. Não execute a segunda suíte sem o SDK nem interprete um skip MCP como sucesso. Os blocos são procedimentos de retomada, não evidência de que já rodaram no CachyOS.

### Continuação, evidências e autorizações

1. Confirme o plano com o responsável e execute a linha de base acima. Compare com o CI Windows já aprovado; investigue diferenças antes de alterar contratos ou acrescentar pins Linux.
2. Use o [exemplo OpenCode V2](../../templates/interop/opencode.json.example) como referência **não validada**, apenas em estado/projeto descartável. Rode o servidor da wheel como controle e compare configuração, `initialize`, `tools/list` e `tools/call` com o mesmo catálogo. Após confirmar acesso a uma sessão real, registre uma prova de papel via MCP; se usar outro host, registre a alternativa e o resultado OpenCode separadamente.
3. Investigue proveniência, capacidades e limites a partir de [`_provenance.py`](../../agent_registry/_provenance.py), [`validator.py`](../../agent_registry/validator.py), [`registry.json`](../../registry.json) e [`compatibility.py`](../../integrations/compatibility.py). Para o caso de proveniência, do checkout descartável, execute `"$base_python" -B -m unittest discover -s tests -p test_core_and_resolver.py -k test_untracked_definition_and_changed_manifest -v`; repita em fixtures independentes para separar execução serial da concorrente e registre contagens, duração e erros sanitizados. Faça o job Linux e as correções mínimas justificadas só após estabelecer a linha de base.
4. Demonstre o [workflow de entrega](../../workflows/spec-driven-delivery.md) em fixture sem dados reais. Solicite o escopo do piloto em paralelo, mas não acesse o projeto real sem permissão. Atualize a matriz e esta spec com SHA, plataforma/versões, comandos, resultado ou bloqueio por frente; entregue o candidato em revisão independente, sem misturar provas de SHAs distintos sem explicitar o motivo.

**Solicitar quando aplicável:** confirmação do escopo e início da implementação; autorização para instalar ferramentas ou adquirir wheels se faltarem localmente; uso de harness/modelo ou credenciais existentes se o acesso da sessão real não estiver autorizado; permissão específica para leitura, configuração ou mudanças no consumidor; confirmação para fixar o commit candidato conforme a política do projeto. Push de branch de ensaio ou integração requer autorização aplicável ao SHA; não dispare CI remoto por conta própria. Não há autorização nesta spec para auditoria, deploy, tag ou release. Não copie credenciais, prompts privados, caminhos pessoais ou dados do consumidor para o Git.

## Checkpoint atual — CachyOS

- **Checkout recuperado:** `git clone https://github.com/Mattdolne/agents_repo agents_repo`; `git status --short --branch --untracked-files=all`, `git rev-parse HEAD` e `git rev-parse refs/remotes/origin/main` confirmaram árvore inicialmente limpa em `main`, igual a `origin/main`, em `f589ecbf3926dd7237663173c16f63ce34cf2c3b`. `git log -1 --format='%H %s' -- docs/specs/007-consolidacao-tecnica-e-adocao-real.md` identificou o adendo esperado. `git diff --name-status 9a341d6 HEAD` confirmou alterações só em documentação desde a base técnica.
- **Ambiente:** CachyOS x86_64, kernel `7.3.7-2-cachyos`, Git `2.56.1`, CPython `3.14.10`, pip `26.3` do sistema, `uv` `0.13.13`. `uv python list --only-installed`, `command -v` e busca em caches/diretórios locais não localizaram CPython 3.12 nem wheelhouse Linux adequada. `pwsh` ausente; é usado pelo adaptador Orca existente, não pelo fluxo Linux do Core/CLI/MCP.
- **Insumos autorizados:** o responsável autorizou a aquisição de CPython 3.12 e wheels via índice oficial. `uv python install --no-bin 3.12`, com `UV_PYTHON_INSTALL_DIR` e `UV_CACHE_DIR` isolados, instalou `3.12.16`. `CANDIDATE_SHA=f589ecbf3926dd7237663173c16f63ce34cf2c3b` no checkout descartável da linha de base.
- **Portabilidade confirmada na base:** `python -B -m unittest discover -s tests -v` em CPython 3.14.10 sem extra: 66 testes, 1 falha e 2 skips (junção exclusiva de Windows e adaptador Orca sem `pwsh`). `test_invalid_syntax` revelou que o diagnóstico padrão de `argparse` ecoa o caminho sintético quando `--roo PATH list` faz `PATH` ser interpretado como comando. A reprodução direta confirmou a mesma falha no CPython 3.12.16. Preservar erro em `stderr`, status 2 e ajuda, sem ecoar argumentos inválidos.
- **Linha de base 3.12.16:** `agent_registry_cli-0.2.0-py3-none-any.whl`, SHA-256 `3c7ad6f64531de46c94cf5417ffc6d7baef90fe9eedabe387ddc3fd20f22e355`. `pip check`, os dois `scripts/smoke_install.py` fora da fonte, `scripts/check_catalog_schema.py`, `agents --root … --json validate/list/version` e `cmp` da definição original passaram. O import veio de `lib/python3.12/site-packages/agent_registry/__init__.py`; CLI reportou `0.2.0`, schema `"1"` e `matches_commit` em `f589ecb`. Suíte base: 63 passaram, 1 falhou (sintaxe) e 2 pulados; seleção MCP: 5 passaram. Download de wheels pelo PyPI oficial seguido de build e instalações `--no-index`; resolução de plataforma sem snapshot Windows.
- **Implementação validada localmente:** `.github/workflows/quality.yml` ganhou job Ubuntu 24.04 x64/Python 3.12; job Windows, permissões, concorrência e gatilhos conferidos por comparação do YAML com `HEAD`. `agent_registry/cli.py` substitui o diagnóstico de sintaxe que ecoava tokens; `tests/test_core_and_resolver.py` confirma que metadados continuam acessíveis para definição cuja leitura o POSIX nega. No checkout separado de `f589ecb` com o diff desses três arquivos (SHA-256 `550acc7520e7390b5ecfe03b5bfd3e0100bbd72d19ea57e314deb686112e185e`), a validação de Bash (`bash -n`) e a execução dos blocos do job (`bash --noprofile --norc -eo pipefail`) passaram; só as checagens de limpeza foram omitidas na execução para aceitar o diff local. Wheel dessa execução: SHA-256 `49f3435d7f4cb3ace724dc45c92e05e2c0c58178aa7489cd807bb9dcfa05eab3`. `unittest discover -s tests -v`: **65 passaram, 2 pulados** sem extra; **70 passaram, 2 pulados** com extra; seleção MCP: **5 passaram**. CPython 3.14.10 sem extra: **65 passaram, 2 pulados**. Em todos os casos, os skips foram junção exclusiva de Windows e teste do adaptador Orca sem `pwsh`; testes de symlink e de permissão POSIX foram executados. GitHub Actions ainda não executado para a mudança.
- **Simplificação:** manter a wheel revisada e a raiz separada. Com wheels prontas, o usuário precisa de catálogo fixado, criar venv, instalar e verificar; o extra pode ser instalado diretamente em um venv limpo, em uma única operação, como no CI. Com as wheels disponíveis, nem base nem MCP precisam de rede para instalar ou executar. O guia POSIX registra a opção direta e preserva origem e rollback. Não adicionar novo instalador.
- **Proveniência — não reproduzido no Linux:** `python -B -m unittest discover -s tests -p test_core_and_resolver.py -k test_untracked_definition_and_changed_manifest -v` em 40 subprocessos seriais (5,19 s) e 40 distribuídos em 8 workers (1,01 s), com fixture temporária Git independente por teste: 0 falhas/40 em cada rodada. Git `2.56.1`, CPython `3.12.16`, base `f589ecb`. O caso verifica a exclusão da definição não rastreada das consultas de metadados e evidencia a diferença dos bytes do manifesto quando alterado. Os demais testes de Git preservaram a precedência dos estados, inclusive blob indisponível e EOL. O caso antigo do Windows segue sem causa atribuída; se voltar a ocorrer, coletar classe/duração do subprocesso local e identificar a etapa antes de mexer em timeout.
- **Limites e acesso — confirmado/limitação conhecida:** `_read_bytes` com stream instrumentado sintético leu `1048577` bytes para manifesto e `2097153` para definição antes de rejeitar; requisição individual máxima de `65536`. As consultas decodificam só após ler sob o teto; `_matches` só pede blob regular com tamanho igual aos bytes já lidos. `validate_catalog` e o validador v1 têm leitura integral de manifesto (risco de custo de memória/CPU em arquivo grande); `check_catalog_schema.py` lê integralmente dois arquivos do checkout, como script de qualidade. Passaram os testes `test_limits_at_read_boundary`, `test_validate_accepts_large_v1_manifest_but_discover_keeps_limit` e `test_path_is_checked_again_at_definition_read`, este último trocando arquivo sintético por diretório antes da rechecagem. A abertura não é atômica, portanto a fronteira documentada continua sendo raiz confiável e filesystem estável. Risco residual de disponibilidade na validação v1 e de consistência sob mudança concorrente: manter o contrato e as premissas; priorizar nova decisão se o uso passar a aceitar raízes não confiáveis ou edição concorrente.
- **Interoperabilidade:** ver [evidências no CachyOS](../interop-evidence.md#cachyos--prova-programática-spec-007). O SDK e o Codex são controles programáticos. A sessão OpenCode `2.4.5` demonstrou recuperação do papel via `get_agent` em stdio (`2025-11-25`), com evento vinculado ao ID da sessão, `matches_commit`, prefixo local e resultado verificável. A CLI `--standalone` continuou a mostrar lista vazia; o diagnóstico dessa divergência é pendente, sem impedir a rota por sessão real comprovada.
- **Autorizações:** o responsável autorizou branch/commit locais do candidato intermediário e sessões reais em fixtures com o host/modelo desta sessão, quando disponíveis, incluindo a revisão independente. Optou por adiar o piloto em consumidor. Execução remota no GitHub continua dependente de autorização de push.
- **Candidato fixado:** `cdb0ddcfcae9a80709cfc50429c2df9e5fb192ce`, branch local `spec-007-cachyos`, base `f589ecbf3926dd7237663173c16f63ce34cf2c3b`. Ambos os blocos `run` do job Linux passaram **sem adaptações**, extraídos do YAML e rodados com `bash --noprofile --norc -eo pipefail` em worktree limpo e `GITHUB_SHA` fixado, CachyOS/CPython 3.12.16. Wheel SHA-256 `f1cc85b07a968baea35456012c4f6ed918401e6f01c0ba77904a79df22c96401`; smokes base/MCP, `pip check`, schema, 65 testes base e 5 MCP passaram, com os dois skips habituais na base. A revisão técnica foi despachada em sessão independente `ses_da2a4c21affeEnhtK4ampRvbdm`, com o SHA completo e worktree separado.
- **Workflow multiagente:** despacho nativo do OpenCode no harness atual para a fixture descartável, base `956a38c804e7b9f850c4ca8c12d76786a9e9c802`, catálogo em `f589ecb`. Implementador `ses_da2a4a90affeYoH24Ugjw7hCpr` voltou com `8ccfb11d203b88b423ed50329c481972cd310956`. O revisor `ses_da2a3d176ffe9mQHg91TY4htcN` recebeu base, entrega e critérios em outro worktree, sem o parecer do implementador, e retornou **aprovado** para o mesmo SHA. Os dois executaram `grep -Fx quantity=5 record.txt && grep -Fx unit=items record.txt && test "$(wc -l < record.txt)" -eq 2`; o diff mostrou alteração só de `quantity=4` para `quantity=5`. O orquestrador confirmou a ancestralidade e a separação dos checkouts; o revisor confirmou a árvore limpa antes e depois. A fixture tinha `AGENTS.md` exigindo o prefixo `CEDAR-LOCAL` e `SPEC.md` limitando a mudança a `record.txt`; ambos os retornos respeitaram o prefixo. O despacho/revisão foi no OpenCode nativo, sem `Start-Role.ps1` ou execução do adaptador Orca.
- **Parecer independente do primeiro candidato:** aprovado para o escopo técnico intermediário em `cdb0ddcfcae9a80709cfc50429c2df9e5fb192ce`, sem bloqueantes. O revisor confirmou os dois smokes de wheel limpa e fora da fonte, schema, 65 testes base/2 skips e 5 MCP, e preservação de Windows no YAML. Wheel da revisão: `8045361861edb1a4128beb41183c6a89d712fe722e84deab39f1d22f5d971d23`. Achado baixo: cobrir explicitamente a omissão de tokens em erros de subcomando e categoria. A recomendação motivou complemento de teste, sem mudança de runtime.
- **Novo parecer independente:** `38b329ed6bc7e83b5e3a8005f13d20f934d735f4` aprovado no escopo técnico, sem novos achados, em novo worktree limpo da sessão de revisão `ses_da2a4c21affeEnhtK4ampRvbdm`. Desde `cdb0ddc`, a única mudança técnica foi em `tests/test_cli.py`. O revisor executou `python -B -m unittest discover -s tests -p test_cli.py -v` (14 passaram), `python -B -m unittest discover -s tests` (65 passaram/2 skips) e `git diff --check`; confirmou a cobertura de subcomando e categoria, status 2, `stdout` vazio e indicação de `--help`. O parecer não cobre as novas provas de host nem o piloto; o aceite continua com o responsável.
- **Reexecução do candidato final no CachyOS:** em checkout limpo de `38b329ed6bc7e83b5e3a8005f13d20f934d735f4`, `bash -n` e os dois blocos `run` integrais do job Linux passaram. Wheel `agent_registry_cli-0.2.0-py3-none-any.whl`, SHA-256 `ea9f263bf78ee4d3fa92f5a61fe31a17248c5ee7ac8b9f64609f55796901bbde`. Suíte base: **65 passaram, 2 pulados**; seleção MCP: **5 passaram**; suíte completa com extra: **70 passaram, 2 pulados** (junção Windows e smoke Orca sem PowerShell). Instalação em venvs limpos sem `PYTHONPATH`, import de `site-packages`, `pip check`, schema e smokes CLI/MCP passaram. `agents version` informou `matches_commit` no SHA candidato, `cmp` confirmou o papel original, e o launcher instalado retornou status 2 com diagnósticos sanitizados para `--roo PATH list`. O commit de registro posterior ao SHA testado altera apenas documentação.
- **CI remoto:** push da branch `spec-007-cachyos` e abertura do [PR #2](https://github.com/Mattdolne/agents_repo/pull/2) autorizados, sem merge. O workflow [Qualidade #48441609528](https://github.com/Mattdolne/agents_repo/actions/runs/48441609528) passou em [Linux](https://github.com/Mattdolne/agents_repo/actions/runs/48441609528/job/148794493781) e [Windows](https://github.com/Mattdolne/agents_repo/actions/runs/48441609528/job/148794493307). O HEAD do PR era `50f83f0b94f968829c896667c7b81c5e6ca2261f`; o checkout efetivo foi o merge sintético `57ca68c6ffad070f4a4a3ff8e50c14d140704784` com a base `f589ecb`. Em cada job, passaram os dois smokes, schema, 66 testes base e os 5 MCP. No Linux, o único skip foi a junção Windows; no Windows, o teste de permissão POSIX. Não houve merge de `main`.
- **Piloto real concluído:** o responsável autorizou uma revisão em leitura em consumidor privado com `main`, base e entrega históricas fixadas, excluindo dados operacionais. Sessão independente no OpenCode `2.4.5` recuperou `reviewer` e `spec-driven-delivery` via MCP stdio `2025-11-25` do catálogo `38b329e`, aplicou as definições e as instruções locais, e emitiu parecer **reprovado para a entrega do consumidor**, com análise e verificação determinística. A adoção real foi demonstrada, sem mudança no consumidor. A [evidência pública](../interop-evidence.md#piloto-de-revisão-em-consumidor-real-spec-007) registra chamadas, comparação com Markdown, limitações e rollback; o parecer exato e as referências privadas ficam no registro local restrito `.git/spec-007-piloto-restrito.md`.
- **Aceite e encerramento:** após os dois jobs verdes e a prova de adoção real, o responsável aceitou encerrar a SPEC-007 com as limitações registradas, mantendo o [PR #2](https://github.com/Mattdolne/agents_repo/pull/2) aberto e sem merge. O candidato técnico revisado é `38b329e`; mudanças posteriores só registram evidência. Consulte os [checks do PR](https://github.com/Mattdolne/agents_repo/pull/2/checks) para a execução do commit documental mais recente. A lista vazia no modo `--standalone` continua sendo uma limitação de diagnóstico; a chamada real em sessão está demonstrada. Correções no consumidor, merge, publicação e início de outra spec exigem autorização própria.

### Registry × capacidades — conferência no CachyOS

| Papel ou workflow | Classificação e evidência |
| --- | --- |
| `orchestrator`, `spec-driven-delivery` | Sem etiquetas v1. `supervised_dispatch` é capacidade técnica; identidade da base e da entrega é evidência de artefato (`pinned_revision`). Para entrega com revisão, também vale o cenário de revisão independente. Ciclo completo pendente. |
| `implementer` | Sem etiquetas v1. Aprovação do escopo e autorização de commit são política do projeto. Aplicação do papel e das instruções locais exige `role_session` e `consumer_instructions`; testes e SHA identificam a entrega. |
| `reviewer` | Sem etiquetas v1. `separate_session` e `separate_checkout` são capacidades técnicas, `pinned_revision` identifica o artefato. Os testes de compatibilidade recusam revisão sem evidência de isolamento; `matches_commit` não comprova sessão ou checkout distintos. |
| `security-auditor`, `on-demand-audit` | `explicit-owner-request`, `identified-target`, `defined-scope` e `read-only-target` são políticas/condições de autorização. `no-intrusive-tests` e `no-external-access` são restrições adicionais do papel, não garantias do host; `review-code-security` é associação de Skill. A recuperação sem execução passou em `test_cen_11_auditor_retrieval_is_not_execution`. O gate Orca exige pedido e foi observado no Windows; não houve execução no Linux sem PowerShell. |

As lacunas de prova são de cenário, não de metadados. Manter o avaliador
com `authorization: not_evaluated` e o catálogo com etiquetas declarativas;
não há alteração contratual ou novo manifesto.

## Riscos e limitações

- **Evidência ambígua:** separar disponibilidade, handshake, chamada, ação do modelo e capacidade de isolamento. Redigir logs sem prompt privado, credencial ou caminho pessoal. Não elevar nível da matriz com prova parcial.
- **Validação Linux bloqueada por ambiente:** aguardar o computador do responsável e confirmar o ambiente local. O CI não substitui essa evidência e simulação não conta como teste em Linux.
- **Mudança incompatível em nome de portabilidade ou segurança:** preservar schema v1, independência de harness, byte a byte do Markdown, APIs e testes; abrir decisão explícita se a mudança exigir quebra.
- **Ruído operacional e proveniência intermitente:** registrar mudanças de versão, saturação e diferenças de filesystem; não desabilitar testes nem tratar ausência de prova como confirmação.
- **Permissões do consumidor e risco residual:** usar o menor escopo, checkout separado e alterações reversíveis, quando autorizadas. Uma tarefa controlada não certifica sandbox. Diagnóstico defensivo do próprio código não aciona o papel de auditor.

## Entregáveis e aceite

Relatório dos pontos técnicos com estados **confirmado**, **não reproduzido**, **limitação conhecida** ou **pendente**; matriz com versão/data/nível/evidência; procedimento de adoção e instalação; CI Windows/Linux; apenas correções justificadas e testes correspondentes. Entregar resultados por critério, comandos, limites, base e SHA revisado. Não considerar concluídos OpenCode, sessão MCP, Linux, workflow ou piloto real sem a evidência ou a decisão explícita aplicável listada acima.
