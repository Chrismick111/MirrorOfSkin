param([switch]$OpenWorkbench,[switch]$PickOnly,[Parameter(Position=0,ValueFromRemainingArguments=$true)][string[]]$Archives)
$ErrorActionPreference='Stop'
$addon=Split-Path $PSScriptRoot -Parent
function Get-MosRuntime {
    $raw=$env:FAUST_MOS_LAUNCHER_COMMAND
    if ($raw) {
        try {
            $parts=@(ConvertFrom-Json -InputObject $raw)
            if ($parts.Count -ge 1 -and $parts[0]) { return @{Prefix=$parts;Python=$null} }
        } catch {}
    }
    if ($env:FAUST_MOS_PYTHON -and (Test-Path -LiteralPath $env:FAUST_MOS_PYTHON)) {
        return @{Prefix=@($env:FAUST_MOS_PYTHON);Python=$env:FAUST_MOS_PYTHON}
    }
    $dataRoot=if ($env:FAUST_MOS_DATA_ROOT) { $env:FAUST_MOS_DATA_ROOT } else { Join-Path $env:APPDATA 'FaustLauncher/MOS_data' }
    $config=Join-Path $dataRoot 'launcher_runtime.json'
    if (Test-Path -LiteralPath $config) {
        try {
            $info=Get-Content -LiteralPath $config -Raw -Encoding UTF8 | ConvertFrom-Json
            $prefix=@($info.command_prefix | ForEach-Object { [string]$_ })
            if ($prefix.Count -ge 1 -and $prefix[0]) {
                $python=$null
                if ($info.python) { $python=[string]$info.python }
                return @{Prefix=$prefix;Python=$python}
            }
        } catch {}
    }
    throw '未找到启动器内联运行时；请先通过启动器打开一次镜像幻化，或设置 FAUST_MOS_LAUNCHER_COMMAND'
}
function Get-MosCommand([string]$script,[string[]]$scriptArgs,[string[]]$pythonArgs=@()) {
    $rt=Get-MosRuntime
    $command=New-Object System.Collections.Generic.List[string]
    foreach ($part in @($rt.Prefix)) { $command.Add([string]$part) }
    if ($rt.Python -and $pythonArgs) { foreach ($arg in $pythonArgs) { $command.Add([string]$arg) } }
    $command.Add($script)
    foreach ($arg in $scriptArgs) { $command.Add([string]$arg) }
    return ,$command.ToArray()
}
if ($OpenWorkbench) {
    $command=@(Get-MosCommand (Join-Path $PSScriptRoot 'workbench.py') @('--addon',$addon,'--host-pid',[string]$PID))
    $exe=$command[0];$rest=@($command[1..($command.Length-1)])
    & $exe @rest
    exit $LASTEXITCODE
}
if (-not $Archives) {
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type @'
using System;
using System.Runtime.InteropServices;
using System.Text;
public static class ImportPickerForeground {
    delegate bool EnumProc(IntPtr window, IntPtr state);
    [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc callback, IntPtr state);
    [DllImport("user32.dll")] static extern IntPtr GetWindow(IntPtr window, uint command);
    [DllImport("user32.dll", CharSet=CharSet.Unicode)] static extern int GetClassName(IntPtr window, StringBuilder name, int size);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr window);
    [DllImport("user32.dll")] static extern bool SetWindowPos(IntPtr window, IntPtr after, int x, int y, int cx, int cy, uint flags);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr window);
    public static bool RaiseDialog(IntPtr owner) {
        const uint GW_OWNER = 4, SWP_NOSIZE = 1, SWP_NOMOVE = 2;
        bool raised = false;
        EnumWindows((window, state) => {
            if (!IsWindowVisible(window) || GetWindow(window, GW_OWNER) != owner)
                return true;
            var name = new StringBuilder(64);
            GetClassName(window, name, name.Capacity);
            if (name.ToString() != "#32770")
                return true;
            raised = SetWindowPos(window, new IntPtr(-1), 0, 0, 0, 0, SWP_NOSIZE | SWP_NOMOVE);
            if (raised) SetForegroundWindow(window);
            return !raised;
        }, IntPtr.Zero);
        return raised;
    }
}
'@
    $picker=New-Object System.Windows.Forms.OpenFileDialog
    $picker.Title='选择外观模组（按 Ctrl 或 Shift 可多选）'
    $picker.Filter='模组文件 (*.zip;*.7z;*.rar;*.bundle;*.carra2;*.bank)|*.zip;*.7z;*.rar;*.bundle;*.carra2;*.bank|所有文件 (*.*)|*.*'
    $picker.Multiselect=$true
    $picker.InitialDirectory=$addon
    $picker.RestoreDirectory=$true
    $owner=New-Object System.Windows.Forms.Form
    $owner.StartPosition='Manual'
    $area=[System.Windows.Forms.Screen]::FromPoint([System.Windows.Forms.Cursor]::Position).WorkingArea
    $owner.Location=[System.Drawing.Point]::new([int]($area.Left+$area.Width/2),[int]($area.Top+$area.Height/2))
    $owner.FormBorderStyle='None'
    $owner.Opacity=0
    $owner.Size=New-Object System.Drawing.Size(1,1)
    $owner.ShowInTaskbar=$false
    $owner.TopMost=$true
    $raiseTimer=New-Object System.Windows.Forms.Timer
    $raiseTimer.Interval=50
    $raiseTimer.Add_Tick({ if ([ImportPickerForeground]::RaiseDialog($owner.Handle)) { $raiseTimer.Stop() } })
    try {
        $owner.Show()
        $owner.Activate()
        $raiseTimer.Start()
        if ($picker.ShowDialog($owner) -ne 'OK') { exit 0 }
        $Archives=$picker.FileNames
    } finally { $raiseTimer.Stop(); $raiseTimer.Dispose(); $picker.Dispose(); $owner.Dispose() }
}
if ($PickOnly) {
    [Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false)
    ConvertTo-Json -InputObject @($Archives) -Compress
    exit 0
}
$failures=0
foreach ($archive in $Archives) {
    Write-Host ('正在读取 '+[IO.Path]::GetFileName($archive)+'，较大的模型可能需要几分钟。')
    $command=@(Get-MosCommand (Join-Path $PSScriptRoot 'skin_import.py') @('--addon',$addon,'--owner-pid',[string]$PID,$archive) @('-B','-X','utf8'))
    $exe=$command[0];$rest=@($command[1..($command.Length-1)])
    & $exe @rest
    if ($LASTEXITCODE -ne 0) { $failures++ }
}
if ($failures) { exit 1 }
