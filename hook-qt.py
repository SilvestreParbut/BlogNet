import os
import sys
from pathlib import Path

if getattr(sys, 'frozen', False):
    base = Path(sys.executable).parent
    os.environ['QT_PLUGIN_PATH'] = str(base)
    os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = str(base / 'platforms')
