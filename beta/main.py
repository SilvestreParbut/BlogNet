import sys
from PyQt6.QtWidgets import QApplication
from database import DatabaseManager
from network import NetworkManager
from ui import BlogNetWindow
import config

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    
    # 1. Cargar la base de datos
    db = DatabaseManager(config.ARCHIVO_DB)
    datos_db = db.cargar_todo()
    
    # 2. Iniciar la red (ahora le decimos dónde están los datos)
    net = NetworkManager(datos_db=datos_db)
    
    # 3. Iniciar la ventana
    window = BlogNetWindow(db, datos_db, network=net)
    window.show()
    
    # 4. Arrancar la red
    net.start()
    
    sys.exit(app.exec())
