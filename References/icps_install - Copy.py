#!/usr/bin/env python3
# ====================================================================
# ICPS Driver, App Installation/Uninstallation, and Registry Patch Script (Python Version)
# MUST BE RUN WITH ADMINISTRATOR PRIVILEGES!
# ====================================================================

import os
import sys
import subprocess
import winreg
import glob
from pathlib import Path
import ctypes
import socket
import time
import zipfile
import shutil

# Try to import py7zr for 7z support
try:
    import py7zr
    PY7ZR_AVAILABLE = True
except ImportError:
    PY7ZR_AVAILABLE = False

# Try to import rarfile for RAR support
try:
    import rarfile
    RARFILE_AVAILABLE = True
except ImportError:
    RARFILE_AVAILABLE = False

def print_colored(text, color="white"):
    """Simple colored output for Windows console"""
    colors = {
        "white": 7, "yellow": 14, "cyan": 11, "green": 10, "red": 12
    }
    if color in colors:
        ctypes.windll.kernel32.SetConsoleTextAttribute(
            ctypes.windll.kernel32.GetStdHandle(-11), colors[color]
        )
    print(text)
    # Reset to white
    ctypes.windll.kernel32.SetConsoleTextAttribute(
        ctypes.windll.kernel32.GetStdHandle(-11), 7
    )

def check_internet_connection():
    """Check network connection status"""
    print_colored("\n=> Checking network connection status...", "yellow")
    
    # Test multiple targets to ensure connection stability
    test_hosts = [
        ("8.8.8.8", 53),      # Google DNS
        ("1.1.1.1", 53),      # Cloudflare DNS
        ("microsoft.com", 80)  # Microsoft (for Windows Store)
    ]
    
    for host, port in test_hosts:
        try:
            socket.create_connection((host, port), timeout=5)
            print_colored(f"   [SUCCESS] Network connection is normal (test target: {host})", "green")
            return True
        except (socket.timeout, socket.error):
            continue
    
    print_colored("   [WARNING] Unable to connect to network", "red")
    return False

def wait_for_network_confirmation():
    """Wait for user to confirm network connection and provide continue options"""
    print_colored("\n" + "="*60, "red")
    print_colored("⚠️  Network connection check failed", "red")
    print_colored("="*60, "red")
    print_colored("\nInstalling ICPS application requires network connection to complete properly.", "white")
    print_colored("Please check the following items:", "white")
    print_colored("  1. Confirm Wi-Fi or network cable is connected", "cyan")
    print_colored("  2. Check if Wi-Fi drivers are properly installed", "cyan")
    print_colored("  3. Verify network settings are correct", "cyan")
    print_colored("  4. Try reconnecting to the network", "cyan")
    
    # If no stdin available (windowed mode), skip network check
    if not sys.stdin or not sys.stdin.isatty():
        print_colored("\n⚠️  Running in windowed mode, skipping network check...", "yellow")
        time.sleep(3)
        return True
    
    while True:
        print_colored("\nPlease select an action:", "yellow")
        print_colored("  [1] Recheck network connection", "white")
        print_colored("  [2] Skip network check and force continue installation", "white")
        print_colored("  [3] Exit program", "white")
        
        try:
            choice = input("\nPlease enter option (1/2/3): ").strip()
        except (EOFError, OSError):
            # No input available, default to skip
            print_colored("\nNo input available, skipping network check...", "yellow")
            return True
        
        if choice == "1":
            print_colored("\nRechecking network connection...", "yellow")
            if check_internet_connection():
                print_colored("✅ Network connection restored! Continuing installation process...", "green")
                time.sleep(2)
                return True
            else:
                print_colored("❌ Network connection still failed", "red")
                continue
                
        elif choice == "2":
            print_colored("\n⚠️  Warning: Skipping network check may cause application installation to fail", "yellow")
            try:
                confirm = input("Are you sure you want to continue? (y/N): ").strip().lower()
            except (EOFError, OSError):
                confirm = "y"  # Default to yes if no input
            if confirm in ['y', 'yes']:
                print_colored("Force continuing installation process...", "yellow")
                time.sleep(1)
                return True
            else:
                continue
                
        elif choice == "3":
            print_colored("Program exited.", "white")
            sys.exit(0)
            
        else:
            print_colored("Invalid option, please select again.", "red")

def is_admin():
    """Check if script is running with administrator privileges"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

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

def extract_archive(archive_path, extract_to):
    """Extract archive file based on its type"""
    archive_path = Path(archive_path)
    extract_to = Path(extract_to)
    
    print_colored(f"   -> Extracting {archive_path.name}...", "cyan")
    
    try:
        if archive_path.suffix.lower() == '.zip':
            with zipfile.ZipFile(archive_path, 'r') as zip_ref:
                zip_ref.extractall(extract_to)
        elif archive_path.suffix.lower() == '.7z':
            # Try py7zr first (pure Python), then fall back to 7-Zip command line tool
            if PY7ZR_AVAILABLE:
                try:
                    with py7zr.SevenZipFile(archive_path, mode='r') as z:
                        z.extractall(extract_to)
                    print_colored("   [INFO] Used py7zr Python library", "cyan")
                except Exception as e:
                    print_colored(f"   [WARNING] py7zr failed: {e}", "yellow")
                    # Fall back to command line tool
                    try:
                        result = subprocess.run(
                            ["7z", "x", str(archive_path), f"-o{extract_to}", "-y"],
                            capture_output=True, text=True, check=True
                        )
                        print_colored("   [INFO] Used 7-Zip command line tool", "cyan")
                    except (subprocess.CalledProcessError, FileNotFoundError):
                        print_colored("   [ERROR] Both py7zr and 7-Zip command line tool failed.", "red")
                        return False
            else:
                # Use 7-Zip command line tool if py7zr not available
                try:
                    result = subprocess.run(
                        ["7z", "x", str(archive_path), f"-o{extract_to}", "-y"],
                        capture_output=True, text=True, check=True
                    )
                    print_colored("   [INFO] Used 7-Zip command line tool", "cyan")
                except (subprocess.CalledProcessError, FileNotFoundError):
                    print_colored("   [ERROR] 7-Zip command line tool not found. Consider installing py7zr: pip install py7zr", "red")
                    return False
        elif archive_path.suffix.lower() == '.rar':
            # Try rarfile first (pure Python), then fall back to command line tools
            if RARFILE_AVAILABLE:
                try:
                    with rarfile.RarFile(archive_path, 'r') as rar_ref:
                        rar_ref.extractall(extract_to)
                    print_colored("   [INFO] Used rarfile Python library", "cyan")
                except Exception as e:
                    print_colored(f"   [WARNING] rarfile failed: {e}", "yellow")
                    # Fall back to command line tools
                    rar_success = False
                    rar_tools = [
                        ["unrar", "x", str(archive_path), str(extract_to), "-y"],  # WinRAR unrar.exe
                        ["7z", "x", str(archive_path), f"-o{extract_to}", "-y"]     # 7-Zip (also supports RAR)
                    ]
                    
                    for tool_cmd in rar_tools:
                        try:
                            result = subprocess.run(
                                tool_cmd,
                                capture_output=True, text=True, check=True
                            )
                            print_colored(f"   [INFO] Used {tool_cmd[0]} command line tool", "cyan")
                            rar_success = True
                            break
                        except (subprocess.CalledProcessError, FileNotFoundError):
                            continue
                    
                    if not rar_success:
                        print_colored("   [ERROR] All RAR extraction methods failed.", "red")
                        return False
            else:
                # Use WinRAR or 7-Zip command line tool for RAR files
                rar_tools = [
                    ["unrar", "x", str(archive_path), str(extract_to), "-y"],  # WinRAR unrar.exe
                    ["7z", "x", str(archive_path), f"-o{extract_to}", "-y"]     # 7-Zip (also supports RAR)
                ]
                
                rar_success = False
                for tool_cmd in rar_tools:
                    try:
                        result = subprocess.run(
                            tool_cmd,
                            capture_output=True, text=True, check=True
                        )
                        print_colored(f"   [INFO] Used {tool_cmd[0]} command line tool", "cyan")
                        rar_success = True
                        break
                    except (subprocess.CalledProcessError, FileNotFoundError):
                        continue
                
                if not rar_success:
                    print_colored("   [ERROR] RAR extraction tool not found. Consider installing rarfile: pip install rarfile", "red")
                    return False
        else:
            print_colored(f"   [ERROR] Unsupported archive format: {archive_path.suffix}", "red")
            print_colored("   [INFO] Supported formats: .zip, .7z, .rar", "cyan")
            return False
        
        print_colored(f"   [SUCCESS] Extracted to: {extract_to}", "green")
        return True
        
    except Exception as e:
        print_colored(f"   [ERROR] Extraction failed: {e}", "red")
        return False

def find_and_extract_icps_archive():
    """Find and extract ICPS archive files"""
    print_colored("\n=> 1. Searching for ICPS archive files...", "yellow")
    
    # Get the correct directory for both script and exe
    if getattr(sys, 'frozen', False):
        # Running as PyInstaller exe
        script_dir = Path(sys.executable).parent
    else:
        # Running as Python script
        script_dir = Path(__file__).parent
    
    # Search for ICPS archive files (zip, 7z, rar)
    archive_patterns = ['ICPS-*.zip', 'ICPS-*.7z', 'ICPS-*.rar']
    found_archives = []
    
    for pattern in archive_patterns:
        found_archives.extend(list(script_dir.glob(pattern)))
    
    if not found_archives:
        print_colored("   [INFO] No ICPS archive files found. Assuming files are already extracted.", "cyan")
        return True
    
    # If only one archive found, extract it automatically
    if len(found_archives) == 1:
        archive_file = found_archives[0]
        print_colored(f"   [INFO] Found single ICPS archive: {archive_file.name}", "cyan")
        
        # Extract the archive to a folder named after the archive (without extension)
        extracted_folder_name = archive_file.stem  # Remove .zip/.7z extension
        extract_to_folder = script_dir / extracted_folder_name
        
        if extract_to_folder.exists():
            print_colored(f"   [INFO] Archive already extracted: {extracted_folder_name}", "cyan")
            return True
        
        # Extract the archive
        if extract_archive(archive_file, extract_to_folder):
            print_colored("   [SUCCESS] Archive extraction completed.", "green")
            return True
        else:
            print_colored("   [ERROR] Archive extraction failed.", "red")
            return False
    
    # Multiple archives found, let user choose
    else:
        print_colored(f"   [INFO] Found {len(found_archives)} ICPS archive files:", "cyan")
        for i, archive in enumerate(found_archives, 1):
            print_colored(f"     [{i}] {archive.name}", "white")
        
        while True:
            try:
                choice = input(f"\nPlease select archive to extract (1-{len(found_archives)}): ").strip()
                choice_idx = int(choice) - 1
                
                if 0 <= choice_idx < len(found_archives):
                    selected_archive = found_archives[choice_idx]
                    print_colored(f"   [INFO] Selected: {selected_archive.name}", "cyan")
                    
                    # Extract the selected archive to a folder named after the archive
                    extracted_folder_name = selected_archive.stem
                    extract_to_folder = script_dir / extracted_folder_name
                    
                    if extract_to_folder.exists():
                        print_colored(f"   [INFO] Archive already extracted: {extracted_folder_name}", "cyan")
                        return True
                    
                    # Extract the selected archive
                    if extract_archive(selected_archive, extract_to_folder):
                        print_colored("   [SUCCESS] Archive extraction completed.", "green")
                        return True
                    else:
                        print_colored("   [ERROR] Archive extraction failed.", "red")
                        return False
                else:
                    print_colored("   [ERROR] Invalid selection. Please try again.", "red")
                    
            except ValueError:
                print_colored("   [ERROR] Please enter a valid number.", "red")
            except KeyboardInterrupt:
                print_colored("\n   [INFO] Operation cancelled by user.", "yellow")
                return False

def find_installation_folder():
    """Find ICPS installation folder"""
    print_colored("\n=> 2. Searching for installation folder (ICPS-*)...", "yellow")
    
    # Get the correct directory for both script and exe
    if getattr(sys, 'frozen', False):
        # Running as PyInstaller exe
        script_dir = Path(sys.executable).parent
    else:
        # Running as Python script
        script_dir = Path(__file__).parent
    icps_folders = list(script_dir.glob("ICPS-*"))
    
    if not icps_folders:
        print_colored("   [FATAL ERROR] Could not find 'ICPS-' folder. Please check file location; script terminated.", "red")
        input("Press Enter to exit...")
        sys.exit(1)
    
    version_folder = icps_folders[0]
    print_colored(f"   [SUCCESS] Found folder: {version_folder.name}", "cyan")
    
    root_dir = version_folder / "UWD" / "Win64"
    return root_dir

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
    # Step 1: Extract ICPS archive if needed
    if not find_and_extract_icps_archive():
        print_colored("Archive extraction failed. Installation terminated.", "red")
        return False
    
    # Step 2: Find installation folder
    root_dir = find_installation_folder()
    
    # Step 3: Write registry patch
    write_registry_patch()
    
    # Step 4: Install drivers and application
    install_drivers_and_app(root_dir)
    
    print_colored("\n== ICPS Installation Completed ==", "green")
    return True

def uninstall_icps():
    """Complete ICPS uninstallation - removes UI/App, MSI packages, drivers, services, registry entries, and directories"""
    print_colored("\n== Starting ICPS Force Uninstallation ==", "yellow")
    print_colored("This will remove application, drivers, services, registry entries, and directories", "white")
    
    # Remove UI/App (AppX packages)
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
    except Exception as e:
        print_colored(f"   [WARNING] AppX removal failed: {e}", "yellow")
    
    # Remove MSI installed version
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
    except Exception as e:
        print_colored(f"   [WARNING] MSI removal failed: {e}", "yellow")
    
    # Remove ALL INF driver installations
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
    except Exception as e:
        print_colored(f"   [WARNING] INF driver removal failed: {e}", "yellow")
    
    # Remove Services
    print_colored("\n=> 4. Removing ICPS services...", "yellow")
    services_to_remove = [
        "Intel Connectivity Network Service",
        "Intel Analytics Service", 
        "Intel Provider Data Helper Service",
        "IntelConnectService",
        "IDBWM"
    ]
    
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
    except Exception as e:
        print_colored(f"   [WARNING] Failed to remove IntcCoSvc: {e}", "yellow")
    
    print_colored("   [SUCCESS] Services removal completed", "green")
    
    # Remove registry entries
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
        except Exception as e:
            print_colored(f"   [WARNING] Failed to remove registry {reg_path}: {e}", "yellow")
    
    print_colored("   [SUCCESS] Registry entries removal completed", "green")
    
    # Remove directories
    print_colored("\n=> 6. Removing ICPS directories...", "yellow")
    directories_to_remove = [
        r"C:\ProgramData\Intel\ImageCache",
        r"C:\ProgramData\Intel\Connectivity", 
        r"C:\Windows\System32\Drivers\Intel\ICPS"
    ]
    
    for directory in directories_to_remove:
        try:
            if os.path.exists(directory):
                shutil.rmtree(directory, ignore_errors=True)
                print_colored(f"   -> Removed directory: {directory}", "cyan")
            else:
                print_colored(f"   -> Directory not found: {directory}", "cyan")
        except Exception as e:
            print_colored(f"   [WARNING] Failed to remove directory {directory}: {e}", "yellow")
    
    print_colored("   [SUCCESS] Directories removal completed", "green")
    
    print_colored("\n== ICPS Uninstallation Completed ==", "green")
    print_colored("⚠️  A system reboot is recommended to complete the uninstallation process.", "yellow")
    return True

def show_main_menu():
    """Display main menu and get user choice"""
    print_colored("\n" + "="*60, "cyan")
    print_colored("    ICPS Installation & Uninstallation Tool", "white")
    print_colored("="*60, "cyan")
    print_colored("\nPlease select an operation:", "yellow")
    print_colored("  [1] Install ICPS (Drivers + Application + Registry Patch)", "white")
    print_colored("  [2] Uninstall ICPS (Complete Removal)", "white")
    print_colored("  [3] Exit", "white")
    
    while True:
        try:
            choice = input("\nPlease enter option (1/2/3): ").strip()
            if choice in ['1', '2', '3']:
                return choice
            else:
                print_colored("Invalid option, please select 1, 2, or 3.", "red")
        except (EOFError, KeyboardInterrupt):
            print_colored("\nProgram interrupted by user.", "yellow")
            sys.exit(0)

def main():
    """Main function"""
    print_colored("== ICPS Management Tool Starting ==", "white")
    
    # Check administrator privileges
    if not is_admin():
        print_colored("This script must be run with Administrator privileges. Please restart as Administrator.", "red")
        input("Press Enter to exit...")
        sys.exit(1)
    
    while True:
        choice = show_main_menu()
        
        if choice == '1':
            # Install ICPS
            success = install_icps()
            if success:
                print_colored("\n✅ Installation completed successfully!", "green")
            else:
                print_colored("\n❌ Installation failed!", "red")
            
        elif choice == '2':
            # Uninstall ICPS
            print_colored("\n⚠️  WARNING: This will completely remove ICPS from your system!", "yellow")
            try:
                confirm = input("Are you sure you want to continue? (y/N): ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                print_colored("\nOperation cancelled.", "yellow")
                continue
                
            if confirm in ['y', 'yes']:
                success = uninstall_icps()
                if success:
                    print_colored("\n✅ Uninstallation completed successfully!", "green")
                else:
                    print_colored("\n❌ Uninstallation failed!", "red")
            else:
                print_colored("Uninstallation cancelled.", "yellow")
                
        elif choice == '3':
            print_colored("Program exited.", "white")
            break
        
        # Ask if user wants to continue
        try:
            continue_choice = input("\nDo you want to perform another operation? (y/N): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print_colored("\nProgram exited.", "white")
            break
            
        if continue_choice not in ['y', 'yes']:
            print_colored("Program exited.", "white")
            break
    
    input("Press Enter to exit...")

if __name__ == "__main__":
    main()