import os
import sys
from pathlib import Path

if hasattr(sys, '_MEIPASS'):
    meipass = Path(sys._MEIPASS)
    qt_plugins = meipass / 'PyQt6' / 'Qt6' / 'plugins'
    if qt_plugins.exists():
        os.environ['QT_PLUGIN_PATH'] = str(qt_plugins)
    qt_platforms = qt_plugins / 'platforms'
    if qt_platforms.exists():
        os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = str(qt_platforms)
    qt_bin = meipass / 'PyQt6' / 'Qt6' / 'bin'
    if qt_bin.exists():
        current = os.environ.get('PATH', '')
        if str(qt_bin) not in current:
            os.environ['PATH'] = str(qt_bin) + os.pathsep + current
