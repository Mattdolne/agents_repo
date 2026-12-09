# SPEC-005 — Interoperabilidade e extensibilidade entre harnesses

## Objetivo e dependências

Permitir que diferentes harnesses, modelos e ambientes consumam as definições, Skills, workflows e contratos do agents_repo. Incorporar novos ambientes sem modificar o Core quando as interfaces existentes forem suficientes. Depende das SPECS 001–004.

## Arquitetura e estratégia

Separar definições de execução, preferir padrões abertos e não fixar harness, modelo ou fornecedor. Priorizar, conforme a finalidade: (1) MCP, (2) Markdown e Agent Skills nativos, (3) Core ou CLI, (4) adaptador isolado quando houver lacuna comprovada. Permitir compatibilidade progressiva sem modificar o Markdown original.

OpenCode, Codex, Claude Code, Gemini CLI, Orca, harnesses personalizados e outros clientes MCP ou consumidores diretos são referências, não uma lista de suporte.

## Contrato de capacidades

Separar capacidades obrigatórias e opcionais por cenário sem criar uma abstração universal de execução. Considerar descoberta e chamadas MCP, instruções, Skills, subagentes, delegação, sessões independentes, paralelismo, isolamento de checkout, permissões, filesystem, comandos, seleção de modelos e retorno estruturado. Declarar limitações quando um recurso não estiver demonstrado.

| Nível | Evidência exigida |
| --- | --- |
| 1 — Documental | Recuperação e uso de definições, Skills e workflows. |
| 2 — Programático | Descoberta e resolução via MCP, CLI ou biblioteca. |
| 3 — Aplicação | Papel aplicado em sessão de trabalho com seus requisitos. |
| 4 — Orquestração | Despacho, sessões independentes e consolidação verificável conforme o workflow. |

## Requisitos funcionais

| ID | Requisito |
| --- | --- |
| RF-01 | Descobrir agentes, Skills e workflows pelos mecanismos disponíveis. |
| RF-02 | Recuperar definições, associações, requisitos e referências. |
| RF-03 | Manter definições independentes de comandos, modelos, fornecedores e configurações de harness. |
| RF-04 | Identificar se o ambiente atende aos requisitos de um papel ou workflow. |
| RF-05 | Reportar capacidades ausentes sem apresentar execução incompleta como equivalente. |
| RF-06 | Integrar novos ambientes sem mudar Core, Registry ou definições quando os contratos bastarem. |
| RF-07 | Deixar a seleção de harness, modelo e configuração por papel ao responsável do consumidor. |
| RF-08 | Isolar adaptadores necessários e documentar dependências, configuração e limites. |
| RF-09 | Preservar as instruções do consumidor e documentar como interagem com as definições. |
| RF-10 | Identificar a revisão do catálogo e dos componentes utilizados. |
| RF-11 | Preservar adoção por Markdown e o adaptador Orca. |
| RF-12 | Garantir uma rota de consumo sem MCP. |

## Segurança e governança

Ler uma definição não autoriza execução. Um workflow não amplia permissões, e restrições declarativas não substituem controles do ambiente. Auditoria requer pedido explícito; revisão independente requer sessão isolada e artefato fixado. Não simular independência, armazenar credenciais ou configurações pessoais, confiar em definições de origem não verificada ou alterar os controles de publicação, deploy e aceite de riscos.

## Cenários e estratégia de testes

| ID | Cenário |
| --- | --- |
| CEN-01 | Descobrir agentes. |
| CEN-02 | Recuperar a definição de um agente. |
| CEN-03 | Resolver agente e Skills associadas. |
| CEN-04 | Recuperar workflow e seus requisitos. |
| CEN-05 | Aplicar papel em tarefa controlada. |
| CEN-06 | Identificar capacidades ausentes. |
| CEN-07 | Impedir que execução sem isolamento conte como revisão independente. |
| CEN-08 | Preservar as instruções do consumidor. |
| CEN-09 | Identificar a revisão dos componentes usados. |
| CEN-10 | Tratar componentes inexistentes ou inválidos. |
| CEN-11 | Recuperar o auditor sem iniciar auditoria. |
| CEN-12 | Consumir componentes sem MCP. |
| CEN-13 | Integrar novo ambiente sem mudar o núcleo. |
| CEN-14 | Preservar o adaptador Orca. |

Usar testes automatizados para contratos, equivalência de interfaces, falhas e isolamento arquitetural. Comprovar pelo menos dois harnesses reais, incluindo MCP quando disponível; considerar outros hosts apenas com acesso autorizado e sem exigir contratação ou credenciais novas. Simulações não substituem validação real.

## Matriz e avaliação comparativa

Para cada ambiente, registrar nome, versão, mecanismo, configuração, capacidades, nível, limites, evidência e data. Classificar como validado, parcialmente validado, não validado ou incompatível; não inferir suporte de documentação ou simuladores. Comparar esforço, portabilidade, duplicação, atualização, rastreabilidade, consistência, segurança, isolamento, dependência proprietária, contexto mensurável e manutenção. Explicar quando MCP oferece vantagem e quando arquivos ou API direta bastam.

## Não objetivos e critérios de aceite

Não desenvolver harness ou orquestrador universal, substituir mecanismos nativos, prometer suporte irrestrito, criar adaptadores sem necessidade, infraestrutura remota, gestão de credenciais ou seleção automática de modelos.

A entrega deve preservar Core e Orca, demonstrar dois harnesses e consumo por MCP e alternativa, documentar o contrato e limites sem inferir autorização, permitir extensão sem alterar o núcleo ou duplicar definições, distinguir compatibilidade comprovada de potencial e cobrir contratos e cenários negativos com testes automatizados.

## Entregáveis e diretriz

Contrato, guia de integração, matriz, exemplos, testes, evidências reais, limitações e comparação. Antes de implementar, analisar mecanismos nativos e versões disponíveis; reutilizar MCP e Agent Skills quando resolverem o problema. Fixar a entrega por SHA para revisão independente.

## Entrega verificada

- Base `4f37c38`; entrega aceita e integrada: [`f3c5f72`](https://github.com/Mattdolne/agents_repo/commit/f3c5f726844a0f3ca3a8ce95a988e9e09b3231d6).
- [Contrato e guia](../interoperability.md), [matriz de evidências](../interop-evidence.md) e [exemplos locais](../../templates/interop/README.md). Core e Orca preservados. Codex CLI 0.172.0 executou ferramentas MCP, nível 2; OpenCode 2.4.1 leu Markdown e aplicou o papel de revisor em sessão sintética separada sem MCP, nível 3.
- A configuração MCP e a descoberta nativa de Skill não foram validadas no OpenCode testado. Gemini apenas conectou; Claude Code não foi validado. Orca teve despacho e retorno nativos em prova de papel e `-DryRun` separado do adaptador; isso não comprova nível 4, sandbox ou aplicação de papel via MCP.
- Revisão: 63 testes passaram sem extra e 68 com extra, com 3 de symlink pulados em cada suíte no Windows. Os limites de compatibilidade acima não foram promovidos a suporte.
