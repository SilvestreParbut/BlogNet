#!/bin/bash

echo "¿Qué versión de BlogNet deseas instalar?"
echo "1) Alpha (Tkinter - Clásica)"
echo "2) Beta (PyQt6 - Nueva interfaz)"
read -p "Opción [1 o 2]: " opcion < /dev/tty

if [ "$opcion" == "2" ]; then
    CARPETA="beta"
    COMANDO="python main.py"
    DEPS="librats Pillow ebooklib pynacl qtawesome"
else
    CARPETA="alpha"
    COMANDO="python blog_p2p_gui.py"
    DEPS="librats Pillow ebooklib pynacl"
fi

echo "Instalando BlogNet ($CARPETA)..."
sudo apt update
sudo apt install -y python3 python3-venv python3-tk git python3-pyqt6

sudo mkdir -p /opt/blognet
sudo chown $USER /opt/blognet

if [ -d "/opt/blognet/.git" ]; then
    cd /opt/blognet && git pull
else
    git clone https://github.com/SilvestreParbut/blognet.git /opt/blognet
    cd /opt/blognet
fi

cd $CARPETA

# Borramos el entorno virtual viejo para empezar limpio
rm -rf .venv

# Creamos el entorno virtual usando los paquetes del sistema
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
pip install --upgrade pip
pip install $DEPS

# Crear lanzador en la terminal
sudo tee /usr/local/bin/blognet > /dev/null << EOF
#!/bin/bash
cd /opt/blognet/$CARPETA
source .venv/bin/activate
$COMANDO "\$@"
EOF
sudo chmod +x /usr/local/bin/blognet

# --- NUEVO: Instalar ícono y acceso directo en el menú ---
echo "Creando acceso directo en el menú de aplicaciones..."

# 1. Copiar el ícono a la carpeta de íconos del usuario
mkdir -p ~/.local/share/icons/hicolor/256x256/apps/
cp /opt/blognet/$CARPETA/blognet.png ~/.local/share/icons/hicolor/256x256/apps/blognet.png

# 2. Crear el archivo .desktop para el menú
mkdir -p ~/.local/share/applications/
cat > ~/.local/share/applications/blognet.desktop << EOF
[Desktop Entry]
Type=Application
Name=BlogNet
Comment=Red descentralizada de blogs P2P
Exec=/usr/local/bin/blognet
Icon=blognet
Terminal=false
Categories=Network;P2P;
EOF

# 3. Actualizar la base de datos de aplicaciones para que aparezca de inmediato
update-desktop-database ~/.local/share/applications/
# -----------------------------------------------------------

echo "¡Listo! BlogNet está instalado. Búscalo en tu menú de aplicaciones o ejecuta 'blognet' desde la terminal."
