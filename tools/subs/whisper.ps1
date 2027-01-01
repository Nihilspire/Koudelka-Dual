# whisper.ps1 -work WORK -name NAME [-wavs FOLDER] [-prompt "names"] [-context 0] [-temp 0.0] [-only "SC*.wav"] [-pieces]
# One hearing: whisper.cpp over every WAV in WORK\FOLDER, its words with their times and how sure it was of each to WORK\out\NAME\*.json. Nothing leaves this computer.
# WORK\bin\whisper-cli.exe is whisper.cpp's program with its DLLs (a build for your graphics card), WORK\model\ggml-large-v3.bin its model.
# One at a time: the model takes 4 to 5 GB of the card's memory. An hour and a half of film takes 5 to 10 minutes on a fast card.
#   -prompt   names that come up, said to it before every piece: it spells them right then, but it can also leave words out or make a title up. It only counts with -context 90
#   -pieces   short cuts (spots.py): a wider search, and no times
param([Parameter(Mandatory)][string]$work, [Parameter(Mandatory)][string]$name, [string]$wavs = "wav", [string]$prompt = "", [int]$context = 0, [string]$temp = "0.0", [string]$only = "*.wav", [switch]$pieces)
$out = "$work\out\$name"; New-Item -ItemType Directory -Force $out | Out-Null
$a = @("-m", "$work\model\ggml-large-v3.bin", "-l", "en", "-t", "6", "-nfa", "-sns", "-ojf", "-np", "-mc", $context, "-tp", $temp)
if ($pieces) { $a += @("-bs", "8", "-bo", "8", "-nt") } else { $a += @("-dtw", "large.v3") }
if ($prompt) { $a += @("--prompt", $prompt, "--carry-initial-prompt") }
$files = @(Get-ChildItem "$work\$wavs" -Filter $only | Sort-Object Name)
foreach ($f in $files) { $a += @("-f", $f.FullName, "-of", "$out\$($f.BaseName)") }
$t = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process "$work\bin\whisper-cli.exe" -ArgumentList ($a | ForEach-Object { if ("$_" -match '\s') { "`"$_`"" } else { "$_" } }) -NoNewWindow -PassThru -Wait -RedirectStandardOutput "$work\out\$name.txt" -RedirectStandardError "$work\out\$name.log"
"{0}: {1} files in, {2} results, exit {3}, {4:n0} s" -f $name, $files.Count, (Get-ChildItem $out -Filter *.json).Count, $p.ExitCode, $t.Elapsed.TotalSeconds
