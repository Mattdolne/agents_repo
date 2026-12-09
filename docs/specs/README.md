# Roadmap de interoperabilidade

Evoluir o repositório para uma ferramenta modular de engenharia de software assistida por IA sem atrelar as instruções a um modelo, fornecedor ou harness. Os arquivos em `agents/` continuam sendo a fonte de verdade das instruções; os exemplos em `workflows/` continuam orientando a escolha das etapas, não impondo um pipeline.

Cada documento separa o pedido aprovado na época da **entrega verificada**. Os SHAs identificam o parecer ou a integração, não um release.

| Spec | Entrega | Depende de | Estado |
| --- | --- | --- | --- |
| [SPEC-001](001-agent-registry.md) | Catálogo de agentes, Skills e workflows; schema e validação | — | Integrada · `f1c54b3` |
| [SPEC-002](002-core-e-resolver.md) | Core, resolução, leitura seletiva e proveniência Git | 001 | Integrada · `271e8d1` |
| [SPEC-003](003-interface-cli.md) | Cinco comandos de consulta e validação local | 002 | Integrada · `7edae56` |
| [SPEC-004](004-agents-mcp-server.md) | Nove ferramentas MCP locais via stdio | 002 | Integrada · `4f37c38` |
| [SPEC-005](005-interoperabilidade-entre-harnesses.md) | Contrato de capacidades, integração e evidências em hosts reais | 001–004 | Integrada · `f3c5f72` |
| [SPEC-006](006-distribuicao-e-manutencao.md) | Instalação, rollback, CI Windows e procedimento de release | 001–005 | Integrada · `9a341d6` |
| [SPEC-007](007-consolidacao-tecnica-e-adocao-real.md) | Portabilidade, interoperabilidade e adoção real | 001–006 | Planejamento registrado; implementação não iniciada; [retomada no CachyOS pendente](007-consolidacao-tecnica-e-adocao-real.md#instrução-de-retomada-no-computador-do-responsável) |

Dependências indicam entregas necessárias, não despachos automáticos. O aceite de uma entrega não inicia a próxima spec.

## Restrições comuns

- Preserve responsabilidades, limites e métodos dos papéis existentes. Não transforme a consulta a um papel em autorização para executá-lo.
- Separe o Core das interfaces. Não duplique instruções Markdown ou regras de resolução na CLI, no MCP ou nas integrações. Não adicione serviços externos, bancos de dados ou infraestrutura remota.
- Preserve o adaptador Orca e a seleção local de harness e modelo. Não faça de nenhum deles um requisito do Core.
- Revisão independente exige sessão e checkout separados e base e entrega fixadas por SHA, sem o parecer do implementador. Um novo SHA exige novo parecer quando a revisão fizer parte do aceite.
- Auditoria defensiva só a pedido explícito do responsável, com alvo e escopo definidos. Nada na ferramenta autoriza push, publicação ou deploy.

## A cada entrega

Antes de despachar, compare a spec com o checkout atual, fixe a base, confira as dependências e os caminhos permitidos e resolva divergências que mudem o aceite. Combine quais etapas são necessárias e quais testes cobrem o risco. Exemplos e decisões ainda abertas não são autorização para ampliar o escopo.

Na consolidação, informe base e referência exata da entrega, evidências por critério, comandos e resultados, verificações não realizadas, limitações e a decisão de aceite pendente. Use [entrega orientada por spec](../../workflows/spec-driven-delivery.md) e, somente quando solicitado, [auditoria sob demanda](../../workflows/on-demand-audit.md).
