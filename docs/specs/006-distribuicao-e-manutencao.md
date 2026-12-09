# SPEC-006 — Distribuição e manutenção

## Objetivo

Tornar o agents_repo instalável, versionável, atualizável e sustentável, sem depender de infraestrutura remota.

## Escopo

- Empacotamento do Core, CLI e MCP.
- Distribuição por GitHub.
- Versionamento de releases.
- Automação de qualidade.
- Documentação de instalação e atualização.

## Requisitos funcionais

RF-01 — Permitir instalação local a partir de uma revisão ou release identificável do GitHub.

RF-02 — Disponibilizar comandos de entrada para CLI e MCP.

RF-03 — Garantir que manifesto, schemas e definições sejam incluídos ou localizados corretamente após instalação.

RF-04 — Permitir fixação de versões pelos projetos consumidores.

RF-05 — Documentar atualização e rollback.

RF-06 — Diferenciar versão do pacote, versão do schema e revisão do catálogo.

RF-07 — Documentar política de compatibilidade e alterações incompatíveis.

RF-08 — Manter changelog das mudanças relevantes.

## Integração contínua

Implementar pipeline proporcional ao projeto para:

- Validar manifesto e schemas.
- Executar testes unitários.
- Executar testes de integração da CLI.
- Executar testes de integração MCP.
- Verificar empacotamento.
- Validar instalação em ambiente limpo.
- Verificar dependências conforme política definida.

Evitar gatilhos redundantes, execuções duplicadas e consumo desnecessário de recursos.

## Requisitos de segurança

- Dependências com versões controladas.
- Permissões mínimas nos workflows.
- Ausência de credenciais no código e nos exemplos.
- Nenhuma publicação automática sem política explicitamente autorizada.
- Instalação reproduzível a partir de referências identificáveis.

## Não objetivos

- Publicação obrigatória no PyPI ou npm.
- Infraestrutura cloud.
- Serviço remoto de registry.
- Atualização automática sem consentimento.
- Telemetria.
- Sistema multiusuário.

## Critérios de aceite

- O projeto pode ser instalado em ambiente limpo.
- CLI e MCP funcionam após instalação.
- Uma versão anterior pode ser reinstalada.
- O catálogo correto é identificado após instalação.
- Os testes automatizados são executados pelo CI.
- O README apresenta instalação, configuração, atualização e solução de problemas.
- Nenhum recurso externo pago é necessário para utilização local.

## Entrega

Pacote instalável, configuração de CI, documentação, estratégia de versionamento e procedimento de release.

A publicação efetiva depende de autorização do responsável pelo projeto.

## Entrega verificada

- Base `f3c5f72`; entrega aceita e integrada: [`9a341d6`](https://github.com/Mattdolne/agents_repo/commit/9a341d6335e6b547341d69251cc5c53ff8ee5c36).
- [Distribuição](../distribution.md): pacote `agent-registry-cli` `0.2.0`, comandos `agents` e `agents-mcp` (extra opcional), catálogo confiável separado por `--root`, schema `"1"` e proveniência de catálogo distinta da versão do pacote. Instalação offline em venv limpo e rollback para `0.1.0` reproduzidos. Política de compatibilidade, changelog e procedimento de release manual documentados.
- Revisão local: 63 testes passaram sem o extra e 68 com ele; 3 de symlink pulados em cada suíte. Os 5 testes MCP passaram sem pulos na seleção explícita. O [CI remoto Windows](https://github.com/Mattdolne/agents_repo/actions/runs/48405565026) passou para o SHA entregue. Linux/macOS não foram demonstrados.
- Ressalva: `git diff --check` sem refs no CI confere alterações locais, não as diferenças entre commits do evento. Não houve tag ou GitHub Release; a decisão de licença para redistribuição segue separada.
