"""
Build script for packaging IFC BIM Attribute Parser v2.0 into a standalone Windows .exe.
Target: dist/IFC_VolumeCalc_v2.0.exe
"""
import os
import sys
import shutil
import PyInstaller.__main__

V2_DIR = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(V2_DIR) == "scripts":
    V2_DIR = os.path.dirname(V2_DIR)

ROOT_DIR = os.path.dirname(V2_DIR)
ENTRY_POINT = os.path.join(V2_DIR, "main.py")
DIST_DIR = os.path.join(ROOT_DIR, "dist")
BUILD_DIR = os.path.join(ROOT_DIR, "build", "v2.0")
ICON_PATH = os.path.join(V2_DIR, "resources", "icon.ico")
RESOURCES_DIR = os.path.join(V2_DIR, "resources")


def build(onefile: bool = True):
    app_name = "IFC_VolumeCalc_v2.0"
    print("=" * 60)
    print(f"Starting PyInstaller build for {app_name} (onefile={onefile})...")
    print(f"V2 Directory:   {V2_DIR}")
    print(f"Entry Point:    {ENTRY_POINT}")
    print(f"Icon Path:      {ICON_PATH}")
    print(f"Dist Dir:       {DIST_DIR}")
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
        f"--paths={V2_DIR}",
        "--collect-all=ifcopenshell",
        "--collect-submodules=pandas",
        "--collect-submodules=openpyxl",
        "--collect-submodules=PySide6",
        "--hidden-import=core",
        "--hidden-import=core.models",
        "--hidden-import=core.numeric_utils",
        "--hidden-import=core.gost_profiles",
        "--hidden-import=core.ifc_parser",
        "--hidden-import=core.aggregator",
        "--hidden-import=core.exporter",
        "--hidden-import=ui",
        "--hidden-import=ui.main_window",
        "--hidden-import=ui.components.gost_calculator_dialog",
        "--hidden-import=ui.components.missing_elements_view",
        "--hidden-import=ui.components.attribute_selector",
        "--hidden-import=ui.components.config_panel",
        "--hidden-import=ui.components.pivot_table_view",
        "--hidden-import=ui.components.file_drop_widget",
        "--hidden-import=ui.components.kpi_card",
        "--hidden-import=ui.workers.parse_worker",
        "--hidden-import=ui.styles.themes",
    ]

    if onefile:
        args.append("--onefile")
    else:
        args.append("--onedir")

    PyInstaller.__main__.run(args)

    print("\n" + "=" * 60)
    exe_path = os.path.join(DIST_DIR, f"{app_name}.exe")
    print(f"Build complete! Executable created at:\n{exe_path}")
    
    # Also copy exe to _v2.0/dist/ for convenience
    v2_dist = os.path.join(V2_DIR, "dist")
    os.makedirs(v2_dist, exist_ok=True)
    v2_exe = os.path.join(v2_dist, f"{app_name}.exe")
    try:
        shutil.copy2(exe_path, v2_exe)
        print(f"Copied copy to: {v2_exe}")
    except Exception as e:
        print(f"Note: Could not copy to _v2.0/dist: {e}")

    print("=" * 60)
    return exe_path


if __name__ == "__main__":
    is_onedir = "--onedir" in sys.argv
    build(onefile=not is_onedir)
