#!/usr/bin/env python3
"""
ICPS Installation Module
Handles ICPS installation including drivers, application, and registry patches
"""

import subprocess
import winreg
import sys

from icps_utils import print_colored, check_internet_connection, wait_for_network_confirmation
from icps_archive import find_and_extract_icps_archive, get_installation_folder


def write_registry_patch():
    """Write registry patch configuration"""
    print_colored("\n=> 3. Writing registry patch...", "yellow")
    
    registry_path_base = r"SYSTEM\CurrentControlSet\Services\Intel Connectivity Network Service"
    reg_value_name = "ValidateOneList"
    reg_value_data = ["Win32_ComputerSystem|Manufacturer@.*"]
    
    try:
        # Write to Parameters path
        path_params = f"{registry_path_base}\\Parameters"
        try:
            key_params = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, path_params)
            winreg.SetValueEx(key_params, reg_value_name, 0, winreg.REG_MULTI_SZ, reg_value_data)
            winreg.CloseKey(key_params)
        except Exception as e:
            print_colored(f"   [WARNING] Parameters path failed: {e}", "yellow")
        
        # Write to ServiceCFG path
        path_cfg = f"{registry_path_base}\\ServiceCFG"
        try:
            key_cfg = winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, path_cfg)
            winreg.SetValueEx(key_cfg, reg_value_name, 0, winreg.REG_MULTI_SZ, reg_value_data)
            winreg.CloseKey(key_cfg)
        except Exception as e:
            print_colored(f"   [WARNING] ServiceCFG path failed: {e}", "yellow")
        
        print_colored("   [SUCCESS] Registry configuration complete. Continuing automatically.", "cyan")
        
    except Exception as e:
        print_colored(f"   [ERROR] Registry configuration failed: {e}", "red")


def install_drivers_and_app(root_dir):
    """Install drivers and application"""
    print_colored("\n=> 4. Installing drivers and application...", "yellow")
    
    # Set file paths
    inf_comp = root_dir / "Drivers" / "ICPSComponent" / "ICPSComponent.inf"
    inf_ext = root_dir / "Drivers" / "ICPSExtension" / "ICPSExtension.inf"
    appx_path = root_dir / "App" / "ICPS.appx"
    
    # Install ICPSComponent Driver
    print("   -> 4.1 Installing ICPSComponent Driver...")
    try:
        result = subprocess.run(
            ["pnputil", "/add-driver", str(inf_comp), "/install"],
            capture_output=True, text=True, check=True
        )
        print(result.stdout)
        print_colored("      [pnputil executed]", "green")
    except subprocess.CalledProcessError as e:
        print_colored(f"      [ERROR] ICPSComponent driver installation failed: {e}", "red")
    
    # Install ICPSExtension Driver
    print("   -> 4.2 Installing ICPSExtension Driver...")
    try:
        result = subprocess.run(
            ["pnputil", "/add-driver", str(inf_ext), "/install"],
            capture_output=True, text=True, check=True
        )
        print(result.stdout)
        print_colored("      [pnputil executed]", "green")
    except subprocess.CalledProcessError as e:
        print_colored(f"      [ERROR] ICPSExtension driver installation failed: {e}", "red")
    
    # Install Appx Application (requires network connection)
    print("   -> 4.3 Installing ICPS.appx Application...")
    
    # Check network connection before installing Appx
    if not check_internet_connection():
        wait_for_network_confirmation()
    
    try:
        result = subprocess.run(
            ["powershell", "-Command", f"Add-AppxPackage -Path '{appx_path}'"],
            capture_output=True, text=True, check=True
        )
        print_colored("      [SUCCESS] Application installation successful.", "green")
    except subprocess.CalledProcessError as e:
        print_colored(f"      [ERROR] Application installation failed: {e}", "red")
        print_colored("      Tip: If installation fails, please confirm network connection is normal and retry", "yellow")


def install_icps():
    """Execute ICPS installation process"""
    print_colored("== ICPS Installation Starting ==", "white")
    
    # Execute installation steps
    # Step 1: Extract ICPS archive if needed and get the extracted folder
    extracted_folder = find_and_extract_icps_archive()
    if extracted_folder is None:
        print_colored("Archive extraction failed. Installation terminated.", "red")
        return False
    
    # Step 2: Get installation folder from the extracted folder
    root_dir = get_installation_folder(extracted_folder)
    if root_dir is None:
        print_colored("Installation folder preparation failed. Installation terminated.", "red")
        return False
    
    # Step 3: Write registry patch
    write_registry_patch()
    
    # Step 4: Install drivers and application
    install_drivers_and_app(root_dir)
    
    print_colored("\n== ICPS Installation Completed ==", "green")
    return True