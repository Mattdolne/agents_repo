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

## O que veio do OnCampus

O `AGENTS.md` do OnCampus concentra prioridades, restrições e verificações proporcionais ao risco. O comando local do OpenCode `/executar-spec` (`~/.config/opencode/commands/executar-spec.md`) recebe uma spec aprovada e chama `~/dev-workflows/Invoke-Spec.ps1`. O script monta os prompts com as instruções de cada etapa, a spec e as referências Git e os envia pela entrada padrão do `codex exec`. Desenvolvimento e revisão ocorrem em sessões e checkouts separados; o revisor recebe a entrega fixada por SHA, sem o parecer do implementador. Um observador devolve o resultado ao OpenCode.

Esse fluxo observado não usa o despacho nativo do Orca. O adaptador deste repositório preserva a separação de papéis e a passagem explícita de contexto, mas usa os comandos nativos do Orca em vez de depender dos scripts ou dos caminhos pessoais do OnCampus.
