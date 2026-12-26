import json
import threading
import time
import datetime
import socket
import os
from pathlib import Path

import trio
import nacl.signing
import nacl.encoding
from PyQt6.QtCore import QObject, pyqtSignal

from libp2p import new_host
from libp2p.crypto.ed25519 import create_new_key_pair
from libp2p.host.autonat import AutoNATService, AutoNATStatus
from libp2p.host.basic_host import BasicHost
from libp2p.kad_dht.kad_dht import DHTMode, KadDHT
from libp2p.network.stream.net_stream_interface import INetStream
from libp2p.pubsub.gossipsub import GossipSub
from libp2p.pubsub.pubsub import PubSub
from libp2p.relay.circuit_v2.config import RelayConfig, RelayRole
from libp2p.relay.circuit_v2.dcutr import DCUtRProtocol
from libp2p.relay.circuit_v2.protocol import CircuitV2Protocol
from libp2p.security.noise import NoiseSecurity
from libp2p.transport.tcp.tcp import TCP
from libp2p.peer.peerinfo import info_from_p2p_addr
from multiaddr import Multiaddr

from config import TEMATICAS


class NetworkManager(QObject):
    # --- Señales (se mantienen igual que antes) ---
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
        self._running = False
        self._host = None
        self._pubsub = None
        self._dht = None
        self._trio_token = None
        self._nursery = None

        # --- Identidad criptográfica (NaCl, se mantiene igual) ---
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

        # --- Hilo dedicado para el bucle de trio ---
        self._trio_thread = threading.Thread(target=self._run_trio, daemon=True)
        self._trio_thread.start()

    def _firmar_mensaje(self, diccionario):
        mensaje_bytes = json.dumps(diccionario, sort_keys=True).encode('utf-8')
        signed = self.llave_privada.sign(mensaje_bytes)
        return signed.signature.hex()

    def _run_trio(self):
        """Ejecuta el bucle de eventos de trio en un hilo dedicado."""
        async def main():
            self._trio_token = trio.lowlevel.current_trio_token()
            await self._setup_host()
        trio.run(main)

    async def _setup_host(self):
        """Configura el host libp2p con NAT traversal completo."""
        # Clave de libp2p (Ed25519)
        libp2p_key = create_new_key_pair()

        # Host con todas las capacidades
        self._host = new_host(
            key_pair=libp2p_key,
            security=NoiseSecurity(),
            transport=TCP(),
            enable_upnp=True,       # Intenta abrir puertos en el router
            enable_nat_service=True, # AutoNAT: detecta si somos alcanzables
        )

        # Dirección de escucha (IPv4 e IPv6)
        listen_addrs = [Multiaddr("/ip4/0.0.0.0/tcp/0")]
        try:
            listen_addrs.append(Multiaddr("/ip6/::/tcp/0"))
        except Exception:
            pass

        async with self._host.run(listen_addrs=listen_addrs):
            self.local_id = str(self._host.get_id())
            print(f"✅ Nodo libp2p iniciado. Peer ID: {self.local_id}")

            # Iniciar servicios en el nursery
            async with trio.open_nursery() as nursery:
                self._nursery = nursery

                # --- AutoNAT ---
                autonat = AutoNATService(self._host)
                nursery.start_soon(autonat.run)

                # --- Circuit Relay v2 (cliente y hop voluntario) ---
                relay_config = RelayConfig(
                    roles=RelayRole.STOP | RelayRole.CLIENT | RelayRole.HOP,
                )
                relay_protocol = CircuitV2Protocol(self._host, config=relay_config)
                nursery.start_soon(relay_protocol.run)

                # --- DCUtR (hole punching) ---
                dcutr = DCUtRProtocol(self._host)
                nursery.start_soon(dcutr.run)

                # --- GossipSub y PubSub ---
                gossipsub = GossipSub(
                    degree=6, degree_low=2, degree_high=12,
                    time_to_live=30, gossip_window=2,
                )
                self._pubsub = PubSub(self._host, gossipsub)
                nursery.start_soon(self._pubsub.run)

                # --- Kademlia DHT ---
                self._dht = KadDHT(self._host, DHTMode.SERVER)
                nursery.start_soon(self._dht.run)

                # --- Stream handler para peticiones JSON directas ---
                self._host.set_stream_handler("/blognet/json/1.0.0", self._handle_json_stream)

                # --- Suscribirse a los topics de BlogNet ---
                await self._subscribe_topics()

                # Mantener vivo
                await trio.sleep_forever()

    async def _subscribe_topics(self):
        """Suscribe a los topics de pubsub de BlogNet."""
        mes_actual = datetime.datetime.now().strftime("%Y-%m")
        mes_pasado = (datetime.datetime.now().replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")

        for tematica in TEMATICAS:
            topic_actual = f"blog:tematica:{tematica}:{mes_actual}"
            topic_pasado = f"blog:tematica:{tematica}:{mes_pasado}"
            await self._pubsub.subscribe(topic_actual, self._al_recibir_anuncio)
            await self._pubsub.subscribe(topic_pasado, self._al_recibir_anuncio)

        await self._pubsub.subscribe("blog:colecciones", self._al_recibir_coleccion)
        await self._pubsub.subscribe("blog:actividad", self._al_recibir_actividad)

    # ------------------------------------------------------------------
    # Handlers de pubsub y streams (adaptados de la versión con librats)
    # ------------------------------------------------------------------

    async def _al_recibir_anuncio(self, topic: str, data: bytes):
        try:
            anuncio = json.loads(data.decode())
            if anuncio.get("is_delete"):
                if "llave" in anuncio and "firma" in anuncio:
                    self.articulo_borrado.emit(anuncio["id"])
                return
            self.nuevo_articulo_recibido.emit(anuncio)
        except Exception:
            pass

    async def _al_recibir_coleccion(self, topic: str, data: bytes):
        try:
            anuncio = json.loads(data.decode())
            if anuncio.get("es_anuncio_coleccion"):
                self.nuevo_articulo_recibido.emit({"is_coleccion_anuncio": True, "data": anuncio})
        except Exception:
            pass

    async def _al_recibir_actividad(self, topic: str, data: bytes):
        try:
            msg = json.loads(data.decode())
            if msg.get("tipo") == "like":
                self.like_recibido.emit(msg)
            elif msg.get("tipo") == "read":
                self.lectura_recibida.emit(msg)
            elif msg.get("tipo") == "backup":
                self.nuevo_articulo_recibido.emit({"id": msg["id"], "is_ping": True, "peer": msg["peer"], "tipo": "save", "respaldos_peers": msg.get("respaldos_peers", [])})
            elif msg.get("tipo") == "remove_backup":
                self.nuevo_articulo_recibido.emit({"id": msg["id"], "is_ping": True, "peer": msg["peer"], "tipo": "remove"})
        except Exception:
            pass

    async def _handle_json_stream(self, stream: INetStream):
        """Maneja un stream entrante con un mensaje JSON."""
        try:
            data = await stream.read(65536)
            if not data:
                return
            value = json.loads(data.decode())
            # Despachar según el tipo de mensaje
            if "tipo" in value and value["tipo"] == "get_article":
                await self._al_recibir_peticion_articulo(stream, value)
            elif "id" in value and "titulo" in value:
                await self._al_recibir_contenido(stream, value)
            elif "tipo" in value and value["tipo"] == "like":
                await self._al_recibir_like(stream, value)
            elif "tipo" in value and value["tipo"] == "read":
                await self._al_recibir_lectura(stream, value)
            elif "tipo" in value and value["tipo"] == "sync_request":
                await self._al_recibir_sync_request(stream, value)
            elif "tipo" in value and value["tipo"] == "sync_response":
                await self._al_recibir_sync_response(stream, value)
            # ... (otros tipos: save_ping, remove_ping, follow_ping, etc.)
        except Exception:
            pass
        finally:
            await stream.close()

    # ------------------------------------------------------------------
    # Métodos de envío (adaptados a la API de py-libp2p)
    # ------------------------------------------------------------------

    def publicar_articulo(self, anuncio_ligero):
        """Publica un anuncio en los topics de temática y etiquetas."""
        async def _pub():
            try:
                mes_actual = datetime.datetime.now().strftime("%Y-%m")
                tematica = anuncio_ligero.get("tematica", "cultura")
                topic = f"blog:tematica:{tematica}:{mes_actual}"
                data = json.dumps(anuncio_ligero).encode()
                await self._pubsub.publish(topic, data)
            except Exception as e:
                print(f"Error publicando: {e}")
        asyncio.run_coroutine_threadsafe(_pub(), self._trio_token)

    def pedir_articulo(self, articulo_id, autor_id, es_respaldo=False):
        """Pide un artículo a un peer específico o a la red."""
        async def _pedir():
            try:
                payload = {"tipo": "get_article", "id": articulo_id, "target": autor_id, "es_respaldo": es_respaldo}
                data = json.dumps(payload).encode()
                if autor_id:
                    # Intentar conexión directa al autor
                    peer_id = self._host.get_id()
                    # (La lógica de conexión directa se maneja con AutoNAT/DCUtR)
                    # Por ahora, difundir a la red
                await self._pubsub.publish("blog:actividad", data)
            except Exception as e:
                print(f"Error pidiendo artículo: {e}")
        asyncio.run_coroutine_threadsafe(_pedir(), self._trio_token)

    def sincronizar_red(self):
        """Envía un sync_request a todos los peers conocidos."""
        async def _sync():
            try:
                payload = {"tipo": "sync_request", "lapidas": [], "is_reply": False, "tags_revocadas": self.tags_revocadas}
                data = json.dumps(payload).encode()
                # Publicar en el topic de actividad como petición de sync
                await self._pubsub.publish("blog:actividad", data)
            except Exception as e:
                print(f"Error en sync: {e}")
        asyncio.run_coroutine_threadsafe(_sync(), self._trio_token)

    # ... (el resto de métodos: enviar_like, enviar_lectura, enviar_lapida, etc.
    #      se adaptan de forma similar usando self._pubsub.publish o streams directos)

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
        # libp2p no expone un puerto único; devolvemos 0
        return 0

    def start(self):
        """Arranca el nodo (ya se inició en __init__)."""
        self._running = True
        print("✅ NetworkManager listo (libp2p).")
