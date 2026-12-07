# Exemplo: auditoria de segurança sob demanda

Use este fluxo somente se o responsável pelo projeto pedir expressamente uma auditoria. Não é agendado nem implícito na revisão comum.

| Etapa | Depende de | Saída |
| --- | --- | --- |
| Delimitar | Solicitação do responsável | Alvo e referência, componentes incluídos/excluídos, métodos defensivos permitidos e destinatários do relatório. |
| Auditar | Solicitação com escopo definido e artefato acessível | Relatório de leitura defensiva, sem alterar o alvo. |
| Decidir | Relatório | Responsável decide se corrige, adia ou aceita o risco; não há correção ou publicação automática. |
| Verificar correções (opcional) | Novo pedido explícito, relatório anterior e nova referência com a correção | Parecer de verificação limitado ao novo alvo. |

Se o pedido já trouxer todo o escopo, encaminhe-o sem repetir a definição. Se o alvo for um desenho ou uma versão que já existe, não há dependência de implementação ou de revisão. Se for uma entrega ainda em produção pelo implementador, aguarde o SHA ou outro artefato fixo. Sem alvo ou autorização claros, pare e peça esclarecimento.

Exemplo de pedido: “Solicito auditoria defensiva do controle de acesso em `<SHA>`, restrita a `<diretórios>`. Consulte código e testes locais com dados sintéticos; não acesse serviços externos, não altere arquivos e envie o relatório apenas à equipe responsável.”
