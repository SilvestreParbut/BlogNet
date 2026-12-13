import sys
import os
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from database import DatabaseManager
from network import NetworkManager
from ui import BlogNetWindow
import config

# NUEVA FUNCIÓN: Encuentra el ícono tanto en desarrollo como en el .exe
def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

def cargar_fuentes():
    from PyQt6.QtGui import QFontDatabase
    fuentes = ["Inter-Regular.ttf", "Lora-Regular.ttf"]
    for fuente in fuentes:
        ruta = resource_path(f"fonts/{fuente}")
        if os.path.exists(ruta):
            QFontDatabase.addApplicationFont(ruta)

if __name__ == "__main__":
    import os
    import sys
    
    # Redirigir errores de la librería a un archivo de log (para limpiar la terminal)
    log_path = os.path.join("blog_state", "blognet_errors.log")
    os.makedirs("blog_state", exist_ok=True)
    #sys.stderr = open(log_path, "a", encoding="utf-8")
    
    app = QApplication(sys.argv)
    cargar_fuentes()
    app.setStyle("Fusion")
    
    # NUEVO: Asignar el ícono a la ventana
    icono_path = resource_path("blognet.png")
    if os.path.exists(icono_path):
        app.setWindowIcon(QIcon(icono_path))
    
    # 1. Cargar la base de datos
    db = DatabaseManager(config.ARCHIVO_DB)
    datos_db = db.cargar_todo()
    
    # 2. Iniciar la red
    net = NetworkManager(datos_db=datos_db)
    
    # 3. Iniciar la ventana
    window = BlogNetWindow(db, datos_db, network=net)
    window.show()
    
    # 4. Arrancar la red
    net.start()
    
    sys.exit(app.exec())
