#!/usr/bin/env python3
"""
STL File Sorter

A desktop application for organizing 3D print files (.stl) into categories
with metadata extraction and auto-sorting capabilities.
"""

import sys
import os
from pathlib import Path

# Add current directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt

from gui.main_window import MainWindow


def main():
    """Application entry point."""
    # Enable High DPI scaling
    os.environ['QT_AUTO_SCREEN_SCALE_FACTOR'] = '1'
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("STL File Sorter")
    app.setOrganizationName("STL Tools")

    try:
        window = MainWindow()
        window.show()
        sys.exit(app.exec_())
    except Exception as e:
        QMessageBox.critical(
            None,
            "Fatal Error",
            f"An unexpected error occurred:\n\n{e}\n\n"
            "Please check the console for more details."
        )
        raise


if __name__ == "__main__":
    main()
