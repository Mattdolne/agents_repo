# CLI local do Agent Registry

Python 3.12 ou posterior, somente biblioteca padrão em execução. A CLI
consulta o [Core](core-and-resolver.md) e não executa papéis, Skills ou
workflows, não instala configurações no projeto consumidor e não usa
serviços externos. Use um catálogo local confiável.

## Sem instalação

No diretório do checkout:

```console
python -B -m agent_registry --help
python -B -m agent_registry list
python -B -m agent_registry list skills
python -B -m agent_registry show skills review-code-security
python -B -m agent_registry show roles reviewer > definicao.md
python -B -m agent_registry --json resolve security-auditor
python -B -m agent_registry validate
python -B -m agent_registry version
python -B -m agent_registry show --help
```

Fora dele, disponibilize o checkout confiável em `PYTHONPATH` e indique a
raiz desejada. Exemplo em shell POSIX, para uma única invocação:

```sh
PYTHONPATH="/caminho/checkout confiável" python -B -m agent_registry \
  --root "/caminho/checkout confiável" --json list roles
```

Em PowerShell, o equivalente é definir
`$env:PYTHONPATH = 'C:\caminho\checkout confiável'` na sessão e executar
`python -B -m agent_registry --root 'C:\caminho\checkout confiável' --json list roles`.
Use redirecionamento que preserve bytes (por exemplo, POSIX, `cmd.exe` ou
PowerShell 7.4+); versões antigas do PowerShell podem recodificar a saída.

## Comando instalado `agents`

Siga o [guia de instalação](distribution.md) para construir a wheel a partir
de um SHA fixado e instalá-la em um venv **fora do catálogo**. Depois, de
qualquer pasta, use o caminho explícito do launcher para evitar conflito
com outro `agents` no `PATH`. Exemplo Windows:

```powershell
& 'C:\caminho\venv\Scripts\agents.exe' --root 'C:\caminho\checkout confiável' list
```

No POSIX, use `/caminho/venv/bin/agents`. A wheel não inclui o catálogo e
não altera como a raiz é escolhida.

## Sintaxe e saídas

```text
agents [--root PATH] [--json] list [CATEGORY]
agents [--root PATH] [--json] show CATEGORY ID
agents [--root PATH] [--json] resolve ROLE_ID
agents [--root PATH] [--json] validate
agents [--root PATH] [--json] version
```

As opções globais vêm **antes** do comando; `--help` pode ser global
(`agents --help`) ou de um comando (`agents resolve --help`) e dispensa
catálogo. `--root` é o diretório atual quando omitido; um caminho relativo
parte do diretório atual. Não há busca em diretórios pais.

- `list`: lista `roles`, `skills` e `workflows`, ou só a categoria indicada.
- `show`: em modo humano, emite somente o Markdown UTF-8 original da
  definição, preservando BOM, quebras de linha e ausência de quebra final.
  Em JSON, inclui o Markdown e os demais campos retornados pelo Core.
- `resolve`: resolve o papel, as dependências transitivas na ordem do Core
  e as Skills diretamente associadas. A saída humana mostra metadados,
  incluindo requisitos e restrições quando houver. Não lê nem concatena
  Markdown, mesmo das Skills associadas.
- `validate`: verifica o manifesto, seus caminhos, referências e grafo pelo
  Core, segundo o [contrato v1](agent-registry.md). Não faz descoberta, não
  consulta Git, não lê Markdown e não aplica o limite de tamanho do manifesto
  das consultas. Não valida documentos JSON Schema independentes. Em JSON,
  retorna `"valid": true` e `schema_version` em caso de sucesso.
- `version`: informa a versão do software (`version` em JSON), a
  `schema_version` do catálogo e a `provenance` do Core, aqui referente ao
  manifesto lido. `matches_commit` confirma correspondência dos bytes
  lidos, `working_copy` indica divergência e `unavailable` indica que não há
  confirmação. Um SHA presente é o `HEAD` observado, não uma confirmação
  por si só. Sem Git, um catálogo local válido continua utilizável, com
  estado `unavailable` e `commit: null`. Sem catálogo válido, `version`
  falha com o erro do Core e não imprime resultado parcial.

Resultados saem em `stdout`. Com `--json`, um comando bem-sucedido emite
um objeto JSON em UTF-8; `list`, `show` e `resolve` preservam integralmente
os objetos do Core. Ajuda é sempre texto. Diagnósticos são texto em
`stderr`, mesmo com `--json`; erros de uso, catálogo e resolução não emitem
resultado parcial em `stdout`. Erros de sintaxe mostram o uso e indicam
`--help`, sem repetir os argumentos recebidos.

| Status | Significado |
| --- | --- |
| `0` | Sucesso ou ajuda solicitada. |
| `2` | Uso inválido: comando, opção ou categoria desconhecida, argumento ausente ou fora de posição. |
| `1` | Falha do Core ou de entrada/saída. Erros do Core incluem seu código estável (por exemplo, `not_found`, `invalid_catalog`, `incompatible_version` ou `invalid_input` para raiz ou formato de ID inválido). |

Aplicam-se os [limites e garantias do Core](core-and-resolver.md#erros-e-limites),
inclusive a distinção entre proveniência dos bytes lidos e verificação do
checkout inteiro.
