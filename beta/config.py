import os

TEMATICAS = ["cultura", "política", "economía", "historia", "moda", "música", "libros", "viajes", "tecnología", "ciencia"]

MAPEO_IDIOMAS = {
    "es": "Español", "en": "English", "de": "Deutsch", "fr": "Français",
    "it": "Italiano", "pt": "Português", "ro": "Română", "sv": "Svenska",
    "no": "Norsk", "da": "Dansk", "ru": "Русский", "ar": "العربية"
}
IDIOMAS = list(MAPEO_IDIOMAS.values())

ARCHIVO_DB = "./blog_state/app_data.db"

TRADUCCIONES = {
    "es": {
        "Descubrir": "Descubrir", "Redactar": "Redactar", "Leyendo": "Leyendo", 
        "Mi espacio": "Mi espacio", "Autores": "Autores", "Avisos": "Avisos", 
        "Categoría:": "Categoría:", "Etiqueta:": "Etiqueta:", "Idioma:": "Idioma:", 
        "Buscar": "Buscar", "Todas": "Todas", "Todos": "Todos", 
        "Título:": "Título:", "Etiquetas:": "Etiquetas:", "Contenido:": "Contenido:", 
        "Publicar artículo": "Publicar artículo", "Mi perfil": "Mi perfil", 
        "Guardar Perfil": "Guardar Perfil", "Mis artículos publicados": "Mis artículos publicados", 
        "Almacenamiento": "Almacenamiento", "Autores seguidos": "Autores seguidos", 
        "Artículos guardados": "Artículos guardados", "Borrar guardado": "Borrar guardado", 
        "Doble clic para leer": "Doble clic para leer", "Guardar artículo": "Guardar artículo", 
        "Editar artículo": "Editar artículo", "Borrar artículo": "Borrar artículo", 
        "Seguir autor": "Seguir autor", "Seguir y Respaldar": "Seguir y Respaldar", 
        "Ver perfil del autor": "Ver perfil del autor", "Recientes de seguidos": "Recientes de seguidos", 
        "Descubrir por azar": "Descubrir por azar", "Nombre:": "Nombre:", "Descripción:": "Descripción:", 
        "Selecciona un autor": "Selecciona un autor", "Título": "Título", "Categoría": "Categoría", 
        "ID (Fecha)": "ID (Fecha)", "Cambiar límite": "Cambiar límite", "Automático": "Automático"
    },
    "en": {
        "Descubrir": "Discover", "Redactar": "Compose", "Leyendo": "Reading", 
        "Mi espacio": "My Space", "Autores": "Authors", "Avisos": "Alerts", 
        "Categoría:": "Category:", "Etiqueta:": "Tag:", "Idioma:": "Language:", 
        "Buscar": "Search", "Todas": "All", "Todos": "All", 
        "Título:": "Title:", "Etiquetas:": "Tags:", "Contenido:": "Content:", 
        "Publicar artículo": "Publish article", "Mi perfil": "My profile", 
        "Guardar Perfil": "Save Profile", "Mis artículos publicados": "My published articles", 
        "Almacenamiento": "Storage", "Autores seguidos": "Followed authors", 
        "Artículos guardados": "Saved articles", "Borrar guardado": "Delete saved", 
        "Doble clic para leer": "Double click to read", "Guardar artículo": "Save article", 
        "Editar artículo": "Edit article", "Borrar artículo": "Delete article", 
        "Seguir autor": "Follow author", "Seguir y Respaldar": "Follow & Backup", 
        "Ver perfil del autor": "View author profile", "Recientes de seguidos": "Recent from followed", 
        "Descubrir por azar": "Discover randomly", "Nombre:": "Name:", "Descripción:": "Description:", 
        "Selecciona un autor": "Select an author", "Título": "Title", "Categoría": "Category", 
        "ID (Fecha)": "ID (Date)", "Cambiar límite": "Change limit", "Automático": "Automatic"
    }
}
