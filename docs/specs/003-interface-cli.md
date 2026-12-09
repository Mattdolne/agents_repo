# SPEC-003 — Interface CLI

## Objetivo

Disponibilizar uma interface de linha de comando para consumir as funcionalidades do Core e Resolver.

## Escopo

Implementar uma CLI local, independente de agentes e serviços externos.

## Comandos mínimos

- agents list
- agents show
- agents resolve
- agents validate
- agents version

A sintaxe definitiva deve ser consistente, documentada e evitar conflitos desnecessários com ferramentas existentes.

## Requisitos funcionais

RF-01 — Listar componentes por categoria.

RF-02 — Consultar definições individuais.

RF-03 — Resolver agentes e suas associações.

RF-04 — Validar manifesto, schema e referências.

RF-05 — Informar versão do software e revisão do catálogo.

RF-06 — Disponibilizar saída legível por humanos e opção de saída JSON.

RF-07 — Utilizar códigos de saída apropriados para sucesso e falha.

RF-08 — Disponibilizar ajuda integrada.

## Requisitos não funcionais

- Reutilizar exclusivamente o núcleo existente para resolução e validação.
- Não duplicar regras de negócio.
- Funcionar offline.
- Não executar agentes ou comandos arbitrários.
- Não modificar arquivos do projeto consumidor.
- Separar resultados estruturados de mensagens de diagnóstico.

## Critérios de aceite

- Todos os comandos documentados funcionam.
- A saída JSON é válida e consumível por outros programas.
- Erros produzem códigos de saída diferentes de zero.
- A CLI pode ser utilizada em scripts e pipelines.
- Os resultados são equivalentes aos retornados diretamente pelo núcleo.
- Testes de integração cobrem execução válida, parâmetros inválidos e falhas de resolução.

## Entrega

CLI funcional, testes, exemplos de utilização e instruções de instalação local.

## Entrega verificada

- Base `271e8d1`; entrega aceita e integrada: [`7edae56`](https://github.com/Mattdolne/agents_repo/commit/7edae5614a944d9c5fc5a0dfe3b09b5bec6e775d).
- A [CLI](../cli.md) oferece os cinco comandos, saída humana e JSON, ajuda e códigos 0/1/2. `validate` aplica o contrato v1 e confere referências pelo Core, sem ler Markdown nem consultar Git; não é um meta-validador de documentos JSON Schema independentes.
- Revisão: 51 testes passaram e 3 de symlink foram pulados no Windows; instalação offline reproduzida. POSIX não testado. Ressalva histórica não bloqueante: o [guia v1](../agent-registry.md) ainda dizia que não havia CLI pública.
