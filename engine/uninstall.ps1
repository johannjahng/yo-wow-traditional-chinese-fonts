# Removes the files yo-wow-fonts.txt lists from every Fonts folder in $yf if they are unchanged,
# moves the files in yo-wow-fonts-backup back, and clears the game's font caches (.slug, .slugo).
$ysha = { param($f) $s = [IO.File]::OpenRead($f); try { -join ([Security.Cryptography.SHA256]::Create().ComputeHash($s) | % { $_.ToString('X2') }) } finally { $s.Dispose() } };
foreach ($yfd in $yf) {
$ymf = "$yfd\yo-wow-fonts.txt"; $ybk = "$yfd\yo-wow-fonts-backup"; $ydel = 0; $yres = 0;
if (Test-Path -LiteralPath $ymf) { foreach ($yln in gc -LiteralPath $ymf) { $ykv = $yln -split '\|'; $ydst = "$yfd\$($ykv[0]).ttf"; if ((Test-Path -LiteralPath $ydst) -and ((& $ysha $ydst) -eq $ykv[1])) { Remove-Item -LiteralPath $ydst -Force; $ydel++ } }; Remove-Item -LiteralPath $ymf -Force };
if (Test-Path -LiteralPath $ybk) { foreach ($ybf in Get-ChildItem -LiteralPath $ybk -File) { if (!(Test-Path -LiteralPath "$yfd\$($ybf.Name)")) { Move-Item -LiteralPath $ybf.FullName -Destination "$yfd\$($ybf.Name)"; $yres++ } }; if (!(Get-ChildItem -LiteralPath $ybk -Force)) { Remove-Item -LiteralPath $ybk } };
if (Test-Path -LiteralPath $yfd) { Get-ChildItem -LiteralPath $yfd -File | ? { $_.Extension -in '.slug', '.slugo' } | Remove-Item -Force; if (!(Get-ChildItem -LiteralPath $yfd -Force)) { Remove-Item -LiteralPath $yfd } };
if ($ydel + $yres) { Write-Host ($yt.r -f $yfd, $ydel, $yres) } else { Write-Host ($yt.x -f $yfd) }
};
Write-Host $yt.ok -ForegroundColor Green;
