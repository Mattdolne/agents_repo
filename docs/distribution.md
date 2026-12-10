# Distribuição e manutenção do Agent Registry

`agent-registry-cli` é o nome da distribuição Python. A versão `0.2.0` é uma
proposta; não há publicação em registry nem tag implícita. Prefira construir
a partir de um checkout local proveniente de `Mattdolne/agents_repo`, fixado
por **SHA completo**, após revisão. Uma tag de release autorizada é um
atalho: confira que a tag (o commit apontado, no caso de tag anotada)
corresponde ao SHA aprovado, sem confiar apenas no nome.

## 1. Fixe os insumos

Exemplo PowerShell; escolha uma pasta nova e informe um SHA completo já
revisado. `core.autocrlf=false` no clone ajuda a preservar os bytes em
relação ao Git, sem alterar a configuração global.

```powershell
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$homeDir = Join-Path $env:TEMP 'agents-fixado'  # escolha pasta nova
$catalog = Join-Path $homeDir 'catalog'
$sha = Read-Host 'SHA completo aprovado de Mattdolne/agents_repo'
if ($sha -cnotmatch '^[0-9a-f]{40}$') { throw 'Informe um SHA GitHub completo.' }
git clone --no-checkout -c core.autocrlf=false https://github.com/Mattdolne/agents_repo.git $catalog
git -C $catalog checkout --detach $sha
if ((git -C $catalog rev-parse HEAD) -cne $sha) { throw 'SHA inesperado.' }
if (git -C $catalog status --porcelain) { throw 'Checkout não está limpo.' }
```

Antes de construir, confira também o commit no GitHub
(`https://github.com/Mattdolne/agents_repo/commit/<SHA>`), o changelog e a
versão esperada. Se partir de uma tag, compare
`git -C $catalog rev-parse 'refs/tags/<tag>^{commit}'` com esse mesmo SHA.
O hash identifica a revisão, não prova autoria, confiança ou aprovação.

O exemplo usa o mesmo pin para código e catálogo. A wheel instala somente
o pacote Python `agent_registry` (inclusive o código do MCP), metadados da
distribuição e launchers. Não leva manifesto, JSON Schema, Markdown de
papéis, Skills ou workflows, adaptador Orca, guias ou testes. Preserve o
checkout completo para esses insumos; não copie arquivos para `site-packages`.

## 2. Gere a wheel e instale em ambiente limpo

Dependências e escopo:

- **Build:** Python 3.12 no procedimento verificado, `venv`/`pip` e
  `setuptools>=70.1` conforme `pyproject.toml`. O procedimento e o CI fixam
  `setuptools==80.9.0`; o `pip` é o fornecido pelo Python do venv. O
  instalador do usuário não precisa de setuptools para consumir a wheel.
- **Runtime base:** Python 3.12+ e biblioteca padrão; nenhuma dependência
  Python adicional. Git local é opcional para informar proveniência.
- **MCP:** SDK `mcp`, `mcp-types`, `anyio` e `jsonschema` fixados no extra
  `mcp`. Windows x64/CPython 3.12 usa o
  [snapshot de versões transitivas](mcp-requirements-win-py312.txt), que
  também atende a validação do schema em CI. Não use esse snapshot em
  outras plataformas (por exemplo, `pywin32` só se aplica ao Windows);
  obtenha wheels da plataforma e registre a resolução para aquele ambiente.

Prepare uma wheelhouse local, se disponível. Para adquirir dependências,
use apenas o índice público oficial em ambiente isolado, sem índices
adicionais configurados. Pule `download` se `$deps` já contiver as wheels
necessárias. No Windows o arquivo de configuração nulo é `NUL`; no POSIX
é `/dev/null`. O download do snapshot MCP só é necessário para o extra
ou testes MCP/validação estrutural.

```powershell
$env:PIP_CONFIG_FILE = 'NUL'
Remove-Item Env:\PYTHONPATH, Env:\PYTHONHOME -ErrorAction SilentlyContinue
$deps = Join-Path $homeDir 'deps'
$lock = Join-Path $catalog 'docs/mcp-requirements-win-py312.txt'
py -3.12 -I -m venv "$homeDir\build"
$build = "$homeDir\build\Scripts\python.exe"
& $build -I -m pip --isolated --disable-pip-version-check download --only-binary=:all: --index-url https://pypi.org/simple --dest $deps setuptools==80.9.0
# Só para o extra/testes MCP:
& $build -I -m pip --isolated --disable-pip-version-check download --only-binary=:all: --index-url https://pypi.org/simple --dest $deps -r $lock

# Deste ponto em diante, a wheelhouse permite instalação e testes offline.
& $build -I -m pip --isolated --disable-pip-version-check install --no-index --find-links $deps setuptools==80.9.0
& $build -I -m pip --isolated --disable-pip-version-check check
# Use uma cópia temporária dos arquivos de build, para não sujar o checkout.
$source = (New-Item -ItemType Directory "$homeDir\source").FullName
Copy-Item "$catalog\pyproject.toml", "$catalog\agent_registry" $source -Recurse
& $build -I -m pip --isolated --disable-pip-version-check wheel --no-index --no-deps --no-build-isolation --wheel-dir "$homeDir\dist" $source
$wheel = (Get-Item "$homeDir\dist\agent_registry_cli-*.whl").FullName
Get-FileHash -Algorithm SHA256 $wheel

$venv = Join-Path $homeDir 'runtime'
py -3.12 -I -m venv $venv
$python = "$venv\Scripts\python.exe"
Set-Location $homeDir  # pasta sem pacote na fonte ou manifesto
& $python -I -m pip --isolated --disable-pip-version-check install --no-index --no-deps $wheel
& $python -I -m pip --isolated --disable-pip-version-check check
& "$venv\Scripts\agents.exe" --root $catalog --json validate
& "$venv\Scripts\agents.exe" --root $catalog --json version

# Opcional: instale o extra da mesma wheel no mesmo venv.
& $python -I -m pip --isolated --disable-pip-version-check install --no-index --only-binary=:all: --find-links $deps --constraint $lock "$wheel[mcp]"
& $python -I -m pip --isolated --disable-pip-version-check check
```

### Linux (shell POSIX)

Use o [procedimento validado no CachyOS](specs/007-consolidacao-tecnica-e-adocao-real.md#próxima-ação-conferir-o-checkout-e-rodar-a-linha-de-base-no-cachyos)
para fixar o checkout, preparar as wheels e rodar os smokes. Use `bin/`
para os executáveis dos venvs e uma wheelhouse da plataforma. A instalação
base usa apenas a wheel do Registry; o extra MCP usa as wheels adicionais já
obtidas para o Linux. A partir de fora do checkout, com `wheel`, `venv`,
`catalog` e, se aplicável, `deps` definidos como caminhos absolutos:

```sh
unset PYTHONPATH PYTHONHOME
export PIP_CONFIG_FILE=/dev/null
python3.12 -I -m venv "$venv"
# Base: escolha esta linha ou a instalação com MCP abaixo.
"$venv/bin/python" -I -m pip --isolated --disable-pip-version-check install --no-index --no-deps "$wheel"
# Com MCP: em vez da linha anterior, use a wheelhouse Linux.
# "$venv/bin/python" -I -m pip --isolated --disable-pip-version-check install --no-index --only-binary=:all: --find-links "$deps" "${wheel}[mcp]"
"$venv/bin/python" -I -m pip --isolated --disable-pip-version-check check
"$venv/bin/agents" --root "$catalog" --json version
"$venv/bin/agents" --root "$catalog" --json validate
```

Mantenha a wheel com seu SHA-256 e o checkout do catálogo pelo SHA aprovado.
Para rollback, volte ao par anterior de launcher e catálogo, conforme a
seção 4. O checkout pré-fixado ou a wheel já revisada evitam repetir aquisição
ou build; não use instalação editável para substituir a prova fora da fonte.

## 3. Configure e diagnostique

- Use caminho absoluto para a raiz do catálogo **local e confiável**.
  Para `agents` a raiz continua sendo o diretório atual quando omitida,
  sem busca em pais ou no venv. Para `agents-mcp`, `--root` é obrigatório
  no lançamento. Veja os [comandos da CLI](cli.md) e o
  [exemplo de configuração no cliente MCP](mcp-server.md#instalação-e-lançamento).
- Confirme `agents --root PATH --json validate` antes de usar uma revisão
  de catálogo diferente daquela do build. Teste também o consumo real
  (`list`, `show` e, se aplicável, inicialização MCP e `get_version`).
  Compare o SHA do catálogo e o do build com sua configuração fixada.
  `schema_version: "1"` é condição de compatibilidade estrutural, não prova
  que todos os IDs ou conteúdos esperados estão presentes.
- `version` e `get_version` informam a versão do software em execução e o
  contrato do catálogo selecionado. A revisão informada na proveniência
  pertence ao catálogo observado, não à wheel. `matches_commit` vale só
  para os bytes lidos; `working_copy` ou `unavailable` não identificam
  conteúdo imutável. Uma cópia sem metadados Git continua utilizável.
- Se faltar binário, confira o caminho do venv em vez de instalar
  globalmente. Se faltar o extra, `agents-mcp` retorna erro em `stderr`;
  reinstale a mesma wheel com `[mcp]` e execute `pip check`. Se a CLI
  rejeitar o catálogo, confira o caminho, `registry.json` e arquivos
  referenciados. Não contorne o erro com uma raiz descoberta implicitamente.
- Um MCP stdio que aguarda entrada de um cliente não travou;
  `stdout` é reservado ao protocolo. Não o configure como servidor HTTP
  e não acrescente configuração de autenticação.

Em execução, use o catálogo local sem rede; o MCP só usa stdio e as
consultas de proveniência são ao Git local. Não há atualização automática,
telemetria nem serviço pago. Rede é necessária para obter o checkout e
wheels que ainda não estiverem disponíveis localmente, não para a
instalação offline nem para o uso.

## 4. Atualize ou reverta

Trate revisão de build, revisão de catálogo e resolução do extra como
insumos explícitos e mantenha o SHA-256 da wheel escolhida. Leia o
[changelog](../CHANGELOG.md), revise alterações de código, catálogo,
versões, Actions e dependências; crie novo checkout e venv lado a lado.
Valide o catálogo e repita os smokes antes de trocar ambos os caminhos
no consumidor. Mantenha o conjunto anterior para reverter sem misturar
launchers, código e insumos.

Rollback demonstrado com
[`f3c5f726844a0f3ca3a8ce95a988e9e09b3231d6`](https://github.com/Mattdolne/agents_repo/commit/f3c5f726844a0f3ca3a8ce95a988e9e09b3231d6):
repita as etapas 1–2 com esse SHA e um diretório/venv separado. A wheel
anterior é `agent_registry_cli-0.1.0-py3-none-any.whl`. De fora do checkout,
`agents --root PATH --json version` deve informar `0.1.0` e schema `"1"`;
confira com `validate` e `pip check`. Essa versão oferece `agents`,
**não** `agents-mcp`. Para MCP, após instalar o extra da wheel `0.1.0`,
aponte seu cliente para o Python do venv anterior e argumentos
`-I -m agent_registry.mcp_server --root PATH`. Confirme `initialize` e
`get_version` antes de reativar a integração. Restaure a raiz de catálogo
anterior junto com o comando.

## Política de manutenção e release manual

- A versão do pacote é definida em `agent_registry/_version.py`, também
  fonte dos metadados da wheel. Use versões crescentes: patch para
  correções compatíveis, minor para adições compatíveis; antes de 1.0
  mudanças incompatíveis exigem ao menos minor, anúncio explícito e
  instruções de migração/rollback (major a partir de 1.0). `schema_version`
  evolui separadamente e só muda se o contrato do catálogo exigir.
- Mudanças nos pins diretos ou transitivos exigem revisão da origem,
  changelogs, compatibilidade, licenças e alertas publicados, atualização do
  snapshot aplicável e `pip check` em venv limpo. O snapshot contém versões,
  não hashes universais. Para repetir os mesmos artefatos, registre os
  SHA-256 das wheels da plataforma e confira-os antes de instalar (quando
  houver um lock com hashes completos, `pip --require-hashes` pode impor a
  conferência). Pin de versão e `pip check` não substituem essa conferência
  nem análise de vulnerabilidades.
- O [workflow de qualidade](../.github/workflows/quality.yml) tem jobs
  Windows e Linux x64, ambos em Python 3.12. O Windows cobre junções,
  launchers, stdio e o snapshot próprio; o Linux usa wheels destinadas à sua
  plataforma, registra a resolução observada e cobre links e permissões
  POSIX. Usa
  [`actions/checkout v6.0.1`](https://github.com/actions/checkout/releases/tag/v6.0.1) e
  [`actions/setup-python v6.1.0`](https://github.com/actions/setup-python/releases/tag/v6.1.0)
  fixados pelos respectivos commits oficiais. Antes de mudar um pin,
  confira o ref oficial e a página da release. A validação estrutural
  usa Draft 2020-12 sem buscar referências externas; a validação semântica
  é feita separadamente pelo Core. Os smokes usam os launchers instalados
  fora da fonte; a suíte MCP é exigida explicitamente, não inferida da
  descoberta padrão. Para reproduzir, use os comandos do workflow com as
  wheels locais, sem o passo de download. Execução remota ainda depende
  de um push autorizado e de confirmação no GitHub.
- Antes de publicar, confirme revisão/aceite, checks locais e CI observado
  no SHA candidato, changelog, versão e schema esperados, comportamento
  em instalação limpa e rollback testado. Registre também as plataformas
  não verificadas. A ausência de licença explícita deixa pendente a
  autorização de redistribuição: não presuma licença nem ofereça artefatos
  para redistribuição sem resolução dessa decisão.
- **Somente após autorização explícita e específica** para o SHA, a versão
  e o que será publicado, o mantenedor pode criar manualmente a tag e
  release do GitHub ancoradas naquele SHA. Confira a tag remota apontando
  para o commit aprovado (a ref `^{}` em `git ls-remote --tags` para uma
  tag anotada) e cite o SHA completo na release. Se for autorizado anexar
  wheel, construa a partir desse SHA em ambiente limpo e divulgue SHA-256,
  nome exato e procedimento de verificação. O CI não cria tags, releases
  ou uploads e não publica em registries.
