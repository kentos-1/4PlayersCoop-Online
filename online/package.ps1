param([string]$Python = 'python', [switch]$CheckWss)
$ErrorActionPreference = 'Stop'
Push-Location "$PSScriptRoot\.."
try {
    $build = 'probe/build/net'
    cmake -S online -B $build -A x64
    if ($LASTEXITCODE) { throw 'CMake configure failed' }
    cmake --build $build --config Release
    if ($LASTEXITCODE) { throw 'Build failed' }
    ctest --test-dir $build -C Release --output-on-failure
    if ($LASTEXITCODE) { throw 'C++ tests failed' }
    & $Python -W error -m unittest discover -s online
    if ($LASTEXITCODE) { throw 'Python tests failed' }
    if ($CheckWss) {
        & $Python -X utf8 -W error online/check_wss.py
        if ($LASTEXITCODE) { throw 'WSS bridge check failed' }
    }
    $dest = "probe/build/package-$([guid]::NewGuid().ToString('N'))"
    New-Item -ItemType Directory $dest | Out-Null
    & $Python -m PyInstaller --onedir --name CoopOnline --collect-all websockets --log-level WARN `
        --distpath $dest --workpath "$dest/tmp" --specpath $dest online/client.py
    if ($LASTEXITCODE) { throw 'Packaging failed' }
    $app = "$dest/CoopOnline"
    & "$app/CoopOnline.exe" --help | Out-Host
    if ($LASTEXITCODE) { throw 'Client check failed' }
    New-Item -ItemType Directory "$app/plugins" | Out-Null
    Copy-Item "$build/Release/coop_online.asi" "$app/plugins/"
    Copy-Item online/README.md,online/RELAY.md $app
    Compress-Archive -Path $app -DestinationPath "$dest/CoopOnline.zip"
    Get-FileHash "$dest/CoopOnline.zip" | Format-List
} finally {
    Pop-Location
}
