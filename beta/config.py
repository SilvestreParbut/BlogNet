import os

TEMATICAS = ["cultura", "política", "economía", "historia", "moda", "música", "libros", "viajes", "tecnología", "ciencia"]

MAPEO_IDIOMAS = {
    "es": "Español", "en": "English", "de": "Deutsch", "fr": "Français",
    "it": "Italiano", "pt": "Português", "ro": "Română", "sv": "Svenska",
    "no": "Norsk", "da": "Dansk", "ru": "Русский", "ar": "العربية"
}
IDIOMAS = list(MAPEO_IDIOMAS.values())

ARCHIVO_DB = "./blog_state/app_data.db"

