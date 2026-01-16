#!/usr/bin/env python3
"""
ICPS Management Tool - Main Entry Point
Modular ICPS installation and uninstallation tool
"""

import sys

from icps_utils import print_colored, is_admin
from icps_installer import install_icps
from icps_uninstaller import uninstall_icps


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