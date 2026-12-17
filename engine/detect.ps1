# Finds every <WoW folder>\<flavor folder>\Fonts for the flavor folders in $yv: from Battle.net's
# install records (product.db) first, then the registry. Sets $yf, or throws $yt.n.
$yc = @(); $ydb = "$env:ProgramData\Battle.net\Agent\product.db";
if (Test-Path -LiteralPath $ydb) { $yc += [regex]::Matches((gc -LiteralPath $ydb -Raw -Encoding UTF8), '[A-Za-z]:[\\/][^\x00-\x1F"*?<>|]*') | % { $_.Value } };
$yc += gp 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue | ? { $_.DisplayName -match 'Warcraft' } | % { $_.InstallLocation };
$yc += gp 'HKLM:\SOFTWARE\WOW6432Node\Blizzard Entertainment\*', 'HKLM:\SOFTWARE\Blizzard Entertainment\*' -ErrorAction SilentlyContinue | % { $_.InstallPath; $_.GamePath };
$yf = @($yc | ? { $_ } | % { $ypp = $_.Trim().Trim('"'); 0..2 | % { if ($ypp) { $ypp; $ypp = Split-Path $ypp } } } | % { $yrt = $_.TrimEnd('\/'); -split $yv | % { "$yrt\$_" } } | ? { Test-Path -LiteralPath $_ -PathType Container } | % { [IO.Path]::GetFullPath($_) + '\Fonts' } | sort -Unique);
if (!$yf) { throw $yt.n };
$yf | % { Write-Host ($yt.f -f (Split-Path $_)) };
