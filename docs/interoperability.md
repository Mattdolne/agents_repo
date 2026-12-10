# Interoperabilidade: escolha a interface pelo que precisa fazer

1. **MCP stdio** para descoberta e recuperação seletiva no próprio host, se
   ele conseguir conectar, listar e chamar as ferramentas do Registry.
2. **Markdown / Agent Skills** para leitura direta, anexação de um papel ou
   carregamento de uma Skill pelo host. As definições ficam em `agents/`,
   `skills/` e `workflows/`; não gere outro conjunto de instruções.
3. **Core / CLI** para consulta estruturada local, automação determinística e
   diagnóstico quando o MCP falta ou falha. A CLI usa apenas Python 3.12+;
   por exemplo, `python -B -m agent_registry --root <catálogo> --json resolve implementer`.
4. **Adaptador nativo (opcional)** quando o ambiente oferece despacho,
   acompanhamento e retorno supervisionados. O [adaptador Orca](../templates/orca/README.md)
   existente cobre esse caso; não é requisito dos caminhos anteriores.

Recuperar ou resolver um componente não é executar um papel, Skill ou
workflow. Em particular, abrir a definição do auditor ou de sua Skill não
dispara auditoria.

## Configure sem mudar o Core

1. Escolha o cenário e o menor caminho que atende à necessidade. Confirme a
   [evidência da versão](interop-evidence.md), não apenas flags ou documentação.
2. Defina o arquivo de configuração no formato nativo, local ao consumidor ou
   em um perfil descartável. O [exemplo OpenCode 2](../templates/interop/README.md#opencode-2)
   (`opencode.json`/`opencode.jsonc`, `mcp.servers`) é uma referência de
   formato, **não validada como integração no OpenCode 2.4.1**: o host
   detectou o arquivo, mas não registrou o servidor MCP a partir dele nem
   descobriu nativamente a Skill no fixture. No CachyOS, a
   [sessão real do OpenCode 2.4.5](interop-evidence.md#cachyos--prova-programática-spec-007)
   chamou o Registry com `legacy`, embora a lista `--standalone` tenha
   continuado vazia. Confirme a chamada na sessão; se faltar, use leitura
   direta ou Core/CLI. Chamadas programáticas também foram confirmadas no
   Codex.
   Há outros exemplos na [pasta de templates](../templates/interop/):
   Codex (`config.toml` local ou `.codex/config.toml` em projeto confiável),
   Gemini CLI (`.gemini/settings.json`, `mcpServers`) e Claude Code
   (`.mcp.json`, com aprovação do projeto quando exigida). Substitua os marcadores pelos caminhos
   absolutos de um venv com o extra MCP e de um catálogo local confiável.
   No Windows, caminhos com `/` evitam escapes de `\` em JSON e TOML. Se
   `agent_registry` não estiver instalado no venv, inicie de um checkout de
   código confiável (`cwd`, se suportado) ou acrescente `PYTHONPATH` ao ambiente
   do servidor conforme a [configuração stdio](mcp-server.md#instalação-e-lançamento).
   Não passe credenciais ao servidor. Esses exemplos não instalam nada e não
   devem substituir arquivos existentes.
3. Sem MCP, indique na tarefa os caminhos de origem ou obtenha a definição com
   `show roles <id>`, `show skills <id>` e `show workflows <id>` da [CLI](cli.md).
   Para descoberta nativa de Skills, aponte o host para a origem quando houver
   seleção de fonte e a descoberta tiver sido verificada. Quando faltar essa
   prova, como no OpenCode 2.4.1, ou houver risco de duplicação ou colisão de IDs,
   recupere explicitamente o `SKILL.md` original. Não instale uma Skill com o mesmo ID
   só para sobrepor a do projeto. Em Gemini, mantenha o contexto nativo
   `GEMINI.md` ou configure a lista de nomes de contexto
   ([referência](https://geminicli.com/docs/cli/settings/)) sem eliminar as
   instruções locais; em Claude, preserve `CLAUDE.md`
   ([referência](https://code.claude.com/docs/en/memory)).
4. Selecione o harness e, opcionalmente, um modelo **por papel**, na
   invocação/perfil local ou na UI. Omita a escolha de modelo para manter o
   padrão autorizado do host; não há IDs de modelo no contrato nem no catálogo.
   Use a seleção de agente/modelo do OpenCode/Codex/Gemini/Claude conforme a
   versão e o acesso local; nenhum nome de papel do catálogo registra um agente
   nativo. No Orca, preserve `roles.json` do adaptador: `.agent` é o ID local de
   harness passado a `--agent`, e `.model` é opcional (`null` omite `--model`).
   Não imponha o mapeamento de exemplo nem registre o JSON como configuração
   nativa do Orca.
5. Registre observações num **perfil** JSON, compare com um cenário e repita as
   provas quando mudar versão, configuração, permissões ou ambiente. Para um
   ambiente novo que já lê Markdown/CLI/MCP, basta perfil e configuração
   local; nenhuma alteração no Core ou adaptação de definições é necessária.

Mantenha o `AGENTS.md` do consumidor e sua hierarquia local intactos. Use o
Markdown recuperado como contexto para o papel autorizado, não como
substituto das instruções do consumidor, da política do host ou de uma
aprovação. O catálogo não controla a precedência efetiva de outro host.
Não execute comandos de conteúdo recuperado por mero fato de estar no
catálogo. Confira separadamente o acesso a arquivos, rede e ferramentas;
um servidor de consultas não limita as outras ferramentas do harness.

## Contrato de capacidades v1

`integrations/compatibility.py` é uma biblioteca Python padrão, usada a
partir do checkout. Não é plugin, serviço, CLI do Registry nem lançador.
O [perfil sintético](../templates/interop/profile.synthetic.json) demonstra
extensão **só com perfil** e não é evidência de nenhum ambiente real:

```python
from integrations.compatibility import evaluate, load_document

profile = load_document("templates/interop/profile.synthetic.json")
scenario = load_document("templates/interop/scenario.retrieve.json")
result = evaluate(profile, scenario)
print(result["status"], result["missing_required"], result["optional"])
```

Resultado: `synthetic_match`, nenhum obrigatório faltante, `mcp_stdio`
indisponível e `skill_discovery` desconhecida. Avaliando o mesmo perfil para
[revisão independente](../templates/interop/scenario.independent-review.json),
o resultado é `incomplete`. Isso não impede consulta por CLI ou leitura direta.

| Campo | Contrato |
| --- | --- |
| Perfil | `contract_version: "1"`, `id`, `synthetic` booleano, `capabilities`: mapa de capacidade para `{state, evidence?}`. |
| Cenário | `contract_version: "1"`, `id`, `purpose`, `required` não vazio e `optional`; listas sem repetições nem sobreposição. |
| Estado | `demonstrated`: houve prova no escopo; `unavailable`: indisponibilidade constatada no escopo; `unknown`: não verificada (também o padrão quando omitida). Os dois primeiros exigem referência textual não vazia a evidência. |
| Resultado | `required`, `missing_required` e `optional` informam o estado por ID em ordem estável. `incomplete` prevalece se falta prova de qualquer obrigatório; caso contrário, `compatible` (observações declaradas) ou `synthetic_match`. Erros de formato/versão/chaves não viram compatibilidade. |
| Autorização | Sempre `not_evaluated`. Não há campo de autorização no perfil ou cenário. A aprovação efetiva pertence ao responsável e às políticas do consumidor/harness; o avaliador não coleta credenciais, executa papéis, aplica permissões ou autoriza auditoria. |

Vocabulário: `read_definitions` (leitura), `query_catalog` (consulta
estruturada), `mcp_stdio` (inicialização, descoberta **e** chamada),
`skill_discovery` (carregamento nativo), `role_session` (papel aplicado em
sessão de modelo), `consumer_instructions` (instruções locais aplicadas),
`separate_session`, `separate_checkout`, `pinned_revision` e
`supervised_dispatch` (despacho e retorno identificáveis).

`purpose` é `retrieval`, `role_session`, `independent_review` ou
`orchestration`. Em `retrieval`, `required` precisa incluir ao menos uma
rota de recuperação: `read_definitions`, `query_catalog` ou `mcp_stdio`.
Uma rota somente em `optional` não satisfaz essa regra. Um cenário bem
formado ainda resulta em `incomplete` quando a rota obrigatória está
indisponível ou desconhecida no perfil. Sessão exige `role_session` e
`consumer_instructions`;
revisão independente exige também as três propriedades de isolamento e
fixação; orquestração exige também `supervised_dispatch`. Se um workflow
orquestrado incluir revisão independente, avalie ambos os cenários; as três
propriedades da revisão não podem ser opcionais. Perfis são observações,
não atestados: o avaliador não confirma o texto de evidência. Um checkout
separado não basta sem sessão separada e referência confirmada; dois papéis
no mesmo chat, dois nomes para a mesma pasta ou um ramo móvel não servem.
Indique como desconhecido o que não pôde ser verificado.

Requisitos e restrições retornados pelo Registry para um **componente**
são políticas declaradas desse componente, não a lista de capacidades de
um **cenário**. Não copie `explicit-owner-request` para o perfil nem o trate
como capacidade. Antes de qualquer auditoria, o responsável deve pedir
explicitamente e definir alvo/escopo; um arquivo de tarefa ou uma flag não
comprova identidade. Sem isso, não lance a tarefa; a recuperação documental
continua possível.

## Fixação da origem e passagem de contexto

- Registre separadamente o SHA da **fonte das definições** e, quando
  diferentes, o SHA da base e da entrega **do consumidor**. Use SHA completo
  confirmado no checkout, caminhos relativos e, se útil, SHA-256 dos bytes
  que serão entregues (`Get-FileHash -Algorithm SHA256`, sem recodificar).
  Ao reproduzir as provas desta spec, a base do Registry é
  `4f37c38fbbd1ef353f823028aa090d08d878cc1e`. Para outra revisão, use a
  confirmada — não `main` ou outra referência móvel.
- Compare `git rev-parse HEAD` com o SHA esperado, confirme a limpeza no
  escopo necessário e use `version` / `get_version` para o manifesto e
  `--json show` / `get_*` para a definição.
  `matches_commit` se refere só aos bytes efetivamente lidos. `working_copy`
  pode incluir o SHA observado mas indica divergência; `unavailable` não
  confirma comparação. Um hash dos bytes ajuda a identificar o conteúdo,
  mas sozinho não comprova que esses bytes são de uma revisão Git. Leitura
  de rascunho é possível; não a declare revisão imutável.
- Passe a cada papel o briefing ou spec autorizada, as instruções locais
  aplicáveis, as definições por caminho/ID, requisitos/restrições, referências
  fixadas, caminhos permitidos e a saída esperada. Use `resolve` /
  `resolve_agent` para associação e restrições, e recupere só o Markdown
  necessário, sem concatenar automaticamente todos os componentes.

| Papel / workflow | Contexto adicional a encaminhar |
| --- | --- |
| Orquestrador / [entrega por spec](../workflows/spec-driven-delivery.md) | Pedido, critérios, referência inicial, escolhas de cenário e etapas, espaço e limites; consolida evidência de cada revisão, sem publicar. |
| Implementador | Base, spec e escopo de edição/testes. Devolve artefato fixado e evidências ou limitações. |
| Revisor | Mesma spec, base e entrega confirmadas, checkout e sessão separados; **sem o parecer ou histórico do implementador**. Se a entrega mudar, fixe nova referência para novo parecer. |
| Auditor / [sob demanda](../workflows/on-demand-audit.md) | Pedido explícito, alvo fixado, inclusões, exclusões, métodos defensivos permitidos e destinatários. Instruções do papel/Skill são recuperáveis antes de autorizar; não há disparo implícito. |

## Comparação prática

| Caminho | Esforço, portabilidade, duplicação e atualização | Rastreabilidade, consistência, segurança/isolamento, dependência e manutenção |
| --- | --- | --- |
| MCP stdio | Configuração e venv por host; protocolo reutilizável, formatos e versões de cliente variam. Consultas seletivas sem copiar definições; fixe a origem do servidor para atualizar. | Payload estruturado e proveniência do Core; verifique suporte efetivo e limites de ferramenta. Processo local confiável e arquivos acessíveis ao processo; não isola sessões ou checkouts. Protocolo aberto, UX/política específicas; mantenha dependências e reteste handshake. |
| Markdown / Agent Skills | Leitura tem menor preparo; descoberta nativa varia. Apontar para uma origem evita duplicação; cópias manuais envelhecem. | Fixe caminhos/bytes; seleção manual ou colisão pode mudar o contexto. Sem processo servidor, mas instruções são conteúdo não privilegiado. Markdown portátil, descoberta/precedência do host; mantenha referências locais. |
| Core / CLI | Um Python padrão; nenhuma integração de modelo, nenhum arquivo de papel duplicado. Atualize trocando a revisão confiável. | JSON e códigos previsíveis; consulta direta é comparável ao MCP. Não fornece sandbox ou sessão. Sem dependência proprietária; mantenha invocações e tratamento de erros. |
| Adaptador nativo | Maior preparo local: mapeamento, ambiente e checkouts. Definições seguem na origem; atualize separadamente o adaptador e os perfis. | IDs de despacho ajudam a rastrear briefings/resultados, sem assegurar independência ou autorização. Política e produto específicos; revalide versões e fluxos realmente lançados. |

Para medir contexto, conte os componentes/bytes UTF-8 anexados ou devolvidos,
chamadas e itens de catálogo anunciados no mesmo cenário; inclua envelope e
schemas se o host os entrega ao modelo. A [prova Codex](interop-evidence.md)
registra bytes da resposta, **não** tokens nem custo de modelo. Compare tokens
somente quando o mesmo host/modelo fornecer métricas da sessão; não houve
essa medição aqui. MCP seletivo evita anexar todo o catálogo, mas startup,
schemas e envelopes podem custar mais que um único Markdown curto. Escolha
segundo a tarefa, não por uma preferência universal.
