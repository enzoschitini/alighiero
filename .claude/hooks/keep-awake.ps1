# Mantem o computador e a tela ligados enquanto o Claude Code trabalha.
#
# start: abre um processo oculto que segura a trava (um por sessao)
# stop:  encerra o processo da sessao, liberando a trava
# hold:  uso interno, e o proprio processo oculto
#
# A trava cai sozinha depois de $MaxMinutes, caso o "stop" nunca chegue.
# Teste: echo '{"session_id":"teste"}' | powershell -NoProfile -File .claude/hooks/keep-awake.ps1 start

param(
    [Parameter(Mandatory)][ValidateSet('start', 'stop', 'hold')][string]$Action,
    [int]$MaxMinutes = 240
)

if ($Action -eq 'hold') {
    $api = Add-Type -Name Power -Namespace KeepAwake -PassThru -MemberDefinition @'
[DllImport("kernel32.dll")]
public static extern uint SetThreadExecutionState(uint esFlags);
'@
    # ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED
    [void]$api::SetThreadExecutionState([uint32]2147483651)
    Start-Sleep -Seconds ($MaxMinutes * 60)
    exit 0
}

# O Claude Code envia os dados do hook em JSON pela entrada padrao
$session = 'default'
try {
    $data = [Console]::In.ReadToEnd() | ConvertFrom-Json
    if ($data.session_id) { $session = $data.session_id -replace '[^\w-]', '' }
} catch {}

$dir = Join-Path $env:TEMP 'claude-keep-awake'
$pidFile = Join-Path $dir "$session.pid"

# Encerra a trava anterior desta sessao, conferindo que o PID ainda e o nosso
if (Test-Path $pidFile) {
    $oldId = [int](Get-Content $pidFile)
    $old = Get-CimInstance Win32_Process -Filter "ProcessId = $oldId"
    if ($old.CommandLine -like '*keep-awake.ps1*hold*') {
        Stop-Process -Id $oldId -Force -ErrorAction SilentlyContinue
    }
    Remove-Item $pidFile -Force
}

if ($Action -eq 'start') {
    New-Item -ItemType Directory -Force $dir | Out-Null
    $holder = Start-Process powershell.exe -WindowStyle Hidden -PassThru -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'RemoteSigned',
        '-File', "`"$PSCommandPath`"", 'hold', '-MaxMinutes', $MaxMinutes
    )
    Set-Content -Path $pidFile -Value $holder.Id
}

exit 0
