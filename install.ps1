#!/usr/bin/env pwsh
$ErrorActionPreference = "Stop"

$Repo = if ($env:WCD_REPO) { $env:WCD_REPO } else { "muzijin701/wechat-channels-downloader" }
$InstallDir = if ($env:WCD_INSTALL_DIR) { $env:WCD_INSTALL_DIR } else { Join-Path $env:LOCALAPPDATA "Programs\wechat-channels-downloader" }
$LocalArchive = $env:WCD_ARCHIVE
$NoModifyPath = $env:WCD_NO_MODIFY_PATH -eq "1"

if ($InstallDir.Contains(";")) {
    throw "Install directory cannot contain ';' on Windows: $InstallDir"
}

$archRaw = if ($env:PROCESSOR_ARCHITEW6432) { $env:PROCESSOR_ARCHITEW6432 } else { $env:PROCESSOR_ARCHITECTURE }
if ($archRaw -eq "ARM64") {
    $Arch = "arm64"
} elseif ($archRaw -eq "AMD64" -or $archRaw -eq "x86_64") {
    $Arch = "x86_64"
} else {
    throw "Unsupported Windows architecture '$archRaw'. Only x86_64 and ARM64 (with x64 emulation) are supported."
}

$TempDir = Join-Path ([System.IO.Path]::GetTempPath()) ("wcd-install-" + [System.Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $TempDir | Out-Null

try {
    if ($LocalArchive) {
        $ArchivePath = (Resolve-Path $LocalArchive).Path
    } else {
        $ReleaseApi = "https://api.github.com/repos/$Repo/releases/latest"
        Write-Host "Fetching latest release metadata from $Repo..."
        $Release = Invoke-RestMethod -Uri $ReleaseApi -Headers @{ "User-Agent" = "wechat-channels-downloader-installer" }
        $Pattern = "windows-$Arch\.zip$"
        $Asset = $Release.assets | Where-Object { $_.name -match $Pattern } | Select-Object -First 1
        if (-not $Asset -and $Arch -eq "arm64") {
            $SupportsX64Emulation = [System.Environment]::Is64BitOperatingSystem -and ([System.Environment]::OSVersion.Version.Build -ge 22000)
            if ($SupportsX64Emulation) {
                $Asset = $Release.assets | Where-Object { $_.name -match "windows-x86_64\.zip$" } | Select-Object -First 1
                if ($Asset) {
                    Write-Host "Notice: No native windows-arm64 release asset found; falling back to $($Asset.name) via Windows x64 emulation."
                }
            }
            if (-not $Asset) {
                throw "No compatible Windows ARM64 release asset found in latest release of $Repo, and x64 emulation fallback is unavailable on this system."
            }
        }
        if (-not $Asset) {
            throw "No Windows release asset matching '$Pattern' found in latest release of $Repo."
        }
        $SumsAsset = $Release.assets | Where-Object { $_.name -eq "SHA256SUMS.txt" } | Select-Object -First 1
        if (-not $SumsAsset) {
            throw "No SHA256SUMS.txt asset found in latest release of $Repo."
        }

        $ArchivePath = Join-Path $TempDir $Asset.name
        $SumsPath = Join-Path $TempDir "SHA256SUMS.txt"
        Write-Host "Downloading $($Asset.name)..."
        Invoke-WebRequest -Uri $Asset.browser_download_url -OutFile $ArchivePath
        Invoke-WebRequest -Uri $SumsAsset.browser_download_url -OutFile $SumsPath

        $ExpectedHash = $null
        foreach ($line in (Get-Content -Path $SumsPath -Encoding UTF8)) {
            if ($line -match '^\s*([0-9a-fA-F]{64})\s+\*?(.+?)\s*$') {
                if ($Matches[2] -eq $Asset.name) {
                    $ExpectedHash = $Matches[1].ToLowerInvariant()
                    break
                }
            }
        }
        if (-not $ExpectedHash) {
            throw "Checksum entry for '$($Asset.name)' not found in SHA256SUMS.txt."
        }
        $ActualHash = (Get-FileHash -Algorithm SHA256 -Path $ArchivePath).Hash.ToLowerInvariant()
        if ($ActualHash -ne $ExpectedHash) {
            throw "SHA256 verification failed for $($Asset.name): expected $ExpectedHash, got $ActualHash."
        }
        Write-Host "Verified SHA256 checksum."
    }

    $ExtractDir = Join-Path $TempDir "unpacked"
    New-Item -ItemType Directory -Force -Path $ExtractDir | Out-Null
    Write-Host "Extracting archive..."
    Expand-Archive -Path $ArchivePath -DestinationPath $ExtractDir -Force

    $topEntries = @(Get-ChildItem -Force -LiteralPath $ExtractDir)
    $SourceRoot = if ($topEntries.Count -eq 1 -and $topEntries[0].PSIsContainer -and -not (Test-Path -LiteralPath (Join-Path $ExtractDir "wechat-channels-downloader.exe"))) {
        $topEntries[0].FullName
    } else {
        $ExtractDir
    }

    if (-not (Test-Path -LiteralPath (Join-Path $SourceRoot "wechat-channels-downloader.exe") -PathType Leaf)) {
        throw "Archive verification failed: wechat-channels-downloader.exe not found in extracted package."
    }

    $Target = [System.IO.DirectoryInfo]($ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir))
    if (-not $Target.Parent) {
        throw "Use a dedicated installation subdirectory instead of the root directory."
    }
    New-Item -ItemType Directory -Force -Path $Target.Parent.FullName | Out-Null
    $InstallDir = Join-Path $Target.Parent.FullName $Target.Name
    $BackupDir = $null
    $AllowedEntries = @(
        "wechat-channels-downloader.exe",
        "wcd.cmd",
        "_internal",
        "readme.md",
        "readme.en.md",
        ".wechat-channels-downloader-install"
    )
    if (Test-Path -LiteralPath $InstallDir) {
        $Existing = Get-Item -LiteralPath $InstallDir -Force
        if (-not $Existing.PSIsContainer -or ($Existing.Attributes -band [System.IO.FileAttributes]::ReparsePoint)) {
            throw "Install path '$InstallDir' must be a directory that is not a link."
        }
        foreach ($item in (Get-ChildItem -Force -LiteralPath $InstallDir)) {
            if ($AllowedEntries -notcontains $item.Name.ToLowerInvariant()) {
                throw "Refusing to overwrite directory '$InstallDir' containing unrelated entry '$($item.Name)'. Use a dedicated subdirectory."
            }
        }
        $BackupDir = "$InstallDir.bak-$([Guid]::NewGuid().ToString('N').Substring(0, 8))"
        [System.IO.Directory]::Move($InstallDir, $BackupDir)
    }

    Write-Host "Installing to $InstallDir..."
    $CreatedInstallDir = $false
    try {
        New-Item -ItemType Directory -Path $InstallDir | Out-Null
        $CreatedInstallDir = $true
        foreach ($item in (Get-ChildItem -Force -LiteralPath $SourceRoot)) {
            Copy-Item -LiteralPath $item.FullName -Destination $InstallDir -Recurse -Force
        }
        $MarkerPath = Join-Path $InstallDir ".wechat-channels-downloader-install"
        if (-not (Test-Path -LiteralPath $MarkerPath)) {
            Set-Content -LiteralPath $MarkerPath -Value "wechat-channels-downloader" -Encoding UTF8
        }
        $AliasPath = Join-Path $InstallDir "wcd.cmd"
        Set-Content -LiteralPath $AliasPath -Value "@echo off`r`n`"%~dp0wechat-channels-downloader.exe`" %*" -Encoding Ascii
        $ExePath = Join-Path $InstallDir "wechat-channels-downloader.exe"
        if (-not (Test-Path -LiteralPath $ExePath -PathType Leaf)) {
            throw "Installation verification failed: $ExePath not found."
        }
    } catch {
        try {
            if ($CreatedInstallDir) {
                Remove-Item -LiteralPath $InstallDir -Recurse -Force
            }
            if ($BackupDir) {
                [System.IO.Directory]::Move($BackupDir, $InstallDir)
            }
        } catch {
            throw "Installation rollback failed for '$InstallDir' (backup: '$BackupDir'): $($_.Exception.Message)"
        }
        throw
    }
    if ($BackupDir) {
        Remove-Item -LiteralPath $BackupDir -Recurse -Force
    }

    if (-not $NoModifyPath) {
        $UserPath = [Environment]::GetEnvironmentVariable("Path", "User")
        $Entries = @()
        if ($UserPath) {
            $Entries = $UserPath -split ";" | Where-Object { $_ -ne "" }
        }
        $AlreadyInPath = $Entries | Where-Object { $_.TrimEnd("\") -ieq $InstallDir.TrimEnd("\") }
        if (-not $AlreadyInPath) {
            $NewPath = ($Entries + $InstallDir) -join ";"
            [Environment]::SetEnvironmentVariable("Path", $NewPath, "User")
            Write-Host "Added $InstallDir to User PATH. Restart your terminal to pick up PATH changes."
        }
    }

    Write-Host "Installed wechat-channels-downloader successfully!"
    Write-Host "Program directory: $InstallDir"
    Write-Host "Data directory:    $HOME\.wechat-channels-downloader"
    Write-Host "Run: wechat-channels-downloader (or short alias: wcd)"
} finally {
    if (Test-Path -LiteralPath $TempDir) {
        Remove-Item -LiteralPath $TempDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
