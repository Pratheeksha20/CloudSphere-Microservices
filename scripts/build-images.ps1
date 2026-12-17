# Build all 12 CloudSphere microservice Docker images locally
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$Services = @(
    "user-service",
    "authentication-service",
    "product-service",
    "order-service",
    "payment-service",
    "inventory-service",
    "notification-service",
    "email-service",
    "review-service",
    "search-service",
    "analytics-service",
    "report-service"
)

Write-Host "Building all 12 CloudSphere Docker images..." -ForegroundColor Cyan

foreach ($Service in $Services) {
    $ImageName = "cloudsphere-$Service"
    $ContextPath = Join-Path (Join-Path $ProjectRoot "services") $Service

    Write-Host "`n---> Building $ImageName from $ContextPath" -ForegroundColor Yellow
    docker build -t $ImageName $ContextPath
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to build Docker image: $ImageName"
        exit 1
    }
}

Write-Host "`nAll 12 CloudSphere Docker images built successfully!" -ForegroundColor Green
docker images cloudsphere-*
