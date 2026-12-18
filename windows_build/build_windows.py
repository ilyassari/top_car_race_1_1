#!/usr/bin/env python3
"""
Windows .exe build script for Top Car Race 1.1 using PyInstaller.
Run this on Windows (or in a Windows VM/CI) to build the executable.
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

# Configuration
APP_NAME = "Top Car Race 1.1"
MAIN_SCRIPT = "main.py"
ICON = "assets/images/cover.png"  # Will be converted to .ico
OUTPUT_DIR = "dist"
BUILD_DIR = "build"
SPEC_FILE = "TopCarRace.spec"

# Assets to include
ASSETS = [
    "assets",
    "game",
    "settings.py",
    "requirements.txt",
    "README.md",
    "data",
]

def run_cmd(cmd, check=True):
    """Run a command and return result."""
    print(f"Running: {cmd}")
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if result.stdout:
        print(result.stdout)
    if result.stderr:
        print(result.stderr)
    if check and result.returncode != 0:
        raise RuntimeError(f"Command failed: {cmd}")
    return result

def create_spec():
    """Create PyInstaller spec file."""
    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['{MAIN_SCRIPT}'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('assets', 'assets'),
        ('game', 'game'),
        ('settings.py', '.'),
        ('requirements.txt', '.'),
        ('README.md', '.'),
        ('data', 'data'),
    ],
    hiddenimports=[
        'pygame',
        'pygame._sdl2',
        'pygame._freetype',
    ],
    hookspath=[],
    hooksconfig={{}},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='{APP_NAME}',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,  # Set to True for debugging
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='assets/images/cover.ico',
)
'''

    with open(SPEC_FILE, 'w') as f:
        f.write(spec_content)
    print(f"Created {SPEC_FILE}")

def convert_icon():
    """Convert PNG to ICO for Windows."""
    try:
        from PIL import Image
        img = Image.open(ICON)
        sizes = [(16,16), (32,32), (48,48), (64,64), (128,128), (256,256)]
        img.save('assets/images/cover.ico', sizes=sizes)
        print("Created cover.ico")
    except Exception as e:
        print(f"Could not convert icon: {e}")
        # Create a dummy ico if PIL not available
        if not os.path.exists('assets/images/cover.ico'):
            shutil.copy2(ICON, 'assets/images/cover.ico')

def clean():
    """Clean previous builds."""
    for path in [OUTPUT_DIR, BUILD_DIR, SPEC_FILE]:
        if os.path.exists(path):
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            print(f"Cleaned {path}")

def main():
    print(f"Building {APP_NAME} for Windows...")
    
    # Ensure we're in the project root
    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
    print(f"Working in: {os.getcwd()}")
    
    # Install PyInstaller if needed
    run_cmd(f"{sys.executable} -m pip install --quiet pyinstaller pillow")
    
    # Convert icon
    convert_icon()
    
    # Clean previous builds
    clean()
    
    # Create spec file
    create_spec()
    
    # Build
    run_cmd(f"pyinstaller {SPEC_FILE} --clean")
    
    # Verify output
    exe_path = Path(OUTPUT_DIR) / f"{APP_NAME}.exe"
    if exe_path.exists():
        size = exe_path.stat().st_size / (1024 * 1024)
        print(f"\n✅ Build successful!")
        print(f"Executable: {exe_path}")
        print(f"Size: {size:.1f} MB")
    else:
        print("\n❌ Build failed - executable not found")
        sys.exit(1)

if __name__ == "__main__":
    main()
