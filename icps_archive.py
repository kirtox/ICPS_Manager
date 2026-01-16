#!/usr/bin/env python3
"""
ICPS Archive Management
Handles extraction of ICPS archive files (zip, 7z, rar)
"""

import subprocess
import zipfile
from pathlib import Path

from icps_utils import print_colored, get_script_directory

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
    """Find and extract ICPS archive files, returns the extracted folder path"""
    print_colored("\n=> 1. Searching for ICPS archive files...", "yellow")
    
    script_dir = get_script_directory()
    
    # Search for ICPS archive files (zip, 7z, rar)
    archive_patterns = ['ICPS-*.zip', 'ICPS-*.7z', 'ICPS-*.rar']
    found_archives = []
    
    for pattern in archive_patterns:
        found_archives.extend(list(script_dir.glob(pattern)))
    
    if not found_archives:
        print_colored("   [INFO] No ICPS archive files found. Looking for existing extracted folders...", "cyan")
        # Look for existing ICPS folders
        icps_folders = list(script_dir.glob("ICPS-*"))
        if icps_folders:
            # Return the first found folder (user didn't extract anything new)
            return icps_folders[0]
        else:
            print_colored("   [ERROR] No ICPS archives or folders found.", "red")
            return None
    
    # If only one archive found, extract it automatically
    if len(found_archives) == 1:
        archive_file = found_archives[0]
        print_colored(f"   [INFO] Found single ICPS archive: {archive_file.name}", "cyan")
        
        # Extract the archive to a folder named after the archive (without extension)
        extracted_folder_name = archive_file.stem  # Remove .zip/.7z extension
        extract_to_folder = script_dir / extracted_folder_name
        
        if extract_to_folder.exists():
            print_colored(f"   [INFO] Archive already extracted: {extracted_folder_name}", "cyan")
            return extract_to_folder
        
        # Extract the archive
        if extract_archive(archive_file, extract_to_folder):
            print_colored("   [SUCCESS] Archive extraction completed.", "green")
            return extract_to_folder
        else:
            print_colored("   [ERROR] Archive extraction failed.", "red")
            return None
    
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
                        return extract_to_folder
                    
                    # Extract the selected archive
                    if extract_archive(selected_archive, extract_to_folder):
                        print_colored("   [SUCCESS] Archive extraction completed.", "green")
                        return extract_to_folder
                    else:
                        print_colored("   [ERROR] Archive extraction failed.", "red")
                        return None
                else:
                    print_colored("   [ERROR] Invalid selection. Please try again.", "red")
                    
            except ValueError:
                print_colored("   [ERROR] Please enter a valid number.", "red")
            except KeyboardInterrupt:
                print_colored("\n   [INFO] Operation cancelled by user.", "yellow")
                return None


def get_installation_folder(extracted_folder):
    """Get installation folder from the extracted folder"""
    print_colored("\n=> 2. Preparing installation folder...", "yellow")
    
    if extracted_folder is None:
        print_colored("   [ERROR] No extracted folder provided.", "red")
        return None
    
    print_colored(f"   [INFO] Using extracted folder: {extracted_folder.name}", "cyan")
    
    root_dir = extracted_folder / "UWD" / "Win64"
    
    # Verify the expected structure exists
    if not root_dir.exists():
        print_colored(f"   [ERROR] Expected structure not found in {extracted_folder.name}", "red")
        print_colored(f"   [ERROR] Looking for: {root_dir}", "red")
        print_colored("   [INFO] Expected structure: ICPS-folder/UWD/Win64/", "cyan")
        return None
    
    print_colored(f"   [SUCCESS] Installation folder ready: {root_dir}", "green")
    return root_dir