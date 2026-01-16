# ====================================================================
# ICPS Driver, App Installation, and Registry Patch Script (Simplified)
# MUST BE RUN WITH ADMINISTRATOR PRIVILEGES!
# ====================================================================

Write-Host "== ICPS Installation and Patch Script Starting ==" -ForegroundColor White

# --------------------------------------------------------------------
# 1. Administrator Privilege Check
# --------------------------------------------------------------------
if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")) {
    Write-Error "This script must be run with Administrator privileges. Please restart as Administrator."
    # Use English prompt to prevent encoding errors
    Read-Host "Press Enter to exit..."
    exit 1
}

# --------------------------------------------------------------------
# 2. Registry Patch Configuration (Silent Execution)
# --------------------------------------------------------------------
Write-Host "`n=> 1. Writing registry patch..." -ForegroundColor Yellow

$RegistryPathBase = "HKLM:\SYSTEM\CurrentSet\Services\Intel Connectivity Network Service"
$RegValueName = "ValidateOneList"
# REG_MULTI_SZ array value ("Win32_ComputerSystem|Manufacturer@.*")
$RegValueData = "Win32_ComputerSystem|Manufacturer@.*" 

try {
    # Write to Parameters path
    $PathParams = "$RegistryPathBase\Parameters"
    if (-not (Test-Path $PathParams)) { New-Item -Path $PathParams -Force | Out-Null }
    Set-ItemProperty -Path $PathParams -Name $RegValueName -Value $RegValueData -Type MultiString -Force
    
    # Write to ServiceCFG path
    $PathCFG = "$RegistryPathBase\ServiceCFG"
    if (-not (Test-Path $PathCFG)) { New-Item -Path $PathCFG -Force | Out-Null }
    Set-ItemProperty -Path $PathCFG -Name $RegValueName -Value $RegValueData -Type MultiString -Force

    Write-Host "   [SUCCESS] Registry configuration complete. Continuing automatically." -ForegroundColor Cyan

} catch {
    Write-Error "   [ERROR] Registry configuration failed: $($_.Exception.Message)"
}

# --------------------------------------------------------------------
# 3. Dynamic Path Location Setup
# --------------------------------------------------------------------
Write-Host "`n=> 2. Searching for installation folder (ICPS-*)..." -ForegroundColor Yellow

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
$VersionFolder = Get-ChildItem -Path $ScriptDir -Directory -Filter "ICPS-*" | Select-Object -First 1

if (-not $VersionFolder) {
    Write-Error "   [FATAL ERROR] Could not find 'ICPS-' folder. Please check file location; script terminated." -ForegroundColor Red
    # Use English prompt to prevent encoding errors
    Read-Host "Press Enter to exit..."
    exit 1
}

Write-Host "   [SUCCESS] Found folder: $($VersionFolder.Name)" -ForegroundColor Cyan
$RootDir = Join-Path -Path $VersionFolder.FullName -ChildPath "UWD\Win64"

# Set full file paths
$InfComp = Join-Path -Path $RootDir -ChildPath "Drivers\ICPSComponent\ICPSComponent.inf"
$InfExt = Join-Path -Path $RootDir -ChildPath "Drivers\ICPSExtension\ICPSExtension.inf"
$AppxPath = Join-Path -Path $RootDir -ChildPath "App\ICPS.appx"


# --------------------------------------------------------------------
# 4. Driver and Application Installation
# --------------------------------------------------------------------
Write-Host "`n=> 3. Installing drivers and application..." -ForegroundColor Yellow

# Install ICPSComponent Driver
Write-Host "   -> 3.1 Installing ICPSComponent Driver..."
& pnputil /add-driver $InfComp /install | Out-Host
Write-Host "      [pnputil executed]" -ForegroundColor Green

# Install ICPSExtension Driver
Write-Host "   -> 3.2 Installing ICPSExtension Driver..."
& pnputil /add-driver $InfExt /install | Out-Host
Write-Host "      [pnputil executed]" -ForegroundColor Green

# Install Appx Application
Write-Host "   -> 3.3 Installing ICPS.appx Application..."
try {
    Add-AppxPackage -Path $AppxPath -ErrorAction Stop
    Write-Host "      [SUCCESS] Application installation successful." -ForegroundColor Green
} catch {
    Write-Error "      [ERROR] Application installation failed: $($_.Exception.Message)"
}


Write-Host "`n== All tasks completed. == " -ForegroundColor Green

# Keep window open
# Use English prompt to prevent encoding errors
Read-Host "Press Enter to exit..."
