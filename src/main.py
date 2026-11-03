"""
Application entrypoint for IFC BIM Attribute Parser & Aggregator.
"""
import sys
import os

# Ensure UTF-8 output on Windows console
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure project root is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from src.ui.main_window import MainWindow


def main():
    # Setup High DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("IFC_VolumeCalc_v1.5")
    app.setApplicationDisplayName("IFC_VolumeCalc v1.5")
    app.setOrganizationName("Antigravity BIM")

    # Set Windows AppUserModelID for proper taskbar icon grouping
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("AntigravityBIM.IFCVolumeCalc.1.5")
        except Exception:
            pass

    # Resolve resource directory
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        base_dir = sys._MEIPASS
    else:
        base_dir = BASE_DIR
    icon_path = os.path.join(base_dir, "resources", "icon.ico")
    if os.path.exists(icon_path):
        from PySide6.QtGui import QIcon
        app.setWindowIcon(QIcon(icon_path))

    # Set default clean UI font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    window = MainWindow()
    window.show()

    # If file passed via CLI or "Open with...", open it immediately
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]) and sys.argv[1].lower().endswith(".ifc"):
        window._start_parsing(sys.argv[1])

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
