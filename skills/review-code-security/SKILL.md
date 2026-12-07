---
name: review-code-security
description: "Audite código e configuração de forma defensiva quando o responsável solicitar explicitamente uma avaliação de segurança sob demanda. Rastreie controles no código, sustente achados com evidências e proponha critérios de correção verificáveis."
---

# Auditoria defensiva de código

## Fixe o alvo e o escopo

- Confirme a solicitação, o alvo, o SHA ou artefato imutável, os componentes incluídos, as exclusões e as verificações permitidas. Se faltar algo que impeça delimitar o trabalho, registre o impedimento e solicite apenas a informação necessária.
- Leia o `AGENTS.md` aplicável e as instruções do papel de auditor. Use a documentação para localizar os pontos de entrada e confirme o caminho executado no código e na configuração da referência auditada.
- Mantenha o alvo em modo somente leitura e use o ambiente isolado autorizado para verificações locais. Limite-se à análise estática, às evidências existentes e a testes defensivos com dados sintéticos e dependências simuladas. Não crie exploits, reproduções de falhas ou testes intrusivos. Não acesse produção, serviços externos ou valores de segredos.

## Rastreie os controles

1. Para cada operação relevante, identifique o ponto de entrada, a identidade resolvida pelo servidor, a decisão de autorização, o recurso alvo e o efeito da operação. Confira se o controle se aplica aos caminhos alternativos e de erro.
2. Em operações com contas, unidades ou organizações, verifique se a decisão de autorização vincula a identidade ao recurso efetivamente lido, gravado ou excluído. Registre onde esse vínculo é estabelecido e quais testes existentes verificam a separação.
3. Priorize os controles pertinentes ao escopo. Considere sessão e expiração, processamento de entradas, exposição de dados, dependências, configuração de publicação e comportamento quando uma dependência falha. Confirme as premissas sobre runtime e configuração com evidência disponível.
4. Antes de registrar um achado, verifique se há um controle em outra camada. Diferencie ausência de cobertura de teste, desvio demonstrado pelo código e comportamento que depende de configuração externa. Registre o que falta verificar quando a evidência for insuficiente.

## Entregue o parecer

- Abra com a referência auditada, o escopo e os achados de maior impacto. Para cada achado, informe gravidade, confiança, `arquivo:linha`, comportamento observado, precondições relevantes, impacto, correção sugerida e critério de aceite defensivo verificável.
- Identifique a fonte da evidência de cada achado como código, teste local autorizado ou validação pendente em ambiente. Registre comandos executados, resultados, áreas examinadas e lacunas. Use apenas evidências sem segredos e sem dados pessoais.
- Se houver um relatório anterior, indique o que foi resolvido, persiste ou reapareceu no alvo atual. Se não houver achados, limite a conclusão ao escopo examinado. Encaminhe o parecer ao solicitante autorizado. Deixe correções, publicação e aceitação de riscos para decisão posterior do responsável.
