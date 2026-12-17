# The install engine. The build keeps the parts a command needs: "zip" when a font comes out of a
# .zip, "7z" when it comes out of a .7z. It expects $yf (Fonts folders), $yu (download URL, SHA-256
# and file name), $yx (download index, file in the archive or '', game file names) and $yt (texts).
#part download
$ysha = { param($f) $s = [IO.File]::OpenRead($f); try { -join ([Security.Cryptography.SHA256]::Create().ComputeHash($s) | % { $_.ToString('X2') }) } finally { $s.Dispose() } };
$yd = Join-Path ([IO.Path]::GetTempPath()) ('yo-wow-fonts-' + [guid]::NewGuid());
New-Item -ItemType Directory -Path $yd | Out-Null;
try {
[Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor 3072;
$ya = @();
for ($yi = 0; $yi -lt $yu.Count; $yi++) {
$yo = "$yd\$yi"; $ya += $yo; $yh = $yt.l -f ($yi + 1), $yu.Count, $yu[$yi][2]; Write-Host $yh;
$yr = [Net.WebRequest]::Create($yu[$yi][0]).GetResponse(); $yn = $yr.ContentLength; $yw = $yr.GetResponseStream(); $yof = [IO.File]::Create($yo);
$yb = New-Object byte[] 1048576; $yg = 0; $ysw = [Diagnostics.Stopwatch]::StartNew(); $yk = 0;
try {
while (($ym = $yw.Read($yb, 0, $yb.Length)) -gt 0) {
$yof.Write($yb, 0, $ym); $yg += $ym;
if ($ysw.ElapsedMilliseconds -ge $yk) { $yk += 250; Write-Progress -Activity $yh -Status ($yt.p -f ($yg / 1MB), ($yn / 1MB), ($yg / 1MB / [Math]::Max($ysw.Elapsed.TotalSeconds, 0.1))) -PercentComplete ([Math]::Min(100, [int](100 * $yg / [Math]::Max($yn, 1)))) }
}
} finally { $yof.Close(); $yw.Close(); $yr.Close(); Write-Progress -Activity $yh -Completed };
if ((& $ysha $yo) -ne $yu[$yi][1]) { throw ($yt.h -f $yu[$yi][2]) }
};
Write-Host $yt.u;
#part zip
$yez = {
$yck = "$($ye[0])|$($ye[1])";
if (!$yzc[$yck]) {
Add-Type -AssemblyName System.IO.Compression.FileSystem; $yzf = [IO.Compression.ZipFile]::OpenRead($yo);
try { $yen = $yzf.Entries | ? { $_.FullName -eq $ye[1] } | select -First 1; if (!$yen) { throw ($yt.m -f $ye[1]) }; $yzc[$yck] = "$yd\s$yj"; [IO.Compression.ZipFileExtensions]::ExtractToFile($yen, $yzc[$yck]) } finally { $yzf.Dispose() }
};
$yo = $yzc[$yck]
};
#part 7z
$ye7 = {
$yxd = "$yd\x$($ye[0])";
if (!(Test-Path -LiteralPath $yxd)) {
New-Item -ItemType Directory -Path $yxd | Out-Null; $ymem = @($yx | ? { $_[0] -eq $ye[0] } | % { $_[1] } | select -Unique); $ytar = "$env:SystemRoot\System32\tar.exe";
if ((Test-Path -LiteralPath $ytar) -and ((& $ytar --version) -match 'liblzma')) { & $ytar -xf $yo -C $yxd @ymem }
else {
$y7z = @((Get-Command 7z.exe -ErrorAction SilentlyContinue).Source, "$env:ProgramFiles\7-Zip\7z.exe", "${env:ProgramFiles(x86)}\7-Zip\7z.exe") | ? { $_ -and (Test-Path -LiteralPath $_) } | select -First 1;
if (!$y7z) { throw $yt.z }; & $y7z x -y "-o$yxd" $yo @ymem | Out-Null
};
if ($LASTEXITCODE) { throw ($yt.m -f $yu[$ye[0]][2]) }
};
$yo = Join-Path $yxd $ye[1];
if (!(Test-Path -LiteralPath $yo)) { throw ($yt.m -f $ye[1]) }
};
#part copy
$yz = @(); $yzc = @{};
for ($yj = 0; $yj -lt $yx.Count; $yj++) { $ye = $yx[$yj]; $yo = $ya[$ye[0]]; if ($ye[1]) { if ($yu[$ye[0]][2] -match '\.zip$') { . $yez } else { . $ye7 } }; $yz += $yo };
$yhs = @($yz | % { & $ysha $_ });
foreach ($yfd in $yf) {
New-Item -ItemType Directory -Path $yfd -Force | Out-Null; Get-ChildItem -LiteralPath $yfd -File | ? { $_.Extension -in '.slug', '.slugo' } | Remove-Item -Force; $ymf = "$yfd\yo-wow-fonts.txt"; $ybk = "$yfd\yo-wow-fonts-backup"; $ymh = @{};
if (Test-Path -LiteralPath $ymf) { gc -LiteralPath $ymf | % { $ykv = $_ -split '\|'; $ymh[$ykv[0]] = $ykv[1] } };
for ($yj = 0; $yj -lt $yx.Count; $yj++) {
foreach ($ynm in -split $yx[$yj][2]) {
$ydst = "$yfd\$ynm.ttf";
if ((Test-Path -LiteralPath $ydst) -and !(Test-Path -LiteralPath "$ybk\$ynm.ttf") -and ($ymh[$ynm] -ne (& $ysha $ydst))) { New-Item -ItemType Directory -Path $ybk -Force | Out-Null; Move-Item -LiteralPath $ydst -Destination "$ybk\$ynm.ttf" };
Copy-Item -LiteralPath $yz[$yj] -Destination $ydst -Force; $ymh[$ynm] = $yhs[$yj]
}
};
$ymh.Keys | sort | % { "$_|$($ymh[$_])" } | Set-Content -LiteralPath $ymf -Encoding ASCII;
Write-Host ($yt.i -f $yfd)
};
Write-Host $yt.ok -ForegroundColor Green
} finally { Remove-Item -LiteralPath $yd -Recurse -Force -ErrorAction SilentlyContinue };
