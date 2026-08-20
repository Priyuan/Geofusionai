"""
Sentinel-2 GUI Application
Run this file to start the GUI
"""

import sys
import os
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import Qt
from gui.main_window import MainWindow
import qdarkstyle

def main():
    """Start the GUI application"""
    app = QApplication(sys.argv)
    
    # Set application style
    app.setStyleSheet(qdarkstyle.load_stylesheet_pyqt5())
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()