import os
import sys
from pathlib import Path

# Esto le dice a Qt que busque los plugins dentro de la carpeta temporal donde PyInstaller descomprime todo
if hasattr(sys, '_MEIPASS'):
    os.environ['QT_PLUGIN_PATH'] = str(Path(sys._MEIPASS) / 'PyQt6' / 'Qt6' / 'plugins')
