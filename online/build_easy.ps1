param([string]$Python = './probe/build/packenv/Scripts/python.exe')
$ErrorActionPreference = 'Stop'
Push-Location "$PSScriptRoot/.."
try {
    $zip = 'probe/build/vise-runner.zip'
    if ((Get-FileHash $zip).Hash -ne 'b4ca6e45c62f8eab523cbfc78bdc386831e7e908ee271f745964c14f002515ae') {throw 'Expected VISE Runner 0.6.0 x64'}
    $dest = "probe/build/easy-$([guid]::NewGuid().ToString('N'))"
    $rt = "$dest/runtime"
    New-Item -ItemType Directory "$rt/plugins","$rt/profiles" | Out-Null
    Add-Type -AssemblyName System.IO.Compression.FileSystem
    $archive = [IO.Compression.ZipFile]::OpenRead((Resolve-Path $zip).Path)
    try {
        foreach ($name in 'xinput1_4.dll','vise_core.dll','vise.ini','profiles/1.0.2.1.json','profiles/natives.1.0.2.1.json') {
            $entry = $archive.Entries | Where-Object {($_.FullName -split '/',2)[1] -eq $name}
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry,"$pwd/$rt/$name")
        }
    } finally { $archive.Dispose() }
    Copy-Item probe/build/vise/LICENSE "$rt/VISE-LICENSE.txt"
    Copy-Item probe/build/net/Release/coop_online.asi "$rt/plugins/"
    & $Python -X utf8 -W error -m unittest discover -s online
    if ($LASTEXITCODE) {throw 'Tests failed'}
    & $Python -m PyInstaller --onefile --windowed --name CoopEasy --collect-all websockets --log-level WARN `
        --distpath $dest --workpath "$dest/tmp" --specpath $dest --add-data "${pwd}/${rt}:runtime" online/easy.py
    if ($LASTEXITCODE) {throw 'Build failed'}
    $test = Start-Process "$dest/CoopEasy.exe" -ArgumentList '--check-ui' -Wait -PassThru
    if ($test.ExitCode) {throw "UI check failed: $($test.ExitCode)"}
    Get-FileHash "$dest/CoopEasy.exe" | Format-List
} finally { Pop-Location }
