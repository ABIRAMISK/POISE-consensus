param(
    [Parameter(Mandatory = $true)]
    [string]$NodeId,

    [Parameter(Mandatory = $true)]
    [int]$AiScore,

    [Parameter(Mandatory = $true)]
    [string]$ZkpProof,

    [string]$ChannelName = "poisemin",
    [string]$ChaincodeName = "poise",

    [Parameter(Mandatory = $true)]
    [string]$TestNetworkRoot
)

$ErrorActionPreference = "Stop"

$peerBin = Join-Path (Split-Path $TestNetworkRoot -Parent) "bin"
if (-not (Test-Path $peerBin)) {
    throw "Fabric bin folder not found: $peerBin"
}

$env:PATH = "$peerBin;$env:PATH"

$org1Base = Join-Path $TestNetworkRoot "organizations\peerOrganizations\org1.example.com"
$ordererBase = Join-Path $TestNetworkRoot "organizations\ordererOrganizations\example.com"

$adminMsp = Join-Path $org1Base "users\Admin@org1.example.com\msp"
$peerTlsCa = Join-Path $org1Base "peers\peer0.org1.example.com\tls\ca.crt"
$ordererTlsCa = Join-Path $ordererBase "orderers\orderer.example.com\msp\tlscacerts\tlsca.example.com-cert.pem"

foreach ($p in @($adminMsp, $peerTlsCa, $ordererTlsCa)) {
    if (-not (Test-Path $p)) {
        throw "Required Fabric path not found: $p"
    }
}

$env:CORE_PEER_LOCALMSPID = "Org1MSP"
$env:CORE_PEER_TLS_ENABLED = "true"
$env:CORE_PEER_MSPCONFIGPATH = $adminMsp
$env:CORE_PEER_ADDRESS = "localhost:7051"
$env:CORE_PEER_TLS_ROOTCERT_FILE = $peerTlsCa

$payloadObject = @{
    function = "VerifyAISelection"
    Args = @(
        (@{
            nodeID = $NodeId
            aiScore = $AiScore
            zkpProof = $ZkpProof
        } | ConvertTo-Json -Compress)
    )
}

$payloadJson = $payloadObject | ConvertTo-Json -Compress

Write-Host "[DEBUG] CORE_PEER_MSPCONFIGPATH=$env:CORE_PEER_MSPCONFIGPATH"
Write-Host "[DEBUG] CORE_PEER_ADDRESS=$env:CORE_PEER_ADDRESS"
Write-Host "[DEBUG] Payload=$payloadJson"

$invokeArgs = @(
    "chaincode", "invoke",
    "-o", "localhost:7050",
    "--ordererTLSHostnameOverride", "orderer.example.com",
    "--tls",
    "--cafile", $ordererTlsCa,
    "-C", $ChannelName,
    "-n", $ChaincodeName,
    "--peerAddresses", "localhost:7051",
    "--tlsRootCertFiles", $peerTlsCa,
    "-c", $payloadJson
)

& peer @invokeArgs

if ($LASTEXITCODE -ne 0) {
    exit $LASTEXITCODE
}