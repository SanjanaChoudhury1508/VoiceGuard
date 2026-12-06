$ErrorActionPreference = "Stop"

$imageName = "voiceguard:challenge"
$containerName = "voiceguard-runner"
$port = 8001
$containerStarted = $false

try {
    Write-Host "`n===== VOICEGUARD: BUILD =====" -ForegroundColor Cyan

    docker build -t $imageName .
    if ($LASTEXITCODE -ne 0) {
        throw "Docker image build failed."
    }

    # Remove an earlier runner container, if one exists.
    $existing = docker ps -aq --filter "name=^/$containerName$"
    if ($existing) {
        docker rm -f $containerName | Out-Null
    }

    Write-Host "`n===== STARTING CONTAINER =====" -ForegroundColor Cyan

    docker run --rm -d `
        --name $containerName `
        -p "${port}:8000" `
        -v voiceguard-runner-data:/app/data `
        $imageName

    if ($LASTEXITCODE -ne 0) {
        throw "Could not start the VoiceGuard container."
    }

    $containerStarted = $true

    Write-Host "`n===== WAITING FOR HEALTH CHECK =====" -ForegroundColor Cyan

    $healthy = $false

    for ($i = 0; $i -lt 30; $i++) {
        try {
            $health = Invoke-RestMethod `
                -Uri "http://localhost:$port/health" `
                -TimeoutSec 2

            if ($health.status -eq "healthy") {
                $healthy = $true
                break
            }
        }
        catch {
            Start-Sleep -Seconds 1
        }
    }

    if (-not $healthy) {
        throw "VoiceGuard did not become healthy within 30 seconds."
    }

    Write-Host "Health check passed." -ForegroundColor Green

    Write-Host "`n===== SUBMITTING SAMPLE CONVERSATION =====" -ForegroundColor Cyan

    $callId = "RUNNER-" + (Get-Date -Format "yyyyMMddHHmmss")

    $body = @{
        call_id = $callId
        agent_id = "agent-demo"
        customer_id = "customer-demo"
        transcript = @(
            @{
                speaker = "customer"
                text = "Can you explain the investment returns?"
            },
            @{
                speaker = "agent"
                text = "I guarantee you will earn 20 percent returns."
            }
        )
    } | ConvertTo-Json -Depth 5

    $result = Invoke-RestMethod `
        -Uri "http://localhost:$port/analyze" `
        -Method Post `
        -ContentType "application/json" `
        -Body $body

    if ($result.status -ne "ANALYZED") {
        throw "Unexpected API response status."
    }

    if ($result.risk_level -ne "CRITICAL") {
        throw "Expected CRITICAL risk level for the sample conversation."
    }

    if ($result.violations.policy_id -notcontains "POL-001") {
        throw "Expected POL-001 violation was not detected."
    }

    Write-Host "`n===== ANALYSIS RESULT =====" -ForegroundColor Cyan
    $result | ConvertTo-Json -Depth 10

    Write-Host "`nVOICEGUARD EXECUTION SUCCESSFUL." -ForegroundColor Green
}
catch {
    Write-Host "`nEXECUTION FAILED: $_" -ForegroundColor Red
    exit 1
}
finally {
    if ($containerStarted) {
        Write-Host "`n===== CLEANING UP =====" -ForegroundColor Cyan
        docker stop $containerName | Out-Null
    }
}
