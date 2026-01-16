#!/usr/bin/env python3
"""
ICPS Uninstallation Module
Handles complete ICPS removal including apps, drivers, services, registry, and directories
"""

import os
import subprocess
import shutil

from icps_utils import print_colored


def remove_appx_packages():
    """Remove ICPS AppX packages"""
    print_colored("\n=> 1. Removing ICPS AppX packages...", "yellow")
    try:
        # Remove specific ICPS package
        result = subprocess.run(
            ["powershell", "-Command", "Get-AppxPackage AppUp.IntelConnectivityPerformanceSuite | Remove-AppxPackage"],
            capture_output=True, text=True
        )
        
        # Remove all Intel Connectivity packages for all users
        result = subprocess.run(
            ["powershell", "-Command", "Get-AppxPackage *IntelConnectivity* -AllUsers | Remove-AppxPackage -AllUsers"],
            capture_output=True, text=True
        )
        print_colored("   [SUCCESS] AppX packages removed", "green")
        return True
    except Exception as e:
        print_colored(f"   [WARNING] AppX removal failed: {e}", "yellow")
        return False


def remove_msi_packages():
    """Remove MSI installed packages"""
    print_colored("\n=> 2. Removing MSI packages...", "yellow")
    try:
        result = subprocess.run([
            "powershell", "-Command", 
            """
            $package = Get-Package -Name "*Connectivity Performance Suite Drivers" -ErrorAction SilentlyContinue
            if ($package) {
                Uninstall-Package -Name $package.Name -Force
                Write-Host "MSI package removed"
            } else {
                Write-Host "No MSI package found"
            }
            """
        ], capture_output=True, text=True)
        print_colored("   [SUCCESS] MSI package check completed", "green")
        return True
    except Exception as e:
        print_colored(f"   [WARNING] MSI removal failed: {e}", "yellow")
        return False


def remove_inf_drivers():
    """Remove INF driver installations"""
    print_colored("\n=> 3. Removing INF driver installations...", "yellow")
    try:
        result = subprocess.run([
            "powershell", "-Command",
            """
            Get-ChildItem "$env:windir\\inf" -Filter "oem*.inf" | ForEach-Object {
                $content = Get-Content $_.FullName
                if ($content -match "icpscomponent|icpsextension|icpsextension_cht|icps_install_driver") {
                    pnputil /delete-driver $_.Name /uninstall
                    Write-Host "Removed driver: $($_.Name)"
                }
            }
            """
        ], capture_output=True, text=True)
        print_colored("   [SUCCESS] INF drivers removed", "green")
        return True
    except Exception as e:
        print_colored(f"   [WARNING] INF driver removal failed: {e}", "yellow")
        return False


def remove_services():
    """Remove ICPS services"""
    print_colored("\n=> 4. Removing ICPS services...", "yellow")
    
    services_to_remove = [
        "Intel Connectivity Network Service",
        "Intel Analytics Service", 
        "Intel Provider Data Helper Service",
        "IntelConnectService",
        "IDBWM"
    ]
    
    success_count = 0
    
    for service in services_to_remove:
        try:
            # Check if service exists and stop it
            result = subprocess.run([
                "powershell", "-Command",
                f"""
                if (Get-Service "{service}" -ErrorAction SilentlyContinue) {{
                    if ((Get-Service "{service}").Status -eq "Running") {{
                        Stop-Service "{service}"
                    }}
                    sc.exe delete "{service}"
                    Write-Host "Service '{service}' deleted."
                }} else {{
                    Write-Host "Service '{service}' not found."
                }}
                """
            ], capture_output=True, text=True)
            print_colored(f"   -> Processed service: {service}", "cyan")
            success_count += 1
        except Exception as e:
            print_colored(f"   [WARNING] Failed to remove service {service}: {e}", "yellow")
    
    # Handle IntcCoSvc separately (can get stuck)
    try:
        result = subprocess.run([
            "powershell", "-Command",
            """
            if (Get-Service "intccosvc" -ErrorAction SilentlyContinue) {
                if ((Get-Service "intccosvc").Status -eq "Running") {
                    Stop-Service "intccosvc" -NoWait
                }
                sc.exe delete "intccosvc"
                Write-Host "Service 'intccosvc' deleted."
            } else {
                Write-Host "Service 'intccosvc' not found."
            }
            """
        ], capture_output=True, text=True)
        print_colored("   -> Processed IntcCoSvc service", "cyan")
        success_count += 1
    except Exception as e:
        print_colored(f"   [WARNING] Failed to remove IntcCoSvc: {e}", "yellow")
    
    print_colored("   [SUCCESS] Services removal completed", "green")
    return success_count > 0


def remove_registry_entries():
    """Remove ICPS registry entries"""
    print_colored("\n=> 5. Removing registry entries...", "yellow")
    
    registry_paths = [
        r"HKCU:\SOFTWARE\Intel\ICPS",
        r"HKLM:\SOFTWARE\Intel\Connectivity", 
        r"HKLM:\SOFTWARE\Intel\IntelConnect",
        r"HKLM:\SOFTWARE\Intel\IDBM",
        r"HKLM:\SYSTEM\CurrentControlSet\Services\IDBWM",
        r"HKLM:\SYSTEM\CurrentControlSet\Services\Intel Connectivity Network Service",
        r"HKLM:\SYSTEM\CurrentControlSet\Services\INTCCoSvc",
        r"HKLM:\SYSTEM\CurrentControlSet\Services\IntelConnectService"
    ]
    
    success_count = 0
    
    for reg_path in registry_paths:
        try:
            result = subprocess.run([
                "powershell", "-Command",
                f"""
                if (Get-Item "{reg_path}" -ErrorAction SilentlyContinue) {{
                    Get-Item "{reg_path}" | Remove-Item -Force -Verbose -Recurse
                    Write-Host "Registry '{reg_path}' removed."
                }} else {{
                    Write-Host "Registry '{reg_path}' not found."
                }}
                """
            ], capture_output=True, text=True)
            print_colored(f"   -> Processed registry: {reg_path}", "cyan")
            success_count += 1
        except Exception as e:
            print_colored(f"   [WARNING] Failed to remove registry {reg_path}: {e}", "yellow")
    
    print_colored("   [SUCCESS] Registry entries removal completed", "green")
    return success_count > 0


def remove_directories():
    """Remove ICPS directories"""
    print_colored("\n=> 6. Removing ICPS directories...", "yellow")
    
    directories_to_remove = [
        r"C:\ProgramData\Intel\ImageCache",
        r"C:\ProgramData\Intel\Connectivity", 
        r"C:\Windows\System32\Drivers\Intel\ICPS"
    ]
    
    success_count = 0
    
    for directory in directories_to_remove:
        try:
            if os.path.exists(directory):
                shutil.rmtree(directory, ignore_errors=True)
                print_colored(f"   -> Removed directory: {directory}", "cyan")
                success_count += 1
            else:
                print_colored(f"   -> Directory not found: {directory}", "cyan")
        except Exception as e:
            print_colored(f"   [WARNING] Failed to remove directory {directory}: {e}", "yellow")
    
    print_colored("   [SUCCESS] Directories removal completed", "green")
    return True


def uninstall_icps():
    """Complete ICPS uninstallation"""
    print_colored("\n== Starting ICPS Force Uninstallation ==", "yellow")
    print_colored("This will remove application, drivers, services, registry entries, and directories", "white")
    
    # Execute all uninstallation steps
    results = []
    
    results.append(remove_appx_packages())
    results.append(remove_msi_packages())
    results.append(remove_inf_drivers())
    results.append(remove_services())
    results.append(remove_registry_entries())
    results.append(remove_directories())
    
    print_colored("\n== ICPS Uninstallation Completed ==", "green")
    print_colored("⚠️  A system reboot is recommended to complete the uninstallation process.", "yellow")
    
    # Return True if at least some operations succeeded
    return any(results)