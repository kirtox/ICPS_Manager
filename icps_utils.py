#!/usr/bin/env python3
"""
ICPS Utility Functions
Common utilities for ICPS installation and uninstallation
"""

import ctypes
import socket
import sys
import time
from pathlib import Path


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


def is_admin():
    """Check if script is running with administrator privileges"""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False


def get_script_directory():
    """Get the correct directory for both script and exe"""
    if getattr(sys, 'frozen', False):
        # Running as PyInstaller exe
        return Path(sys.executable).parent
    else:
        # Running as Python script
        return Path(__file__).parent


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