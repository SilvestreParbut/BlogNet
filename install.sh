#!/bin/bash

echo "=== Instalador de BlogNet ==="
read -p "¿Deseas instalar BlogNet en este sistema? (s/n): " confirm < /dev/tty
if [[ "$confirm" != "s" && "$confirm" != "S" ]]; then
    echo "Instalación cancelada."
    exit 0
fi

echo "Solicitando permisos de administrador..."
sudo -v

echo "Instalando dependencias del sistema..."
sudo apt update
sudo apt install -y python3 python3-venv git python3-pyqt6

sudo mkdir -p /opt/blognet
sudo chown $USER /opt/blognet

if [ -d "/opt/blognet/.git" ]; then
    cd /opt/blognet && git pull
else
    git clone https://github.com/SilvestreParbut/blognet.git /opt/blognet
    cd /opt/blognet
fi

# Borramos el entorno virtual viejo para empezar limpio
rm -rf .venv

# Creamos el entorno virtual usando los paquetes del sistema
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
pip install --upgrade pip
pip install librats Pillow ebooklib pynacl qtawesome

# Crear lanzador en la terminal
sudo tee /usr/local/bin/blognet > /dev/null << EOF
#!/bin/bash
cd /opt/blognet
source .venv/bin/activate
python main.py "\$@"
EOF
sudo chmod +x /usr/local/bin/blognet

# --- Instalar ícono y acceso directo en el menú ---
echo "Creando acceso directo en el menú de aplicaciones..."

# 1. Copiar el ícono a la carpeta de íconos del usuario
mkdir -p ~/.local/share/icons/hicolor/256x256/apps/
cp /opt/blognet/blognet.png ~/.local/share/icons/hicolor/256x256/apps/blognet.png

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
