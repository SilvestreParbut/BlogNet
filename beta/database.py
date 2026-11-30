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

            self.cursor.execute("SELECT id, datos FROM articulos_propios")
            datos["mis_articulos"] = {r[0]: json.loads(r[1]) for r in self.cursor.fetchall()}
            
            self.cursor.execute("SELECT id, datos FROM articulos_descubiertos")
            datos["articulos_descubiertos"] = [json.loads(r[1]) for r in self.cursor.fetchall()]
            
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

    def guardar_todo(self, datos):
        try:
            # Guardar configuraciones
            for k, v in datos["config"].items():
                self.cursor.execute("INSERT OR REPLACE INTO config (clave, valor) VALUES (?, ?)", (k, json.dumps(v, ensure_ascii=False)))
            
            self.conn.commit()
        except Exception as e:
            print(f"Error al guardar: {e}")

    # --- MÉTODOS NUEVOS PARA LA INTERFAZ ---
    def guardar_articulo_guardado(self, art):
        try:
            self.cursor.execute("INSERT OR REPLACE INTO articulos_guardados (id, datos) VALUES (?, ?)", 
                                (art["id"], json.dumps(art, ensure_ascii=False)))
            self.conn.commit()
        except Exception as e:
            print(f"Error guardando artículo: {e}")

    def guardar_like(self, articulo_id, lista_likes):
        try:
            self.cursor.execute("UPDATE articulos_propios SET datos = json_set(datos, '$.likes', ?) WHERE id = ?", 
                                (json.dumps(lista_likes), articulo_id))
            self.cursor.execute("UPDATE articulos_descubiertos SET datos = json_set(datos, '$.likes', ?) WHERE id = ?", 
                                (json.dumps(lista_likes), articulo_id))
            self.cursor.execute("UPDATE articulos_guardados SET datos = json_set(datos, '$.likes', ?) WHERE id = ?", 
                                (json.dumps(lista_likes), articulo_id))
            self.conn.commit()
        except Exception as e:
            print(f"Error guardando like: {e}")
