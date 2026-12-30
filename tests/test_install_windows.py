"""Run the real installer in isolated PowerShell processes with a fake scheduler.

No ScheduledTasks module is loaded and no real task or Python process is started.
The fake module has its own Continue preference, matching the module-scope error
behavior that made the installer's script-level Stop preference insufficient.
"""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SHELLS = [path for name in ("powershell.exe", "pwsh.exe")
          if (path := shutil.which(name))] if sys.platform == "win32" else []
DAILY = "WorkBuddyAutoSignin"
POLL = "WorkBuddyGrowthPoll"


def current_user_identity(shell):
    script = ("[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false);"
              "[System.Security.Principal.WindowsIdentity]::GetCurrent().Name")
    result = subprocess.run(
        [shell, "-NoProfile", "-NonInteractive", "-Command", script],
        capture_output=True, encoding="utf-8", errors="replace", timeout=30)
    return result.stdout.strip()


HARNESS = r'''
param($Installer, $TracePath, $Scenario)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
Import-Module Microsoft.PowerShell.Management
Import-Module Microsoft.PowerShell.Utility
# Prevent an omitted mock from falling through to the real scheduler module.
$PSModuleAutoloadingPreference = 'None'
$fake = New-Module -ArgumentList $TracePath, $Scenario, (Split-Path $Installer) -ScriptBlock {
    param($TracePath, $Scenario, $FixtureRoot)
    $script:ErrorActionPreference = 'Continue'
    $script:TracePath = $TracePath
    $script:Scenario = $Scenario
    $script:FixtureRoot = $FixtureRoot
    function Trace($Kind, $Name, $Value) {
        $line = @{kind=$Kind; name=$Name; value=$Value} | ConvertTo-Json -Compress -Depth 10
        [System.IO.File]::AppendAllText($script:TracePath, $line + "`n")
    }
    function Get-Command {
        [CmdletBinding()] param($Name)
        if ($Name -ne 'pythonw') { throw "Unexpected command lookup: $Name" }
        [pscustomobject]@{Source=(Join-Path $script:FixtureRoot 'pythonw.exe')}
    }
    function New-ScheduledTaskPrincipal {
        [CmdletBinding()] param($UserId, $LogonType, $RunLevel)
        if ($script:Scenario -eq 'principal-error') {
            Write-Error 'Principal creation failed'
            return
        }
        [pscustomobject]@{UserId=$UserId; LogonType=$LogonType; RunLevel=$RunLevel}
    }
    function New-ScheduledTaskAction {
        [CmdletBinding()] param($Execute, $Argument)
        [pscustomobject]@{Execute=$Execute; Arguments=$Argument}
    }
    function New-ScheduledTaskTrigger {
        [CmdletBinding()] param([switch]$Daily, $At)
        [pscustomobject]@{Daily=[bool]$Daily; At=$At}
    }
    function New-ScheduledTaskSettingsSet {
        [CmdletBinding()] param([switch]$StartWhenAvailable, [switch]$Hidden,
            [switch]$DontStopIfGoingOnBatteries, [switch]$AllowStartIfOnBatteries,
            [timespan]$ExecutionTimeLimit)
        [pscustomobject]@{Seconds=$ExecutionTimeLimit.TotalSeconds; Hidden=[bool]$Hidden;
            StartWhenAvailable=[bool]$StartWhenAvailable}
    }
    function Register-ScheduledTask {
        [CmdletBinding()] param($TaskName, $TaskPath, $Action, $Trigger, $Settings,
            $Principal, $Description, [switch]$Force)
        Trace 'register' $TaskName @{path=$TaskPath; action=$Action; triggers=$Trigger;
            settings=$Settings; principal=$Principal; force=[bool]$Force}
        if (($script:Scenario -eq 'register-first' -and $TaskName -eq 'WorkBuddyAutoSignin') -or
            ($script:Scenario -eq 'register-second' -and $TaskName -eq 'WorkBuddyGrowthPoll')) {
            Write-Error 'Access is denied (0x80070005)' -ErrorId 'HRESULT 0x80070005,Register-ScheduledTask'
            return
        }
        [pscustomobject]@{TaskName=$TaskName; State='Ready'}
    }
    function Get-ScheduledTask {
        [CmdletBinding()] param($TaskName, $TaskPath)
        Trace 'get' $TaskName $TaskPath
        if ($script:Scenario -eq 'get-error' -and $TaskName -eq 'WorkBuddyGrowthPoll') {
            Write-Error 'Cannot read scheduled task'
            return
        }
        if ($script:Scenario -eq ('missing-' + $TaskName)) { return }
        [pscustomobject]@{TaskName=$TaskName; TaskPath=$TaskPath; State='Ready'}
    }
    function Get-ScheduledTaskInfo {
        [CmdletBinding()] param($TaskName, $TaskPath)
        Trace 'info' $TaskName $TaskPath
        if ($TaskName -eq 'WorkBuddyGrowthPoll') {
            if ($script:Scenario -eq 'info-error') {
                Write-Error 'Cannot read scheduled task info'
                return
            }
            if ($script:Scenario -eq 'info-missing') { return }
        }
        [pscustomobject]@{NextRunTime=[datetime]'2026-10-17T00:05:00'}
    }
    Export-ModuleMember -Function Get-Command, New-ScheduledTaskPrincipal,
        New-ScheduledTaskAction, New-ScheduledTaskTrigger, New-ScheduledTaskSettingsSet,
        Register-ScheduledTask, Get-ScheduledTask, Get-ScheduledTaskInfo
}
Import-Module $fake -Force
# 安装参数从旁路文件读，不走命令行：powershell.exe -File 对以 - 开头、带引号或反斜杠的
# 参数解析得并不可靠，实测会静默丢掉。而且要用 @hashtable 才叫「按名字传参」——
# @array 只是按位置传，第一个位置正好是 [switch]，参数会被吞掉。
$argFile = Join-Path (Split-Path -LiteralPath $Installer) 'installer-args.txt'
$installerArgs = @{}
if (Test-Path -LiteralPath $argFile) {
    foreach ($line in Get-Content -LiteralPath $argFile) {
        if (-not $line) { continue }
        $key, $value = $line -split '=', 2
        if ([string]::IsNullOrEmpty($value)) { $installerArgs[$key] = $true }
        else { $installerArgs[$key] = $value }
    }
}
& $Installer @installerArgs
exit $LASTEXITCODE
'''


@unittest.skipUnless(SHELLS, "Windows PowerShell is required for installer tests")
class WindowsInstallerTests(unittest.TestCase):
    def run_installer(self, shell, scenario, prefix="workbuddy installer 空格 ", neutral_cwd=False,
                      with_notify=True, with_lightup=False, extra_args=()):
        with tempfile.TemporaryDirectory(prefix=prefix) as temp:
            root = Path(temp)
            installer = root / "install-windows.ps1"
            shutil.copyfile(ROOT / "install-windows.ps1", installer)
            (root / "signin.py").touch()
            if with_notify:
                (root / "notify.py").touch()
            if with_lightup:
                (root / "lightup.py").touch()
            (root / "pythonw.exe").touch()
            harness = root / "harness.ps1"
            harness.write_text(HARNESS, encoding="utf-8-sig")
            if extra_args:
                (root / "installer-args.txt").write_text(
                    "\n".join(extra_args) + "\n", encoding="utf-8")
            trace = root / "trace.jsonl"
            cwd = None
            if neutral_cwd:
                cwd = root / "cwd"
                cwd.mkdir()
            result = subprocess.run(
                [shell, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                 "-File", str(harness), "-Installer", str(installer),
                 "-TracePath", str(trace), "-Scenario", scenario],
                cwd=cwd, capture_output=True, encoding="utf-8", errors="replace", timeout=30)
            events = [json.loads(line) for line in trace.read_text(encoding="utf-8-sig").splitlines()] \
                if trace.exists() else []
            return result, events

    def assert_failed(self, result):
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertNotIn("两个定时任务已就位", result.stdout)
        self.assertNotIn(" 完成", result.stdout)
        self.assertIn("失败", result.stdout)

    def test_success_verifies_both_tasks_and_preserves_schedules(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                identity = current_user_identity(shell)
                result, events = self.run_installer(shell, "success")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("两个定时任务已就位", result.stdout)
                self.assertEqual([(e["kind"], e["name"]) for e in events],
                                 [("register", DAILY), ("register", POLL),
                                  ("get", DAILY), ("info", DAILY),
                                  ("get", POLL), ("info", POLL)])
                for event, mode, seconds, label, tail in zip(
                        events[:2], ("silent", "silent-poll"), (600, 300),
                        ("签到", "成长轮询"), (" --always", "")):
                    value = event["value"]
                    self.assertEqual(value["path"], "\\")
                    self.assertTrue(value["force"])
                    self.assertEqual(value["principal"]["RunLevel"], "Limited")
                    self.assertEqual(value["principal"]["LogonType"], "Interactive")
                    self.assertEqual(value["principal"]["UserId"], identity)
                    self.assertEqual(value["settings"]["Seconds"], seconds)
                    self.assertTrue(value["settings"]["StartWhenAvailable"])
                    self.assertTrue(value["settings"]["Hidden"])
                    # 默认走 notify.py 包装：pythonw 下 stdout 是黑洞，结果只进日志，
                    # 没有这层包装就永远看不到失败。--always 只属于每日签到。
                    self.assertRegex(
                        value["action"]["Arguments"],
                        '^".*notify[.]py" ' + label + ' ".*signin[.]py" ' + mode + tail + '$')
                self.assertEqual(events[0]["value"]["triggers"]["At"], "00:05")
                self.assertEqual([t["At"] for t in events[1]["value"]["triggers"]],
                                 ["01:00", "05:00", "09:00", "13:00", "17:00", "21:00"])
                self.assertTrue(all(e["value"] == "\\" for e in events[2:]))

    def test_bracketed_install_directory_resolves_literal_paths(self):
        # A neutral cwd is required: when $PSScriptRoot lookup breaks, the installer
        # falls back to Get-Location, where the repo's real signin.py would mask it.
        for shell in SHELLS:
            with self.subTest(shell=shell):
                result, events = self.run_installer(
                    shell, "success",
                    prefix="workbuddy installer [brackets] ",
                    neutral_cwd=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("两个定时任务已就位", result.stdout)
                self.assertEqual([(e["kind"], e["name"]) for e in events],
                                 [("register", DAILY), ("register", POLL),
                                  ("get", DAILY), ("info", DAILY),
                                  ("get", POLL), ("info", POLL)])
                for event, mode in zip(events[:2], ("silent", "silent-poll")):
                    action = event["value"]["action"]
                    self.assertIn("[brackets]", action["Execute"])
                    self.assertIn("[brackets]", action["Arguments"])
                    # notify.py 与 signin.py 同目录，方括号目录必须能原样解析成字面路径。
                    self.assertRegex(action["Arguments"],
                                     r'signin[.]py" ' + mode + r'(\s--always)?$')

    def test_registration_error_stops_even_when_old_tasks_can_be_read(self):
        # The mock reads return Ready even after registration fails: existing tasks
        # must not make a failed update look like a successful installation.
        for shell in SHELLS:
            for scenario, names in (("register-first", [DAILY]), ("register-second", [DAILY, POLL])):
                with self.subTest(shell=shell, scenario=scenario):
                    result, events = self.run_installer(shell, scenario)
                    self.assert_failed(result)
                    self.assertEqual([(e["kind"], e["name"]) for e in events],
                                     [("register", name) for name in names])
                    self.assertIn("0x80070005", result.stdout)
                    self.assertIn("管理员", result.stdout)
                    self.assertIn("模式 A", result.stdout)
                    if scenario == "register-second":
                        self.assertIn("已注册：" + DAILY, result.stdout)

    def test_readback_failures_never_print_success(self):
        for shell in SHELLS:
            for scenario in ("get-error", "missing-" + DAILY, "missing-" + POLL,
                             "info-error", "info-missing"):
                with self.subTest(shell=shell, scenario=scenario):
                    result, events = self.run_installer(shell, scenario)
                    self.assert_failed(result)
                    self.assertEqual([e["name"] for e in events if e["kind"] == "register"], [DAILY, POLL])
                    self.assertIn("校验", result.stdout)

    def test_definition_failure_stops_before_registration(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                result, events = self.run_installer(shell, "principal-error")
                self.assert_failed(result)
                self.assertEqual(events, [])

    def test_missing_notify_script_refuses_instead_of_installing_silently(self):
        # 静默任务唯一的出口是 notify.py。缺了它硬装上去，任务会「成功运行但什么都看不到」，
        # 比装不上更难查，所以这里必须直接失败。
        for shell in SHELLS:
            with self.subTest(shell=shell):
                result, events = self.run_installer(shell, "success", with_notify=False)
                self.assert_failed(result)
                self.assertIn("notify.py", result.stdout)
                self.assertIn("-NoNotify", result.stdout)
                self.assertEqual(events, [])

    def test_no_notify_switch_falls_back_to_bare_commands(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                result, events = self.run_installer(
                    shell, "success", with_notify=False, extra_args=["NoNotify"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                for event, mode in zip(events[:2], ("silent", "silent-poll")):
                    self.assertRegex(event["value"]["action"]["Arguments"],
                                     '^".*signin[.]py" ' + mode + '$')

    def test_with_lightup_registers_a_third_optional_task(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                result, events = self.run_installer(
                    shell, "success", with_lightup=True, extra_args=["WithLightup"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("三个定时任务已就位", result.stdout)
                self.assertEqual([(e["kind"], e["name"]) for e in events],
                                 [("register", DAILY), ("register", POLL),
                                  ("register", "WorkBuddyLightUp"),
                                  ("get", DAILY), ("info", DAILY),
                                  ("get", POLL), ("info", POLL),
                                  ("get", "WorkBuddyLightUp"), ("info", "WorkBuddyLightUp")])
                light = events[2]["value"]
                self.assertRegex(light["action"]["Arguments"],
                                 '^".*notify[.]py" 活跃地图 ".*lightup[.]py" silent$')
                # 默认与轮询同频，但晚 10 分钟：lightup 不参与 signin 的运行锁，
                # 同时起会并发打接口，还会让 notify 把两边的日志行认错。
                self.assertEqual([t["At"] for t in light["triggers"]],
                                 ["01:10", "05:10", "09:10", "13:10", "17:10", "21:10"])
                self.assertGreaterEqual(light["settings"]["Seconds"], 600)

    def test_lightup_accepts_a_single_explicit_time(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                result, events = self.run_installer(
                    shell, "success", with_lightup=True,
                    extra_args=["WithLightup", "LightupAt=07:15"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual([t["At"] for t in events[2]["value"]["triggers"]], ["07:15"])

    def test_lightup_switch_without_the_script_refuses(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                result, events = self.run_installer(
                    shell, "success", with_lightup=False, extra_args=["WithLightup"])
                self.assert_failed(result)
                self.assertIn("lightup.py", result.stdout)
                self.assertEqual(events, [])

    def test_lightup_time_is_validated(self):
        for shell in SHELLS:
            with self.subTest(shell=shell):
                result, events = self.run_installer(
                    shell, "success", with_lightup=True,
                    extra_args=["WithLightup", "LightupAt=25:99"])
                self.assert_failed(result)
                self.assertIn("HH:mm", result.stdout)
                self.assertEqual(events, [])


if __name__ == "__main__":
    unittest.main()
