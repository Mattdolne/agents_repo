# Core e resolvedor do Agent Registry

API Python 3.12+, somente biblioteca padrão. Passe uma raiz local explícita
em cada chamada (`str` ou `PathLike` de texto; um caminho relativo refere-se
ao diretório corrente). A API lê o [registro v1](agent-registry.md) a cada
operação e também está disponível pela [CLI local](cli.md). Não há acesso
remoto, seleção de modelos, execução de instruções ou validação semântica
do Markdown. Requisitos e restrições são dados declarativos, não autorização.

```python
import json
from pathlib import Path

from agent_registry import discover, list_components, locate, resolve

root = Path("meu-checkout")
catalog = discover(root)
roles = list_components(root, "roles")
workflow = locate(root, "workflows", "spec-driven-delivery")
role = resolve(root, "roles", "security-auditor")
skill = resolve(root, "skills", "review-code-security", include_markdown=True)
print(json.dumps(role, ensure_ascii=False))
print(skill["markdown"], end="")
```

## Operações e resultados

As consultas abaixo retornam dicionários serializáveis em JSON, com
`schema_version: "1"` e `provenance`. As referências `definition` são
caminhos relativos v1, com `/`; a API não inclui a raiz absoluta nos metadados.

| Operação | Campos adicionais |
| --- | --- |
| `discover(root)` | `components`: mapa com `roles`, `skills`, `workflows`, nessa ordem, inclusive categorias vazias. |
| `list_components(root, category)` | `category` e `components`: lista da categoria solicitada. |
| `locate(root, category, component_id)` | `component`: metadados da entrada, sem expandir relações. |
| `resolve(root, category, component_id, *, include_markdown=False)` | `component`, `dependencies` e, apenas para `roles`, `skills` com metadados das Skills associadas diretamente. Acrescenta `markdown` apenas com `include_markdown=True`. |

Separadamente, `validate_catalog(root)` verifica o manifesto v1 e suas
referências com a mesma checagem de raiz e os mesmos erros sanitizados das
consultas. Retorna `{"valid": true, "schema_version": "1"}` em JSON (dicionário
com `True` em Python), sem descobrir metadados, ler Markdown ou consultar Git.

Listagens são ordenadas por ID crescente dentro da categoria. Cada item tem
`category`, `id`, `definition`, `depends_on`, `requirements` e `restrictions`;
metadados de `roles` têm também `skills` (lista de IDs). Listas declaradas
preservam a ordem do manifesto e aparecem vazias se omitidas. A lista de
metadados `skills` no resultado de resolução mantém a ordem dessa associação,
sem herdar Skills dos papéis dependentes nem expandir o grafo das Skills
associadas.

`dependencies` é o fecho transitivo de `depends_on` **na mesma categoria**,
sem a entrada consultada nem duplicatas. Cada dependência precede as entradas
que dependem dela; a cada passo, vence o menor ID entre as entradas já
disponíveis. `roles.skills` não é `depends_on` e não participa dessa ordenação.
Ao resolver uma Skill individualmente, suas próprias dependências seguem a
mesma regra.

Por padrão, nenhuma operação abre os arquivos Markdown. O validador
compartilhado verifica estrutura, caminhos (inclusive existência e
confinamento) e grafo do catálogo inteiro. Ao pedir `include_markdown=True`,
o resolvedor reaplica as checagens de caminho imediatamente antes de abrir
**somente** a definição solicitada, nunca as dependências ou Skills
associadas. A string retornada preserva o texto UTF-8, inclusive eventual BOM,
frontmatter, CRLF/LF mistos e ausência de quebra final. Não interpreta,
normaliza ou reescreve o conteúdo.

## Erros e limites

`ResolverError` tem um atributo `code` estável e uma mensagem genérica, sem
caminhos absolutos, conteúdo, stderr do Git ou diagnósticos internos. A
operação não retorna resultado parcial se falhar.

| `code` | Significado |
| --- | --- |
| `invalid_input` | Raiz inválida ou inacessível, formato de ID inválido ou opção `include_markdown` não booleana. |
| `invalid_category` | Categoria diferente de `roles`, `skills` ou `workflows`. |
| `not_found` | ID bem formado ausente na categoria. |
| `incompatible_version` | Valor de `schema_version` diferente da string `"1"` em um manifesto com os campos obrigatórios. |
| `invalid_catalog` | JSON/UTF-8 do manifesto inválido, estrutura ou metadados inválidos, caminho fora do formato v1, ou relações inválidas. |
| `content_unavailable` | Manifesto ou caminho de definição inexistente, inseguro ou ilegível, ou Markdown solicitado que não é UTF-8. |
| `size_limit` | Manifesto ou definição solicitada acima do limite. |

As consultas impõem limites inclusivos de **1 MiB** para `registry.json` e
**2 MiB** para uma definição solicitada (**3 MiB** de insumos do checkout por
operação no máximo, mais um byte de detecção por leitura). São aplicados ao
ler bytes, antes da decodificação. Uma consulta sem texto não avalia tamanho
nem UTF-8 dos arquivos Markdown. `validate_catalog(root)` não aplica esses
limites, assim como o validador da SPEC-001, `agent_registry.validator.validate(root)`,
que mantém seu retorno `None` e `RegistryError` de diagnóstico.

Use uma raiz confiável e um filesystem estável. A raiz é canonicalizada; o
resolvedor rejeita links ou pontos de nova análise na raiz fornecida e nos
caminhos do catálogo sob ela. As checagens de caminho e a abertura não são
atômicas contra mudanças concorrentes. A API não inspeciona a origem física de
volumes montados nem protege contra um ambiente ou checkout hostil.

## Proveniência Git

`provenance` contém `commit` (SHA completo do `HEAD` observado ou `null`) e
`state`:

- `matches_commit`: para cada insumo lido, seus bytes correspondem aos do
  blob regular no mesmo commit: sempre `registry.json`, mais o Markdown
  solicitado, se houve leitura de definição. Não atesta outros arquivos,
  limpeza do checkout, autorização ou autenticidade do commit.
- `working_copy`: há insumo ausente como blob regular naquele commit ou com
  bytes diferentes. Um arquivo não rastreado só afeta o resultado se foi
  efetivamente lido. Uma divergência comprovada prevalece mesmo que outro
  insumo não possa ser verificado. Não é uma revisão imutável.
- `unavailable`: não foi possível confirmar a proveniência com segurança.
  Por exemplo, Git ausente ou sem suporte a `--no-lazy-fetch`, objeto local
  indisponível, raiz diferente da do worktree ou consulta que falhou/expirou.
  O SHA fica presente se observado antes da falha, mas não prova os bytes.
  O resultado local continua utilizável.

A comparação usa bytes brutos do checkout e objetos brutos Git, sem índice,
`git status`, filtros, textconv ou critérios de equivalência textual. Uma
conversão LF → CRLF ou CRLF → LF (por exemplo, pelo checkout com
`core.autocrlf` ou `.gitattributes`) basta para produzir `working_copy`, mesmo
quando `git status` não relata mudanças.

As consultas Git são sem shell, somente leitura, limitadas a três segundos
por subprocesso, com o `.git` da raiz explícito, confirmação do worktree e
comparação contra o SHA observado, não contra um `HEAD` consultado novamente.
O resolvedor remove variáveis `GIT_*` herdadas e ignora a configuração
global e de sistema; desativa substituição de objetos, bloqueia protocolos e
exige suporte a `--no-lazy-fetch`, inclusive em clones parciais. Não faz
fetch, mesmo quando um objeto falta. Não há resolução arbitrária de refs.

O executável Git encontrado no `PATH`, as configurações e objetos locais e
os vínculos explícitos de metadados do repositório são parte do ambiente
confiável (por exemplo, `.git` de worktrees vinculados, includes, diretório
comum e objetos alternativos). Devem apontar para dados locais e estáveis;
a API não é uma sandbox para configurações ou armazenamento Git hostis.
No Windows, a descoberta de `git.exe` percorre o `PATH` na ordem configurada.
Só considera caminhos absolutos com letra de unidade: ignora entradas vazias,
relativas, UNC (inclusive estendido) e namespaces de dispositivo antes de
consultar candidatos. `GetDriveTypeW` descarta unidades de rede mapeadas e
unidades cujo tipo não pode ser confirmado. Não há busca implícita no
diretório corrente, nem subprocesso se não houver candidato elegível.
Essa triagem não prova a localidade de origens indiretas: mesmo em uma
unidade classificada como local, os diretórios, volumes e redirecionamentos
(por exemplo, junções, links ou montagens) do `PATH` devem ser confiáveis,
locais e estáveis.
