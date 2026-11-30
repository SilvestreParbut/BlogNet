#!/bin/bash

echo "¿Qué versión de BlogNet deseas instalar?"
echo "1) Alpha (Tkinter - Clásica)"
echo "2) Beta (PyQt6 - Nueva interfaz)"
read -p "Opción [1 o 2]: " opcion < /dev/tty

if [ "$opcion" == "2" ]; then
    CARPETA="beta"
    COMANDO="python main.py"
    # NOTA: PyQt6 se instala por apt, no por pip
    DEPS="librats Pillow ebooklib pynacl qtawesome pytorrentdht"
else
    CARPETA="alpha"
    COMANDO="python blog_p2p_gui.py"
    DEPS="librats Pillow ebooklib pynacl pytorrentdht"
fi

echo "Instalando BlogNet ($CARPETA)..."
sudo apt update
# Instalamos python3-pyqt6 a nivel de sistema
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
# --system-site-packages permite que el venv use el PyQt6 de Linux Mint
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
pip install --upgrade pip
pip install $DEPS

# Crear lanzador
sudo tee /usr/local/bin/blognet > /dev/null << EOF
#!/bin/bash
cd /opt/blognet/$CARPETA
source .venv/bin/activate
$COMANDO "\$@"
EOF
sudo chmod +x /usr/local/bin/blognet

echo "¡Listo! Ejecuta 'blognet' desde la terminal."
