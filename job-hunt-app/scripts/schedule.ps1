<#
Adds, shows or removes the daily job-hunt schedule in Windows Task Scheduler.
See SCHEDULING.md.

  powershell -ExecutionPolicy Bypass -File scripts\schedule.ps1 install [-RunAt 01:00] [-EmailAt 07:00] [-Runner native|docker]
  powershell -ExecutionPolicy Bypass -File scripts\schedule.ps1 show
  powershell -ExecutionPolicy Bypass -File scripts\schedule.ps1 remove

-EmailAt none   schedules the pipeline only (no digest email).
-Runner         native (default when .venv exists or docker is missing) runs
                .venv\Scripts\python.exe; docker runs `docker compose`.
-WhatIf         prints the tasks without creating them.

The tasks run as you, only while you're logged in, and run late if the PC
was off or asleep at the scheduled time.
#>
param(
    [Parameter(Position = 0)][ValidateSet('install', 'show', 'remove')][string]$Action = 'show',
    [string]$RunAt = '01:00',
    [string]$EmailAt = '07:00',
    [ValidateSet('', 'native', 'docker')][string]$Runner = '',
    [switch]$WhatIf
)
$ErrorActionPreference = 'Stop'

$ProjectDir = Split-Path -Parent $PSScriptRoot
$Prefix = 'job-hunt-'
$LogFile = Join-Path $ProjectDir 'logs\schedule.log'

function Get-JobHuntTasks { Get-ScheduledTask -TaskName "$Prefix*" -ErrorAction SilentlyContinue }

function Resolve-Runner {
    if ($Runner) { return $Runner }
    if (Test-Path (Join-Path $ProjectDir '.venv\Scripts\python.exe')) { return 'native' }
    if (Get-Command docker -ErrorAction SilentlyContinue) { return 'docker' }
    return 'native'
}

function New-TaskCommand([string]$what) {
    $mode = Resolve-Runner
    if ($mode -eq 'docker') {
        if ($what -eq 'run') { $inner = 'docker compose run --rm job-hunt' }
        else { $inner = 'docker compose run --rm --entrypoint python job-hunt -m app.send_digest' }
    }
    else {
        $py = Join-Path $ProjectDir '.venv\Scripts\python.exe'
        if (-not (Test-Path $py)) { $py = 'python' } else { $py = "`"$py`"" }
        if ($what -eq 'run') { $inner = "$py -m app.runner" } else { $inner = "$py -m app.send_digest" }
    }
    # cmd.exe handles the cd + log redirection; the daily run first pulls the
    # repo (ignoring failure) so profile/config edits pushed elsewhere apply.
    if ($what -eq 'run') { $inner = "(git -C .. pull --ff-only & $inner)" }
    return "/c cd /d `"$ProjectDir`" && $inner >> `"$LogFile`" 2>&1"
}

function Get-Time([string]$t) {
    if ($t -notmatch '^([01]?\d|2[0-3]):[0-5]\d$') { throw "Bad time '$t' - use HH:MM" }
    return [datetime]::ParseExact($t.PadLeft(5, '0'), 'HH:mm', $null)
}

switch ($Action) {
    'show' {
        $tasks = Get-JobHuntTasks
        if (-not $tasks) { 'No job-hunt schedule installed.'; break }
        foreach ($t in $tasks) {
            $next = ($t | Get-ScheduledTaskInfo).NextRunTime
            "{0}  next run: {1}  ->  cmd.exe {2}" -f $t.TaskName, $next, $t.Actions[0].Arguments
        }
    }
    'remove' {
        Get-JobHuntTasks | ForEach-Object {
            if ($WhatIf) { "Would remove $($_.TaskName)" }
            else { Unregister-ScheduledTask -TaskName $_.TaskName -Confirm:$false; "Removed $($_.TaskName)" }
        }
    }
    'install' {
        $plan = @(@{ Name = "${Prefix}daily-run"; At = $RunAt; What = 'run' })
        if ($EmailAt -ne 'none') { $plan += @{ Name = "${Prefix}send-digest"; At = $EmailAt; What = 'email' } }
        New-Item -ItemType Directory -Force (Split-Path $LogFile) | Out-Null
        $settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Hours 3)
        foreach ($p in $plan) {
            $time = Get-Time $p.At
            $args = New-TaskCommand $p.What
            if ($WhatIf) { "Would create $($p.Name) daily at $($p.At): cmd.exe $args"; continue }
            $action = New-ScheduledTaskAction -Execute 'cmd.exe' -Argument $args -WorkingDirectory $ProjectDir
            $trigger = New-ScheduledTaskTrigger -Daily -At $time
            Register-ScheduledTask -TaskName $p.Name -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
            "Created $($p.Name), daily at $($p.At) (runner: $(Resolve-Runner))"
        }
        if (-not $WhatIf) { "Logs: $LogFile" }
    }
}
