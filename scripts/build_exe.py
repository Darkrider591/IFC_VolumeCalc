"""
Build script for packaging IFC BIM Attribute Parser into a standalone Windows .exe.
Uses PyInstaller with automatic collection of ifcopenshell and PySide6 dependencies.
"""
import os
import sys
import PyInstaller.__main__

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENTRY_POINT = os.path.join(BASE_DIR, "src", "main.py")
DIST_DIR = os.path.join(BASE_DIR, "dist")
BUILD_DIR = os.path.join(BASE_DIR, "build")
ICON_PATH = os.path.join(BASE_DIR, "resources", "icon.ico")
RESOURCES_DIR = os.path.join(BASE_DIR, "resources")


def build(onefile: bool = True):
    app_name = "IFC_VolumeCalc_v1.5"
    print("=" * 60)
    print(f"Starting PyInstaller build for {app_name} (onefile={onefile})...")
    print(f"Base Directory: {BASE_DIR}")
    print(f"Entry Point:    {ENTRY_POINT}")
    print(f"Icon Path:      {ICON_PATH}")
    print("=" * 60)

    # PyInstaller arguments
    args = [
        ENTRY_POINT,
        f"--name={app_name}",
        "--noconsole",  # GUI mode without console window
        "--noconfirm",  # Overwrite output directory without confirmation
        "--clean",
        f"--distpath={DIST_DIR}",
        f"--workpath={BUILD_DIR}",
        f"--icon={ICON_PATH}",
        f"--add-data={RESOURCES_DIR};resources",
        "--collect-all=ifcopenshell",
        "--collect-submodules=pandas",
        "--collect-submodules=openpyxl",
        "--collect-submodules=PySide6",
        "--hidden-import=src",
        "--hidden-import=src.core",
        "--hidden-import=src.core.gost_profiles",
        "--hidden-import=src.ui",
        "--hidden-import=src.ui.components.gost_calculator_dialog",
    ]

    if onefile:
        args.append("--onefile")
    else:
        args.append("--onedir")

    PyInstaller.__main__.run(args)

    print("\n" + "=" * 60)
    if onefile:
        exe_path = os.path.join(DIST_DIR, f"{app_name}.exe")
        print(f"Build complete! Executable created at:\n{exe_path}")
    else:
        exe_path = os.path.join(DIST_DIR, app_name, f"{app_name}.exe")
        print(f"Build complete! Portable app created at:\n{exe_path}")
    print("=" * 60)
    return exe_path


if __name__ == "__main__":
    # Default to onefile build if not specified
    is_onedir = "--onedir" in sys.argv
    build(onefile=not is_onedir)
