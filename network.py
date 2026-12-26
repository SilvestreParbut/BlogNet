from PyQt6.QtCore import QObject, pyqtSignal
from librats_py import RatsNode, LogLevel, set_log_level
import json
import threading
import datetime
import socket
import nacl.signing
import nacl.encoding
import nacl.utils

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
        set_log_level(LogLevel.WARN)
        self.datos_db = datos_db
        self.node = RatsNode(0, protocol="blog-p2p/1.0", data_dir=data_dir)
        self.local_id = None
        self.tags_revocadas = {}
        self.lapidas_locales = set()
        
        # --- GENERACIÓN Y PERSISTENCIA DE LLAVES CRIPTOGRÁFICAS ---
        import os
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
        # -----------------------------------------------------------
        
        self._configurar()

    def _firmar_mensaje(self, diccionario):
        mensaje_bytes = json.dumps(diccionario, sort_keys=True).encode('utf-8')
        signed = self.llave_privada.sign(mensaje_bytes)
        return signed.signature.hex()

    def _configurar(self):
        self.node.enable_pubsub()
        self.node.enable_json()
        self.node.enable_dht()
        self.node.enable_mdns()
        self.node.enable_port_mapping()
        self.node.enable_hole_punch()
        self.node.enable_relay()
        
        try:
            self.node.on_peer_connected(self._al_conectar_peer)
        except: pass
        
        ahora = datetime.datetime.now()
        mes_actual = ahora.strftime("%Y-%m")
        mes_pasado = (ahora.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m")
        
        for tematica in TEMATICAS:
            self.node.subscribe(f"blog:tematica:{tematica}:{mes_actual}", self._al_recibir_anuncio)
            self.node.subscribe(f"blog:tematica:{tematica}:{mes_pasado}", self._al_recibir_anuncio)

        self.node.subscribe("blog:colecciones", self._al_recibir_coleccion)
            
        self.node.on_json("sync_response", self._al_recibir_sync_response)
        self.node.on_json("sync_request", self._al_recibir_sync_request)
        self.node.on_json("article_content", self._al_recibir_contenido)
        self.node.on_json("like_article", self._al_recibir_like)
        self.node.on_json("read_article", self._al_recibir_lectura)
        self.node.on_json("get_article", self._al_recibir_peticion_articulo)
        self.node.on_json("save_ping", self._al_recibir_save_ping)
        self.node.on_json("remove_ping", self._al_recibir_remove_ping)
        self.node.on_json("follow_ping", self._al_recibir_follow_ping)
        self.node.on_json("tag_notification", self._al_recibir_tag_notification)
        self.node.on_json("collection_notification", self._al_recibir_notificacion_coleccion)
        self.node.on_json("tag_revoked", self._al_recibir_tag_revoked)
        self.node.on_json("lapida_directa", self._al_recibir_lapida_directa)
        self.node.subscribe("blog:actividad", self._al_recibir_actividad)
        self.node.on_json("get_coleccion", self._al_recibir_peticion_coleccion)
        self.node.on_json("coleccion_completa", self._al_recibir_coleccion_completa)

            
    def _al_conectar_peer(self, peer_id):
        print(f"🟢 ¡NUEVO PAR CONECTADO (PyQt)!: {peer_id[:12]}...")
        try:
            # Enviamos nuestro catálogo y nuestras revocaciones
            self.node.send_json(peer_id, "sync_request", {
                "lapidas": list(self.lapidas_locales), "is_reply": False, "tags_revocadas": self.tags_revocadas
            })
        except Exception as e: 
            print(f"Error enviando sync: {e}")

    def _al_recibir_sync_request(self, peer_id, value):
        lapidas_remotas = value.get("lapidas", []) if isinstance(value, dict) else []
        for aid in lapidas_remotas:
            self.lapidas_locales.add(aid)
            self.articulo_borrado.emit(aid)

        # Recibir revocaciones del otro peer
        tags_remotas = value.get("tags_revocadas", {}) if isinstance(value, dict) else {}
        for aid, nombres in tags_remotas.items():
            if aid not in self.tags_revocadas: self.tags_revocadas[aid] = []
            for n in nombres:
                if n not in self.tags_revocadas[aid]: 
                    self.tags_revocadas[aid].append(n)
                    self.nuevo_articulo_recibido.emit({"is_tag_revoked": True, "data": {"id": aid, "nombre_a_quitar": n}})

        catalogo = []
        respaldos = []
        if self.datos_db:
            todos = {}
            for art in self.datos_db.get("mis_articulos", {}).values(): todos[art["id"]] = art
            for art in self.datos_db.get("articulos_guardados", {}).values(): todos[art["id"]] = art
            for art in self.datos_db.get("articulos_descubiertos", []): todos[art["id"]] = art
            catalogo = list(todos.values())
            respaldos = list(self.datos_db.get("articulos_guardados", {}).keys())
            
        respuesta = {
            "catalogo": catalogo, "lapidas": list(self.lapidas_locales), "backups": respaldos,
            "tags_revocadas": self.tags_revocadas
        }
        try:
            self.node.send_json(peer_id, "sync_response", respuesta)
            es_respuesta = value.get("is_reply", False) if isinstance(value, dict) else False
            if not es_respuesta:
                self.node.send_json(peer_id, "sync_request", {
                    "lapidas": list(self.lapidas_locales), "is_reply": True, "backups": respaldos, "tags_revocadas": self.tags_revocadas
                })
        except: pass

    def _al_recibir_sync_response(self, peer_id, value):
        if isinstance(value, dict):
            catalogo_recibido = value.get("catalogo", [])
            ids_recibidos = {art["id"] for art in catalogo_recibido}
            
            tags_remotas = value.get("tags_revocadas", {})
            for aid, nombres in tags_remotas.items():
                if aid not in self.tags_revocadas: self.tags_revocadas[aid] = []
                for n in nombres:
                    if n not in self.tags_revocadas[aid]:
                        self.tags_revocadas[aid].append(n)
                        self.nuevo_articulo_recibido.emit({"is_tag_revoked": True, "data": {"id": aid, "nombre_a_quitar": n}})
            
            for art in catalogo_recibido:
                # --- NUEVO: Verificar firma de cada artículo del catálogo ---
                # El catálogo solo contiene anuncios ligeros (sin contenido).
                # No podemos verificar su firma aquí. Se aceptan como pistas.
                # La verificación real se hace al recibir el contenido completo.
                
                self.nuevo_articulo_recibido.emit(art)
                if self.datos_db and art.get("autor") in self.datos_db["config"].get("autores_respaldados", []):
                    ya_guardado = art["id"] in self.datos_db.get("articulos_guardados", {})
                    if not ya_guardado:
                        self.pedir_articulo(art["id"], art["autor"], es_respaldo=True)
                
            if self.datos_db:
                for art in list(self.datos_db.get("articulos_descubiertos", [])):
                    if art.get("autor") == peer_id and art["id"] not in ids_recibidos:
                        self.articulo_borrado.emit(art["id"])

    def _al_recibir_anuncio(self, peer_id, topic, data):
        try:
            anuncio = json.loads(data.decode())
            if topic == "blog:system:profiles":
                if self.datos_db is not None:
                    # Verificar firma del perfil
                    if "llave" in anuncio and "firma" in anuncio:
                        try:
                            datos_firma = {k: v for k, v in anuncio.items() if k not in ["llave", "firma"]}
                            vk = nacl.signing.VerifyKey(anuncio["llave"], encoder=nacl.encoding.HexEncoder)
                            vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(anuncio["firma"]))
                        except Exception:
                            print(f"⚠️ Firma inválida en perfil de {peer_id[:8]}. Ignorado.")
                            return
                    else:
                        print(f"⚠️ Perfil sin firma de {peer_id[:8]}. Ignorado.")
                        return
                    self.datos_db["perfiles_autores"][anuncio["autor"]] = {
                        "nombre": anuncio.get("nombre", ""),
                       "descripcion": anuncio.get("descripcion", ""),
                        "horario": anuncio.get("horario", ""),
                       "utc_offset": anuncio.get("utc_offset", 0.0),
                       "llave_publica": anuncio.get("llave"),
                        "autores_seguidos": anuncio.get("autores_seguidos", [])
                    }

                    self.nuevo_articulo_recibido.emit({"is_profile_update": True, "data": anuncio})
                return
                
            if anuncio.get("is_delete"):
                # 1. Verificar firma criptográfica
                if "llave" not in anuncio or "firma" not in anuncio:
                    print(f"⚠️ Lápida sin firma de {peer_id[:8]}. Ignorada.")
                    return
                try:
                    datos_firma = {"id": anuncio["id"], "is_delete": True, "autor": anuncio["autor"]}
                    vk = nacl.signing.VerifyKey(anuncio["llave"], encoder=nacl.encoding.HexEncoder)
                    vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(anuncio["firma"]))
                except Exception:
                    print(f"⚠️ Firma inválida en lápida de {peer_id[:8]}. Ignorada.")
                    return
                
                # 2. Si tenemos el artículo localmente, verificar que el autor coincida
                art = None
                if self.datos_db:
                    art = self.datos_db.get("mis_articulos", {}).get(anuncio["id"])
                    if not art:
                        art = self.datos_db.get("articulos_guardados", {}).get(anuncio["id"])
                    if not art:
                        art = next((a for a in self.datos_db.get("articulos_descubiertos", []) if a["id"] == anuncio["id"]), None)
                
                if art and art.get("autor") != anuncio["autor"]:
                    print(f"⚠️ Lápida de {peer_id[:8]} para artículo ajeno (autor no coincide). Ignorada.")
                    return
                
                # 3. Si no tenemos el artículo, confiamos en la firma y aceptamos la lápida
                self.lapidas_locales.add(anuncio["id"])
                self.articulo_borrado.emit(anuncio["id"])
            else:
                # Los anuncios ligeros no tienen contenido, así que no podemos verificar su firma.
                # Se aceptan como pistas. La verificación real se hace al recibir el contenido completo.
                self.nuevo_articulo_recibido.emit(anuncio)
        except Exception:
            pass

    def _al_recibir_coleccion(self, peer_id, topic, data):
        try:
            anuncio = json.loads(data.decode())
            if not anuncio.get("es_anuncio_coleccion"):
                return
            # Verificar firma (formato nuevo con idioma/versiones, con fallback al antiguo)
            if "llave" in anuncio and "firma" in anuncio:
                vk = nacl.signing.VerifyKey(anuncio["llave"], encoder=nacl.encoding.HexEncoder)
                verificada = False
                try:
                    datos_firma = {
                        "id": anuncio["id"], "titulo": anuncio["titulo"],
                        "descripcion": anuncio.get("descripcion", ""),
                        "autor": anuncio["autor"],
                        "num_articulos": anuncio.get("num_articulos", 0),
                        "idioma": anuncio.get("idioma", "Español"),
                        "versiones": anuncio.get("versiones", {})
                    }
                    vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(anuncio["firma"]))
                    verificada = True
                except Exception:
                    try:
                        datos_firma_old = {
                            "id": anuncio["id"], "titulo": anuncio["titulo"],
                            "descripcion": anuncio.get("descripcion", ""),
                            "autor": anuncio["autor"],
                            "num_articulos": anuncio.get("num_articulos", 0)
                        }
                        vk.verify(json.dumps(datos_firma_old, sort_keys=True).encode('utf-8'), bytes.fromhex(anuncio["firma"]))
                        verificada = True
                    except Exception:
                        pass
                if not verificada:
                    print(f"⚠️ Firma inválida en anuncio de colección de {peer_id[:8]}. Ignorada.")
                    return
            # Emitir a la UI para que se guarde como colección descubierta
            self.nuevo_articulo_recibido.emit({"is_coleccion_anuncio": True, "data": anuncio})
        except Exception:
            pass

    def publicar_articulo(self, anuncio_ligero):
        def _publicar():
            try:
                import datetime
                mes_actual = datetime.datetime.now().strftime("%Y-%m")
                tematica = anuncio_ligero.get("tematica", "cultura")
                
                # Si ya tiene firma (calculada sobre el artículo completo), la respetamos.
                if not anuncio_ligero.get("firma") or not anuncio_ligero.get("llave"):
                    datos_firma = {
                        "id": anuncio_ligero["id"], "titulo": anuncio_ligero["titulo"], "autor": anuncio_ligero["autor"],
                        "etiquetas": anuncio_ligero.get("etiquetas", []), "tematica": anuncio_ligero.get("tematica", ""),
                        "idioma": anuncio_ligero.get("idioma", ""), "contenido_html": anuncio_ligero.get("contenido", {}).get("html", "")
                    }
                    anuncio_ligero["llave"] = self.llave_publica
                    anuncio_ligero["firma"] = self._firmar_mensaje(datos_firma)
                
                self.node.publish(f"blog:tematica:{tematica}:{mes_actual}", json.dumps(anuncio_ligero).encode())
                for etiqueta in anuncio_ligero.get("etiquetas", []):
                    self.node.publish(f"blog:etiqueta:{etiqueta.lower()}:{mes_actual}", json.dumps(anuncio_ligero).encode())
                print(f"📢 Artículo publicado en la red: {anuncio_ligero['titulo']}")
            except Exception as e:
                print(f"Error publicando: {e}")
        threading.Thread(target=_publicar, daemon=True).start()

    def _al_recibir_peticion_articulo(self, peer_id, value):
        articulo_id = value.get("id") if isinstance(value, dict) else None
        target = value.get("target") if isinstance(value, dict) else None
        
        # Si soy el autor, respondo siempre.
        # Si no soy el autor pero tengo el artículo guardado como respaldo, también respondo.
        art = None
        if self.datos_db:
            if articulo_id in self.datos_db.get("mis_articulos", {}):
                art = self.datos_db["mis_articulos"][articulo_id]
            elif articulo_id in self.datos_db.get("articulos_guardados", {}):
                art = self.datos_db["articulos_guardados"][articulo_id]
                
        if art:
            art_a_enviar = art.copy()
            if art["id"] in self.tags_revocadas:
                nombres_revocados = self.tags_revocadas[art["id"]]
                art_a_enviar["etiquetas"] = [e for e in art_a_enviar.get("etiquetas", []) if e not in nombres_revocados]
            
            if not art_a_enviar.get("firma") or not art_a_enviar.get("llave"):
                if "versiones" in art_a_enviar and art_a_enviar["versiones"]:
                    datos_firma = {
                        "id": art_a_enviar["id"], "titulo": art_a_enviar["titulo"], "autor": art_a_enviar["autor"],
                        "etiquetas": art_a_enviar.get("etiquetas", []), "tematica": art_a_enviar.get("tematica", ""),
                        "idioma": art_a_enviar.get("idioma", ""), "contenido_html": art_a_enviar.get("contenido", {}).get("html", ""),
                        "versiones": art_a_enviar.get("versiones", {})
                    }
                else:
                    datos_firma = {
                        "id": art_a_enviar["id"], "titulo": art_a_enviar["titulo"], "autor": art_a_enviar["autor"],
                        "etiquetas": art_a_enviar.get("etiquetas", []), "tematica": art_a_enviar.get("tematica", ""),
                        "idioma": art_a_enviar.get("idioma", ""), "contenido_html": art_a_enviar.get("contenido", {}).get("html", "")
                    }
                art_a_enviar["llave"] = self.llave_publica
                art_a_enviar["firma"] = self._firmar_mensaje(datos_firma)
            art_a_enviar["es_respaldo"] = value.get("es_respaldo", False)
            
            try:
                self.node.send_json(peer_id, "article_content", art_a_enviar)
            except Exception as e:
                print(f"Error enviando artículo: {e}")

    def pedir_articulo(self, articulo_id, autor_id, es_respaldo=False):
        def _pedir():
            # 1. Intentar enviar al autor directamente (si falla, es normal: está desconectado)
            if autor_id:
                try:
                    self.node.send_json(autor_id, "get_article", {"id": articulo_id, "target": autor_id, "es_respaldo": es_respaldo})
                except Exception:
                    pass  # Silencioso: el autor está offline, los respaldos responderán
            
            # 2. Broadcast a toda la red (siempre se ejecuta)
            try:
                self.node.broadcast_json("get_article", {"id": articulo_id, "es_respaldo": es_respaldo})
            except Exception as e:
                print(f"Error en broadcast: {e}")
        threading.Thread(target=_pedir, daemon=True).start()

    def _al_recibir_contenido(self, peer_id, value):
        if "llave" in value and "firma" in value:
            try:
                # Intento 1: Formato nuevo (con versiones)
                datos_firma = {
                    "id": value["id"], "titulo": value["titulo"], "autor": value["autor"],
                    "etiquetas": value.get("etiquetas", []), "tematica": value.get("tematica", ""),
                    "idioma": value.get("idioma", ""), "contenido_html": value.get("contenido", {}).get("html", ""),
                    "versiones": value.get("versiones", {})
                }
                vk = nacl.signing.VerifyKey(value["llave"], encoder=nacl.encoding.HexEncoder)
                vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(value["firma"]))
            except Exception:
                try:
                    # Intento 2: Formato antiguo (sin versiones, compatible con nodos viejos)
                    datos_firma_old = {
                        "id": value["id"], "titulo": value["titulo"], "autor": value["autor"],
                        "etiquetas": value.get("etiquetas", []), "tematica": value.get("tematica", ""),
                        "idioma": value.get("idioma", ""), "contenido_html": value.get("contenido", {}).get("html", "")
                    }
                    vk = nacl.signing.VerifyKey(value["llave"], encoder=nacl.encoding.HexEncoder)
                    vk.verify(json.dumps(datos_firma_old, sort_keys=True).encode('utf-8'), bytes.fromhex(value["firma"]))
                    print(f"ℹ️ Artículo de {peer_id[:8]} verificado con firma antigua (compatible).")
                except Exception:
                    print(f"⚠️ Firma inválida en contenido de {peer_id[:8]}. Artículo rechazado.")
                    return
        else:
            print(f"⚠️ Artículo sin firma de {peer_id[:8]}. Artículo rechazado.")
            return
        if value.get("es_respaldo"):
            self.respaldo_recibido.emit(value)
        else:
            self.articulo_completo_recibido.emit(value)

        # LÍMITE DE TAMAÑO: Rechazar artículos de más de 5 MB
        try:
            tamano_bytes = len(json.dumps(value, ensure_ascii=False).encode('utf-8'))
            if tamano_bytes > 5 * 1024 * 1024:  # 5 MB
                print(f"⚠️ Artículo demasiado grande de {peer_id[:8]} ({tamano_bytes / 1024 / 1024:.1f} MB). Rechazado.")
                return
        except Exception:
            pass

    def enviar_like(self, articulo_id, autor_id):
        def _enviar():
            try:
                payload = {"id": articulo_id, "peer": self.local_id, "tipo": "like"}
                self.node.publish("blog:actividad", json.dumps(payload).encode())
                self.node.send_json(autor_id, "like_article", payload)
            except Exception: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def _al_recibir_like(self, peer_id, value):
        self.like_recibido.emit(value)

    def enviar_lectura(self, articulo_id, autor_id):
        def _enviar():
            try:
                datos_firma = {"id": articulo_id, "peer": self.local_id, "tipo": "read"}
                payload = datos_firma.copy()
                payload["llave"] = self.llave_publica
                payload["firma"] = self._firmar_mensaje(datos_firma)
                
                self.node.publish("blog:actividad", json.dumps(payload).encode())
                if autor_id:
                    self.node.send_json(autor_id, "read_article", payload)
            except Exception: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def _al_recibir_lectura(self, peer_id, value):
        self.lectura_recibida.emit(value)

    def obtener_ip_local(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except: return "127.0.0.1"

    def obtener_puerto(self):
        try: return self.node.listen_port
        except: return 0
        
    def start(self):
        def _run():
            self.node.start()
            self.local_id = self.node.local_id
            print(f"✅ Nodo PyQt iniciado. Peer ID: {self.local_id}")
        threading.Thread(target=_run, daemon=True).start()

    def _al_recibir_save_ping(self, peer_id, value):
        aid = value.get("id")
        if not aid: return
        if "llave" in value and "firma" in value:
            try:
                datos_firma = {"id": aid, "peer": value.get("peer"), "tipo": "save"}
                vk = nacl.signing.VerifyKey(value["llave"], encoder=nacl.encoding.HexEncoder)
                vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(value["firma"]))
            except Exception:
                print(f"⚠️ Firma inválida en save_ping de {peer_id[:8]}. Ignorado.")
                return
        else:
            return
        peers_remotos = value.get("respaldos_peers", [])
        self.nuevo_articulo_recibido.emit({"id": aid, "is_ping": True, "peer": value.get("peer"), "tipo": "save", "respaldos_peers": peers_remotos})

    def _al_recibir_remove_ping(self, peer_id, value):
        aid = value.get("id")
        if not aid: return
        # remove_ping no se firma actualmente; lo dejamos pasar pero usamos peer_id de la conexión
        self.nuevo_articulo_recibido.emit({"id": aid, "is_ping": True, "peer": peer_id, "tipo": "remove"})

    def _al_recibir_follow_ping(self, peer_id, value):
        if "llave" in value and "firma" in value:
            try:
                datos_firma = {"peer": value.get("peer"), "nombre": value.get("nombre"), "tipo": value.get("tipo")}
                vk = nacl.signing.VerifyKey(value["llave"], encoder=nacl.encoding.HexEncoder)
                vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(value["firma"]))
            except Exception:
                print(f"⚠️ Firma inválida en follow_ping de {peer_id[:8]}. Ignorado.")
                return
        else:
            print(f"⚠️ Follow_ping sin firma de {peer_id[:8]}. Ignorado.")
            return
        self.nuevo_articulo_recibido.emit({"is_follow_ping": True, "peer": value.get("peer"), "nombre": value.get("nombre"), "tipo": value.get("tipo")})

    def _al_recibir_tag_notification(self, peer_id, value):
        self.nuevo_articulo_recibido.emit({"is_tag_notification": True, "data": value})
        print(f"🔔 Notificación de etiqueta recibida de {peer_id[:8]}")

    def enviar_remove_ping(self, articulo_id, autor_id):
        def _enviar():
            try:
                self.node.send_json(autor_id, "remove_ping", {"id": articulo_id})
                payload = {"id": articulo_id, "peer": self.local_id, "tipo": "remove_backup"}
                self.node.publish("blog:actividad", json.dumps(payload).encode())
            except Exception: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def publicar_perfil(self, perfil):
        def _enviar():
            msg = perfil.copy()
            msg.setdefault("autores_seguidos", [])
            msg["autor"] = self.local_id
            msg["llave"] = self.llave_publica
            msg["firma"] = self._firmar_mensaje(msg)
            try:
                self.node.publish("blog:system:profiles", json.dumps(msg).encode())
            except: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def enviar_tag_notification(self, autor_id, notificacion):
        def _enviar():
            try:
                self.node.send_json(autor_id, "tag_notification", notificacion)
            except: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def publicar_coleccion(self, coleccion):
        def _enviar():
            try:
                # Anuncio ligero: solo los metadatos, sin la lista completa de artículos
                anuncio_ligero = {
                    "id": coleccion["id"],
                    "titulo": coleccion["titulo"],
                    "descripcion": coleccion.get("descripcion", ""),
                    "autor": coleccion["autor"],
                    "autor_nombre": coleccion.get("autor_nombre", "Anónimo"),
                    "num_articulos": coleccion.get("num_articulos", len(coleccion.get("articulos", []))),
                    "idioma": coleccion.get("idioma", "Español"),
                    "versiones": coleccion.get("versiones", {}),
                    "es_anuncio_coleccion": True
                }
                datos_firma = {
                    "id": anuncio_ligero["id"], "titulo": anuncio_ligero["titulo"],
                    "descripcion": anuncio_ligero["descripcion"],
                    "autor": anuncio_ligero["autor"],
                    "num_articulos": anuncio_ligero["num_articulos"],
                    "idioma": anuncio_ligero["idioma"],
                    "versiones": anuncio_ligero["versiones"]
                }
                anuncio_ligero["llave"] = self.llave_publica
                anuncio_ligero["firma"] = self._firmar_mensaje(datos_firma)
                self.node.publish("blog:colecciones", json.dumps(anuncio_ligero).encode())
            except Exception as e:
                print(f"Error publicando colección: {e}")
        threading.Thread(target=_enviar, daemon=True).start()

    def enviar_coleccion_descargada(self, autor_id, col_id):
        def _enviar():
            try: self.node.send_json(autor_id, "collection_downloaded", {"id": col_id})
            except Exception: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def enviar_tag_notification(self, autor_id, notificacion):
        def _enviar():
            try: self.node.send_json(autor_id, "tag_notification", notificacion)
            except Exception: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def enviar_lapida(self, articulo_id):
        def _enviar():
            datos_firma = {"id": articulo_id, "is_delete": True, "autor": self.local_id}
            anuncio = datos_firma.copy()
            anuncio["llave"] = self.llave_publica
            anuncio["firma"] = self._firmar_mensaje(datos_firma)
            
            # 1. Guardar en la lista local de lápidas para futuras sincronizaciones
            self.lapidas_locales.add(articulo_id)
            
            # 2. Publicar en pubsub (rápido para peers suscritos al tópico)
            try:
                mes_actual = datetime.datetime.now().strftime("%Y-%m")
                for tematica in TEMATICAS:
                    self.node.publish(f"blog:tematica:{tematica}:{mes_actual}", json.dumps(anuncio).encode())
            except: pass
            
            # 3. Enviar directo a TODOS los peers conectados (garantía)
            try:
                for peer_id in self.node.peer_ids:
                    self.node.send_json(peer_id, "lapida_directa", anuncio)
            except: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def enviar_save_ping(self, articulo_id, autor_id, respaldos_peers):
        def _enviar():
            try:
                datos_firma = {"id": articulo_id, "peer": self.local_id, "tipo": "save"}
                payload = datos_firma.copy()
                payload["respaldos_peers"] = respaldos_peers
                payload["llave"] = self.llave_publica
                payload["firma"] = self._firmar_mensaje(datos_firma)
                self.node.send_json(autor_id, "save_ping", payload)
            except Exception: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def publicar_backup(self, articulo_id, respaldos_peers):
        def _enviar():
            try:
                datos_firma = {"id": articulo_id, "peer": self.local_id, "tipo": "backup"}
                payload = datos_firma.copy()
                payload["respaldos_peers"] = respaldos_peers
                payload["llave"] = self.llave_publica
                payload["firma"] = self._firmar_mensaje(datos_firma)
                self.node.publish("blog:actividad", json.dumps(payload).encode())
            except Exception: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def enviar_notificacion_coleccion(self, autor_id, datos_notif):
        def _enviar():
            try:
                # Firmar los datos de la notificación
                datos_firma = {
                    "articulo_id": datos_notif.get("articulo_id"),
                    "titulo": datos_notif.get("titulo"),
                    "coleccion_titulo": datos_notif.get("coleccion_titulo"),
                    "autor": datos_notif.get("autor"),
                    "autor_nombre": datos_notif.get("autor_nombre")
                }
                payload = datos_firma.copy()
                payload["llave"] = self.llave_publica
                payload["firma"] = self._firmar_mensaje(datos_firma)
                self.node.send_json(autor_id, "collection_notification", payload)
            except Exception as e:
                print(f"Error enviando notificación de colección: {e}")
        threading.Thread(target=_enviar, daemon=True).start()
    def _al_recibir_notificacion_coleccion(self, peer_id, value):
        # Verificar firma de la notificación
        if "llave" in value and "firma" in value:
            try:
                datos_firma = {
                    "articulo_id": value.get("articulo_id"),
                    "titulo": value.get("titulo"),
                    "coleccion_titulo": value.get("coleccion_titulo"),
                    "autor": value.get("autor"),
                    "autor_nombre": value.get("autor_nombre")
                }
                vk = nacl.signing.VerifyKey(value["llave"], encoder=nacl.encoding.HexEncoder)
                vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(value["firma"]))
            except Exception:
                print(f"⚠️ Firma inválida en notificación de colección de {peer_id[:8]}. Ignorada.")
                return
        else:
            print(f"⚠️ Notificación de colección sin firma de {peer_id[:8]}. Ignorada.")
            return
        self.nuevo_articulo_recibido.emit({"is_collection_notification": True, "data": value})

    def _al_recibir_tag_revoked(self, peer_id, value):
        articulo_id = value.get("id")
        nombre_a_quitar = value.get("nombre_a_quitar")
        if not articulo_id or not nombre_a_quitar:
            return
        # Verificar firma
        if "llave" not in value or "firma" not in value:
            print(f"⚠️ Revocación sin firma de {peer_id[:8]}. Ignorada.")
            return
        try:
            datos_firma = {"id": articulo_id, "nombre_a_quitar": nombre_a_quitar, "peer_firmante": value.get("peer_firmante", "")}
            vk = nacl.signing.VerifyKey(value["llave"], encoder=nacl.encoding.HexEncoder)
            vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(value["firma"]))
        except Exception:
            print(f"⚠️ Firma inválida en revocación de {peer_id[:8]}. Ignorada.")
            return
        # Verificar que el firmante sea el dueño del nombre que se quiere quitar
        peer_firmante = value.get("peer_firmante", "")
        nombre_firmante = ""
        if self.datos_db:
            perfil = self.datos_db.get("perfiles_autores", {}).get(peer_firmante, {})
            nombre_firmante = perfil.get("nombre", "").strip().lower()
        # Si no tenemos el perfil, confiamos en la firma (el peer_id está en el mensaje firmado)
        if nombre_firmante and nombre_firmante != nombre_a_quitar.strip().lower():
            print(f"⚠️ {peer_id[:8]} intentó quitar una etiqueta ajena. Ignorada.")
            return
        if articulo_id and nombre_a_quitar:
            if articulo_id not in self.tags_revocadas:
                self.tags_revocadas[articulo_id] = []
            if nombre_a_quitar not in self.tags_revocadas[articulo_id]:
                self.tags_revocadas[articulo_id].append(nombre_a_quitar)
            # Emitimos señal a la interfaz para que actualice
            self.nuevo_articulo_recibido.emit({"is_tag_revoked": True, "data": value})

    def _al_recibir_lapida_directa(self, peer_id, value):
        # Verificar firma
        if "llave" not in value or "firma" not in value:
            print(f"⚠️ Lápida directa sin firma de {peer_id[:8]}. Ignorada.")
            return
        try:
            datos_firma = {"id": value["id"], "is_delete": True, "autor": value["autor"]}
            vk = nacl.signing.VerifyKey(value["llave"], encoder=nacl.encoding.HexEncoder)
            vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(value["firma"]))
        except Exception:
            print(f"⚠️ Firma inválida en lápida directa de {peer_id[:8]}. Ignorada.")
            return
        
        articulo_id = value.get("id")
        if not articulo_id:
            return
        
        # Verificar autor si tenemos el artículo
        autor_declarado = value.get("autor")
        if self.datos_db:
            art = self.datos_db.get("mis_articulos", {}).get(articulo_id)
            if not art:
                art = self.datos_db.get("articulos_guardados", {}).get(articulo_id)
            if not art:
                art = next((a for a in self.datos_db.get("articulos_descubiertos", []) if a["id"] == articulo_id), None)
            if art and art.get("autor") != autor_declarado:
                print(f"⚠️ Lápida directa con autor incorrecto para {articulo_id[:12]}. Ignorada.")
                return
        
        self.lapidas_locales.add(articulo_id)
        self.articulo_borrado.emit(articulo_id)

    def _al_recibir_actividad(self, peer_id, topic, data):
        try:
            msg = json.loads(data.decode())
            if msg.get("tipo") == "like":
                self.like_recibido.emit(msg)
            elif msg.get("tipo") == "read":
                self.lectura_recibida.emit(msg)
            elif msg.get("tipo") == "backup":
                if "llave" in msg and "firma" in msg:
                    try:
                        datos_firma = {"id": msg["id"], "peer": msg["peer"], "tipo": "backup"}
                        vk = nacl.signing.VerifyKey(msg["llave"], encoder=nacl.encoding.HexEncoder)
                        vk.verify(json.dumps(datos_firma, sort_keys=True).encode('utf-8'), bytes.fromhex(msg["firma"]))
                        self.nuevo_articulo_recibido.emit({"id": msg["id"], "is_ping": True, "peer": msg["peer"], "tipo": "save", "respaldos_peers": msg.get("respaldos_peers", [])})
                    except Exception:
                        print(f"⚠️ Firma inválida en backup de {peer_id[:8]}. Ignorado.")
                else:
                    print(f"⚠️ Backup sin firma de {peer_id[:8]}. Ignorado.")
            elif msg.get("tipo") == "remove_backup":
                self.nuevo_articulo_recibido.emit({"id": msg["id"], "is_ping": True, "peer": msg["peer"], "tipo": "remove"})
        except Exception:
            pass

    def publicar_follow_ping(self, autor_id, nombre_seguidor):
        def _enviar():
            try:
                if isinstance(nombre_seguidor, dict):
                    nombre = nombre_seguidor.get("nombre", "Anónimo")
                    tipo = nombre_seguidor.get("tipo", "seguir")
                else:
                    nombre = nombre_seguidor
                    tipo = "seguir"
                datos_firma = {"peer": self.local_id, "nombre": nombre, "tipo": tipo}
                payload = datos_firma.copy()
                payload["llave"] = self.llave_publica
                payload["firma"] = self._firmar_mensaje(datos_firma)
                self.node.send_json(autor_id, "follow_ping", payload)
            except Exception: pass
        threading.Thread(target=_enviar, daemon=True).start()

    def enviar_tag_revoked(self, articulo_id, nombre_a_quitar):
        def _enviar():
            try:
                # Incluir el nombre del firmante para que solo pueda quitarse a sí mismo
                nombre_firmante = self.datos_db["config"].get("nombre_usuario", "").strip() if self.datos_db else ""
                if nombre_firmante.lower() != nombre_a_quitar.strip().lower():
                    print("⚠️ No puedes revocar una etiqueta que no es tuya.")
                    return
                datos_firma = {"id": articulo_id, "nombre_a_quitar": nombre_a_quitar, "peer_firmante": self.local_id}
                payload = datos_firma.copy()
                payload["llave"] = self.llave_publica
                payload["firma"] = self._firmar_mensaje(datos_firma)
                self.node.broadcast_json("tag_revoked", payload)
            except Exception as e:
                print(f"Error enviando revocación: {e}")
        threading.Thread(target=_enviar, daemon=True).start()

    def sincronizar_red(self):
        def _sync():
            try:
                for peer_id in self.node.peer_ids:
                    self.node.send_json(peer_id, "sync_request", {
                        "lapidas": list(self.lapidas_locales), "is_reply": False, "tags_revocadas": self.tags_revocadas
                    })
                print("🔄 Sincronización manual solicitada a la red.")
            except Exception as e:
                print(f"Error al sincronizar red: {e}")
        threading.Thread(target=_sync, daemon=True).start()

    def pedir_coleccion(self, col_id, autor_id):
        def _pedir():
            if autor_id:
                try:
                    self.node.send_json(autor_id, "get_coleccion", {"id": col_id})
                except Exception:
                    pass
            try:
                self.node.broadcast_json("get_coleccion", {"id": col_id})
            except Exception:
                pass
        threading.Thread(target=_pedir, daemon=True).start()

    def _al_recibir_peticion_coleccion(self, peer_id, value):
        col_id = value.get("id") if isinstance(value, dict) else None
        if not col_id: return
        if self.datos_db:
            col = self.datos_db.get("mis_colecciones", {}).get(col_id)
            if col:
                try:
                    self.node.send_json(peer_id, "coleccion_completa", col)
                except Exception:
                    pass

    def _al_recibir_coleccion_completa(self, peer_id, value):
        if not isinstance(value, dict) or not value.get("id"):
            return
        if not value.get("articulos"):
            return
        self.nuevo_articulo_recibido.emit({"is_coleccion_completa": True, "data": value})

    def pedir_coleccion(self, col_id, autor_id):
        def _pedir():
            if autor_id:
                try:
                    self.node.send_json(autor_id, "get_coleccion", {"id": col_id})
                except Exception:
                    pass
            try:
                self.node.broadcast_json("get_coleccion", {"id": col_id})
            except Exception:
                pass
        threading.Thread(target=_pedir, daemon=True).start()

    def _al_recibir_peticion_coleccion(self, peer_id, value):
        col_id = value.get("id") if isinstance(value, dict) else None
        if not col_id: return
        if self.datos_db:
            col = self.datos_db.get("mis_colecciones", {}).get(col_id)
            if not col:
                col2 = self.datos_db.get("colecciones_descubiertas", {}).get(col_id)
                if col2 and col2.get("articulos"):
                    col = col2
            if col:
                try:
                    self.node.send_json(peer_id, "coleccion_completa", col)
                except Exception:
                    pass

    def _al_recibir_coleccion_completa(self, peer_id, value):
        if not isinstance(value, dict) or not value.get("id"):
            return
        if not value.get("articulos"):
            return
        self.nuevo_articulo_recibido.emit({"is_coleccion_completa": True, "data": value})
