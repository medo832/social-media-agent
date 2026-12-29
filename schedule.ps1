# Runs the agent every day. Change the time here, then run this file again.
$time = "6:00PM"

$action = New-ScheduledTaskAction -Execute "$PSScriptRoot\run_agent.bat"
$trigger = New-ScheduledTaskTrigger -Daily -At $time
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName "SocialMediaAgent" -Action $action -Trigger $trigger -Settings $settings -Force
