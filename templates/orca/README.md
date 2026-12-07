# Adaptador local para Orca

O formato nativo verificado no **Orca 1.4.295** é a seleção por flags: `orca agent launch --agent … [--model …] --prompt …` para o coordenador e `orca orchestration worker-start --agent … [--model …] --spec-file …` para o despacho supervisionado. `roles.json` é lido **pelo adaptador PowerShell**, não pelo Orca. Não instale esse JSON em `~/.orca` nem espere que `agents/*.md` registre IDs de harness.

## Descoberta e instruções

- `orca agent installed --environment local --json` lista IDs de harness detectados no host. Nesta instalação, confirmou `opencode`, `opencode2` (padrão) e `codex`, entre outros. `orca agent models --agent <id> --worktree <seletor> --environment local --json` lista modelos disponíveis naquele contexto. Descubra novamente no host de destino.
- `orca skills installed --environment local --json` mostrou `orchestration` como skill instalada. Ela ensina o protocolo, não registra os quatro papéis. Use `orca skills get orchestration` para obter as instruções da sua versão. Se o Orca fornecer `ORCA_CLI_COMMAND`, use esse executável nas chamadas manuais também.
- O projeto fornece instruções persistentes via `AGENTS.md` ([OpenCode](https://opencode.ai/docs/instructions), [Codex](https://developers.openai.com/codex/agent-configuration/agents-md)). O adaptador anexa o texto do papel selecionado ao prompt inicial ou à spec do worker; não depende de descoberta implícita de arquivos em `agents/`. O Orca entrega ao worker o briefing e o cabeçalho de despacho, com o protocolo para pedir ajuda e devolver o resultado ao coordenador.

## Instalação em outro projeto

1. Tenha Orca ativo, PowerShell 7.3+ e os harnesses instalados e autenticados no host. Abra o projeto no Orca e mescle o [modelo de AGENTS.md](../AGENTS.md) no arquivo da raiz, sem sobrescrever instruções existentes.
2. Copie o conteúdo versionado deste repositório (sem `.git`) para `.agent-workflows/` na raiz do projeto, mantendo os caminhos relativos. No `AGENTS.md` do projeto, aponte para `.agent-workflows/templates/orca/README.md`. Selecione as etapas conforme o pedido, não conforme a ordem dos arquivos.
3. Copie `roles.example.json` para `roles.json` ao lado de `Start-Role.ps1`, ou passe `-ConfigPath <arquivo>` em cada chamada. Para **cada papel**, `agent` é o ID do harness para `--agent`; `model` é o ID listado pelo catálogo do harness para `--model`. Com `null`, a flag é omitida e vale o padrão da sessão/harness. O exemplo usa OpenCode 2 para orquestrar e Codex para os demais, mas ambos podem ser escolhidos por papel, sem editar `agents/`.
4. Para seleção explícita de modelo em OpenCode, use um workspace existente no host da CLI e um ID disponível no catálogo. O adaptador não cria worktrees e não passa `--effort`. Se houver erro de seleção, confira o catálogo; não substitua silenciosamente pelo modelo padrão.

## Uso

Na raiz do projeto, descubra seletores com `orca worktree list --environment local --json`. Use um seletor exato, como `path:<caminho>`, ou `current` se o Orca reconhecer o workspace do chamador. Confira as referências em cada checkout; selecionar um worktree não altera seu Git HEAD nem transfere commits.

```powershell
$start = './.agent-workflows/templates/orca/Start-Role.ps1'
& $start -Role orchestrator -Worktree 'path:C:/projetos/app' -DryRun
& $start -Role orchestrator -Worktree 'path:C:/projetos/app'
```

Passe o pedido na sessão do orquestrador. **A partir dessa sessão**, despache apenas as etapas autorizadas, usando um briefing por tarefa. Se não houver Run vinculada, o primeiro `worker-start --spec-file` pode criá-la e vinculá-la; guarde os IDs da resposta. Exemplos com worktrees existentes e briefings já preparados:

```powershell
$start = './.agent-workflows/templates/orca/Start-Role.ps1'
& $start -Role implementer -Worktree 'path:C:/projetos/app-dev' -BriefFile './brief-dev.md'
# Só quando o SHA/artefato estiver disponível no checkout independente:
& $start -Role reviewer -Worktree 'path:C:/projetos/app-review' -BriefFile './brief-review.md'
# Só quando o responsável pedir expressamente e delimitar a auditoria:
& $start -Role security-auditor -Worktree 'path:C:/projetos/app-audit' -BriefFile './brief-audit.md' -AuditRequested
```

No briefing do implementador, inclua spec ou critérios, base, caminhos autorizados e saída esperada. No do revisor, inclua spec, base e entrega fixada, sem o parecer do implementador. No do auditor, registre quem solicitou, alvo, escopo, exclusões e verificações permitidas. `-AuditRequested` é uma confirmação do operador, **não** autenticação ou autorização concedida pelo script; não configure um disparo automático.

Siga o guia da versão para receber resultados e tratar falhas. Um despacho aceito não significa tarefa concluída, e o script não reenvia em caso de falha. Os arquivos de despacho são retidos na pasta temporária local para diagnóstico e recuperação; trate-os como dados do projeto, não inclua segredos e remova-os conforme sua política após concluir a execução. `-DryRun` verifica a configuração e mostra as flags sem lançar sessões nem gravar briefings. O adaptador não impõe sandbox ou permissões de arquivo: configure as restrições do harness/ambiente antes de executar e reserve revisão e auditoria a espaços adequadamente isolados.
