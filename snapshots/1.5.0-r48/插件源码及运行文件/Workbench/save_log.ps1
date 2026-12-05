param(
    [Parameter(Mandatory=$true)][string]$Title,
    [Parameter(Mandatory=$true)][string]$Suggested,
    [Parameter(Mandatory=$true)][ValidateSet('log','txt','json')][string]$Extension
)
$ErrorActionPreference='Stop'
[Console]::OutputEncoding=New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName System.Windows.Forms
$picker=New-Object System.Windows.Forms.SaveFileDialog
$owner=New-Object System.Windows.Forms.Form
try {
    $picker.Title=$Title
    $picker.DefaultExt=$Extension
    $picker.Filter="$($Extension.ToUpperInvariant()) (*.$Extension)|*.$Extension"
    $picker.FileName=$Suggested
    $picker.AddExtension=$true
    $picker.CheckPathExists=$true
    $picker.OverwritePrompt=$true
    $picker.RestoreDirectory=$true
    $picker.ValidateNames=$true
    $picker.add_FileOk({
        param($dialog,$eventArgs)
        if ([IO.Path]::GetExtension($dialog.FileName) -ine ".$Extension") {
            $eventArgs.Cancel=$true
            [System.Windows.Forms.MessageBox]::Show($owner,"*.$Extension",$Title,
                [System.Windows.Forms.MessageBoxButtons]::OK,[System.Windows.Forms.MessageBoxIcon]::Warning) | Out-Null
        }
    })
    $owner.StartPosition='CenterScreen'
    $owner.FormBorderStyle='None'
    $owner.Opacity=0
    $owner.Size=[System.Drawing.Size]::new(1,1)
    $owner.ShowInTaskbar=$false
    $owner.TopMost=$true
    $owner.Show()
    $owner.Activate()
    if ($picker.ShowDialog($owner) -eq 'OK') {
        @{path=$picker.FileName;exists=[IO.File]::Exists($picker.FileName)} | ConvertTo-Json -Compress
    }
} finally {
    $picker.Dispose()
    $owner.Dispose()
}
