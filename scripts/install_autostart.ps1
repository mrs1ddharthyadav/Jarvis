# Registers a scheduled task that starts WinAssistent as administrator at sign-in.
# Run through install_autostart.bat (it takes care of admin rights).
param([switch]$DryRun)
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$launcher = Join-Path $root "run_admin.bat"
$user = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name

$action = New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$launcher`"" -WorkingDirectory $root
$trigger = New-ScheduledTaskTrigger -AtLogOn -User $user
$trigger.Delay = "PT15S"   # give audio devices / Bluetooth time to connect
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew

if ($DryRun) {
    Write-Host "Dry run OK: would start '$launcher' for $user at sign-in (admin, 15 s delay)."
    exit 0
}

Register-ScheduledTask -TaskName "WinAssistent" -Action $action -Trigger $trigger -Principal $principal `
    -Settings $settings -Description "Starts the WinAssistent voice assistant at sign-in" -Force | Out-Null
Write-Host "Done! WinAssistent will start as administrator 15 seconds after you sign in."
Write-Host "To undo it, run uninstall_autostart.bat."
