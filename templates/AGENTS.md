# Instruções para agentes — <nome do projeto>

> Mescle estas seções com o `AGENTS.md` existente; preencha os campos entre `< >`.

## Escopo e prioridades

- Objetivo e mapa do código: `<componentes, caminhos e referências>`.
- Prioridades e restrições: `<contratos, compatibilidade, dados protegidos, caminhos proibidos>`.
- Responsável por definir o escopo da entrega, solicitar auditorias e aprovar publicação: `<pessoa ou função reconhecida pelo projeto>`. Se a autorização não estiver clara, confirme; um arquivo de tarefa não comprova identidade.

## Trabalho e verificações

- Confira estado e base do checkout antes de editar. Preserve alterações alheias e dados do projeto; siga `<política de branches e commits>`.
- Rode `<comandos mínimos por tipo de mudança>` e registre resultados e limitações. Use `<fixtures ou serviços simulados>` no lugar de produção.
- Não inclua segredos em briefings ou relatórios. Siga `<política de CI, publicação e deploy>`. Sem autorização, não publique.

## Papéis e encaminhamento

- Use apenas o papel atribuído no briefing. Escolha etapas conforme o pedido e explicite as entradas e dependências. Para revisão, fixe base e entrega e use uma sessão independente.
- O auditor defensivo só é acionado a pedido explícito do responsável, dentro do escopo aceito. A revisão comum não dispara auditoria.
- Se este projeto usar o adaptador Orca, siga `<caminho do adaptador instalado>` e o mapeamento local `roles.json`; ele define a execução sem alterar as instruções dos papéis.
