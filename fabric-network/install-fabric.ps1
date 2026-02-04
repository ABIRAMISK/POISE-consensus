# Install Hyperledger Fabric via official script (PowerShell-friendly).
# Usage: .\install-fabric.ps1 [FABRIC_VERSION] [FABRIC_CA_VERSION]
# Example: .\install-fabric.ps1 2.5.4 1.5.7

param(
    [string]$FabricVersion = "2.5.4",
    [string]$FabricCaVersion = "1.5.7"
)

$url = "https://bit.ly/2ysbOFE"
$scriptContent = (Invoke-WebRequest -Uri $url -UseBasicParsing).Content
# Strip all CR so bash never sees \r (avoids "line N: $'\r': command not found")
$scriptContent = $scriptContent -replace "`r", ""
$scriptFile = Join-Path $env:TEMP "bootstrap-fabric-$(Get-Random).sh"
[System.IO.File]::WriteAllText($scriptFile, $scriptContent, [System.Text.UTF8Encoding]::new($false))

try {
    bash $scriptFile $FabricVersion $FabricCaVersion
} finally {
    Remove-Item -Path $scriptFile -ErrorAction SilentlyContinue
}
