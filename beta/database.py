import sqlite3
import json
import os

class DatabaseManager:
    def __init__(self, db_path):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self._init_db()

    def _init_db(self):
        self.cursor.execute("CREATE TABLE IF NOT EXISTS config (clave TEXT PRIMARY KEY, valor TEXT)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS articulos_propios (id TEXT PRIMARY KEY, datos TEXT)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS articulos_descubiertos (id TEXT PRIMARY KEY, datos TEXT)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS articulos_guardados (id TEXT PRIMARY KEY, datos TEXT)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS perfiles (id TEXT PRIMARY KEY, datos TEXT)")
        self.cursor.execute("CREATE TABLE IF NOT EXISTS colecciones (id TEXT PRIMARY KEY, datos TEXT, es_propia INTEGER)")
        self.conn.commit()

    def guardar_kv(self, clave, valor):
        try:
            self.cursor.execute("INSERT OR REPLACE INTO config (clave, valor) VALUES (?, ?)", 
                                (clave, json.dumps(valor, ensure_ascii=False)))
            self.conn.commit()
        except Exception as e:
            print(f"Error en guardar_kv: {e}")

    def leer_kv(self, clave, defecto):
        try:
            self.cursor.execute("SELECT valor FROM config WHERE clave = ?", (clave,))
            fila = self.cursor.fetchone()
            if fila:
                return json.loads(fila[0])
        except Exception:
            pass
        return defecto

    def cargar_todo(self):
        datos = {
            "config": {}, "mis_articulos": {}, "articulos_descubiertos": [],
            "articulos_guardados": {}, "perfiles_autores": {},
            "mis_colecciones": {}, "colecciones_descubiertas": {}
        }
        try:
            self.cursor.execute("SELECT clave, valor FROM config")
            for clave, valor in self.cursor.fetchall():
                datos["config"][clave] = json.loads(valor)

            # Asegurarnos de que etiquetas_revocadas exista
            if "etiquetas_revocadas" not in datos["config"]:
                datos["config"]["etiquetas_revocadas"] = {}

            self.cursor.execute("SELECT id, datos FROM articulos_propios")
            datos["mis_articulos"] = {r[0]: json.loads(r[1]) for r in self.cursor.fetchall()}
            
            self.cursor.execute("DELETE FROM articulos_descubiertos")
            self.conn.commit()
            datos["articulos_descubiertos"] = []
            
            self.cursor.execute("SELECT id, datos FROM articulos_guardados")
            datos["articulos_guardados"] = {r[0]: json.loads(r[1]) for r in self.cursor.fetchall()}
            
            self.cursor.execute("SELECT id, datos FROM perfiles")
            datos["perfiles_autores"] = {r[0]: json.loads(r[1]) for r in self.cursor.fetchall()}
            
            self.cursor.execute("SELECT id, datos, es_propia FROM colecciones")
            for r in self.cursor.fetchall():
                if r[2] == 1: datos["mis_colecciones"][r[0]] = json.loads(r[1])
                else: datos["colecciones_descubiertas"][r[0]] = json.loads(r[1])
        except Exception as e:
            print(f"Error al cargar: {e}")
        return datos

    def guardar_articulo_guardado(self, art):
        try:
            self.cursor.execute("INSERT OR REPLACE INTO articulos_guardados (id, datos) VALUES (?, ?)", 
                                (art["id"], json.dumps(art, ensure_ascii=False)))
            self.conn.commit()
        except Exception as e:
            print(f"Error guardando artículo: {e}")

    def guardar_like(self, articulo_id, lista_likes):
        try:
            # En lugar de json_set, leemos, modificamos y guardamos.
            for tabla in ["articulos_propios", "articulos_descubiertos", "articulos_guardados"]:
                self.cursor.execute(f"SELECT datos FROM {tabla} WHERE id = ?", (articulo_id,))
                fila = self.cursor.fetchone()
                if fila:
                    art = json.loads(fila[0])
                    art["likes"] = lista_likes
                    self.cursor.execute(f"UPDATE {tabla} SET datos = ? WHERE id = ?", (json.dumps(art, ensure_ascii=False), articulo_id))
            self.conn.commit()
        except Exception as e:
            print(f"Error guardando like: {e}")

    def limpiar_espacio_muerto(self):
        try:
            self.cursor.execute("VACUUM")
            self.conn.commit()
            print("🧹 Base de datos compactada. Imágenes huérfanas eliminadas.")
        except Exception as e:
            print(f"Error al compactar la base de datos: {e}")
