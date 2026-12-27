import json
import threading
import time
import datetime
import socket
import os
import secrets

import trio
import nacl.signing
import nacl.encoding
from PyQt6.QtCore import QObject, pyqtSignal

from libp2p import new_host
from libp2p.crypto.secp256k1 import create_new_key_pair
from libp2p.crypto.x25519 import create_new_key_pair as create_new_x25519_key_pair
from libp2p.host.autonat import AutoNATService
from libp2p.kad_dht.kad_dht import DHTMode, KadDHT
from libp2p.network.stream.net_stream import INetStream
from libp2p.pubsub.gossipsub import GossipSub
from libp2p.pubsub.pubsub import Pubsub
from libp2p.relay.circuit_v2.config import RelayConfig, RelayRole
from libp2p.relay.circuit_v2.dcutr import DCUtRProtocol
from libp2p.relay.circuit_v2.protocol import CircuitV2Protocol
from libp2p.security.noise.transport import (
    PROTOCOL_ID as NOISE_PROTOCOL_ID,
    Transport as NoiseTransport,
)
from libp2p.transport.tcp.tcp import TCP
from libp2p.utils.address_validation import (
    get_available_interfaces,
    get_optimal_binding_address,
)
from multiaddr import Multiaddr

from config import TEMATICAS


class NetworkManager(QObject):
    # Señales (se mantienen igual que antes)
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
        self._host = None
        self._pubsub = None
        self._dht = None
        self._trio_token = None
        self._nursery = None
        self._running = False

        # Identidad criptográfica (NaCl, se mantiene igual)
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

        self._trio_thread = threading.Thread(target=self._run_trio, daemon=True)
        self._trio_thread.start()

    def _firmar_mensaje(self, diccionario):
        mensaje_bytes = json.dumps(diccionario, sort_keys=True).encode('utf-8')
        signed = self.llave_privada.sign(mensaje_bytes)
        return signed.signature.hex()

    def _run_trio(self):
        async def main():
            self._trio_token = trio.lowlevel.current_trio_token()
            await self._setup_host()
        trio.run(main)

    async def _setup_host(self):
        # Crear key pair para el host
        secret = secrets.token_bytes(32)
        key_pair = create_new_key_pair(secret)
        # Crear key pair X25519 para el handshake de Noise
        noise_key_pair = create_new_x25519_key_pair()

        noise_transport = NoiseTransport(
            libp2p_keypair=key_pair,
            noise_privkey=noise_key_pair.private_key,
        )
        security_options = {NOISE_PROTOCOL_ID: noise_transport}

        # Crear el host con las opciones de seguridad
        self._host = new_host(
            key_pair=key_pair,
            sec_opt=security_options,
            transport=TCP(),
        )

        # Direcciones de escucha
        listen_addrs = get_available_interfaces(8000)
        optimal_addr = get_optimal_binding_address(8000)

        async with self._host.run(listen_addrs=listen_addrs):
            self.local_id = str(self._host.get_id())
            print(f"✅ Nodo libp2p iniciado. Peer ID: {self.local_id}")
            print(f"   Escuchando en: {self._host.get_addrs()}")
            print(f"   Dirección óptima: {optimal_addr}")

            async with trio.open_nursery() as nursery:
                self._nursery = nursery

                # AutoNAT
                try:
                    autonat = AutoNATService(self._host)
                    nursery.start_soon(autonat.run)
                except Exception as e:
                    print(f"⚠️ AutoNAT no disponible: {e}")

                # Circuit Relay v2
                try:
                    relay_config = RelayConfig(
                        roles=RelayRole.STOP | RelayRole.CLIENT | RelayRole.HOP,
                    )
                    relay_protocol = CircuitV2Protocol(self._host, config=relay_config)
                    nursery.start_soon(relay_protocol.run)
                except Exception as e:
                    print(f"⚠️ Circuit Relay no disponible: {e}")

                # DCUtR (hole punching)
                try:
                    dcutr = DCUtRProtocol(self._host)
                    nursery.start_soon(dcutr.run)
                except Exception as e:
                    print(f"⚠️ DCUtR no disponible: {e}")

                # GossipSub y PubSub
                gossipsub = GossipSub(degree=6, degree_low=2, degree_high=12, time_to_live=30)
                self._pubsub = Pubsub(self._host, gossipsub)
                nursery.start_soon(self._pubsub.run)

                # Kademlia DHT
                self._dht = KadDHT(self._host, DHTMode.SERVER)
                nursery.start_soon(self._dht.run)

                # Stream handler
                self._host.set_stream_handler("/blognet/json/1.0.0", self._handle_json_stream)

                # Suscribirse a topics
                await self._subscribe_topics()

                # Conectar a bootstrap nodes públicos de IPFS (para descubrimiento DHT)
                nursery.start_soon(self._connect_bootstrap)

                await trio.sleep_forever()

    async def _connect_bootstrap(self):
        """Conecta a los bootstrap nodes públicos de IPFS para entrar en el DHT."""
        from libp2p.peer.peerinfo import info_from_p2p_addr
        bootstrap_addrs = [
            "/dnsaddr/bootstrap.libp2p.io/p2p/QmNnooDu7bfjPFoTZYxMNLWUQJyrVwtbZg5gBMjTezGAJN",
            "/dnsaddr/bootstrap.libp2p.io/p2p/QmQCU2EcMqAqQPR2i9bChDtGNJchTbq5TbXJJ16u19uLTa",
            "/dnsaddr/bootstrap.libp2p.io/p2p/QmbLHAnMoJPWSCR5Zhtx6BHJX9KiKNN6tpvbUcqanj75Nb",
            "/dnsaddr/bootstrap.libp2p.io/p2p/QmcZf59bWwK5XFi76CZX8cbJ4BhTzzA3gU1ZjYZcYW3dwt",
        ]
        for addr_str in bootstrap_addrs:
            try:
                addr = Multiaddr(addr_str)
                info = info_from_p2p_addr(addr)
                await self._host.connect(info)
                print(f"🔗 Conectado a bootstrap: {addr_str[:60]}...")
            except Exception as e:
                print(f"⚠️ Bootstrap {addr_str[:60]}... falló: {e}")

    async def _subscribe_topics(self):
        mes_actual = datetime.datetime.now().strftime("%Y-%m")
        mes_pasado = (datetime.datetime.now().replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
        for tematica in TEMATICAS:
            await self._pubsub.subscribe(f"blog:tematica:{tematica}:{mes_actual}", self._al_recibir_anuncio)
            await self._pubsub.subscribe(f"blog:tematica:{tematica}:{mes_pasado}", self._al_recibir_anuncio)
        await self._pubsub.subscribe("blog:actividad", self._al_recibir_actividad)

    async def _al_recibir_anuncio(self, topic: str, data: bytes):
        try:
            anuncio = json.loads(data.decode())
            if anuncio.get("is_delete"):
                self.articulo_borrado.emit(anuncio["id"])
                return
            self.nuevo_articulo_recibido.emit(anuncio)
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
        except Exception:
            pass

    async def _handle_json_stream(self, stream: INetStream):
        try:
            data = await stream.read(65536)
            if not data:
                return
            value = json.loads(data.decode())
            if value.get("tipo") == "get_article":
                await self._al_recibir_peticion_articulo(stream, value)
            elif "id" in value and "titulo" in value:
                await self._al_recibir_contenido(stream, value)
            elif value.get("tipo") == "like":
                await self._al_recibir_like(stream, value)
        except Exception:
            pass
        finally:
            await stream.close()

    async def _al_recibir_peticion_articulo(self, stream, value):
        articulo_id = value.get("id")
        art = None
        if self.datos_db:
            art = self.datos_db.get("mis_articulos", {}).get(articulo_id) or self.datos_db.get("articulos_guardados", {}).get(articulo_id)
        if art:
            try:
                await stream.write(json.dumps(art).encode())
            except Exception:
                pass

    async def _al_recibir_contenido(self, stream, value):
        self.articulo_completo_recibido.emit(value)

    async def _al_recibir_like(self, stream, value):
        self.like_recibido.emit(value)

    def publicar_articulo(self, anuncio_ligero):
        async def _pub():
            try:
                mes_actual = datetime.datetime.now().strftime("%Y-%m")
                tematica = anuncio_ligero.get("tematica", "cultura")
                topic = f"blog:tematica:{tematica}:{mes_actual}"
                await self._pubsub.publish(topic, json.dumps(anuncio_ligero).encode())
            except Exception as e:
                print(f"Error publicando: {e}")
        if self._trio_token:
            try:
                trio.from_thread.run(_pub, trio_token=self._trio_token)
            except Exception as e:
                print(f"Error enviando a trio: {e}")

    def pedir_articulo(self, articulo_id, autor_id, es_respaldo=False):
        async def _pedir():
            try:
                payload = {"tipo": "get_article", "id": articulo_id, "target": autor_id, "es_respaldo": es_respaldo}
                await self._pubsub.publish("blog:actividad", json.dumps(payload).encode())
            except Exception as e:
                print(f"Error pidiendo artículo: {e}")
        if self._trio_token:
            try:
                trio.from_thread.run(_pedir, trio_token=self._trio_token)
            except Exception as e:
                print(f"Error enviando a trio: {e}")

    def sincronizar_red(self):
        async def _sync():
            try:
                payload = {"tipo": "sync_request", "lapidas": [], "is_reply": False, "tags_revocadas": self.tags_revocadas}
                await self._pubsub.publish("blog:actividad", json.dumps(payload).encode())
            except Exception as e:
                print(f"Error en sync: {e}")
        if self._trio_token:
            try:
                trio.from_thread.run(_sync, trio_token=self._trio_token)
            except Exception as e:
                print(f"Error enviando a trio: {e}")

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
        return 8000

    def start(self):
        self._running = True
        print("✅ NetworkManager listo (libp2p).")
