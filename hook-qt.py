import os
import sys
from pathlib import Path

# Mantener referencias a los handles de add_dll_directory para que no los libere el GC
_dll_handles = []

if hasattr(sys, '_MEIPASS'):
    meipass = Path(sys._MEIPASS)
    qt_dir = meipass / 'PyQt6' / 'Qt6'
    qt_bin = qt_dir / 'bin'
    qt_plugins = qt_dir / 'plugins'
    qt_platforms = qt_plugins / 'platforms'

    if qt_bin.is_dir():
        try:
            _dll_handles.append(os.add_dll_directory(str(qt_bin)))
        except Exception:
            pass
        current_path = os.environ.get('PATH', '')
        if str(qt_bin) not in current_path:
            os.environ['PATH'] = str(qt_bin) + os.pathsep + current_path

    if qt_plugins.is_dir():
        os.environ['QT_PLUGIN_PATH'] = str(qt_plugins)
    if qt_platforms.is_dir():
        os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = str(qt_platforms)

    # Forzar OpenGL por software (necesario en GPUs antiguas como Intel HD 3000 del T420)
    os.environ.setdefault('QT_OPENGL', 'software')
