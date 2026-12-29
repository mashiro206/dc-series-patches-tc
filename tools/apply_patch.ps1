<#
.SYNOPSIS
    D.C. Series zh-TW Binary Patch Installer & Restorer (No Python Required)
.DESCRIPTION
    Pure Windows PowerShell 5.1 / 7+ installer using official xdelta3.exe (Apache 2.0).
    Supports interactive drag-and-drop, spaces/CJK paths, base SHA256 verification,
    automatic backup before patching, output SHA256 verification, and 1-click restore.
#>
[CmdletBinding()]
param(
    [string]$Game = "",
    [string]$GameDir = "",
    [string]$PatchDir = "",
    [string]$PatchZip = "",
    [string]$OutputDir = "",
    [string]$Xdelta3Path = "",
    [switch]$CopyKept,
    [switch]$DryRun,
    [switch]$Restore,
    [switch]$SkipBackup,
    [switch]$ForceBase,
    [switch]$NonInteractive
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

try {
    [Console]::OutputEncoding = [System.Text.Encoding]::UTF8
} catch { }

$BACKUP_ROOT_NAME = "_zhtw_backup"
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path

function Clean-PathInput([string]$raw) {
    if ($null -eq $raw) { return "" }
    $s = $raw.Trim()
    if (($s.StartsWith('"') -and $s.EndsWith('"')) -or ($s.StartsWith("'") -and $s.EndsWith("'"))) {
        if ($s.Length -ge 2) {
            $s = $s.Substring(1, $s.Length - 2)
        }
    }
    return $s.Trim()
}

function Get-FileSha256([string]$path) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $fs = [System.IO.File]::Open($path, [System.IO.FileMode]::Open, [System.IO.FileAccess]::Read, [System.IO.FileShare]::Read)
    try {
        $bytes = $sha.ComputeHash($fs)
        return ([System.BitConverter]::ToString($bytes) -replace '-', '').ToLowerInvariant()
    } finally {
        $fs.Dispose()
        $sha.Dispose()
    }
}

function Ensure-ParentDir([string]$filePath) {
    $parent = [System.IO.Path]::GetDirectoryName($filePath)
    if ($parent -and -not [System.IO.Directory]::Exists($parent)) {
        [System.IO.Directory]::CreateDirectory($parent) | Out-Null
    }
}

function Clear-ReadOnly([string]$filePath) {
    if ([System.IO.File]::Exists($filePath)) {
        $attr = [System.IO.File]::GetAttributes($filePath)
        if ($attr -band [System.IO.FileAttributes]::ReadOnly) {
            [System.IO.File]::SetAttributes($filePath, ($attr -bxor [System.IO.FileAttributes]::ReadOnly))
        }
    }
}

function Is-PureAscii([string]$text) {
    foreach ($ch in $text.ToCharArray()) {
        if ([int]$ch -gt 127) { return $false }
    }
    return $true
}

function Build-CaseInsensitiveIndex([string]$rootDir) {
    $rootFull = [System.IO.Path]::GetFullPath($rootDir).TrimEnd('\', '/')
    $idx = @{}
    $prefixLen = $rootFull.Length + 1
    $stack = New-Object System.Collections.Generic.Stack[string]
    $stack.Push($rootFull)
    while ($stack.Count -gt 0) {
        $cur = $stack.Pop()
        try {
            foreach ($dir in [System.IO.Directory]::GetDirectories($cur)) {
                $name = [System.IO.Path]::GetFileName($dir)
                if ($name -ieq $BACKUP_ROOT_NAME) { continue }
                $stack.Push($dir)
            }
            foreach ($file in [System.IO.Directory]::GetFiles($cur)) {
                $rel = $file.Substring($prefixLen).Replace('\', '/')
                $idx[$rel.ToLowerInvariant()] = $file
            }
        } catch {
            Write-Warning "Cannot enumerate directory: $cur ($($_.Exception.Message))"
        }
    }
    return $idx
}

function Resolve-RelFile([string]$rootDir, [string]$relPosix, [hashtable]$ciIndex) {
    $relNative = $relPosix.Replace('/', '\')
    $direct = [System.IO.Path]::Combine($rootDir, $relNative)
    if ([System.IO.File]::Exists($direct)) { return $direct }
    $key = $relPosix.Replace('\', '/').ToLowerInvariant()
    if ($ciIndex.ContainsKey($key)) { return $ciIndex[$key] }
    return $null
}

function Find-Xdelta3([string]$explicit, [string]$patchRoot) {
    $cands = New-Object System.Collections.Generic.List[string]
    if ($explicit) { $cands.Add($explicit) }
    if ($patchRoot) {
        $cands.Add([System.IO.Path]::Combine($patchRoot, "xdelta3.exe"))
        $cands.Add([System.IO.Path]::Combine($patchRoot, "bin\xdelta3.exe"))
    }
    $cands.Add([System.IO.Path]::Combine($SCRIPT_DIR, "xdelta3.exe"))
    $cands.Add([System.IO.Path]::Combine($SCRIPT_DIR, "bin\xdelta3.exe"))
    $cmd = Get-Command "xdelta3.exe" -ErrorAction SilentlyContinue
    if ($cmd) { $cands.Add($cmd.Source) }
    $cmd2 = Get-Command "xdelta3" -ErrorAction SilentlyContinue
    if ($cmd2) { $cands.Add($cmd2.Source) }

    foreach ($c in $cands) {
        if ($c -and [System.IO.File]::Exists($c)) {
            return [System.IO.Path]::GetFullPath($c)
        }
    }
    throw "xdelta3.exe not found. Keep xdelta3.exe beside apply_patch.ps1 or inside tools\bin\."
}

function Invoke-XdeltaDecode([string]$xdExe, [string]$srcFile, [string]$deltaFile, [string]$outFile, [string]$asciiTempDir) {
    Ensure-ParentDir $outFile
    $useSrc = $srcFile
    $useDelta = $deltaFile
    $useOut = $outFile
    $cleanupSrc = $false
    $cleanupDelta = $false
    $moveOut = $false

    try {
        if (-not (Is-PureAscii $srcFile)) {
            $useSrc = [System.IO.Path]::Combine($asciiTempDir, "xd_src_" + [System.Guid]::NewGuid().ToString("N") + ".bin")
            [System.IO.File]::Copy($srcFile, $useSrc, $true)
            $cleanupSrc = $true
        }
        if (-not (Is-PureAscii $deltaFile)) {
            $useDelta = [System.IO.Path]::Combine($asciiTempDir, "xd_dlt_" + [System.Guid]::NewGuid().ToString("N") + ".xdelta")
            [System.IO.File]::Copy($deltaFile, $useDelta, $true)
            $cleanupDelta = $true
        }
        if (-not (Is-PureAscii $outFile)) {
            $useOut = [System.IO.Path]::Combine($asciiTempDir, "xd_out_" + [System.Guid]::NewGuid().ToString("N") + ".bin")
            $moveOut = $true
        }

        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $xdExe
        $psi.Arguments = "-d -f -s `"$useSrc`" `"$useDelta`" `"$useOut`""
        $psi.UseShellExecute = $false
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        $psi.CreateNoWindow = $true

        $proc = [System.Diagnostics.Process]::Start($psi)
        $stdErr = $proc.StandardError.ReadToEnd()
        $stdOut = $proc.StandardOutput.ReadToEnd()
        $proc.WaitForExit()
        if ($proc.ExitCode -ne 0) {
            throw "xdelta3 failed (exit $($proc.ExitCode)) for '$([System.IO.Path]::GetFileName($deltaFile))': $stdErr $stdOut"
        }

        if ($moveOut) {
            Clear-ReadOnly $outFile
            if ([System.IO.File]::Exists($outFile)) { [System.IO.File]::Delete($outFile) }
            [System.IO.File]::Move($useOut, $outFile)
        }
    } finally {
        if ($cleanupSrc -and [System.IO.File]::Exists($useSrc)) { [System.IO.File]::Delete($useSrc) }
        if ($cleanupDelta -and [System.IO.File]::Exists($useDelta)) { [System.IO.File]::Delete($useDelta) }
    }
}

function Expand-ZipSafe([string]$zipPath, [string]$destDir) {
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $destFull = [System.IO.Path]::GetFullPath($destDir)
    [System.IO.Directory]::CreateDirectory($destFull) | Out-Null
    $za = [System.IO.Compression.ZipFile]::OpenRead($zipPath)
    try {
        foreach ($entry in $za.Entries) {
            if ([string]::IsNullOrEmpty($entry.Name)) { continue }
            $target = [System.IO.Path]::GetFullPath([System.IO.Path]::Combine($destFull, $entry.FullName.Replace('/', '\')))
            if (-not $target.StartsWith($destFull.TrimEnd('\') + '\', [System.StringComparison]::OrdinalIgnoreCase)) {
                throw "Unsafe path inside zip archive: $($entry.FullName)"
            }
            Ensure-ParentDir $target
            [System.IO.Compression.ZipFileExtensions]::ExtractToFile($entry, $target, $true)
        }
    } finally {
        $za.Dispose()
    }
}

function New-AsciiTempDir([string]$prefix) {
    # Ensure temp dir path is strictly ASCII for xdelta3 compatibility even if user profile has CJK chars
    $base = [System.IO.Path]::GetTempPath()
    if (-not (Is-PureAscii $base)) {
        $drive = [System.Environment]::GetEnvironmentVariable("SystemDrive")
        if (-not $drive) { $drive = "C:" }
        $base = "$drive\Temp"
    }
    $dir = [System.IO.Path]::Combine($base, ($prefix + "_" + [System.Guid]::NewGuid().ToString("N").Substring(0, 10)))
    [System.IO.Directory]::CreateDirectory($dir) | Out-Null
    return $dir
}

function Invoke-Restore([string]$gameId, [string]$gameDirPath, [bool]$isDryRun) {
    $backupDir = [System.IO.Path]::Combine($gameDirPath, $BACKUP_ROOT_NAME, $gameId)
    $indexPath = [System.IO.Path]::Combine($backupDir, "restore_index.json")
    if (-not [System.IO.File]::Exists($indexPath)) {
        Write-Host "[ERROR] 找不到備份索引檔：$indexPath" -ForegroundColor Red
        return 2
    }

    $data = [System.IO.File]::ReadAllText($indexPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
    $restored = 0
    $removed = 0
    $errors = 0

    foreach ($item in $data.overwritten) {
        $rel = [string]$item.target_path
        $bakFile = [System.IO.Path]::Combine($backupDir, "files", $rel.Replace('/', '\'))
        $dstFile = [System.IO.Path]::Combine($gameDirPath, $rel.Replace('/', '\'))
        $expected = [string]$item.original_sha256

        if (-not [System.IO.File]::Exists($bakFile)) {
            Write-Host "[ERROR] 遺失備份檔：$bakFile" -ForegroundColor Red
            $errors++
            continue
        }
        if ($isDryRun) {
            $restored++
            continue
        }
        Ensure-ParentDir $dstFile
        Clear-ReadOnly $dstFile
        [System.IO.File]::Copy($bakFile, $dstFile, $true)
        $actual = Get-FileSha256 $dstFile
        if ($actual -ne $expected) {
            Write-Host "[ERROR] 還原雜湊不符：$rel" -ForegroundColor Red
            $errors++
        } else {
            $restored++
        }
    }

    foreach ($relObj in $data.created) {
        $rel = [string]$relObj
        $dstFile = [System.IO.Path]::Combine($gameDirPath, $rel.Replace('/', '\'))
        if ([System.IO.File]::Exists($dstFile)) {
            if ($isDryRun) {
                $removed++
                continue
            }
            Clear-ReadOnly $dstFile
            [System.IO.File]::Delete($dstFile)
            $removed++
        }
    }

    if ($errors -eq 0) {
        Write-Host ("[SUCCESS] 還原完成：restored={0}, removed_created={1}, errors=0" -f $restored, $removed) -ForegroundColor Green
        Write-Host "備份資料夾保留於：$backupDir"
        return 0
    } else {
        Write-Host ("[ERROR] 還原失敗：restored={0}, removed_created={1}, errors={2}" -f $restored, $removed, $errors) -ForegroundColor Red
        return 3
    }
}

function Invoke-Apply(
    [string]$gameDirPath,
    [string]$patchRoot,
    [string]$zipPath,
    [string]$expectedGameId,
    [string]$outDirPath,
    [string]$xdOverride,
    [bool]$doCopyKept,
    [bool]$isDryRun,
    [bool]$noBackup,
    [bool]$allowMismatch
) {
    if (-not [System.IO.Directory]::Exists($gameDirPath)) {
        Write-Host "[ERROR] 找不到遊戲目錄：$gameDirPath" -ForegroundColor Red
        return 2
    }

    $tmpRoot = New-AsciiTempDir "dc_zhtw_ps"
    try {
        $workDir = $patchRoot
        if ($zipPath) {
            if (-not [System.IO.File]::Exists($zipPath)) {
                Write-Host "[ERROR] 找不到補丁壓縮包：$zipPath" -ForegroundColor Red
                return 2
            }
            Write-Host "正在解壓縮補丁包：$zipPath ..."
            $workDir = [System.IO.Path]::Combine($tmpRoot, "pkg")
            Expand-ZipSafe $zipPath $workDir
        }

        $manifestPath = [System.IO.Path]::Combine($workDir, "patch_manifest.json")
        if (-not [System.IO.File]::Exists($manifestPath)) {
            Write-Host "[ERROR] 找不到 patch_manifest.json（請確認補丁資料夾是否完整）：$workDir" -ForegroundColor Red
            return 2
        }

        $xdExe = Find-Xdelta3 $xdOverride $workDir
        $manifest = [System.IO.File]::ReadAllText($manifestPath, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
        $gameId = [string]$manifest.game_id

        if ($expectedGameId -and ($expectedGameId.ToLowerInvariant() -ne $gameId.ToLowerInvariant())) {
            Write-Host "[ERROR] 補丁 game_id '$gameId' 與指定 '$expectedGameId' 不符。" -ForegroundColor Red
            return 2
        }

        $entries = @($manifest.entries)
        Write-Host ""
        Write-Host "作品：$($manifest.title) ($gameId) v$($manifest.version)" -ForegroundColor Cyan
        Write-Host "需求基底：$($manifest.base_edition)"
        Write-Host "項目數量：$($entries.Count) | xdelta3：$xdExe"
        Write-Host "[1/3] 正在核對基底遊戲檔案與 SHA256 雜湊..."

        $ciIndex = Build-CaseInsensitiveIndex $gameDirPath
        $resolvedSources = @{}
        $missing = New-Object System.Collections.Generic.List[string]
        $mismatches = New-Object System.Collections.Generic.List[string]

        for ($i = 0; $i -lt $entries.Count; $i++) {
            $e = $entries[$i]
            $srcRel = [string]$e.source_path
            $srcPath = Resolve-RelFile $gameDirPath $srcRel $ciIndex
            if ($null -eq $srcPath) {
                $missing.Add($srcRel)
                continue
            }
            $resolvedSources[$i] = $srcPath
            $actualSha = Get-FileSha256 $srcPath
            if ($actualSha -ne ([string]$e.source_sha256).ToLowerInvariant()) {
                $mismatches.Add("$srcRel`n    expected: $($e.source_sha256)`n    actual:   $actualSha")
            }
        }

        if ($missing.Count -gt 0) {
            Write-Host "[ERROR] 缺少 $($missing.Count) 個必要基底檔案：" -ForegroundColor Red
            $show = [Math]::Min(15, $missing.Count)
            for ($i = 0; $i -lt $show; $i++) { Write-Host "  - $($missing[$i])" -ForegroundColor Red }
            if ($missing.Count -gt $show) { Write-Host "  ... 尚有 $($missing.Count - $show) 個" -ForegroundColor Red }
            return 4
        }

        if ($mismatches.Count -gt 0) {
            Write-Host "[ERROR] 基底 SHA256 不符（共 $($mismatches.Count) 檔）：" -ForegroundColor Red
            $show = [Math]::Min(10, $mismatches.Count)
            for ($i = 0; $i -lt $show; $i++) { Write-Host "  - $($mismatches[$i])" -ForegroundColor Red }
            if ($mismatches.Count -gt $show) { Write-Host "  ... 尚有 $($mismatches.Count - $show) 個" -ForegroundColor Red }
            if (-not $allowMismatch) {
                Write-Host "已中止安裝以保護原檔，請確認您的遊戲為支援之乾淨版本。" -ForegroundColor Yellow
                return 5
            }
            Write-Host "[WARN] 因指定 -ForceBase，繼續套用。" -ForegroundColor Yellow
        }

        $nDelta = ($entries | Where-Object { $_.action -eq "xdelta" } | Measure-Object).Count
        $nKeep = ($entries | Where-Object { $_.action -eq "keep_source" } | Measure-Object).Count
        Write-Host "  OK：全部 $($entries.Count)/$($entries.Count) 個基底檔案驗證通過。" -ForegroundColor Green

        if ($isDryRun) {
            Write-Host "[DRY-RUN] 準備就緒：$nDelta 個 .xdelta 差分檔、$nKeep 個未變動基底檔（未寫入任何檔案）。" -ForegroundColor Green
            return 0
        }

        Write-Host "[2/3] 正在重建繁中化檔案並驗證輸出 SHA256..."
        $stageDir = [System.IO.Path]::Combine($tmpRoot, "staged")
        [System.IO.Directory]::CreateDirectory($stageDir) | Out-Null

        for ($i = 0; $i -lt $entries.Count; $i++) {
            $e = $entries[$i]
            $action = [string]$e.action
            $tgtRel = [string]$e.target_path
            $srcPath = [string]$resolvedSources[$i]
            $stagedOut = [System.IO.Path]::Combine($stageDir, $tgtRel.Replace('/', '\'))

            if ($action -eq "xdelta") {
                $deltaRel = [string]$e.patch_file
                $deltaPath = [System.IO.Path]::Combine($workDir, $deltaRel.Replace('/', '\'))
                if (-not [System.IO.File]::Exists($deltaPath)) {
                    Write-Host "[ERROR] 補丁包缺少差分檔：$deltaRel" -ForegroundColor Red
                    return 6
                }
                $dSha = Get-FileSha256 $deltaPath
                if ($dSha -ne ([string]$e.patch_sha256).ToLowerInvariant()) {
                    Write-Host "[ERROR] 差分檔已損毀：$deltaRel" -ForegroundColor Red
                    return 6
                }
                Invoke-XdeltaDecode $xdExe $srcPath $deltaPath $stagedOut $tmpRoot
                $outSha = Get-FileSha256 $stagedOut
                if ($outSha -ne ([string]$e.target_sha256).ToLowerInvariant()) {
                    Write-Host "[ERROR] 輸出 SHA256 不符：$tgtRel" -ForegroundColor Red
                    return 7
                }
            } elseif ($action -eq "keep_source") {
                if ($doCopyKept) {
                    Ensure-ParentDir $stagedOut
                    [System.IO.File]::Copy($srcPath, $stagedOut, $true)
                    $outSha = Get-FileSha256 $stagedOut
                    if ($outSha -ne ([string]$e.target_sha256).ToLowerInvariant()) {
                        Write-Host "[ERROR] 保留檔 SHA256 不符：$tgtRel" -ForegroundColor Red
                        return 7
                    }
                }
            } else {
                Write-Host "[ERROR] 未知動作：$action ($tgtRel)" -ForegroundColor Red
                return 6
            }
        }
        Write-Host "  OK：$nDelta 個差分檔重建驗證通過、$nKeep 個原版未改檔已確認。" -ForegroundColor Green

        $inPlace = [string]::IsNullOrEmpty($outDirPath)
        $destRoot = if ($inPlace) { [System.IO.Path]::GetFullPath($gameDirPath) } else { [System.IO.Path]::GetFullPath($outDirPath) }
        Write-Host "[3/3] 正在寫入至 $destRoot ..."

        $backupDir = [System.IO.Path]::Combine($gameDirPath, $BACKUP_ROOT_NAME, $gameId)
        $overwrittenList = New-Object System.Collections.Generic.List[object]
        $createdList = New-Object System.Collections.Generic.List[string]

        if ($inPlace -and -not $noBackup) {
            [System.IO.Directory]::CreateDirectory([System.IO.Path]::Combine($backupDir, "files")) | Out-Null
        }

        $installed = 0
        foreach ($e in $entries) {
            if (($e.action -eq "keep_source") -and (-not $doCopyKept)) { continue }
            $tgtRel = [string]$e.target_path
            $stagedOut = [System.IO.Path]::Combine($stageDir, $tgtRel.Replace('/', '\'))
            $dstFile = [System.IO.Path]::Combine($destRoot, $tgtRel.Replace('/', '\'))

            if ($inPlace -and -not $noBackup) {
                if ([System.IO.File]::Exists($dstFile)) {
                    $bakFile = [System.IO.Path]::Combine($backupDir, "files", $tgtRel.Replace('/', '\'))
                    if (-not [System.IO.File]::Exists($bakFile)) {
                        Ensure-ParentDir $bakFile
                        [System.IO.File]::Copy($dstFile, $bakFile, $true)
                        $overwrittenList.Add(@{
                            target_path = $tgtRel
                            original_sha256 = (Get-FileSha256 $dstFile)
                        })
                    }
                } else {
                    $createdList.Add($tgtRel)
                }
            }

            Ensure-ParentDir $dstFile
            Clear-ReadOnly $dstFile
            [System.IO.File]::Copy($stagedOut, $dstFile, $true)
            $finalSha = Get-FileSha256 $dstFile
            if ($finalSha -ne ([string]$e.target_sha256).ToLowerInvariant()) {
                Write-Host "[ERROR] 寫入後最終 SHA256 不符：$tgtRel" -ForegroundColor Red
                return 8
            }
            $installed++
        }

        if ($inPlace -and -not $noBackup) {
            $idxPath = [System.IO.Path]::Combine($backupDir, "restore_index.json")
            if (-not [System.IO.File]::Exists($idxPath)) {
                $idxObj = [ordered]@{
                    game_id = $gameId
                    version = [string]$manifest.version
                    overwritten = $overwrittenList
                    created = $createdList
                }
                $idxJson = $idxObj | ConvertTo-Json -Depth 6
                [System.IO.File]::WriteAllText($idxPath, $idxJson + "`n", (New-Object System.Text.UTF8Encoding($false)))
            }
        }

        Write-Host ""
        Write-Host "[SUCCESS] 安裝完成！已驗證 $installed 個檔案 -> $destRoot" -ForegroundColor Green
        if ($inPlace -and -not $noBackup) {
            Write-Host "原檔備份：$backupDir"
        }
        if ($manifest.font_requirement) {
            Write-Host "字型說明：$($manifest.font_requirement)"
        }
        if ($manifest.launch_note) {
            Write-Host "啟動方式：$($manifest.launch_note)"
        }
        return 0
    } finally {
        if ([System.IO.Directory]::Exists($tmpRoot)) {
            try {
                [System.IO.Directory]::Delete($tmpRoot, $true)
            } catch { }
        }
    }
}

# === Entry point ===
$cleanGameDir = Clean-PathInput $GameDir
$cleanPatchDir = Clean-PathInput $PatchDir
$cleanPatchZip = Clean-PathInput $PatchZip
$cleanOutDir = Clean-PathInput $OutputDir
$cleanXd = Clean-PathInput $Xdelta3Path

# CLI mode
if ($cleanGameDir) {
    if ($Restore) {
        if (-not $Game) {
            $localMf = [System.IO.Path]::Combine($SCRIPT_DIR, "patch_manifest.json")
            if ([System.IO.File]::Exists($localMf)) {
                $Game = [string](([System.IO.File]::ReadAllText($localMf, [System.Text.Encoding]::UTF8) | ConvertFrom-Json).game_id)
            }
        }
        if (-not $Game) {
            Write-Host "[ERROR] -Restore 需要指定 -Game <game_id>。" -ForegroundColor Red
            exit 2
        }
        exit (Invoke-Restore $Game $cleanGameDir ([bool]$DryRun))
    }

    if (-not $cleanPatchZip -and -not $cleanPatchDir) {
        if ([System.IO.File]::Exists([System.IO.Path]::Combine($SCRIPT_DIR, "patch_manifest.json"))) {
            $cleanPatchDir = $SCRIPT_DIR
        } else {
            Write-Host "[ERROR] 請指定 -PatchDir 或 -PatchZip（或將本腳本放在已解壓的補丁包內）。" -ForegroundColor Red
            exit 2
        }
    }

    exit (Invoke-Apply $cleanGameDir $cleanPatchDir $cleanPatchZip $Game $cleanOutDir $cleanXd ([bool]$CopyKept) ([bool]$DryRun) ([bool]$SkipBackup) ([bool]$ForceBase))
}

if ($NonInteractive) {
    Write-Host "[ERROR] NonInteractive mode requires -GameDir." -ForegroundColor Red
    exit 2
}

# Interactive mode (double-click apply_patch.bat)
Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "  D.C. 系列繁體中文化補丁安裝器 (免 Python / xdelta3)" -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan
$localManifest = [System.IO.Path]::Combine($SCRIPT_DIR, "patch_manifest.json")
$detectedId = ""
if ([System.IO.File]::Exists($localManifest)) {
    $mf = [System.IO.File]::ReadAllText($localManifest, [System.Text.Encoding]::UTF8) | ConvertFrom-Json
    $detectedId = [string]$mf.game_id
    Write-Host "已偵測補丁包：$($mf.title) ($detectedId) v$($mf.version)" -ForegroundColor Green
    Write-Host "需求基底版本：$($mf.base_edition)"
    $cleanPatchDir = $SCRIPT_DIR
} else {
    $rawZip = Read-Host "請輸入或拖曳補丁 .zip 路徑"
    $cleanPatchZip = Clean-PathInput $rawZip
    if (-not $cleanPatchZip) { exit 1 }
}

Write-Host ""
Write-Host "請選擇操作："
Write-Host "  [1] 套用繁體中文化補丁（自動核驗 SHA256 並備份原檔）"
Write-Host "  [2] 僅驗證基底檔案 SHA256（唯讀測試，不寫入）"
Write-Host "  [3] 還原原版備份（復原上次套用前的檔案）"
Write-Host "  [Q] 離開"
$choice = (Read-Host "輸入選項 [1/2/3/Q]").Trim().ToUpperInvariant()
if ($choice -eq "Q" -or -not $choice) { exit 0 }

$rawDir = Read-Host "請輸入或拖曳乾淨基底遊戲資料夾路徑"
$cleanGameDir = Clean-PathInput $rawDir
if (-not $cleanGameDir) { exit 1 }

switch ($choice) {
    "1" {
        exit (Invoke-Apply $cleanGameDir $cleanPatchDir $cleanPatchZip $detectedId "" $cleanXd $false $false $false $false)
    }
    "2" {
        exit (Invoke-Apply $cleanGameDir $cleanPatchDir $cleanPatchZip $detectedId "" $cleanXd $false $true $false $false)
    }
    "3" {
        if (-not $detectedId) {
            $detectedId = (Read-Host "請輸入作品 ID（例如 dc2_fl）").Trim()
        }
        exit (Invoke-Restore $detectedId $cleanGameDir $false)
    }
    default {
        Write-Host "無效選項。" -ForegroundColor Red
        exit 1
    }
}
