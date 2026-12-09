# SPEC-004 — Agents MCP Server

## Objetivo

Disponibilizar as funcionalidades do Agent Registry e do Core por meio do Model Context Protocol, permitindo consumo por diferentes hosts de IA.

## Escopo

Implementar um servidor MCP local utilizando transporte stdio e SDK compatível com os clientes pretendidos.

## Ferramentas mínimas

- list_agents
- get_agent
- resolve_agent
- list_skills
- get_skill
- list_workflows
- get_workflow
- validate_registry
- get_version

Avaliar o uso complementar de Resources e Prompts, considerando a compatibilidade real dos hosts. Não depender exclusivamente de primitivas sem suporte comprovado.

## Requisitos funcionais

RF-01 — Disponibilizar descoberta padronizada das ferramentas.

RF-02 — Definir contratos estruturados de entrada e saída.

RF-03 — Permitir consulta individual e resolução de componentes.

RF-04 — Informar requisitos, associações e origem dos conteúdos recuperados.

RF-05 — Reutilizar o Core sem duplicar lógica de negócio.

RF-06 — Retornar erros compatíveis com o protocolo.

RF-07 — Permitir descoberta resumida e carregamento seletivo de conteúdo para limitar consumo de contexto.

RF-08 — Documentar configuração para clientes MCP locais.

## Requisitos de segurança

- Servidor exclusivamente de leitura.
- Proibir acesso arbitrário ao sistema de arquivos.
- Validar todos os argumentos recebidos.
- Não executar comandos de shell fornecidos pelo cliente.
- Não acessar credenciais, segredos ou serviços externos.
- Não permitir alteração de projetos ou do catálogo.
- Não iniciar auditorias ou agentes.
- Utilizar stderr para diagnóstico e reservar stdout para o protocolo.
- Fixar versões compatíveis das dependências.

## Não objetivos

- Streamable HTTP.
- Hospedagem remota.
- Autenticação OAuth.
- Banco de dados.
- Orquestração de agentes.
- Execução de ferramentas de segurança.
- Gerenciamento de memória persistente.

## Critérios de aceite

- O servidor inicia corretamente via stdio.
- Um cliente MCP consegue descobrir e executar as ferramentas.
- O MCP Inspector ou cliente equivalente valida os contratos.
- Os resultados correspondem aos do Core.
- Entradas inválidas são rejeitadas sem comprometer o servidor.
- Tentativas de acesso fora do catálogo são bloqueadas.
- O servidor não modifica o sistema consumidor.
- A revisão e a origem dos componentes são preservadas.
- Testes automatizados validam a integração MCP.

## Entrega

Servidor MCP, contratos das ferramentas, testes, documentação de configuração e evidências de funcionamento.

Registre a versão do protocolo e do SDK utilizada, bem como eventuais limitações de compatibilidade.

## Entrega verificada

- Base `7edae56`; entrega aceita e integrada: [`4f37c38`](https://github.com/Mattdolne/agents_repo/commit/4f37c38fbbd1ef353f823028aa090d08d878cc1e).
- As nove ferramentas do [servidor stdio](../mcp-server.md) delegam ao Core. O SDK oficial `2.3.0` negociou `2025-11-25` com o cliente de teste. O servidor anuncia `inputSchema` e retorna conteúdo estruturado, sem anunciar `outputSchema`; Resources e Prompts não são necessários.
- Revisão: 56 testes passaram com o extra e 51 sem ele, com 3 de symlink pulados em cada suíte. Cliente SDK real validou as ferramentas e a resposta correlacionada a `tools/call` com `params` inválido. Inspector, outros hosts e outras plataformas não foram testados nessa etapa.
