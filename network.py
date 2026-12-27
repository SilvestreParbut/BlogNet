import asyncio
import json
import threading
import time
import datetime
import os
import socket

import nacl.signing
import nacl.encoding
from PyQt6.QtCore import QObject, pyqtSignal

from warpgate import Gate, TCP, peer

from config import TEMATICAS


class NetworkManager(QObject):
    nuevo_articulo_recibido = pyqtSignal(dict)
    articulo_completo_recibido = pyqtSignal(dict)
    like_recibido = pyqtSignal(dict)
    articulo_borrado = pyqtSignal(str)
    respaldo_recibido = pyqtSignal(dict)
    lectura_recibida = pyqtSignal(dict)

    def __init__(self, data_dir="./blog_state", datos_db=None):
        super().__init__()
        self.datos_db = datos_db
        self.data_dir = data_dir
        self.local_id = None
        self.tags_revocadas = {}
        self.lapidas_locales = set()
        self._loop = None
        self._gate = None
        self._running = False

        # Identidad NaCl (firma de artículos)
        ruta_llave = os.path.join(data_dir, "identidad.key")
        if os.path.exists(ruta_llave):
            with open(ruta_llave, "rb") as f:
                self.llave_privada = nacl.signing.SigningKey(f.read())
        else:
            self.llave_privada = nacl.signing.SigningKey.generate()
            os.makedirs(data_dir, exist_ok=True)
            with open(ruta_llave, "wb") as f:
                f.write(bytes(self.llave_privada))
        self.llave_publica = self.llave_privada.verify_key.encode(encoder=nacl.encoding.HexEncoder).decode()

        # Hilo para el bucle asyncio de Warpgate
        self._async_thread = threading.Thread(target=self._run_async, daemon=True)
        self._async_thread.start()

    def _firmar_mensaje(self, diccionario):
        mensaje_bytes = json.dumps(diccionario, sort_keys=True).encode('utf-8')
        signed = self.llave_privada.sign(mensaje_bytes)
        return signed.signature.hex()

    def _run_async(self):
        async def main():
            self._loop = asyncio.get_running_loop()
            await self._setup_gate()
        asyncio.run(main())

    async def _setup_gate(self):
        """Crea el Gate de Warpgate. El nombre actúa como identidad pública."""
        # El nombre debe ser único en la red. Usamos un hash corto de la clave pública.
        gate_name = f"blognet.{self.llave_publica[:12]}"
        self._gate = Gate(gate_name)

        # Iniciar escucha en todas las interfaces
        async with self._gate as gate:
            self.local_id = gate_name
            print(f"✅ Nodo Warpgate iniciado. Nombre: {self.local_id}")

            # Bucle para aceptar conexiones entrantes
            async def handle(pipe, msg):
                try:
                    data = json.loads(msg.decode())
                    # Despachar según tipo de mensaje (misma lógica que antes)
                    if data.get("tipo") == "get_article":
                        await self._handle_get_article(pipe, data)
                    elif "id" in data and "titulo" in data:
                        self.articulo_completo_recibido.emit(data)
                    elif data.get("tipo") == "like":
                        self.like_recibido.emit(data)
                    # ... otros tipos
                except Exception:
                    pass

            await gate.listen(handle)

            # Mantener vivo
            await asyncio.Event().wait()

    async def _handle_get_article(self, pipe, data):
        aid = data.get("id")
        art = None
        if self.datos_db:
            art = self.datos_db.get("mis_articulos", {}).get(aid) or self.datos_db.get("articulos_guardados", {}).get(aid)
        if art:
            await pipe.send(json.dumps(art).encode())

    def _run_coro(self, coro):
        """Ejecuta una corrutina en el bucle de asyncio desde el hilo de Qt."""
        if self._loop:
            asyncio.run_coroutine_threadsafe(coro, self._loop)

    def publicar_articulo(self, anuncio_ligero):
        """Publica un anuncio a todos los peers conectados. Warpgate no tiene pub/sub nativo,
        así que enviaremos a los peers que conozcamos (o a todos los conectados)."""
        async def _pub():
            # En Warpgate, cada peer tiene un nombre. Podríamos mantener una lista de peers
            # y hacer pipe.send a cada uno. Para simplicidad, aquí se asume que hay un
            # peer "hub" o que se difunde a todos los que hayan conectado.
            # En una implementación completa, mantendrías un diccionario de pipes activos.
            print(f"📢 Publicando artículo: {anuncio_ligero.get('titulo')}")
            # Esta parte requiere gestionar los pipes activos; se omite en el esqueleto.
        self._run_coro(_pub())

    def pedir_articulo(self, articulo_id, autor_id, es_respaldo=False):
        async def _pedir():
            payload = {"tipo": "get_article", "id": articulo_id, "target": autor_id, "es_respaldo": es_respaldo}
            # Buscar el peer por nombre (autor_id) y conectar
            try:
                target = peer.find(autor_id)
                link = await self._gate.connect(target, transport=TCP, timeout=10.0)
                if link:
                    async with link:
                        await link.send(json.dumps(payload).encode())
                        response = await link.receive()
                        if response:
                            art = json.loads(response.decode())
                            self.articulo_completo_recibido.emit(art)
            except Exception as e:
                print(f"Error pidiendo artículo: {e}")
        self._run_coro(_pedir())

    def sincronizar_red(self):
        # Implementar similar: conectar a peers conocidos y pedir sync.
        print("🔄 Sincronización manual solicitada.")

    def obtener_ip_local(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def obtener_puerto(self):
        return 0

    def start(self):
        self._running = True
        print("✅ NetworkManager listo (Warpgate).")
