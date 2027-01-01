<#
.SYNOPSIS
  1-Click Batch Video Downloader & Caption-in-Filename Packager (Tokyo Studio v7.7)
.DESCRIPTION
  Downloads rendered MP4 videos, captions, and covers from the GitHub `renders` branch of
  `maihaianh2911-bit/japan-video-studio-v6`, archives originals in Downloads\<BatchName>_9_videos\,
  and writes ready-to-post MP4 files directly into C:\Users\Administrator\Downloads\ with each
  video's Japanese caption + up to 5 hashtags embedded safely in the filename.
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File tools/deliver_batch.ps1 -DatePrefix 2027-01-01 -BatchName dot2
.EXAMPLE
  powershell -ExecutionPolicy Bypass -File tools/deliver_batch.ps1 -Slugs @("2027-01-01-k01-...","2027-01-01-k05-...")
#>
param(
    [string]$DatePrefix = "",
    [string[]]$Slugs = @(),
    [string]$BatchName = "",
    [string]$Repo = "maihaianh2911-bit/japan-video-studio-v6",
    [string]$DownloadsDir = "$env:USERPROFILE\Downloads",
    [string]$McpConfigPath = "$env:USERPROFILE\.gemini\config\mcp_config.json"
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

function Get-GitHubToken {
    if ($env:GITHUB_TOKEN) { return $env:GITHUB_TOKEN.Trim() }
    if (Test-Path -LiteralPath $McpConfigPath) {
        $cfg = Get-Content -LiteralPath $McpConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if ($cfg.mcpServers.github.headers.Authorization) {
            return ($cfg.mcpServers.github.headers.Authorization -replace '^(?:Bearer|token)\s+', '').Trim()
        }
    }
    throw "GitHub token not found in GITHUB_TOKEN or $McpConfigPath"
}

function Sanitize-CaptionFilename {
    param([string]$CaptionText, [int]$MaxLen = 140)
    if (-not $CaptionText) { return "untitled" }
    $lines = ($CaptionText -replace "`r", "") -split "`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ -ne "" }
    $tagLine = ""
    $bodyParts = New-Object System.Collections.Generic.List[string]
    foreach ($ln in $lines) {
        if ($ln -match '^画像出典') {
            continue
        }
        if ($ln -match '^(#|＃)') {
            if (-not $tagLine) { $tagLine = $ln }
        } else {
            $bodyParts.Add($ln)
        }
    }
    $tags = @()
    if ($tagLine) {
        $tags = ($tagLine -split '\s+' | Where-Object { $_ -match '^(#|＃)' } | Select-Object -First 5)
    }
    $tagsStr = ($tags -join " ").Trim()
    $bodyStr = ($bodyParts -join " ").Trim()
    $combined = if ($tagsStr) { "$bodyStr $tagsStr".Trim() } else { $bodyStr }

    # Replace Windows-forbidden filename characters with full-width Japanese equivalents
    $s = $combined
    $s = $s -replace '\|', ([char]0xFF5C)
    $s = $s -replace '\?', ([char]0xFF1F)
    $s = $s -replace '/', ([char]0x30FB)
    $s = $s -replace '\\', ([char]0x30FB)
    $s = $s -replace ':', ([char]0xFF1A)
    $s = $s -replace '\*', ([char]0xFF0A)
    $s = $s -replace '"', ([char]0x201D)
    $s = $s -replace '<', ([char]0xFF1C)
    $s = $s -replace '>', ([char]0xFF1E)
    $s = ($s -replace '\s+', ' ').Trim().TrimEnd('.')

    if ($s.Length -gt $MaxLen) {
        if ($tagsStr -and ($tagsStr.Length + 16) -lt $MaxLen) {
            $bodyBudget = $MaxLen - $tagsStr.Length - 2
            $bClean = $bodyStr
            $bClean = $bClean -replace '\|', ([char]0xFF5C) -replace '\?', ([char]0xFF1F) -replace '[/\\]', ([char]0x30FB) -replace ':', ([char]0xFF1A) -replace '[\*"<>]', ''
            $bClean = ($bClean -replace '\s+', ' ').Trim()
            if ($bClean.Length -gt $bodyBudget) {
                $bClean = $bClean.Substring(0, [Math]::Max(8, $bodyBudget - 1)).TrimEnd() + ([char]0x2026)
            }
            $s = "$bClean $tagsStr".Trim()
        } else {
            $s = $s.Substring(0, $MaxLen).TrimEnd()
        }
    }
    return $s
}

function Resolve-ChannelCode {
    param([string]$Slug, [hashtable]$Headers)
    if ($Slug -match '(?i)(?:^|[-_])(?:kenh|k)(\d{2})(?:[-_]|$)') {
        return "K$($Matches[1])"
    }
    try {
        $rawStory = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/contents/stories/${Slug}.json?ref=main" -Headers $Headers
        $j = if ($rawStory -is [string]) { $rawStory | ConvertFrom-Json } else { $rawStory }
        $st = "$($j.style)".ToLower()
        switch ($st) {
            "magazine" { return "K01" }
            "fushi"    { return "K05" }
            "misuteri" { return "K10" }
            "kotoba"   { return "K12" }
            "otona"    { return "K13" }
            "chiri"    {
                if ($j.chiri -and "$($j.chiri.scope)".ToLower() -eq "world") { return "K11" }
                return "K14"
            }
            "rekishi"  {
                if ($j.rekishi -and "$($j.rekishi.theme)".ToLower() -eq "sekaishi") { return "K06" }
                return "K08"
            }
        }
    } catch { }
    return "KXX"
}

$token = Get-GitHubToken
$apiHeaders = @{
    Authorization = "Bearer $token"
    Accept        = "application/vnd.github+json"
    "User-Agent"  = "tokyo-studio-deliver-v77"
}
$rawHeaders = @{
    Authorization = "Bearer $token"
    Accept        = "application/vnd.github.raw+json"
    "User-Agent"  = "tokyo-studio-deliver-v77"
}

if (-not $Slugs -or $Slugs.Count -eq 0) {
    if (-not $DatePrefix) {
        throw "Provide either -DatePrefix (e.g. '2027-01-01') or -Slugs @('slug1','slug2',...)"
    }
    $rootEntries = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/contents?ref=renders" -Headers $apiHeaders
    $Slugs = @($rootEntries | Where-Object {
        $_.type -eq "dir" -and $_.name.StartsWith($DatePrefix) -and ($_.name -notmatch '(?i)(?:^|-)(?:thu|mau|test|demo)(?:-|$)')
    } | ForEach-Object { $_.name } | Sort-Object)
}

if (-not $Slugs -or $Slugs.Count -eq 0) {
    throw "No rendered folders found on branch 'renders' matching the given criteria."
}

if (-not $BatchName) {
    $BatchName = if ($DatePrefix) { "batch_$($DatePrefix -replace '[^0-9A-Za-z_-]','')" } else { "batch_$(Get-Date -Format 'yyyyMMdd_HHmm')" }
}
$archiveDir = Join-Path $DownloadsDir "${BatchName}_9_videos"
New-Item -ItemType Directory -Force -Path $archiveDir | Out-Null

$releaseAssets = @{}
if ($DatePrefix) {
    try {
        $relObj = Invoke-RestMethod -Uri "https://api.github.com/repos/$Repo/releases/tags/batch-${DatePrefix}" -Headers $apiHeaders
        foreach ($a in ($relObj.assets | Where-Object { $_ -ne $null })) {
            $releaseAssets[$a.name] = $a.browser_download_url
        }
    } catch { }
}

$results = @()
foreach ($slug in $Slugs) {
    $ch = Resolve-ChannelCode -Slug $slug -Headers $rawHeaders
    $dirUrl = "https://api.github.com/repos/$Repo/contents/${slug}?ref=renders"
    $entries = Invoke-RestMethod -Uri $dirUrl -Headers $apiHeaders
    $byName = @{}
    foreach ($e in $entries) { $byName[$e.name] = $e }

    $relAssetName = "${slug}__video.mp4"
    $hasReleaseMp4 = $releaseAssets.ContainsKey($relAssetName)
    if (-not $byName.ContainsKey("video.mp4") -and -not $hasReleaseMp4) {
        Write-Warning "Skipping $slug ($ch): video.mp4 not found on renders branch or batch Release."
        continue
    }

    $captionTxt = ""
    $wcCap = New-Object System.Net.WebClient
    $wcCap.Headers.Add("Authorization", "Bearer $token")
    $wcCap.Headers.Add("Accept", "application/vnd.github.raw+json")
    $wcCap.Headers.Add("User-Agent", "tokyo-studio-deliver-v83")
    try {
        if ($byName.ContainsKey("caption.txt")) {
            $capBytes = $wcCap.DownloadData("https://api.github.com/repos/$Repo/contents/${slug}/caption.txt?ref=renders")
            $captionTxt = [System.Text.Encoding]::UTF8.GetString($capBytes).TrimStart([char]0xFEFF)
        } else {
            try {
                $capBytes = $wcCap.DownloadData("https://api.github.com/repos/$Repo/contents/captions/${slug}.txt?ref=main")
                $captionTxt = [System.Text.Encoding]::UTF8.GetString($capBytes).TrimStart([char]0xFEFF)
            } catch { $captionTxt = $slug }
        }
    } finally {
        $wcCap.Dispose()
    }

    $origMp4 = Join-Path $archiveDir "${ch}_${slug}.mp4"
    $wc = New-Object System.Net.WebClient
    $wc.Headers.Add("Authorization", "Bearer $token")
    $wc.Headers.Add("User-Agent", "tokyo-studio-deliver-v80")
    try {
        if ($hasReleaseMp4) {
            $dlUrl = $releaseAssets[$relAssetName]
        } else {
            $dlUrl = if ($byName["video.mp4"].download_url) { $byName["video.mp4"].download_url } else { "https://api.github.com/repos/$Repo/contents/${slug}/video.mp4?ref=renders" }
            if ($dlUrl -like "https://api.github.com/*") {
                $wc.Headers.Add("Accept", "application/vnd.github.raw+json")
            }
        }
        $wc.DownloadFile($dlUrl, $origMp4)
    } finally {
        $wc.Dispose()
    }

    [System.IO.File]::WriteAllText((Join-Path $archiveDir "${ch}_${slug}_caption.txt"), $captionTxt, [System.Text.UTF8Encoding]::new($false))
    foreach ($cov in @("cover.jpg", "cover_9x16.png")) {
        if ($byName.ContainsKey($cov) -and $byName[$cov].download_url) {
            $wc2 = New-Object System.Net.WebClient
            $wc2.Headers.Add("Authorization", "Bearer $token")
            $wc2.Headers.Add("User-Agent", "tokyo-studio-deliver-v77")
            try { $wc2.DownloadFile($byName[$cov].download_url, (Join-Path $archiveDir "${ch}_${cov}")) } finally { $wc2.Dispose() }
        }
    }

    $safeCap = Sanitize-CaptionFilename -CaptionText $captionTxt -MaxLen 140
    $readyName = "${ch}_${safeCap}.mp4"
    $readyPath = Join-Path $DownloadsDir $readyName
    Copy-Item -LiteralPath $origMp4 -Destination $readyPath -Force

    $mb = [Math]::Round(((Get-Item -LiteralPath $readyPath).Length / 1MB), 2)
    $results += [PSCustomObject]@{
        Channel = $ch
        SizeMB  = $mb
        File    = $readyName
    }
    Write-Output ("[OK] {0} ({1} MB) -> {2}" -f $ch, $mb, $readyName)
}

Write-Output ""
Write-Output ("Delivered {0} video(s) to {1} (originals archived in {2})" -f $results.Count, $DownloadsDir, $archiveDir)
