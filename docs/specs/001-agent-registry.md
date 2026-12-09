# SPEC-001 — Agent Registry

## Objetivo

Implementar um catálogo versionado e legível por máquinas para descoberta dos agentes, skills e workflows existentes no agents_repo.

## Escopo

- Criar manifesto central de componentes.
- Definir schema versionado para o manifesto.
- Implementar validação determinística.
- Documentar inclusão, alteração e remoção de componentes.
- Preservar a estrutura documental e o adaptador Orca.

## Requisitos funcionais

RF-01 — O manifesto deve identificar agentes, skills e workflows por IDs únicos dentro de suas respectivas categorias.

RF-02 — Cada componente deve possuir referência válida à sua definição no repositório.

RF-03 — Deve ser possível declarar associações entre agentes e skills.

RF-04 — Deve ser possível declarar requisitos e restrições de execução sem vincular componentes a harnesses específicos.

RF-05 — O manifesto deve possuir versão de schema.

RF-06 — O validador deve detectar IDs duplicados, referências inexistentes, dependências inválidas e ciclos quando aplicáveis.

RF-07 — O validador deve impedir referências que escapem do diretório autorizado, inclusive por links simbólicos.

RF-08 — A Skill existente deve preservar seus metadados nativos. Evite duplicá-los desnecessariamente no manifesto.

## Requisitos não funcionais

- Validação determinística e independente de LLM.
- Funcionamento offline.
- Dependências mínimas.
- Mensagens de erro acionáveis.
- Compatibilidade com os componentes existentes.

## Não objetivos

- Servidor MCP.
- CLI pública.
- Execução ou orquestração de agentes.
- Banco de dados.
- Infraestrutura remota.
- Alteração das responsabilidades dos agentes.

## Critérios de aceite

- Todos os componentes existentes estão representados no catálogo.
- O manifesto válido é aceito pelo validador.
- Manifestos inválidos são rejeitados com indicação do problema.
- Referências externas e caminhos inseguros são rejeitados.
- A associação entre auditor e Skill de segurança é representada.
- O adaptador Orca permanece funcional.
- Testes automatizados cobrem os principais cenários positivos e negativos.
- A documentação explica como registrar novos componentes.

## Entrega

Manifesto, schema, implementação do validador, testes e documentação.

Justifique o formato escolhido para o manifesto e a linguagem de implementação. Prefira soluções simples e amplamente suportadas.

## Entrega verificada

- Base `3d5e580`; entrega aceita e integrada: [`f1c54b3`](https://github.com/Mattdolne/agents_repo/commit/f1c54b33d7ee3f19690f3903fafbb277f3a4e360).
- `registry.json` e o [schema v1](../../schemas/agent-registry-v1.schema.json) registram quatro papéis, uma Skill e dois workflows. O validador usa Python 3.12+ com biblioteca padrão, mantém os metadados nativos no `SKILL.md` e vincula `security-auditor` a `review-code-security` sem autorizar execução. Consulte o [guia de manutenção](../agent-registry.md).
- Revisão: 14 testes passaram, 2 de symlink foram pulados no Windows, a junção passou e 132 comparações lexicais concordaram entre schema e validador. Orca foi verificado em `-DryRun`; não houve auditoria, lançamento real pelo adaptador ou execução Linux nessa etapa.
