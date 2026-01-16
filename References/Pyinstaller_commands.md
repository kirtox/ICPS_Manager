# PyInstaller Commands for ICPS Management Tool

## Modular Version (Recommended)

### 📦 Basic Packaging
```bash
pyinstaller --onefile --console --name "ICPS_Manager" icps_main.py
```

### 📦 Full Packaging with Icon
```bash
pyinstaller --name ICPS_Manager --onefile --console --icon=./assets/images/intel_logo.ico icps_main.py
```

### 🔗 Using Spec File (Advanced)
```bash
# First generate spec file (optional)
pyinstaller --name ICPS_Manager --onefile --console --icon=./assets/images/intel_logo.ico icps_main.py

# Then use spec file for rebuilding
pyinstaller --clean --noconfirm icps_manager.spec
```

---

## Legacy Single File Version

### 📦 Initialization
```bash
pyinstaller --name ICPS_Installation --onefile --console --icon=./assets/images/intel_logo.ico icps_install.py
```

### 🔗 Generate exe file
```bash
pyinstaller --clean --noconfirm icps_install.spec
```

---

## Module Structure
The modular version consists of:
- `icps_main.py` - Main entry point and menu system ⭐ **This is what you package**
- `icps_utils.py` - Common utilities and helper functions
- `icps_archive.py` - Archive extraction functionality
- `icps_installer.py` - Installation logic
- `icps_uninstaller.py` - Uninstallation logic

## File Structure for Packaging
```
project_folder/
├── icps_main.py          ← Package this file
├── icps_utils.py         ← Auto-included
├── icps_archive.py       ← Auto-included
├── icps_installer.py     ← Auto-included
├── icps_uninstaller.py   ← Auto-included
├── assets/
│   └── images/
│       └── intel_logo.ico
└── ICPS-*.zip           ← Your installation files
```

## Command Explanation
- `--onefile`: Creates a single executable file
- `--console`: Shows console window (important for user interaction)
- `--name`: Sets the output executable name
- `--icon`: Adds custom icon (optional)
- `--clean`: Removes temporary files before building
- `--noconfirm`: Overwrites existing spec file without asking

## Output Location
The executable will be created in the `dist/` folder.

## Notes
- PyInstaller automatically detects and includes all imported modules
- The executable will include all necessary Python dependencies
- Test the executable on a clean system to ensure all dependencies are included
- All modules must be in the same directory as `icps_main.py`

