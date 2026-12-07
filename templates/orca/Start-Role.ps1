#Requires -Version 7.3
[CmdletBinding()]
param(
    [Parameter(Mandatory)]
    [ValidateSet('orchestrator', 'implementer', 'reviewer', 'security-auditor')]
    [string] $Role,

    [Parameter(Mandatory)]
    [ValidateNotNullOrEmpty()]
    [string] $Worktree,

    [string] $BriefFile,
    [string] $ConfigPath = (Join-Path $PSScriptRoot 'roles.json'),
    [switch] $AuditRequested,
    [switch] $DryRun
)

$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $false
$Role = $Role.ToLowerInvariant()

if ($Role -eq 'security-auditor' -and !$AuditRequested) {
    throw 'Auditoria exige pedido explícito do responsável. Confirme autorização e escopo antes de usar -AuditRequested.'
}
if ($AuditRequested -and $Role -ne 'security-auditor') {
    throw '-AuditRequested só se aplica a security-auditor.'
}
if ($Worktree -in 'new-child', 'new-top-level') {
    throw 'Use um workspace existente: este adaptador não cria worktrees.'
}
if ($Role -eq 'orchestrator' -and $BriefFile) {
    throw 'Inicie a coordenação sem -BriefFile e passe o pedido pelo chat aberto.'
}
if ($Role -ne 'orchestrator' -and !$BriefFile) {
    throw 'Workers exigem -BriefFile com a tarefa e suas entradas.'
}

$config = Get-Content -LiteralPath $ConfigPath -Raw | ConvertFrom-Json -AsHashtable
if ($config -isnot [System.Collections.IDictionary]) {
    throw 'roles.json deve ser um objeto JSON com os papéis como chaves.'
}
$selection = $config[$Role]
if ($selection -isnot [System.Collections.IDictionary] -or
    $selection.agent -isnot [string] -or $selection.agent -notmatch '^[a-z0-9][a-z0-9_-]*$') {
    throw "Configure o ID do harness em '$Role.agent' no arquivo de papéis."
}
$model = $selection.model
if ($null -ne $model -and ($model -isnot [string] -or $model -notmatch '^\S+$' -or $model.StartsWith('-'))) {
    throw "Use um ID de modelo válido ou null em '$Role.model'."
}
$launchOptions = @('--environment', 'local', '--worktree', $Worktree, '--agent', $selection.agent)
if ($null -ne $model) {
    $launchOptions += @('--model', $model)
}

$rolePath = Join-Path $PSScriptRoot "../../agents/$Role.md"
$instructions = Get-Content -LiteralPath $rolePath -Raw
if ($Role -eq 'orchestrator') {
    $prompt = "$instructions`nLeia o AGENTS.md aplicável e aguarde o pedido do usuário. Para despachar, use a documentação local do adaptador e o guia de orquestração da versão instalada do Orca."
    $orcaArgs = @('agent', 'launch') + $launchOptions + @('--prompt', $prompt, '--json')
} else {
    $brief = Get-Content -LiteralPath $BriefFile -Raw
    if ([string]::IsNullOrWhiteSpace($brief)) { throw 'O briefing está vazio.' }
    $spec = "$instructions`nLeia o AGENTS.md aplicável. Siga o protocolo informado no cabeçalho do despacho Orca.`n`n## Briefing da tarefa`n`n$brief"
    $specPath = Join-Path ([IO.Path]::GetTempPath()) "agent-workflows-$([guid]::NewGuid()).md"
    $orcaArgs = @('orchestration', 'worker-start') + $launchOptions + @('--spec-file', $specPath, '--task-title', $Role, '--json')
}

if ($DryRun) {
    # Não exibe o prompt nem grava o briefing. O caminho é apenas ilustrativo.
    $preview = $orcaArgs.Clone()
    if ($Role -eq 'orchestrator') { $preview[$preview.Length - 2] = '<instruções do orquestrador>' }
    [pscustomobject]@{ role = $Role; arguments = $preview } | ConvertTo-Json -Depth 3
    return
}

$orca = if ($env:ORCA_CLI_COMMAND) { $env:ORCA_CLI_COMMAND }
elseif ($env:ORCA_DEV_REPO_ROOT) { 'orca-dev' }
elseif ($IsLinux -and !$env:ORCA_TERMINAL_HANDLE) { 'orca-ide' }
else { 'orca' }
$executable = Get-Command $orca -CommandType Application,ExternalScript

if ($Role -ne 'orchestrator') {
    [IO.File]::WriteAllText($specPath, $spec)
    Write-Host "Briefing de despacho: $specPath"
}
& $executable @orcaArgs
exit $LASTEXITCODE
