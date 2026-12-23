# Local driver: send a CcStudioCtl request to the CharaStudio machine over SSH and print the response.
# usage: pwsh kst.ps1 <name> <timeout_s> <command lines...>   (or pipe lines in with -File <req.txt>)
# -SshHost (else $env:KK_STUDIO_HOST): SSH alias of that machine (required).
# -RemoteDir (else $env:KK_STUDIO_REMOTE_DIR, else kkstudio): folder there holding st.py and the st/ inbox, relative to the
#   SSH login directory. -StudioDir (else $env:KK_STUDIO_DIR): passed to st.py as --studio-dir when given.
[CmdletBinding(PositionalBinding = $false)]
param([Parameter(Position = 0)][string]$Name, [Parameter(Position = 1)][int]$Timeout = 120, [string]$File,
      [string]$SshHost = $env:KK_STUDIO_HOST,
      [string]$RemoteDir = $(if ($env:KK_STUDIO_REMOTE_DIR) { $env:KK_STUDIO_REMOTE_DIR } else { 'kkstudio' }),
      [string]$StudioDir = $env:KK_STUDIO_DIR,
      [Parameter(ValueFromRemainingArguments)] [string[]]$Lines)
if (-not $SshHost) { throw 'Set KK_STUDIO_HOST (SSH alias of the CharaStudio machine) or pass -SshHost' }
if (-not $Name) { throw 'usage: kst.ps1 <name> <timeout_s> <command lines...>  (or -File <req.txt>)' }
$tmp = Join-Path ([IO.Path]::GetTempPath()) "kst_$Name.txt"
if ($File) { Copy-Item $File $tmp -Force } else { [IO.File]::WriteAllText($tmp, ($Lines -join "`n") + "`n", [Text.UTF8Encoding]::new($false)) }
$rd = $RemoteDir.TrimEnd('\', '/')
scp -q $tmp "${SshHost}:$($rd -replace '\\', '/')/st/$Name.txt"
if ($LASTEXITCODE) { throw "scp failed" }
$dirArg = if ($StudioDir) { " --studio-dir `"$StudioDir`"" } else { '' }
ssh $SshHost "python $rd\st.py $rd\st\$Name.txt $Timeout$dirArg"
