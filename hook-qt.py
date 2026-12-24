import os
import sys

if hasattr(sys, '_MEIPASS'):
    meipass = sys._MEIPASS
    for sub in ('PyQt6/Qt6/plugins', '_internal/PyQt6/Qt6/plugins'):
        p = os.path.join(meipass, *sub.split('/'))
        if os.path.isdir(p):
            os.environ['QT_PLUGIN_PATH'] = p
            platforms = os.path.join(p, 'platforms')
            if os.path.isdir(platforms):
                os.environ['QT_QPA_PLATFORM_PLUGIN_PATH'] = platforms
            break
