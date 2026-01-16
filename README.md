# ICPS_Manager

ICPS_Manager is a Windows command-line tool for installing and completely uninstalling Intel Connectivity Performance Suite (ICPS) from a machine.

It automates:
- Extracting an ICPS release archive (ZIP / 7Z / RAR)
- Installing ICPS drivers via `pnputil`
- Installing the ICPS AppX package via PowerShell (`Add-AppxPackage`)
- Applying a registry configuration required by the service
- Performing a “force uninstall” that removes packages, drivers, services, registry entries, and directories

> Important: This tool makes system-level changes (drivers, services, registry). Run only on systems where you understand and accept the impact.

---

## Features

- Interactive menu (Install / Uninstall / Exit)
- Auto-detects ICPS archives named `ICPS-*.zip`, `ICPS-*.7z`, or `ICPS-*.rar` in the same folder as the script/exe
- Supports already-extracted ICPS folders named `ICPS-*`
- Handles common uninstall cleanup tasks and recommends a reboot

---

## Requirements

- Windows 10/11
- Administrator privileges (must run as Admin)
- Python 3.8+ (if running from source)
- PowerShell available on the system
- Driver installation capability (`pnputil` is built into Windows)

### Optional (archive extraction)

Archive extraction supports multiple methods:

- For `.zip`: built-in Python `zipfile` (no extras needed)
- For `.7z`:
	- Preferred: `py7zr` (`pip install py7zr`)
	- Fallback: `7z` command-line tool available on PATH
- For `.rar`:
	- Preferred: `rarfile` (`pip install rarfile`) plus a backend extractor if required by your environment
	- Fallback: `unrar` or `7z` command-line tool available on PATH

---

## ICPS Package Layout (expected)

After extraction, the tool expects this structure:

```
ICPS-<version>\
	UWD\
		Win64\
			App\
				ICPS.appx
			Drivers\
				ICPSComponent\ICPSComponent.inf
				ICPSExtension\ICPSExtension.inf
```

If the archive or folder you provide does not follow this layout, installation will stop.

---

## How To Run

### Run from source

1. Open an elevated terminal (Run as Administrator)
2. From the project folder:

```powershell
python .\icps_main.py
```

### Run as a packaged EXE (PyInstaller)

1. Build the executable (see “Build EXE” below)
2. Run the EXE as Administrator

---

## Install Flow (what it does)

Choosing **Install** performs:

1. Search for `ICPS-*.zip/.7z/.rar` in the tool directory and extract it (or reuse an existing `ICPS-*` folder)
2. Prepare the root folder at `ICPS-*\UWD\Win64`
3. Write a registry configuration:
	 - `HKLM\SYSTEM\CurrentControlSet\Services\Intel Connectivity Network Service\Parameters`
	 - `HKLM\SYSTEM\CurrentControlSet\Services\Intel Connectivity Network Service\ServiceCFG`
	 - Value: `ValidateOneList` (REG_MULTI_SZ)
4. Install drivers using `pnputil`:
	 - `Drivers\ICPSComponent\ICPSComponent.inf`
	 - `Drivers\ICPSExtension\ICPSExtension.inf`
5. Install the AppX:
	 - `App\ICPS.appx` using `Add-AppxPackage`
	 - The script checks network connectivity first because AppX install may require it

---

## Uninstall Flow (what it does)

Choosing **Uninstall** attempts a full cleanup:

1. Remove ICPS AppX packages (including Intel Connectivity packages)
2. Remove MSI packages if present
3. Remove INF-installed drivers by scanning `C:\Windows\inf\oem*.inf` for ICPS-related markers and calling `pnputil /delete-driver`
4. Stop and delete ICPS-related services (e.g., Intel Connectivity Network Service, IntelConnectService, IDBWM, INTCCoSvc)
5. Remove ICPS-related registry keys
6. Remove related directories (for example under `C:\ProgramData\Intel\...`)

A reboot is recommended after uninstall.

---

## Build EXE (PyInstaller)

This repo includes a PyInstaller spec file and example commands.

### Option A: One-liner (simple)

```powershell
pyinstaller --name ICPS_Manager --onefile --windowed --icon=./assets/images/intel_logo.ico icps_main.py
```

### Option B: Using the spec file (recommended)

```powershell
pyinstaller --clean --noconfirm ICPS_Manager.spec
```

Notes:
- The spec currently builds with `console=True` (shows a console window). If you want a windowed app, change the spec accordingly.
- Ensure the icon path `assets\images\intel_logo.ico` exists.

---

## Troubleshooting

### “This script must be run with Administrator privileges”

Run PowerShell/Terminal as Administrator, then start the tool again.

### Driver install fails (pnputil errors)

- Confirm you are running as Administrator
- Confirm the `.inf` paths exist under `ICPS-*\UWD\Win64\Drivers\...`
- Some environments enforce driver signing or policy restrictions

### AppX install fails

- Confirm you have a working network connection
- Confirm the AppX path exists: `...\App\ICPS.appx`
- Try installing manually to see the detailed error:

```powershell
Add-AppxPackage -Path "C:\path\to\ICPS.appx"
```

### Archive extraction fails

- Prefer installing `py7zr` for `.7z` archives
- Ensure `7z` / `unrar` is installed and available on PATH if you rely on external tools

---

## Project Files

- `icps_main.py`: interactive entry point
- `icps_installer.py`: install workflow
- `icps_uninstaller.py`: uninstall workflow
- `icps_archive.py`: archive discovery and extraction
- `icps_utils.py`: admin check, networking check, colored output

---

## Safety Notes

- Use on test machines first.
- Uninstall is aggressive by design and may remove Intel connectivity components beyond ICPS if they match the package/service patterns.