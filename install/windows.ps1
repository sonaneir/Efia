# Creates "Efia" shortcuts in the Start menu and on the desktop.
# Run again after moving the folder. Then: right-click the shortcut -> "Pin to taskbar".
$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot
# the Python environment lives next to the app (.venv), so it moves and gets deleted together with it
$venv = Join-Path $root ".venv"
$pyw = Join-Path $venv "Scripts\pythonw.exe"

# ---- what Efia needs: if something is missing, offer to install it (winget = Microsoft's package manager)
function Confirm-Install($what) {
    return (Read-Host "$what is not installed. Install it now? [Y/n]") -notmatch '^\s*(n|no)\s*$'
}
function Install-WithWinget($id, $what, $url) {
    if ((Get-Command winget -ErrorAction SilentlyContinue) -and (Confirm-Install $what)) {
        winget install --id $id -e --source winget --accept-source-agreements --accept-package-agreements | Out-Host
        # programs installed just now are not in this window's PATH yet
        $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
        return
    }
    Write-Host "Install $what from $url and run this again."
}
function Find-Python {
    # really run it: the "python" that only opens Microsoft Store is not Python
    $found = @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
    foreach ($c in @("python") + $found) {
        try {
            $exe = & $c -c "import sys; print(sys.executable if sys.version_info >= (3, 11) else '')" 2>$null
            if ($exe) { return "$exe".Trim() }
        } catch {}
    }
}
if (-not (Test-Path $pyw)) {
    $py = Find-Python
    if (-not $py) {
        Install-WithWinget "Python.Python.3.13" "Python 3.13" "https://www.python.org/downloads/"
        $py = Find-Python
        if (-not $py) { Write-Host "Python 3.11+ was not found."; exit 1 }
    }
    Write-Host "Creating the Python environment in $venv ..."
    & $py -m venv $venv
    if ($LASTEXITCODE) { exit 1 }
}
Write-Host "Checking dependencies ..."
& (Join-Path $venv "Scripts\python.exe") -m pip install -q --disable-pip-version-check -r (Join-Path $root "requirements.txt")
if ($LASTEXITCODE) { Write-Host "Could not install the dependencies (no internet?)."; exit 1 }

# Efia's own exe: under pythonw.exe Task Manager and docks would show "Python"
$exe = & (Join-Path $venv "Scripts\python.exe") (Join-Path $root "app\system\winexe.py")
if ($LASTEXITCODE -or -not $exe) { $exe = $pyw }

# the window is drawn by WebView2: part of Windows 11, may be missing on Windows 10
$wv = "Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
if (-not ("HKLM:\SOFTWARE\WOW6432Node\$wv", "HKLM:\SOFTWARE\$wv", "HKCU:\Software\$wv" | Where-Object { (Get-ItemProperty $_ -ErrorAction SilentlyContinue).pv })) {
    Install-WithWinget "Microsoft.EdgeWebView2Runtime" "Microsoft WebView2" "https://developer.microsoft.com/microsoft-edge/webview2/"
}
# Ollama and the models are offered by Efia itself on the first start

# remove shortcuts left from the old names
foreach ($name in "LocalMind", "Orin") {
    foreach ($dir in "Programs", "Desktop") {
        $old = Join-Path ([Environment]::GetFolderPath($dir)) "$name.lnk"
        # only our own: it starts main.py from this folder
        if ((Test-Path $old) -and (New-Object -ComObject WScript.Shell).CreateShortcut($old).Arguments -like "*$(Join-Path $root 'main.py')*") { Remove-Item $old }
    }
}

# The shortcut carries the same AppUserModelID the app sets on itself (main.py APP_ID),
# so Windows shows Efia's icon on the taskbar instead of Python's.
$appId = "Efia.Desktop"
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;

[ComImport, Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
interface IPropertyStore {
    int GetCount(out uint c);
    int GetAt(uint i, out PROPERTYKEY k);
    int GetValue(ref PROPERTYKEY k, out PROPVARIANT v);
    int SetValue(ref PROPERTYKEY k, ref PROPVARIANT v);
    int Commit();
}
[StructLayout(LayoutKind.Sequential, Pack = 4)] struct PROPERTYKEY { public Guid fmtid; public uint pid; }
[StructLayout(LayoutKind.Explicit)] struct PROPVARIANT { [FieldOffset(0)] public ushort vt; [FieldOffset(8)] public IntPtr p; }

public static class EfiaShortcut {
    [DllImport("shell32.dll", CharSet = CharSet.Unicode)]
    static extern int SHGetPropertyStoreFromParsingName(string path, IntPtr pbc, int flags, ref Guid riid, out IPropertyStore ps);

    public static void SetAppId(string lnk, string id) {
        Guid iid = new Guid("886D8EEB-8CF2-4446-8D02-CDBA1DBDCF99");
        IPropertyStore ps;
        Marshal.ThrowExceptionForHR(SHGetPropertyStoreFromParsingName(lnk, IntPtr.Zero, 2, ref iid, out ps)); // GPS_READWRITE
        PROPERTYKEY key = new PROPERTYKEY { fmtid = new Guid("9F4C2855-9F79-4B39-A8D0-E1D42DE1D5F3"), pid = 5 }; // System.AppUserModel.ID
        PROPVARIANT v = new PROPVARIANT { vt = 31, p = Marshal.StringToCoTaskMemUni(id) }; // VT_LPWSTR
        try {
            Marshal.ThrowExceptionForHR(ps.SetValue(ref key, ref v));
            Marshal.ThrowExceptionForHR(ps.Commit());
        } finally {
            Marshal.FreeCoTaskMem(v.p);
            Marshal.ReleaseComObject(ps);
        }
    }
}
"@ -ErrorAction SilentlyContinue

$shell = New-Object -ComObject WScript.Shell
$targets = @(
    (Join-Path ([Environment]::GetFolderPath("Programs")) "Efia.lnk"),
    (Join-Path ([Environment]::GetFolderPath("Desktop")) "Efia.lnk")
)
# an app pinned to the taskbar keeps its own copy of the shortcut: update it too
# (pinned under the old name it stays "Orin" in the tooltip until it is pinned again)
foreach ($name in "Efia", "Orin") {
    $pinned = Join-Path $env:APPDATA "Microsoft\Internet Explorer\Quick Launch\User Pinned\TaskBar\$name.lnk"
    if (Test-Path $pinned) { $targets += $pinned }
}
foreach ($lnkPath in $targets) {
    $lnk = $shell.CreateShortcut($lnkPath)
    $lnk.TargetPath = $exe
    $lnk.Arguments = "`"$(Join-Path $root 'main.py')`""
    $lnk.WorkingDirectory = $root
    $lnk.IconLocation = (Join-Path $root "static\petals.ico") + ",0"
    $lnk.Description = "Efia - local AI chat"
    $lnk.Save()
    [EfiaShortcut]::SetAppId($lnkPath, $appId)
    Write-Host "Created $lnkPath"
}
