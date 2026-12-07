# Exemplo: entrega orientada por spec

Escolha as etapas com o responsável pelo projeto. A ordem abaixo é um exemplo: as entradas, e não a posição na lista, determinam quando uma etapa pode começar.

| Etapa | Entrada necessária | Saída |
| --- | --- | --- |
| Planejar | Pedido e restrições do projeto | Spec ou plano com base, escopo, critérios e verificações. |
| Implementar | Spec ou briefing aprovado, uma base fixa e espaço de trabalho autorizado | SHA de entrega (ou artefato imutável equivalente) e evidências de teste. |
| Revisar | Spec ou critérios, base e SHA/artefato de entrega acessível ao revisor | Parecer independente vinculado ao alvo. |
| Corrigir, se necessário | Parecer com achados acionáveis e autorização para editar | Novo SHA/artefato. Se uma revisão for exigida, emita novo parecer sobre ele. |
| Consolidar | Resultados das etapas adotadas e verificações exigidas pelo projeto | Decisão pendente ou pacote de entrega com referências, evidências, limitações e próximos passos. |

Já tem uma spec aprovada? Pule o planejamento. Já tem uma mudança pronta? Comece pela revisão, sem repetir o desenvolvimento. Planejamento pode ser a única etapa. Se o projeto exigir revisão para entregar, não substitua o parecer por um relato do implementador.

Para revisão independente, use uma sessão e um checkout separados. Disponibilize a mesma spec e os SHAs de base e entrega; não envie a conclusão do implementador. Em vez de revisar um diretório ainda em edição, aguarde uma revisão fixada. Tarefas sem dependência e sem conflito de escrita podem ocorrer em paralelo.

O auditor não é uma etapa automática. Se o responsável pedir uma [auditoria](on-demand-audit.md), ela pode ocorrer antes da implementação (sobre um desenho existente) ou em paralelo à revisão (sobre um artefato fixo). Se o responsável torná-la condição de entrega, a consolidação aguarda o relatório do alvo correto. Nenhuma etapa concede permissão de publicação.
