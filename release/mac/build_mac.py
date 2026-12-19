#!/usr/bin/env python3
"""
macOS .app bundle build script for Top Car Race 1.1 using PyInstaller.
Run this on macOS to build the application bundle.

Usage:
    python3 build_mac.py

Output:
    dist/Top Car Race 1.1.app   (macOS application bundle)
    dist/TopCarRace-1.1.dmg     (optional disk image, if create-dmg is installed)
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path

# Configuration
APP_NAME = "Top Car Race 1.1"
APP_ID = "org.ilyassari.TopCarRace"
MAIN_SCRIPT = "main.py"
ICON = "assets/images/cover.png"  # Will be converted to .icns
ICON_ICNS = "assets/images/cover.icns"
OUTPUT_DIR = "dist"
BUILD_DIR = "build"
SPEC_FILE = "TopCarRace.spec"

# Assets to include
DATA_DIRS = [
    "assets",
    "game",
    "data",
]
DATA_FILES = [
    "settings.py",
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


def convert_icon():
    """Convert PNG to ICNS for macOS."""
    icns_path = Path(ICON_ICNS)
    if icns_path.exists():
        print(f"Icon already exists: {icns_path}")
        return str(icns_path)

    # Try using iconutil (macOS built-in)
    iconset_dir = Path("assets/images/cover.iconset")
    iconset_dir.mkdir(exist_ok=True)

    sizes = [(16, 16), (32, 32), (64, 64), (128, 128), (256, 256), (512, 512)]
    try:
        from PIL import Image
        img = Image.open(ICON)
        for w, h in sizes:
            resized = img.resize((w, h), Image.LANCZOS)
            resized.save(iconset_dir / f"icon_{w}x{h}.png")
        # Also save @2x versions
        for w, h in [(32, 32), (64, 64), (256, 256), (512, 512)]:
            resized = img.resize((w * 2, h * 2), Image.LANCZOS)
            resized.save(iconset_dir / f"icon_{w}x{h}@2x.png")

        result = run_cmd(
            f"iconutil -c icns {iconset_dir} -o {icns_path}", check=False
        )
        if icns_path.exists():
            print(f"Created {icns_path}")
            shutil.rmtree(iconset_dir, ignore_errors=True)
            return str(icns_path)
    except ImportError:
        print("PIL not available, trying iconutil with PNG directly")

    # Fallback: copy PNG if conversion fails
    if not icns_path.exists():
        shutil.copy2(ICON, icns_path)
        print(f"Copied PNG as fallback icon: {icns_path}")
    return str(icns_path)


def create_info_plist():
    """Create Info.plist for the .app bundle."""
    plist_content = f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key>
    <string>{APP_NAME}</string>
    <key>CFBundleDisplayName</key>
    <string>{APP_NAME}</string>
    <key>CFBundleIdentifier</key>
    <string>{APP_ID}</string>
    <key>CFBundleVersion</key>
    <string>1.1.0</string>
    <key>CFBundleShortVersionString</key>
    <string>1.1.0</string>
    <key>CFBundlePackageType</key>
    <string>APPL</string>
    <key>CFBundleIconFile</key>
    <string>cover.icns</string>
    <key>LSMinimumSystemVersion</key>
    <string>10.13</string>
    <key>NSHighResolutionCapable</key>
    <true/>
    <key>LSApplicationCategoryType</key>
    <string>public.app-category.arcade-games</string>
</dict>
</plist>"""
    return plist_content


def create_spec():
    """Create PyInstaller spec file for macOS."""
    icon_path = convert_icon()
    spec_content = f'''# -*- mode: python ; coding: utf-8 -*-

block_cipher = None

a = Analysis(
    ['{MAIN_SCRIPT}'],
    pathex=['.'],
    binaries=[],
    datas=[
        ('assets', 'assets'),
        ('game', 'game'),
        ('data', 'data'),
        ('settings.py', '.'),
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
    exclude_binaries=True,
    name='{APP_NAME}',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity='-',
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='{APP_NAME}',
)

app = BUNDLE(
    coll,
    name='{APP_NAME}.app',
    icon='{icon_path}',
    bundle_identifier='{APP_ID}',
    info_plist_content='''
{create_info_plist()}''',
)
'''

    with open(SPEC_FILE, 'w') as f:
        f.write(spec_content)
    print(f"Created {SPEC_FILE}")


def clean():
    """Clean previous builds."""
    for path in [OUTPUT_DIR, BUILD_DIR, SPEC_FILE]:
        if os.path.exists(path):
            if os.path.isdir(path):
                shutil.rmtree(path)
            else:
                os.remove(path)
            print(f"Cleaned {path}")


def create_dmg():
    """Create a .dmg disk image if possible."""
    dmg_path = Path(OUTPUT_DIR) / f"TopCarRace-1.1.dmg"
    if shutil.which("create-dmg") or shutil.which("hdiutil"):
        app_path = Path(OUTPUT_DIR) / f"{APP_NAME}.app"
        cmd = f'hdiutil create -volname "{APP_NAME}" -srcfolder "{app_path}" -ov -format UDZO "{dmg_path}"'
        result = run_cmd(cmd, check=False)
        if dmg_path.exists():
            print(f"Created {dmg_path}")
            return True
    print("create-dmg not available, skipping .dmg creation")
    return False


def main():
    print(f"Building {APP_NAME} for macOS...")
    print(f"Platform: {sys.platform}")

    if sys.platform != "darwin":
        print("\n⚠️  WARNING: This script is intended for macOS.")
        print("   Running on other platforms may not produce a working .app bundle.\n")

    # Ensure we're in the project root
    os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/../..")
    print(f"Working in: {os.getcwd()}")

    # Install PyInstaller if needed
    run_cmd(f"{sys.executable} -m pip install --quiet pyinstaller pillow")

    # Clean previous builds
    clean()

    # Create spec file
    create_spec()

    # Build
    run_cmd(f"pyinstaller {SPEC_FILE} --clean --windowed")

    # Verify output
    app_path = Path(OUTPUT_DIR) / f"{APP_NAME}.app"
    if app_path.exists():
        print(f"\n✅ Build successful!")
        print(f"App bundle: {app_path}")
        total_size = sum(f.stat().st_size for f in app_path.rglob("*") if f.is_file())
        print(f"Size: {total_size / (1024 * 1024):.1f} MB")

        # Try to create DMG
        create_dmg()
    else:
        print("\n❌ Build failed - .app bundle not found")
        sys.exit(1)


if __name__ == "__main__":
    main()
