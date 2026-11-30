#!/bin/bash

echo "¿Qué versión de BlogNet deseas instalar?"
echo "1) Alpha (Tkinter - Clásica)"
echo "2) Beta (PyQt6 - Nueva interfaz)"
read -p "Opción [1 o 2]: " opcion < /dev/tty

if [ "$opcion" == "2" ]; then
    CARPETA="beta"
    COMANDO="python main.py"
    DEPS="PyQt6 librats Pillow ebooklib"
else
    CARPETA="alpha"
    COMANDO="python blog_p2p_gui.py"
    DEPS="librats Pillow ebooklib"
fi

echo "Instalando BlogNet ($CARPETA)..."
sudo apt update
sudo apt install -y python3 python3-venv python3-tk git

sudo mkdir -p /opt/blognet
sudo chown $USER /opt/blognet

if [ -d "/opt/blognet/.git" ]; then
    cd /opt/blognet && git pull
else
    git clone https://github.com/SilvestreParbut/blognet.git /opt/blognet
    cd /opt/blognet
fi

cd $CARPETA
python3 -m venv .venv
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
