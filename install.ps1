# One-line installer for Windows:
#   irm https://raw.githubusercontent.com/sonaneir/Efia/main/install.ps1 | iex
# Puts Efia into your home folder (another place: $env:EFIA_DIR) and runs install_shortcuts.ps1.
& {
    $ErrorActionPreference = "Stop"
    $ProgressPreference = "SilentlyContinue"  # the progress bar makes Windows PowerShell download many times slower
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $repo = if ($env:EFIA_REPO) { $env:EFIA_REPO } else { "https://github.com/sonaneir/Efia" }
    $dir = if ($env:EFIA_DIR) { $env:EFIA_DIR } else { Join-Path $env:USERPROFILE "Efia" }

    if (Test-Path (Join-Path $dir "main.py")) {
        Write-Host "Efia is already in $dir, setting it up again. New versions come with the update button in the app."
    } elseif ((Test-Path $dir) -and (Get-ChildItem $dir -Force | Select-Object -First 1)) {
        Write-Host "$dir exists and is not Efia. Choose another place: `$env:EFIA_DIR = 'D:\Efia'"; return
    } elseif (Get-Command git -ErrorAction SilentlyContinue) {
        Write-Host "Downloading Efia into $dir ..."
        git clone -q $repo $dir
        if ($LASTEXITCODE) { Write-Host "Could not download Efia."; return }
    } else {
        Write-Host "Downloading Efia into $dir ..."
        $tmp = Join-Path $env:TEMP ("efia-" + [guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory $tmp | Out-Null
        Invoke-WebRequest -UseBasicParsing "https://codeload.github.com/sonaneir/Efia/zip/refs/heads/main" -OutFile "$tmp\efia.zip"
        Expand-Archive "$tmp\efia.zip" $tmp
        if (Test-Path $dir) { Remove-Item $dir }  # it is empty, see above
        Move-Item (Get-ChildItem $tmp -Directory | Select-Object -First 1).FullName $dir
        Remove-Item "$tmp\efia.zip"
    }
    powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $dir "install_shortcuts.ps1")
    if ($LASTEXITCODE) { Write-Host "Setup did not finish, see the message above."; return }
    Write-Host "Done. Open Efia from the Start menu."
}
