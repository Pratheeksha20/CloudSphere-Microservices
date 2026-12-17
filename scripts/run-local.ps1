# Run all 12 CloudSphere microservices locally on host ports 5001-5012
$ErrorActionPreference = "Stop"

$NetworkName = "cloudsphere-net"

# Ensure a shared Docker bridge network exists for inter-service communication
$existingNet = docker network ls --filter "name=^${NetworkName}$" --format "{{.Name}}"
if (-not $existingNet) {
    Write-Host "Creating Docker network: $NetworkName" -ForegroundColor Cyan
    docker network create $NetworkName | Out-Null
    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to create Docker network: $NetworkName"
        exit 1
    }
}

$Services = @(
    @{ Name = "user-service";           Port = 5001 },
    @{ Name = "authentication-service"; Port = 5002 },
    @{ Name = "product-service";        Port = 5003 },
    @{ Name = "order-service";          Port = 5004 },
    @{ Name = "payment-service";        Port = 5005 },
    @{ Name = "inventory-service";      Port = 5006 },
    @{ Name = "notification-service";   Port = 5007 },
    @{ Name = "email-service";          Port = 5008 },
    @{ Name = "review-service";         Port = 5009 },
    @{ Name = "search-service";         Port = 5010 },
    @{ Name = "analytics-service";      Port = 5011 },
    @{ Name = "report-service";         Port = 5012 }
)

Write-Host "Starting all 12 CloudSphere containers..." -ForegroundColor Cyan

foreach ($Svc in $Services) {
    $ContainerName = "cloudsphere-$($Svc.Name)"
    $ImageName = "cloudsphere-$($Svc.Name)"
    $HostPort = $Svc.Port

    # Remove existing container with the same name if present
    $existingContainer = docker ps -a --filter "name=^/${ContainerName}$" --format "{{.Names}}"
    if ($existingContainer) {
        Write-Host "Removing existing container: $ContainerName" -ForegroundColor DarkGray
        docker rm -f $ContainerName | Out-Null
    }

    Write-Host "Starting $ContainerName on http://localhost:$HostPort -> container:5000" -ForegroundColor Yellow
    docker run -d `
        --name $ContainerName `
        --network $NetworkName `
        --restart unless-stopped `
        -p "${HostPort}:5000" `
        $ImageName | Out-Null

    if ($LASTEXITCODE -ne 0) {
        Write-Error "Failed to start container: $ContainerName"
        exit 1
    }
}

Write-Host "`nAll 12 CloudSphere containers are running:" -ForegroundColor Green
docker ps --filter "name=cloudsphere-" --format "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"
