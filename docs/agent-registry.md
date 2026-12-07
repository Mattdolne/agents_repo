# Registro de agentes — versão 1

[`registry.json`](../registry.json) é um índice local, não configurador de
harness. Os arquivos Markdown continuam sendo a fonte de verdade para as
instruções, os requisitos completos e os metadados nativos da Skill. O registro
não repete o `name` ou a `description` do frontmatter nem inicia sessões,
executa instruções ou comprova autorização.

## Contrato

O [JSON Schema v1](../schemas/agent-registry-v1.schema.json), Draft 2020-12,
define a estrutura. `schema_version` é a string `"1"`; versões desconhecidas
são rejeitadas. As três categorias são arrays obrigatórios, mesmo quando
vazios. Cada entrada tem `id` único na sua categoria e `definition` relativo à
raiz, com `/` como separador:

| Categoria | Definição autorizada |
| --- | --- |
| `roles` | `agents/<arquivo>.md` |
| `skills` | `skills/<diretório>/SKILL.md` |
| `workflows` | `workflows/<arquivo>.md` |

IDs usam grupos de letras ASCII minúsculas ou dígitos separados por hífens.
Os nomes variáveis nos caminhos começam com letra ASCII minúscula ou dígito e
podem conter também `_` e `-`; nomes de dispositivos reservados no Windows
não são aceitos em nenhuma plataforma. O arquivo deve existir, ser regular
e ter o formato de caminho da categoria; não há interpretação do Markdown.

- `skills`: lista opcional em papéis, com IDs da categoria `skills`. Registra
  uma associação, como `security-auditor` → `review-code-security`, não chama a
  Skill. As associações só vão de papéis para Skills e não formam ciclos.
- `depends_on`: lista opcional de IDs **da mesma categoria** da entrada.
  Define dependência declarativa entre entradas, não ordem de etapas dentro
  de um workflow. IDs ausentes, autorreferências e outros ciclos são erros.
  Não há dependências incondicionais entre as entradas atuais.
- `requirements` e `restrictions`: listas opcionais de etiquetas declarativas.
  No catálogo atual, `explicit-owner-request` exige pedido explícito do
  responsável, `identified-target` exige um alvo identificável e
  `defined-scope` exige escopo definido. `read-only-target`,
  `no-intrusive-tests` e `no-external-access` indicam, respectivamente, alvo
  somente para leitura, proibição de testes intrusivos e proibição de acesso
  externo. As etiquetas não implementam permissões nem substituem os
  limites do Markdown: revisão comum não é pedido de auditoria.

As listas opcionais podem ser omitidas ou vazias e não aceitam valores
repetidos. Campos desconhecidos são rejeitados. O validador também rejeita
chaves JSON repetidas, verifica IDs e relações e impede caminhos absolutos,
remotos ou fora da categoria, tanto lexicalmente quanto após confirmação
canônica. Para não seguir redirecionamentos, rejeita links simbólicos e
pontos de nova análise (incluindo junções) mesmo quando internos, no
arquivo e em qualquer componente sob a raiz, incluindo o próprio diretório
da categoria e o caminho de `registry.json`.

A raiz local fornecida ao validador é confiável. Use um checkout estável:
as verificações de caminho e a leitura não são atômicas e não protegem
contra alterações concorrentes no filesystem.

## Manutenção e testes

1. Ao incluir um componente, adicione o Markdown no diretório autorizado e
   cadastre o caminho e um ID estável. Use os campos opcionais só quando a
   relação ou a política constar das definições.
2. Ao alterar caminho, ID ou política, sincronize a entrada e atualize
   referências ao ID. Ao remover um componente, retire a entrada e resolva
   todas as referências antes de validar. Não mude o Markdown para acomodar
   uma duplicação de metadados no catálogo.
3. Rode na raiz, sem rede ou instalações adicionais:

   ```sh
   python -B -m unittest discover -s tests -v
   ```

   Os testes conferem o catálogo real e isolam casos negativos em diretórios
   temporários. Casos de links ou junções podem ser pulados se a plataforma
   ou as permissões não permitirem criá-los.

JSON é interoperável e pode ser lido sem ferramentas adicionais; JSON Schema
documenta tipos e campos para consumidores. O validador específico para v1
usa **Python 3.12 ou mais recente**, versão mínima suportada e testada com as
APIs de caminhos e de grafos da biblioteca padrão. Não há dependências de
terceiros, motor genérico de schema ou necessidade de baixar o meta-schema.
Ao alterar o contrato, mantenha schema, validador e testes alinhados e
introduza uma nova versão para mudanças incompatíveis.

O ponto interno `agent_registry.validator.validate(root)` recebe a raiz do
repositório, retorna `None` em caso de sucesso ou lança `RegistryError` com
o primeiro problema identificado. Para consumir o registro via biblioteca,
veja [Core e resolvedor](core-and-resolver.md). Não há CLI pública nem
integração com o adaptador Orca.
