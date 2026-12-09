# SPEC-002 — Core e Resolver

## Objetivo

Implementar um núcleo independente de interfaces para descoberta, carregamento, resolução e validação dos componentes do Agent Registry.

## Escopo

Criar uma biblioteca que possa ser consumida futuramente por CLI, MCP e adaptadores específicos de harness.

## Requisitos funcionais

RF-01 — Listar agentes, skills e workflows registrados.

RF-02 — Recuperar componentes por categoria e ID.

RF-03 — Resolver um agente juntamente com suas skills associadas, requisitos e referências.

RF-04 — Resolver dependências declaradas de maneira determinística.

RF-05 — Retornar resultados estruturados, serializáveis e documentados.

RF-06 — Identificar a revisão Git correspondente aos componentes carregados, quando disponível.

RF-07 — Diferenciar uma revisão imutável de um checkout com alterações locais.

RF-08 — Retornar erros explícitos para componentes inexistentes, inválidos ou incompatíveis.

RF-09 — Permitir carregamento individual de skills para evitar inclusão desnecessária de conteúdo no contexto dos agentes.

RF-10 — Preservar as instruções originais sem reescrita, interpretação semântica ou transformação por LLM.

## Requisitos não funcionais

- Independência de harness, modelo e fornecedor.
- Operação somente de leitura sobre as definições.
- Separação entre lógica de resolução e interfaces externas.
- Proteção contra acesso a arquivos externos ao catálogo.
- Tratamento seguro de erros e limites proporcionais de leitura.
- Ausência de chamadas de rede durante a resolução local.

## Não objetivos

- Execução de agentes.
- Gerenciamento de sessões.
- Seleção automática de modelos.
- Validação semântica de código ou especificações.
- Servidor HTTP.
- Servidor MCP.

## Critérios de aceite

- Todos os componentes podem ser descobertos programaticamente.
- Um agente pode ser resolvido com suas associações.
- Resultados equivalentes são produzidos para entradas e revisões equivalentes.
- Componentes inválidos ou ausentes geram erros previsíveis.
- A origem e a revisão dos conteúdos são identificáveis.
- Alterações locais não são apresentadas incorretamente como conteúdo imutável.
- Testes unitários e de integração validam o contrato do núcleo.

## Entrega

Biblioteca reutilizável, contratos de entrada e saída, testes e documentação de consumo programático.

## Entrega verificada

- Base `f1c54b3`; entrega aceita e integrada: [`271e8d1`](https://github.com/Mattdolne/agents_repo/commit/271e8d130e994105831d908c03d5240991715a31).
- A [API Python](../core-and-resolver.md) lista, localiza e resolve por categoria/ID. Preserva o Markdown sob demanda, separa associação de Skill de dependência e ordena dependências de modo estável. Compara bytes de insumos lidos com blobs de um mesmo commit e distingue `matches_commit`, `working_copy` e `unavailable`.
- Revisão: 37 testes passaram e 3 de symlink foram pulados no Windows. Casos de origem Git remota foram simulados. Linux, clone parcial real e origens indiretas não foram demonstrados; raiz e filesystem locais, confiáveis e estáveis são premissas documentadas, não garantias de atomicidade.
