param([Parameter(Mandatory)][string]$Path)

$ErrorActionPreference = 'Stop'
$exe = (Resolve-Path -LiteralPath $Path).Path
$signature = Get-AuthenticodeSignature -LiteralPath $exe
if ($signature.Status -ne 'NotSigned') { throw "Expected NotSigned. Got $($signature.Status)." }
$actualHash = (Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash
$hashRecord = Get-Content -LiteralPath "$exe.sha256" -Raw
if ($actualHash -ne ($hashRecord -split '\s+')[0]) { throw 'The EXE hash differs from its checksum file.' }

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Drawing
$windowLookup = @'
using System;
using System.Runtime.InteropServices;
using System.Text;

public static class CheckerTestWindow {
    private delegate bool Visitor(IntPtr window, IntPtr data);
    [DllImport("user32.dll")] private static extern bool EnumWindows(Visitor visitor, IntPtr data);
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr window, out int process);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    private static extern int GetWindowText(IntPtr window, StringBuilder text, int capacity);

    public static IntPtr Find(int[] processIds, string title) {
        IntPtr found = IntPtr.Zero;
        EnumWindows((window, data) => {
            int owner;
            GetWindowThreadProcessId(window, out owner);
            if (Array.IndexOf(processIds, owner) < 0) return true;
            var text = new StringBuilder(256);
            GetWindowText(window, text, text.Capacity);
            if (!String.Equals(title, text.ToString(), StringComparison.Ordinal)) return true;
            found = window;
            return false;
        }, IntPtr.Zero);
        return found;
    }
}
'@
Add-Type -TypeDefinition $windowLookup
$icon = [Drawing.Icon]::ExtractAssociatedIcon($exe)
if ($null -eq $icon) { throw 'Windows could not load the EXE icon.' }
$icon.Dispose()

$descendants = [Windows.Automation.TreeScope]::Descendants
function Find-Control($Window, [string]$Name, $ControlType) {
    $property = [Windows.Automation.AutomationElement]::NameProperty
    $condition = [Windows.Automation.PropertyCondition]::new($property, $Name)
    if ($ControlType) {
        $typeProperty = [Windows.Automation.AutomationElement]::ControlTypeProperty
        $typeCondition = [Windows.Automation.PropertyCondition]::new($typeProperty, $ControlType)
        $condition = [Windows.Automation.AndCondition]::new($condition, $typeCondition)
    }
    $Window.FindFirst($descendants, $condition)
}

$testOriginalPath = $env:Path
try {
    $env:Path = @((Join-Path $env:SystemRoot 'System32'), $env:SystemRoot) -join ';'
    $launcher = Start-Process -FilePath $exe -WindowStyle Hidden -PassThru
} finally {
    $env:Path = $testOriginalPath
}
$windowProcess = $null
$window = $null
$edit = [Windows.Automation.ControlType]::Edit
$ownedChildren = [Collections.Generic.HashSet[int]]::new()
try {
    $deadline = [DateTime]::UtcNow.AddSeconds(40)
    while (-not $window -and [DateTime]::UtcNow -lt $deadline) {
        $children = Get-CimInstance -ClassName Win32_Process -Filter "ParentProcessId = $($launcher.Id)"
        foreach ($child in $children) { [void]$ownedChildren.Add($child.ProcessId) }
        $processIds = [int[]](@($launcher.Id) + @($children | ForEach-Object ProcessId))
        $windowHandle = [CheckerTestWindow]::Find($processIds, 'Password Security Checker')
        if ($windowHandle -ne [IntPtr]::Zero) {
            try {
                $candidate = [Windows.Automation.AutomationElement]::FromHandle($windowHandle)
                $ownerId = $candidate.Current.ProcessId
                if ($ownerId -is [int] -and $ownerId -in $processIds) {
                    $input = Find-Control $candidate 'Password' $edit
                    $show = Find-Control $candidate 'Show password'
                    $check = Find-Control $candidate 'Check'
                    if ($input -and $show -and $check) {
                        $windowProcess = Get-Process -Id $ownerId -ErrorAction SilentlyContinue
                        if ($windowProcess) { $window = $candidate }
                    }
                }
            } catch [Windows.Automation.ElementNotAvailableException] {
                # The window can exist before its accessibility provider is ready.
            }
        }
        if (-not $window) {
            if ($launcher.HasExited) { throw "The EXE exited before opening its window with code $($launcher.ExitCode)." }
            Start-Sleep -Milliseconds 200
        }
    }
    if (-not $window) { throw 'The standalone EXE did not open an accessible window with its password controls.' }
    if (-not $input.Current.IsPassword) {
        throw 'The packaged UI did not expose a protected password field.'
    }

    $toggle = $show.GetCurrentPattern([Windows.Automation.TogglePattern]::Pattern)
    # Standard Persian top-row keys followed by a date in local digits.
    $sample = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('2LbYtdir2YLZgdi62LnZh9iu2K3YrNqG27HbtNuw27XbsNux27DbsSE='))
    $input.GetCurrentPattern([Windows.Automation.ValuePattern]::Pattern).SetValue($sample)
    $toggle.Toggle()
    $preview = Find-Control $window $sample ([Windows.Automation.ControlType]::Text)
    if (-not $preview -or $preview.Current.IsOffscreen -or -not $input.Current.IsPassword) {
        throw 'The eye did not show a read-only preview while keeping the edit protected.'
    }
    $toggle.Toggle()
    $check.GetCurrentPattern([Windows.Automation.InvokePattern]::Pattern).Invoke()

    $deadline = [DateTime]::UtcNow.AddSeconds(10)
    do {
        $rating = Find-Control $window 'Fair'
        $advice = Find-Control $window 'Avoid simple Persian keyboard patterns.'
        if ($rating -and $advice) { break }
        Start-Sleep -Milliseconds 100
    } while ([DateTime]::UtcNow -lt $deadline)
    if (-not $rating -or -not $advice) {
        throw 'The packaged app did not give the expected Persian keyboard pattern rating and advice.'
    }
    if (-not (Find-Control $window 'Password' $edit).Current.IsPassword) { throw 'The password field did not remask.' }
    Write-Output 'PASS EXE launch, icon, Authenticode, checksum, protected field, eye preview, and Persian keyboard pattern.'
} finally {
    if ($windowProcess -and -not $windowProcess.HasExited) {
        $null = $windowProcess.CloseMainWindow()
        if (-not $windowProcess.WaitForExit(5000)) { Stop-Process -Id $windowProcess.Id }
    }
    foreach ($childId in $ownedChildren) {
        $childProcess = Get-Process -Id $childId -ErrorAction SilentlyContinue
        if ($childProcess -and $childProcess.Path -eq $exe) { Stop-Process -Id $childId }
    }
    if (-not $launcher.HasExited -and -not $launcher.WaitForExit(5000)) {
        Stop-Process -Id $launcher.Id
    }
}
