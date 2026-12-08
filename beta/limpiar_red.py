import sqlite3
import json
import os
import shutil

# Ruta de la base de datos
DB_PATH = "blog_state/app_data.db"

if not os.path.exists(DB_PATH):
    print(f"❌ No se encontró la base de datos en {DB_PATH}")
    exit(1)

# 1. Hacer respaldo de seguridad
respaldo = "blog_state/app_data_backup.db"
shutil.copy(DB_PATH, respaldo)
print(f"✅ Respaldo creado en: {respaldo}")

# 2. Conectar y limpiar
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Borrar artículos de otros usuarios
cursor.execute("DELETE FROM articulos_descubiertos")
print("🗑️ Artículos descubiertos eliminados.")

cursor.execute("DELETE FROM articulos_guardados")
print("🗑️ Artículos guardados eliminados.")

# Limpiar firmas viejas de mis artículos (para que se re-firmen)
cursor.execute("SELECT id, datos FROM articulos_propios")
articulos = cursor.fetchall()
for aid, datos_json in articulos:
    art = json.loads(datos_json)
    art.pop("firma", None)
    art.pop("llave", None)
    cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", 
                   (aid, json.dumps(art, ensure_ascii=False)))
print(f"🔑 Firmas viejas eliminadas de {len(articulos)} artículos propios (se re-firmarán al enviarse).")

# Limpiar configuraciones viejas (notificaciones, revocaciones, timestamp de spam)
cursor.execute("DELETE FROM config WHERE clave IN ('notificaciones_etiquetas', 'etiquetas_revocadas', 'ultimo_post_ts')")
print("🧹 Notificaciones y revocaciones viejas eliminadas.")

conn.commit()
conn.close()
print("✅ ¡Purga completada! Ahora puedes iniciar BlogNet de nuevo.")
