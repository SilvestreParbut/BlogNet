from PyQt6.QtWidgets import (QMainWindow, QTabWidget, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QLineEdit, 
                             QComboBox, QListWidget, QTextEdit, QSplitter, 
                             QScrollArea, QFrame, QListWidgetItem, QGridLayout, 
                             QFileDialog, QMessageBox, QToolBar, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QToolButton, QProgressBar, QDialog, QInputDialog, QCheckBox, QMenu, QSpinBox)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QTextCursor, QTextCharFormat, QTextBlockFormat, QImage, QTextImageFormat, QPixmap, QAction, QIcon
from config import TEMATICAS, IDIOMAS, MAPEO_IDIOMAS
from translations import TRADUCCIONES
import time
import os
import base64
import re
import json
import html as html_lib
from urllib.parse import quote, unquote
import qtawesome as qta

# --- CLASE PARA LAS TARJETAS ESTILO MEDIUM ---
class ArticleCard(QFrame):
    clicked = pyqtSignal(dict)
    serie_clicked = pyqtSignal(str, str)

    def __init__(self, art, full_art=None, idioma="es", respuestas_count=0, serie_total=0, serie_parte_display=0):
        self._t = lambda texto: TRADUCCIONES.get(idioma, {}).get(texto, texto)
        super().__init__()
        self.art = art
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setObjectName("articleCard")
        self.setFrameShape(QFrame.Shape.NoFrame) 
        
        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(20)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(6)
        text_layout.setAlignment(Qt.AlignmentFlag.AlignTop)

        autor = art.get("autor_nombre", self._t("Desconocido"))
        fecha_str = art.get("id", "").split("-")[-1]
        try:
            ts = int(fecha_str)
            tm = time.localtime(ts)
            dia = tm.tm_mday
            mes_idx = tm.tm_mon - 1
            meses_base = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
            mes_traducido = self._t(meses_base[mes_idx])
            
            formato_fecha = self._t("fecha_formato")
            if formato_fecha == "fecha_formato":
                # Sin traducción definida para este idioma: usar formato español
                formato_fecha = "{dia} de {mes}"
            fecha = formato_fecha.format(dia=dia, mes=mes_traducido)
        except:
            fecha = self._t("Hace poco")
        
        lbl_autor = QLabel(f"{autor}  ·  {fecha}")
        lbl_autor.setObjectName("lblAutorFecha")
        text_layout.addWidget(lbl_autor)

        # --- LÓGICA DE TRADUCCIONES ---
        versiones = art.get("versiones", {})
        idioma_original = art.get("idioma", "Español")
        idioma_ui_nombre = MAPEO_IDIOMAS.get(idioma, "Español")
        
        titulo_mostrar = art.get("titulo", self._t("Sin título"))
        contenido_mostrar = full_art.get("contenido", {}) if full_art else {}
        serie_nombre_display = art.get("serie_nombre", "")
        
        if idioma_ui_nombre == idioma_original:
            pass
        elif idioma in versiones:
            titulo_mostrar = versiones[idioma].get("titulo", titulo_mostrar)
            contenido_mostrar = {"html": versiones[idioma].get("html", ""), "texto": versiones[idioma].get("texto", "")}
            _v_sn = versiones[idioma].get("serie_nombre", "").strip()
            if _v_sn:
                serie_nombre_display = _v_sn
        elif "en" in versiones:
            titulo_mostrar = versiones["en"].get("titulo", titulo_mostrar)
            contenido_mostrar = {"html": versiones["en"].get("html", ""), "texto": versiones["en"].get("texto", "")}
            _v_sn = versiones["en"].get("serie_nombre", "").strip()
            if _v_sn:
                serie_nombre_display = _v_sn

        lbl_titulo = QLabel(titulo_mostrar)
        font_titulo = QFont("Helvetica", 18, QFont.Weight.Bold)
        lbl_titulo.setFont(font_titulo)
        lbl_titulo.setWordWrap(True)
        lbl_titulo.setMaximumHeight(80)
        lbl_titulo.setObjectName("lblTituloCard")
        text_layout.addWidget(lbl_titulo)

        # --- BADGE DE SERIE ---
        if art.get("serie_nombre"):
            parte = serie_parte_display if serie_parte_display > 0 else art.get("serie_parte", 1)
            if serie_total and serie_total > 0:
                badge_text = f'{self._t("Parte")} {parte} {self._t("de_serie")} {serie_total} · {serie_nombre_display}'
            else:
                badge_text = f'{self._t("Parte")} {parte} · {serie_nombre_display}'
            lbl_serie = QLabel(badge_text)
            lbl_serie.setObjectName("lblSerieCard")
            lbl_serie.setWordWrap(True)
            lbl_serie.setCursor(Qt.CursorShape.PointingHandCursor)
            lbl_serie.mousePressEvent = self._on_serie_click
            text_layout.addWidget(lbl_serie)

        # --- SNIPPET ---
        if art.get("respuesta_a"):
            snippet = f">> {self._t('Artículo en respuesta a')} \"{art.get('respuesta_a_titulo', '')}\" {self._t('del autor')} \"{art.get('respuesta_a_autor_nombre', '')}\""
        else:
            snippet = self._t("Abre el artículo para leer más...")
            if contenido_mostrar and isinstance(contenido_mostrar, dict):
                if "html" in contenido_mostrar:
                    html_limpio = re.sub(r'<style.*?</style>', '', contenido_mostrar["html"], flags=re.DOTALL)
                    texto_completo = re.sub(r'<[^>]*>', '', html_limpio)
                else:
                    texto_completo = contenido_mostrar.get("texto", "")
                texto_limpio = re.sub(r'\[IMG_\d+\]', '', texto_completo)
                texto_limpio = " ".join(texto_limpio.split())
                snippet = (texto_limpio[:180] + "...") if len(texto_limpio) > 180 else texto_limpio
        
        lbl_snippet = QLabel(snippet)
        lbl_snippet.setObjectName("lblSnippet")
        lbl_snippet.setWordWrap(True)
        text_layout.addWidget(lbl_snippet)

        # --- MÉTRICAS ---
        likes = len(art.get("likes", []))
        respaldos = art.get("respaldos", 0)
        lecturas = len(art.get("lecturas", []))
        idioma_art = art.get("idioma", "Español")
        
        etiquetas = ", ".join(art.get("etiquetas", []))
        cat_traducida = self._t(art.get('tematica', 'N/A'))
        texto_meta = f"{self._t('Categoría:')} {cat_traducida}"
        if etiquetas:
            texto_meta += f"   |   {self._t('Etiquetas:')} {etiquetas}"
        
        texto_meta += f"   |   ★ {likes}   |   {self._t('Respaldos:')} {respaldos}"
        texto_meta += f"   |   {self._t('Lecturas:')} {lecturas}"
        
        if respuestas_count > 0:
            texto_meta += f"   |   {self._t('Respuestas:')} {respuestas_count}"
            
        if versiones:
            nombres_idiomas = [idioma_art] + [MAPEO_IDIOMAS.get(cod, cod) for cod in versiones.keys()]
            nombres_idiomas = list(dict.fromkeys(nombres_idiomas))
            texto_meta += f"   |   {self._t('Idiomas:')} {', '.join(nombres_idiomas)}"
        else:
            texto_meta += f"   |   {self._t('Idioma:')} {idioma_art}"
        
        lbl_metricas = QLabel(texto_meta)
        lbl_metricas.setObjectName("lblMetricas")
        text_layout.addWidget(lbl_metricas)

        layout.addLayout(text_layout, stretch=1)

        # --- IMAGEN ---
        imagen_b64 = None
        if full_art and isinstance(full_art.get("contenido"), dict):
            if "html" in full_art["contenido"]:
                match = re.search(r'<img[^>]+src="([^"]+)"', full_art["contenido"]["html"])
                if match:
                    imagen_b64 = match.group(1)
            else:
                imgs = full_art["contenido"].get("imagenes", {})
                if imgs:
                    imagen_b64 = f"data:image/jpeg;base64,{list(imgs.values())[0]}"

        if imagen_b64:
            try:
                if imagen_b64.startswith("data:image"):
                    b64_data = imagen_b64.split(",")[1]
                    img_data = base64.b64decode(b64_data)
                    image = QImage.fromData(img_data)
                    pixmap = QPixmap.fromImage(image)
                    pixmap = pixmap.scaled(160, 120, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
                    
                    lbl_img = QLabel()
                    lbl_img.setPixmap(pixmap)
                    lbl_img.setFixedSize(160, 120)
                    lbl_img.setStyleSheet("border-radius: 6px;") 
                    layout.addWidget(lbl_img, alignment=Qt.AlignmentFlag.AlignTop)
            except Exception:
                pass

    def _on_serie_click(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.serie_clicked.emit(self.art.get("autor", ""), str(self.art.get("serie_nombre", "")).strip())
        event.accept()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.art)
        super().mousePressEvent(event)

class CustomArticleEditor(QTextEdit):
    def insertFromMimeData(self, source):
        if source.hasHtml():
            html = source.html()
            # 1. Eliminar font-family (tipografía)
            html = re.sub(r'font-family\s*:\s*[^;"]+;?', '', html)
            # 2. Eliminar font-size (tamaño de fuente)
            html = re.sub(r'font-size\s*:\s*[^;"]+;?', '', html)
            # 3. Eliminar etiquetas <font face="..."> que algunos editores usan
            html = re.sub(r'<font[^>]*>', '', html)
            html = html.replace('</font>', '')
            # 4. Limpiar atributos style vacíos
            html = re.sub(r'style\s*=\s*""', '', html)
            
            self.insertHtml(html)
        else:
            self.insertPlainText(source.text())

class BlogNetWindow(QMainWindow):
    def __init__(self, db, datos_db, network=None):
        super().__init__()
        self.db = db
        self.datos_db = datos_db
        self.network = network
        self.idioma_actual = self.datos_db["config"].get("idioma_actual", "es")
        
        self.setWindowTitle(self._t("BlogNet — Red Descentralizada"))
        self.resize(1200, 800)
        self.is_dark_mode = False
        self.pagina_actual = 1
        self.articulos_por_pagina = 20
        
        self.articulo_actual = None
        self.idioma_lectura_actual = "original"
        self.idioma_edicion_actual = "original"
        self.tamano_fuente_lectura = 16
        self.filtro_categoria_actual = "Todas"
        self.filtro_idioma_actual = "Todos los idiomas"
        self.filtro_etiqueta_actual = ""
        self.editando_id = None
        self.coleccion_actual = None
        self.respondiendo_a = None
        self.versiones_traduccion = {}
        self.html_original_edicion = None
        self.titulo_original_edicion = None
        self.serie_original_edicion = None
        # Temporizador para medir el tiempo de lectura
        from PyQt6.QtCore import QTimer
        self.timer_lectura = QTimer(self)
        self.timer_lectura.setSingleShot(True)
        self.timer_lectura.timeout.connect(self._registrar_lectura_completada)
        self.articulo_en_lectura = None
        self._esperando_origen_borrado = False
        self.indice_coleccion = 0
        # Timer para restaurar el título de "Leyendo" después de una descarga masiva
        from PyQt6.QtCore import QTimer
        self.timer_respaldo = QTimer(self)
        self.timer_respaldo.setSingleShot(True)
        self.timer_respaldo.timeout.connect(self._restaurar_titulo_lectura)

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        # --- NUEVO: Selector de Idioma de la interfaz ---
        self.combo_idioma_ui = QComboBox()
        self.combo_idioma_ui.setCursor(Qt.CursorShape.PointingHandCursor)
        for cod, nom in MAPEO_IDIOMAS.items():
            self.combo_idioma_ui.addItem(nom, cod)
        
        # Seleccionar el idioma actual guardado
        idx = self.combo_idioma_ui.findData(self.idioma_actual)
        if idx >= 0: self.combo_idioma_ui.setCurrentIndex(idx)
        
        self.combo_idioma_ui.currentIndexChanged.connect(self._cambiar_idioma_ui)
        # ------------------------------------------------

        self.btn_tema = QPushButton(self._t("Cambiar Tema"))
        self.btn_tema.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_tema.setObjectName("btnTema")
        self.btn_tema.clicked.connect(self.toggle_dark_mode)
        
        corner_widget = QWidget()
        corner_layout = QHBoxLayout(corner_widget)
        corner_layout.setContentsMargins(5, 0, 5, 0)
        corner_layout.addWidget(self.combo_idioma_ui) # <-- Agregamos el combo aquí
        corner_layout.addWidget(self.btn_tema)
        self.tabs.setCornerWidget(corner_widget, Qt.Corner.TopRightCorner)
        self.tab_descubrir = QWidget()
        self.tab_leyendo = QWidget()
        self.tab_redactar = QWidget()
        self.tab_mi_espacio = QWidget()
        self.tab_autores = QWidget()
        self.tab_avisos = QWidget()

        self.tabs.addTab(self.tab_descubrir, self._t("Descubrir"))
        self.tabs.addTab(self.tab_leyendo, self._t("Leyendo"))
        self.tabs.addTab(self.tab_redactar, self._t("Redactar"))
        self.tabs.addTab(self.tab_mi_espacio, self._t("Mi espacio"))
        self.tabs.addTab(self.tab_autores, self._t("Autores"))
        self.tabs.addTab(self.tab_avisos, self._t("Avisos"))

        self._construir_tab_descubrir()
        self._construir_tab_leyendo()
        self._construir_tab_redactar()
        self._construir_tab_mi_espacio()
        self._construir_tab_autores()
        self._construir_tab_avisos()
        
        self._cargar_datos_en_ui()
        
        if self.network:
            self.network.nuevo_articulo_recibido.connect(self.recibir_nuevo_articulo)
            self.network.articulo_completo_recibido.connect(self.mostrar_articulo_completo)
            self.network.like_recibido.connect(self.actualizar_like_en_vivo)
            self.network.articulo_borrado.connect(self._limpiar_articulo_borrado)
            self.network.lectura_recibida.connect(self.actualizar_lectura_en_vivo)
            self.network.respaldo_recibido.connect(self._guardar_respaldo_silencioso)

        self._conectar_botones()
        self.tabs.currentChanged.connect(self._al_cambiar_pestana)
        self._aplicar_estilo()

    def _conectar_botones(self):
        self.btn_guardar.clicked.connect(self._guardar_articulo_actual)
        self.btn_borrar_guardado.clicked.connect(self._borrar_articulo_guardado)
        self.btn_exportar_epub.clicked.connect(self._exportar_epub)
        self.btn_ver_autor.clicked.connect(self._ver_perfil_actual)
        self.btn_editar.clicked.connect(lambda: self._editar_mi_articulo(self.articulo_actual["id"]) if self.articulo_actual else None)
        self.btn_borrar.clicked.connect(lambda: self._borrar_mi_articulo(self.articulo_actual["id"]) if self.articulo_actual else None)
        self.btn_seguir.clicked.connect(self._seguir_autor_actual)
        self.btn_respaldar.clicked.connect(self._seguir_y_respaldar_actual)
        
        # Lógica para el texto con el cursor
        self.texto_lectura.mousePressEvent = self._texto_mouse_press
        self.lbl_heart.mousePressEvent = self._dar_me_gusta
        self.lbl_count.mousePressEvent = self._dar_me_gusta

    def _al_cambiar_pestana(self, index):
        # Si el usuario entra a la pestaña de Avisos (índice 5), quitamos el (¡Nuevo!)
        if index == 5:
            self.tabs.setTabText(5, self._t("Avisos"))
        if index == 2:  # Redactar
            self._poblar_series_existentes()

    def _t(self, texto):
        d = TRADUCCIONES.get(self.idioma_actual, {})
        if texto in d:
            return d[texto]
        if self.idioma_actual != "en":
            d_en = TRADUCCIONES.get("en", {})
            if texto in d_en:
                return d_en[texto]
        return texto

    def _serie_traducida(self, art):
        sn_orig = str(art.get("serie_nombre", "")).strip()
        if not sn_orig: return ""
        idioma_orig = art.get("idioma", "Español")
        idioma_ui_nombre = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
        versiones = art.get("versiones", {})
        if idioma_ui_nombre == idioma_orig:
            return sn_orig
        if self.idioma_actual in versiones:
            v = str(versiones[self.idioma_actual].get("serie_nombre", "")).strip()
            if v: return v
        if "en" in versiones:
            v = str(versiones["en"].get("serie_nombre", "")).strip()
            if v: return v
        return sn_orig

    def _serie_nombre_para_idioma(self, serie_orig, arts):
        idioma_ui_nombre = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
        for art in arts:
            if art.get("idioma", "Español") == idioma_ui_nombre:
                sn = str(art.get("serie_nombre", "")).strip()
                if sn: return sn
            versiones = art.get("versiones", {})
            if self.idioma_actual in versiones:
                sn = str(versiones[self.idioma_actual].get("serie_nombre", "")).strip()
                if sn: return sn
            if "en" in versiones:
                sn = str(versiones["en"].get("serie_nombre", "")).strip()
                if sn: return sn
        return serie_orig

    def _coleccion_titulo_para_idioma(self, col):
        titulo_orig = col.get("titulo", "")
        idioma_orig = col.get("idioma", "Español")
        idioma_ui_nombre = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
        versiones = col.get("versiones", {})
        if idioma_ui_nombre == idioma_orig or not versiones:
            return titulo_orig
        if self.idioma_actual in versiones:
            t = str(versiones[self.idioma_actual].get("titulo", "")).strip()
            if t: return t
        if "en" in versiones:
            t = str(versiones["en"].get("titulo", "")).strip()
            if t: return t
        return titulo_orig

    def _coleccion_desc_para_idioma(self, col):
        desc_orig = col.get("descripcion", "")
        idioma_orig = col.get("idioma", "Español")
        idioma_ui_nombre = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
        versiones = col.get("versiones", {})
        if idioma_ui_nombre == idioma_orig or not versiones:
            return desc_orig
        if self.idioma_actual in versiones:
            d = str(versiones[self.idioma_actual].get("descripcion", "")).strip()
            if d: return d
        if "en" in versiones:
            d = str(versiones["en"].get("descripcion", "")).strip()
            if d: return d
        return desc_orig

    def _abrir_serie_en_perfil(self, autor_id, serie_nombre):
        if not autor_id or not serie_nombre: return
        self.tabs.setCurrentWidget(self.tab_autores)
        self._abrir_perfil_autor(autor_id, highlight_series=serie_nombre)

    def _extraer_menciones(self, texto):
        """Devuelve IDs de autores mencionados con @nombre.
        Soporta nombres con espacios (@héctor rodríguez) y puntuación final (@héctor. / @héctor,).
        Usa match contra los nombres conocidos en perfiles_autores, prefiriendo el más largo.
        """
        autores = self.datos_db.get("perfiles_autores", {})
        autores_list = []
        for autor_id, perfil in autores.items():
            nombre = str(perfil.get("nombre", "")).strip()
            if nombre:
                autores_list.append((nombre, autor_id))
        autores_list.sort(key=lambda x: len(x[0]), reverse=True)
        
        resultado = set()
        texto_lower = texto.lower()
        idx = 0
        while True:
            at_pos = texto_lower.find('@', idx)
            if at_pos == -1:
                break
            for nombre, autor_id in autores_list:
                nombre_lower = nombre.lower()
                end = at_pos + 1 + len(nombre_lower)
                if texto_lower[at_pos + 1:end] == nombre_lower:
                    # Verificar que lo que sigue no forma parte de la palabra
                    if end >= len(texto) or not (texto[end].isalnum() or texto[end] == '_'):
                        resultado.add(autor_id)
                        break
            idx = at_pos + 1
        return list(resultado)

    def _aplicar_estilo(self):
        # Actualizar el tamaño de fuente del editor de redacción
        self._forzar_tamano_redactar()
        if self.is_dark_mode:
            self.setStyleSheet(f"""
                QMainWindow, QWidget {{ background-color: #121212; color: #e0e0e0; }}
                QTabWidget::pane {{ border: none; background: #121212; }}
                QTabBar::tab {{ background: #1e1e1e; color: #aaa; padding: 10px 20px; margin-right: 2px; border-radius: 6px 6px 0 0; }}
                QTabBar::tab:selected {{ background: #121212; color: #ffffff; font-weight: bold; border-top: 2px solid #0078d7; }}
                QPushButton#btnTema {{ background: #1e1e1e; color: #aaa; border-radius: 6px 6px 0 0; border: none; padding: 10px 15px; font-size: 12px; }}
                QPushButton#btnTema:hover {{ background: #2d2d2d; color: #fff; }}
                QScrollArea {{ border: none; background-color: transparent; }}
                QScrollArea > QWidget > QWidget {{ background-color: transparent; }}
                QLabel {{ background-color: transparent; }}
                QScrollBar:vertical {{ border: none; background: #121212; width: 12px; margin: 0px; }}
                QScrollBar::handle:vertical {{ background: #444; border-radius: 6px; min-height: 20px; }}
                QFrame#articleCard {{ background-color: #1e1e1e; border: none; border-radius: 10px; }}
                QFrame#articleCard:hover {{ background-color: #252525; }}
                QLabel#lblAutorFecha {{ color: #c0c0c0; font-size: 12px; }}
                QLabel#lblTituloCard {{ color: #ffffff; }}
                QLabel#lblSnippet {{ color: #bbb; font-style: italic; font-size: 14px; }}
                QLabel#lblMetricas {{ color: #b0b0b0; font-size: 11px; margin-top: 5px; }}
                QLabel#lblSerieCard {{ color: #a8a8a8; font-size: 12px; font-weight: normal; }}
                QLabel#lblContadorPalabras {{ color: #ffffff; font-style: italic; font-size: 12px; padding: 4px; }}
                QLabel#lblTituloLectura {{ font-size: 22px; font-weight: bold; color: #ffffff; margin-bottom: 5px; }}
                QLabel#lblRespaldos {{ color: #4caf50; font-weight: bold; font-size: 11px; border: 1px solid #4caf50; border-radius: 4px; padding: 2px 6px; }}
                QTextEdit {{ background: #1e1e1e; color: #e0e0e0; border: 1px solid #444; border-radius: 8px; }}
                QLineEdit, QComboBox {{ background: #1e1e1e; color: white; border: 1px solid #555; padding: 5px; border-radius: 4px; }}
                QListWidget {{ background: #1e1e1e; color: white; border: none; border-radius: 8px; padding: 5px; }}
                QPushButton {{ background: #333; color: white; border: none; border-radius: 4px; padding: 4px 8px; }}
                QPushButton:hover {{ background: #444; }}
                QToolBar {{ border: none; background: transparent; spacing: 2px; }}
                QToolButton {{ padding: 4px; border-radius: 4px; }}
                QToolButton:hover {{ background: #333; }}
                QTableWidget {{ background: #1e1e1e; color: white; border: none; }}
                QProgressBar {{ border: 1px solid #ffffff; border-radius: 4px; background-color: #1e1e1e; text-align: center; }}
                QProgressBar::chunk {{ background-color: #0078d7; border-radius: 3px; }}
                QHeaderView::section {{ background: #333; color: white; border: 1px solid #444; }}
            """)
            self.btn_tema.setText(self._t("Modo Claro"))
        else:
            self.setStyleSheet(f"""
                QMainWindow, QWidget {{ background-color: #e4e6eb; color: #111; }}
                QTabWidget::pane {{ border: none; background: #e4e6eb; }}
                QTabBar::tab {{ background: #d1d5db; color: #444; padding: 10px 20px; margin-right: 2px; border-radius: 6px 6px 0 0; }}
                QTabBar::tab:selected {{ background: #e4e6eb; color: #005a9e; font-weight: bold; border-top: 2px solid #005a9e; }}
                QPushButton#btnTema {{ background: #d1d5db; color: #444; border-radius: 6px 6px 0 0; border: none; padding: 10px 15px; font-size: 12px; }}
                QPushButton#btnTema:hover {{ background: #c0c4cb; color: #111; }}
                QScrollArea {{ border: none; background-color: transparent; }}
                QScrollArea > QWidget > QWidget {{ background-color: transparent; }}
                QLabel {{ background-color: transparent; }}
                QScrollBar:vertical {{ border: none; background: #e4e6eb; width: 12px; margin: 0px; }}
                QScrollBar::handle:vertical {{ background: #b0b5bd; border-radius: 6px; min-height: 20px; }}
                QFrame#articleCard {{ background-color: #ffffff; border: none; border-radius: 10px; }}
                QFrame#articleCard:hover {{ background-color: #fdfdfd; }}
                QLabel#lblAutorFecha {{ color: #444444; font-size: 12px; }}
                QLabel#lblTituloCard {{ color: #000; }}
                QLabel#lblSnippet {{ color: #444; font-style: italic; font-size: 14px; }}
                QLabel#lblMetricas {{ color: #555555; font-size: 11px; margin-top: 5px; }}
                QLabel#lblSerieCard {{ color: #666666; font-size: 12px; font-weight: normal; }}
                QLabel#lblContadorPalabras {{ color: #000000; font-style: italic; font-size: 12px; padding: 4px; }}
                QLabel#lblTituloLectura {{ font-size: 22px; font-weight: bold; color: #000; margin-bottom: 5px; }}
                QLabel#lblRespaldos {{ color: #2e7d32; font-weight: bold; font-size: 11px; border: 1px solid #2e7d32; border-radius: 4px; padding: 2px 6px; }}
                QTextEdit {{ background: #ffffff; color: #111; border: none; border-radius: 8px; }}
                QLineEdit, QComboBox {{ background: #ffffff; color: black; border: 1px solid #ccc; padding: 5px; border-radius: 4px; }}
                QListWidget {{ background: #ffffff; color: black; border: none; border-radius: 8px; padding: 5px; }}
                QPushButton {{ background: #ffffff; color: black; border: 1px solid #ccc; border-radius: 4px; padding: 4px 8px; }}
                QPushButton:hover {{ background: #f0f0f0; }}
                QToolBar {{ border: none; background: transparent; spacing: 2px; }}
                QToolButton {{ padding: 4px; border-radius: 4px; }}
                QToolButton:hover {{ background: #d1d5db; }}
                QTableWidget {{ background: #ffffff; color: black; border: 1px solid #ccc; }}
                QHeaderView::section {{ background: #f0f0f0; color: black; border: 1px solid #ccc; }}
            """)
            self.btn_tema.setText(self._t("Modo Oscuro"))

        # --- SOLUCIÓN DEFINITIVA PARA LOS DESPLEGABLES (ComboBox) ---
        color_bg = "#1e1e1e" if self.is_dark_mode else "#ffffff"
        color_fg = "#ffffff" if self.is_dark_mode else "#000000"
        color_sel_bg = "#e0e0e0" if self.is_dark_mode else "#005a9e"
        color_sel_fg = "#000000" if self.is_dark_mode else "#ffffff"
        
        # CSS más limpio: sin background-color en el item base para no tapar el hover
        estilo_combo = f"""
            QComboBox QAbstractItemView {{
                background-color: {color_bg};
                color: {color_fg};
                border: 1px solid #555;
                outline: none;
            }}
            QComboBox QAbstractItemView::item {{
                padding: 5px;
                min-height: 20px;
            }}
            QComboBox QAbstractItemView::item:hover, 
            QComboBox QAbstractItemView::item:selected {{
                background-color: {color_sel_bg};
                color: {color_sel_fg};
            }}
        """
        
        # Importamos el delegado necesario
        from PyQt6.QtWidgets import QStyledItemDelegate
        
        for combo in self.findChildren(QComboBox):
            # 1. Forzamos un delegado limpio para que respete el CSS
            combo.setItemDelegate(QStyledItemDelegate(combo))
            
            # 2. Aplicamos el CSS solo a la vista desplegable
            combo.view().setStyleSheet(estilo_combo)
            
            # 3. Activamos el seguimiento del mouse (Vital para el hover en Linux)
            combo.view().setMouseTracking(True)

    def toggle_dark_mode(self):
        self.is_dark_mode = not self.is_dark_mode
        self._aplicar_estilo()
        self._actualizar_iconos_toolbar()
        self._renderizar_panel_derecho()

    def _construir_tab_descubrir(self):
        layout_principal = QVBoxLayout(self.tab_descubrir)
        layout_principal.setContentsMargins(20, 20, 20, 20)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(4)
        splitter.setChildrenCollapsible(False)

        # --- COLUMNA IZQUIERDA (2/3) ---
        col_izq = QWidget()
        layout_izq = QVBoxLayout(col_izq)
        layout_izq.setContentsMargins(0, 0, 10, 0)

        layout_filtros = QHBoxLayout()
        layout_filtros.addWidget(QLabel(self._t("Categoría:")))
        self.combo_categoria = QComboBox()
        self.combo_categoria.addItems([self._t("Todas")] + [self._t(t) for t in TEMATICAS])
        layout_filtros.addWidget(self.combo_categoria)

        layout_filtros.addWidget(QLabel(self._t("Buscar:")))
        self.entrada_etiqueta_ui = QLineEdit()
        self.entrada_etiqueta_ui.setFixedWidth(150)
        self.entrada_etiqueta_ui.returnPressed.connect(self._aplicar_filtros)
        layout_filtros.addWidget(self.entrada_etiqueta_ui)

        layout_filtros.addWidget(QLabel(self._t("Idioma:")))
        self.combo_idioma = QComboBox()
        self.combo_idioma.addItems([self._t("Todos los idiomas")] + [self._t(i) for i in IDIOMAS])
        layout_filtros.addWidget(self.combo_idioma)

        self.btn_buscar = QPushButton(self._t("Buscar"))
        self.btn_buscar.clicked.connect(self._aplicar_filtros)
        layout_filtros.addWidget(self.btn_buscar)

        self.btn_sorprendeme = QPushButton(self._t("¡Sorpréndeme!"))
        self.btn_sorprendeme.clicked.connect(self._sorprendeme)
        layout_filtros.addWidget(self.btn_sorprendeme)
        
        layout_filtros.addStretch()

        self.btn_actualizar_red = QPushButton()
        self.btn_actualizar_red.setIcon(qta.icon('fa5s.sync-alt', color='black' if not self.is_dark_mode else 'white'))
        self.btn_actualizar_red.setToolTip(self._t("Actualizar desde la red"))
        self.btn_actualizar_red.clicked.connect(self._actualizar_desde_red)
        layout_filtros.addWidget(self.btn_actualizar_red)
        layout_izq.addLayout(layout_filtros)

        self.scroll_descubrir = QScrollArea()
        self.scroll_descubrir.setWidgetResizable(True)
        self.widget_tarjetas = QWidget()
        self.layout_tarjetas = QVBoxLayout(self.widget_tarjetas)
        self.layout_tarjetas.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.layout_tarjetas.setSpacing(15) 
        self.scroll_descubrir.setWidget(self.widget_tarjetas)
        layout_izq.addWidget(self.scroll_descubrir)

        layout_pag = QHBoxLayout()
        self.btn_pag_ant = QPushButton(self._t("◀ Anterior"))
        self.btn_pag_ant.clicked.connect(self._pagina_anterior)
        layout_pag.addWidget(self.btn_pag_ant)
        self.lbl_paginacion = QLabel(self._t("Página 1 de 1"))
        self.lbl_paginacion.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_paginacion.setStyleSheet("font-weight: bold;")
        layout_pag.addWidget(self.lbl_paginacion, stretch=1)
        self.btn_pag_sig = QPushButton(self._t("Siguiente ▶"))
        self.btn_pag_sig.clicked.connect(self._pagina_siguiente)
        layout_pag.addWidget(self.btn_pag_sig)
        layout_izq.addLayout(layout_pag)

        splitter.addWidget(col_izq)

        # --- COLUMNA DERECHA (1/3) DINÁMICA ---
        col_der = QWidget()
        self.layout_der = QVBoxLayout(col_der)
        self.layout_der.setContentsMargins(10, 0, 0, 0)
        
        # Botón de configuración (engranaje)
        btn_config_layout = QHBoxLayout()
        btn_config_layout.addStretch()
        self.btn_config_widgets = QToolButton()
        self.btn_config_widgets.setIcon(qta.icon('fa5s.cog', color='black' if not self.is_dark_mode else 'white'))
        self.btn_config_widgets.setToolTip(self._t("Configurar panel lateral"))
        self.btn_config_widgets.setFixedSize(30, 30)
        self.btn_config_widgets.clicked.connect(self._abrir_configuracion_widgets)
        btn_config_layout.addWidget(self.btn_config_widgets)
        self.layout_der.addLayout(btn_config_layout)
        
        # Contenedor donde se inyectarán los widgets
        self.widgets_container = QWidget()
        self.widgets_layout = QVBoxLayout(self.widgets_container)
        self.widgets_layout.setContentsMargins(0, 0, 0, 0)
        self.widgets_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.layout_der.addWidget(self.widgets_container, stretch=1)
        
        splitter.addWidget(col_der)
        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([800, 380])
        layout_principal.addWidget(splitter)
        
        # Renderizar los widgets guardados
        self._renderizar_panel_derecho()

    def _abrir_configuracion_widgets(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self._t("Configurar Panel Lateral"))
        dialog.setFixedSize(300, 350)
        layout = QVBoxLayout(dialog)
        
        layout.addWidget(QLabel(self._t("Selecciona hasta 3 secciones para mostrar:")))
        
        # Widgets disponibles
        opciones = [
            ("articulos", self._t("⭐ Artículos más valorados")),
            ("temas", self._t("🔥 Temas populares")),
            ("autores", self._t("👤 Autores destacados")),
            ("colecciones", self._t("📚 Colecciones destacadas")),
            ("conversaciones", self._t("💬 Conversaciones"))
        ]
        
        checkboxes = {}
        activos = self.datos_db["config"].get("widgets_panel", ["articulos", "temas", "conversaciones"])
        
        for clave, texto in opciones:
            cb = QCheckBox(texto)
            cb.setChecked(clave in activos)
            checkboxes[clave] = cb
            layout.addWidget(cb)
            
        lbl_error = QLabel("")
        lbl_error.setStyleSheet("color: red;")
        layout.addWidget(lbl_error)
        
        def guardar():
            seleccionados = [clave for clave, cb in checkboxes.items() if cb.isChecked()]
            if len(seleccionados) > 3:
                lbl_error.setText(self._t("Máximo 3 secciones permitidas."))
                return
            if not seleccionados:
                lbl_error.setText(self._t("Selecciona al menos una."))
                return
                
            # Guardar en BD
            self.datos_db["config"]["widgets_panel"] = seleccionados
            if self.db:
                self.db.guardar_kv("widgets_panel", seleccionados)
                
            self._renderizar_panel_derecho()
            dialog.accept()
            
        btn_guardar = QPushButton(self._t("Guardar"))
        btn_guardar.clicked.connect(guardar)
        layout.addWidget(btn_guardar)
        dialog.exec()

    def _renderizar_panel_derecho(self):
        # Limpieza profunda: eliminar widgets y layouts
        while self.widgets_layout.count():
            item = self.widgets_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                # Eliminar layouts hijos recursivamente
                while item.layout().count():
                    child = item.layout().takeAt(0)
                    if child.widget():
                        child.widget().deleteLater()
                    elif child.layout():
                        while child.layout().count():
                            sub = child.layout().takeAt(0)
                            if sub.widget(): sub.widget().deleteLater()
        
        activos = self.datos_db["config"].get("widgets_panel", ["articulos", "temas", "conversaciones"])
        panel_color = '#e0e0e0' if self.is_dark_mode else '#333333'
        
        # Orden de visualización
        if "articulos" in activos:
            layout_art = QHBoxLayout()
            icon_art = QLabel()
            icon_art.setPixmap(qta.icon('fa5s.star', color=panel_color).pixmap(16, 16))
            layout_art.addWidget(icon_art)
            lbl_art = QLabel(self._t("Artículos más valorados"))
            lbl_art.setStyleSheet("font-weight: bold;")
            layout_art.addWidget(lbl_art)
            layout_art.addStretch()
            self.widgets_layout.addLayout(layout_art)
            
            self.lista_top_articulos = QListWidget()
            self.lista_top_articulos.itemDoubleClicked.connect(self._abrir_desde_top)
            self.widgets_layout.addWidget(self.lista_top_articulos, stretch=1)
            self._actualizar_top_articulos()
            
        if "temas" in activos:
            layout_tem = QHBoxLayout()
            icon_tem = QLabel()
            icon_tem.setPixmap(qta.icon('fa5s.fire', color=panel_color).pixmap(16, 16))
            layout_tem.addWidget(icon_tem)
            lbl_tem = QLabel(self._t("Temas populares"))
            lbl_tem.setStyleSheet("font-weight: bold;")
            layout_tem.addWidget(lbl_tem)
            layout_tem.addStretch()
            self.widgets_layout.addLayout(layout_tem)
            
            self.combo_tiempo_temas = QComboBox()
            self.combo_tiempo_temas.addItems([self._t("Hoy"), self._t("Esta semana"), self._t("Este mes")])
            self.combo_tiempo_temas.setCurrentIndex(1)
            self.combo_tiempo_temas.currentTextChanged.connect(self._actualizar_temas_populares)
            self.widgets_layout.addWidget(self.combo_tiempo_temas)
            self.lista_temas = QListWidget()
            self.lista_temas.itemDoubleClicked.connect(self._filtrar_por_tema)
            self.widgets_layout.addWidget(self.lista_temas, stretch=1)
            self._actualizar_temas_populares()
            
        if "autores" in activos:
            layout_aut = QHBoxLayout()
            icon_aut = QLabel()
            icon_aut.setPixmap(qta.icon('fa5s.user', color=panel_color).pixmap(16, 16))
            layout_aut.addWidget(icon_aut)
            lbl_aut = QLabel(self._t("Autores destacados"))
            lbl_aut.setStyleSheet("font-weight: bold;")
            layout_aut.addWidget(lbl_aut)
            layout_aut.addStretch()
            self.widgets_layout.addLayout(layout_aut)
            
            self.combo_filtro_autores = QComboBox()
            self.combo_filtro_autores.addItems([self._t("Reputación global"), self._t("En ascenso")])
            self.combo_filtro_autores.currentTextChanged.connect(self._actualizar_top_autores)
            self.widgets_layout.addWidget(self.combo_filtro_autores)
            self.lista_top_autores = QListWidget()
            self.lista_top_autores.itemDoubleClicked.connect(self._abrir_autor_desde_top)
            self.widgets_layout.addWidget(self.lista_top_autores, stretch=1)
            self._actualizar_top_autores()
            
        if "colecciones" in activos:
            layout_col = QHBoxLayout()
            icon_col = QLabel()
            icon_col.setPixmap(qta.icon('fa5s.book', color=panel_color).pixmap(16, 16))
            layout_col.addWidget(icon_col)
            lbl_col = QLabel(self._t("Colecciones destacadas"))
            lbl_col.setStyleSheet("font-weight: bold;")
            layout_col.addWidget(lbl_col)
            layout_col.addStretch()
            self.widgets_layout.addLayout(layout_col)
            
            self.lista_colecciones_destacadas = QListWidget()
            self.lista_colecciones_destacadas.itemDoubleClicked.connect(lambda item: self._abrir_coleccion(item.data(Qt.ItemDataRole.UserRole)))
            self.widgets_layout.addWidget(self.lista_colecciones_destacadas, stretch=1)
            self._actualizar_colecciones_destacadas()
            
        if "conversaciones" in activos:
            layout_con = QHBoxLayout()
            icon_con = QLabel()
            icon_con.setPixmap(qta.icon('fa5s.comments', color=panel_color).pixmap(16, 16))
            layout_con.addWidget(icon_con)
            lbl_con = QLabel(self._t("Conversaciones"))
            lbl_con.setStyleSheet("font-weight: bold;")
            layout_con.addWidget(lbl_con)
            layout_con.addStretch()
            self.widgets_layout.addLayout(layout_con)
            
            self.lista_conversaciones = QListWidget()
            self.lista_conversaciones.itemDoubleClicked.connect(self._abrir_conversacion_desde_panel)
            self.widgets_layout.addWidget(self.lista_conversaciones, stretch=1)
            self._actualizar_conversaciones()

    def _actualizar_temas_populares(self):
        if not hasattr(self, 'lista_temas'): return
        self.lista_temas.clear()
        from collections import Counter
        
        filtro_idx = self.combo_tiempo_temas.currentIndex()
        ahora = time.time()
        if filtro_idx == 0: limite = ahora - 86400
        elif filtro_idx == 1: limite = ahora - (86400 * 7)
        else: limite = ahora - (86400 * 30)
        
        conteo = Counter()
        for art in self.datos_db["articulos_descubiertos"]:
            try:
                ts = int(art["id"].split("-")[-1])
                if ts >= limite:
                    for et in art.get("etiquetas", []):
                        conteo[et.lower()] += 1
                    cat = art.get("tematica")
                    if cat: conteo[cat.lower()] += 1
            except: pass
            
        for tema, cant in conteo.most_common(10):
            # Las categorías se traducen; las etiquetas son del usuario y se muestran tal cual
            tema_visible = self._t(tema) if tema in TEMATICAS else tema
            item = QListWidgetItem(f"#{tema_visible} ({cant})")
            item.setData(Qt.ItemDataRole.UserRole, tema)
            # Determinar si es una categoría o una etiqueta
            if tema in TEMATICAS:
                item.setData(Qt.ItemDataRole.UserRole + 1, "categoria")
            else:
                item.setData(Qt.ItemDataRole.UserRole + 1, "etiqueta")
            self.lista_temas.addItem(item)

    def _filtrar_por_tema(self, item):
        if not item:
            return
        tema = item.data(Qt.ItemDataRole.UserRole)
        
        # Poner el tema en el campo de búsqueda global
        self.entrada_etiqueta_ui.setText(tema)
        # Limpiar el filtro de categoría para no restringir
        self.combo_categoria.setCurrentIndex(0) # "Todas"
        
        # Aplicar el filtro
        self._aplicar_filtros()
        self.tabs.setCurrentWidget(self.tab_descubrir)
            
    def _actualizar_conversaciones(self):
        if not hasattr(self, 'lista_conversaciones'): return
        self.lista_conversaciones.clear()
        
        # Construir un mapa de respuestas: {id_padre: [id_hijo1, id_hijo2, ...]}
        respuestas_por_padre = {}
        for art in self.datos_db["articulos_descubiertos"]:
            padre = art.get("respuesta_a")
            if padre:
                if padre not in respuestas_por_padre:
                    respuestas_por_padre[padre] = []
                respuestas_por_padre[padre].append(art["id"])
        
        # Buscar todas las raíces (artículos sin respuesta_a que tengan al menos una respuesta)
        lapidas = self.network.lapidas_locales if self.network else set()
        for art in self.datos_db["articulos_descubiertos"]:
            if art["id"] in lapidas:
                continue  # La raíz fue borrada, no la mostramos como conversación
            if not art.get("respuesta_a") and art["id"] in respuestas_por_padre:
                # Recolectar todos los IDs de la conversación en orden (raíz -> respuestas -> respuestas de respuestas)
                ids_conversacion = []
                def recolectar(aid):
                    ids_conversacion.append(aid)
                    for hijo in respuestas_por_padre.get(aid, []):
                        recolectar(hijo)
                recolectar(art["id"])
                
                num_respuestas = len(ids_conversacion) - 1
                if num_respuestas > 0:
                    item = QListWidgetItem(f'💬 {self._t("A partir de:")} "{art.get("titulo", self._t("Sin título"))}" ({num_respuestas} {self._t("respuestas")})')
                    item.setData(Qt.ItemDataRole.UserRole, ids_conversacion)
                    self.lista_conversaciones.addItem(item)

    def _abrir_conversacion_desde_panel(self, item):
        ids_conversacion = item.data(Qt.ItemDataRole.UserRole)
        if not ids_conversacion: return
        
        # Buscar los objetos de los artículos en el orden recolectado
        articulos_conv = []
        for aid in ids_conversacion:
            art = next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == aid), None)
            if art:
                articulos_conv.append(art)
                
        if not articulos_conv: return
        
        # Crear una "pseudo-colección" para aprovechar la navegación encadenada (Anterior/Siguiente)
        self.coleccion_actual = {
            "id": f"conv-{ids_conversacion[0]}",
            "titulo": f'{self._t("Conversación:")} {articulos_conv[0].get("titulo", "")}',
            "articulos": ids_conversacion,
            "es_conversacion": True
        }
        self.indice_coleccion = 0
        self.tabs.setCurrentWidget(self.tab_leyendo)
        self._nav_ir_a_articulo()

    def _actualizar_colecciones_destacadas(self):
        if not hasattr(self, 'lista_colecciones_destacadas'): return
        self.lista_colecciones_destacadas.clear()
        cols = list(self.datos_db.get("mis_colecciones", {}).values()) + list(self.datos_db.get("colecciones_descubiertas", {}).values())
        cols.sort(key=lambda x: len(x.get("articulos", [])), reverse=True)
        for c in cols[:10]:
            n_arts = len(c.get('articulos', [])) or c.get('num_articulos', 0)
            item = QListWidgetItem(f"📚 {self._coleccion_titulo_para_idioma(c)} ({n_arts})")
            item.setData(Qt.ItemDataRole.UserRole, c["id"])
            self.lista_colecciones_destacadas.addItem(item)

    def _aplicar_filtros(self):
        cat_sel = self.combo_categoria.currentText()
        self.filtro_categoria_actual = "Todas"
        if cat_sel != self._t("Todas") and cat_sel != "Todas":
            for t in TEMATICAS:
                if self._t(t) == cat_sel:
                    self.filtro_categoria_actual = t
                    break

        idioma_sel = self.combo_idioma.currentText()
        self.filtro_idioma_actual = "Todos los idiomas"
        if idioma_sel != self._t("Todos los idiomas") and idioma_sel != "Todos los idiomas":
            for i in IDIOMAS:
                if self._t(i) == idioma_sel:
                    self.filtro_idioma_actual = i
                    break

        self.filtro_etiqueta_actual = self.entrada_etiqueta_ui.text().strip().lower()
        self.pagina_actual = 1
        self.actualizar_paginacion()

    def _sorprendeme(self):
        import random
        if not self.datos_db["articulos_descubiertos"]:
            QMessageBox.information(self, self._t("Sin artículos"), self._t("No hay artículos en la red."))
            return
            
        # Artículos que no son míos
        articulos_ajenos = [a for a in self.datos_db["articulos_descubiertos"] if a.get("autor") != self.network.local_id]
        if not articulos_ajenos:
            QMessageBox.information(self, self._t("Sin sorpresas"), self._t("No hay artículos de otros autores."))
            return
            
        # Contar cuántos artículos he leído/guardado por categoría
        categorias_leidas = {cat: 0 for cat in TEMATICAS}
        for art in list(self.datos_db["mis_articulos"].values()) + list(self.datos_db["articulos_guardados"].values()):
            cat = art.get("tematica")
            if cat in categorias_leidas:
                categorias_leidas[cat] += 1
                
        # 1. Buscar categorías que no he leído NUNCA
        cats_no_leidas = [c for c, count in categorias_leidas.items() if count == 0]
        if cats_no_leidas:
            elegidos = [a for a in articulos_ajenos if a.get("tematica") in cats_no_leidas]
            if elegidos:
                self.abrir_articulo(random.choice(elegidos))
                return
                
        # 2. Si ya leí de todas, buscar las categorías MENOS leídas
        min_val = min(categorias_leidas.values())
        cats_menos_leidas = [c for c, count in categorias_leidas.items() if count == min_val]
        elegidos = [a for a in articulos_ajenos if a.get("tematica") in cats_menos_leidas]
        
        if elegidos:
            self.abrir_articulo(random.choice(elegidos))
        else:
            # 3. Si no hay en las menos leídas, elegir cualquiera
            self.abrir_articulo(random.choice(articulos_ajenos))

    def _actualizar_desde_red(self):
        if self.network:
            self.network.sincronizar_red()
            QMessageBox.information(self, self._t("Actualizando"), self._t("Buscando los últimos artículos en la red...\nEsto puede tardar unos segundos."))

    def _construir_tab_leyendo(self):
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)

        panel_izq = QWidget()
        layout_izq = QVBoxLayout(panel_izq)
        layout_izq.setContentsMargins(10, 10, 10, 10)
        layout_izq.addWidget(QLabel(self._t("Almacenamiento")))
        self.barra_espacio = QProgressBar()
        self.barra_espacio.setRange(0, 100)
        self.barra_espacio.setTextVisible(False)
        layout_izq.addWidget(self.barra_espacio)
        self.btn_cambiar_limite = QPushButton(self._t("Cambiar límite"))
        self.btn_cambiar_limite.clicked.connect(self._cambiar_limite)
        layout_izq.addWidget(self.btn_cambiar_limite)
        self.lbl_espacio = QLabel("0 MB / 100 MB")
        self.lbl_espacio.setStyleSheet("font-size: 11px; color: gray;")
        layout_izq.addWidget(self.lbl_espacio)
        
        layout_izq.addWidget(QLabel(self._t("Autores seguidos")))
        self.lista_autores_ui = QListWidget()
        self.lista_autores_ui.itemDoubleClicked.connect(self._abrir_autor_desde_lista)
        layout_izq.addWidget(self.lista_autores_ui, stretch=1)
        
        layout_izq.addWidget(QLabel(self._t("Artículos guardados")))
        self.lista_guardados_ui = QListWidget()
        layout_izq.addWidget(self.lista_guardados_ui, stretch=1)

        btn_guardados_layout = QHBoxLayout()
        self.btn_borrar_guardado = QPushButton(self._t("Borrar"))
        self.btn_exportar_epub = QPushButton(self._t("Guardar EPUB"))
        btn_guardados_layout.addWidget(self.btn_borrar_guardado)
        btn_guardados_layout.addWidget(self.btn_exportar_epub)
        layout_izq.addLayout(btn_guardados_layout)

        layout_izq.addWidget(QLabel(self._t("Recientes de seguidos")))
        self.lista_recientes_ui = QListWidget()
        layout_izq.addWidget(self.lista_recientes_ui, stretch=1)
        
        self.lista_guardados_ui.itemDoubleClicked.connect(self._abrir_articulo_desde_lista)
        self.lista_recientes_ui.itemDoubleClicked.connect(self._abrir_articulo_desde_lista)
        self.lista_autores_ui.itemDoubleClicked.connect(self._abrir_autor_desde_lista)
        
        panel_der = QWidget()
        layout_der = QVBoxLayout(panel_der)
        layout_der.setContentsMargins(10, 5, 10, 5) 
        
        self.lbl_titulo_lectura = QLabel(self._t("Doble clic para leer"))
        self.lbl_titulo_lectura.setObjectName("lblTituloLectura")
        self.lbl_titulo_lectura.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_titulo_lectura.setWordWrap(True)
        self.lbl_titulo_lectura.setMaximumHeight(150)
        layout_der.addWidget(self.lbl_titulo_lectura)
        
        self.lbl_respaldos = QLabel()
        self.lbl_respaldos.setObjectName("lblRespaldos")
        self.lbl_respaldos.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_respaldos.hide()
        layout_der.addWidget(self.lbl_respaldos, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.texto_lectura = QTextEdit()
        self.texto_lectura.setReadOnly(True)
        self.texto_lectura.setMouseTracking(True)
        self.texto_lectura.mouseMoveEvent = self._texto_mouse_move
        layout_der.addWidget(self.texto_lectura)

        self.frame_botones_lectura = QHBoxLayout()
        self.frame_botones_lectura.setContentsMargins(0, 5, 0, 0) 
        
        self.btn_guardar = QPushButton(self._t("Guardar"))
        self.btn_editar = QPushButton(self._t("Editar"))
        self.btn_borrar = QPushButton(self._t("Borrar"))
        self.btn_seguir = QPushButton(self._t("Seguir autor"))
        self.btn_respaldar = QPushButton(self._t("Seguir y Respaldar"))
        self.btn_ver_autor = QPushButton(self._t("Ver autor"))
        self.btn_responder = QPushButton(self._t("↩️ Responder"))
        self.btn_responder.clicked.connect(self._preparar_respuesta)
        self.btn_quitar_etiqueta = QPushButton(self._t("Quitarme la etiqueta"))
        self.btn_quitar_etiqueta.setStyleSheet("background-color: #d9534f; color: white; font-weight: bold;")
        self.btn_quitar_etiqueta.clicked.connect(self._quitar_etiqueta_actual)
        self.btn_zoom_in = QPushButton("A+")
        self.btn_zoom_in.setFixedWidth(35)
        self.btn_zoom_in.clicked.connect(self._aumentar_fuente)
        self.btn_zoom_out = QPushButton("A-")
        self.btn_zoom_out.setFixedWidth(35)
        self.btn_zoom_out.clicked.connect(self._disminuir_fuente)
        
        self.lbl_heart = QLabel("★")
        self.lbl_heart.setStyleSheet("color: #D4AF37; font-size: 18px;")
        self.lbl_heart.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_count = QLabel("(0)")
        self.lbl_count.setStyleSheet("font-weight: bold; font-size: 13px;")
        self.lbl_count.setCursor(Qt.CursorShape.PointingHandCursor)

        self.frame_botones_lectura.addStretch()
        self.frame_botones_lectura.addWidget(self.btn_guardar)
        self.frame_botones_lectura.addWidget(self.btn_editar)
        self.frame_botones_lectura.addWidget(self.btn_borrar)
        self.frame_botones_lectura.addWidget(self.btn_seguir)
        self.frame_botones_lectura.addWidget(self.btn_respaldar)
        self.frame_botones_lectura.addWidget(self.btn_ver_autor)
        self.frame_botones_lectura.addWidget(self.btn_responder)
        self.frame_botones_lectura.addWidget(self.btn_quitar_etiqueta)
        self.frame_botones_lectura.addSpacing(10)
        self.frame_botones_lectura.addWidget(self.lbl_heart)
        self.frame_botones_lectura.addWidget(self.lbl_count)
        self.frame_botones_lectura.addSpacing(10)
        self.frame_botones_lectura.addWidget(self.btn_zoom_out)
        self.frame_botones_lectura.addWidget(self.btn_zoom_in)
        
        # NUEVO: Botón de traducciones
        self.btn_traducciones = QPushButton(self._t("Traducciones"))
        self.btn_traducciones.setStyleSheet("background-color: #005a9e; color: white; font-weight: bold;")
        self.menu_traducciones = QMenu(self)
        self.btn_traducciones.setMenu(self.menu_traducciones)
        self.btn_traducciones.hide()
        self.frame_botones_lectura.addWidget(self.btn_traducciones)
        
        self.frame_botones_lectura.addStretch()

        layout_der.addLayout(self.frame_botones_lectura)

        self.btn_guardar.hide()
        self.btn_editar.hide()
        self.btn_borrar.hide()
        self.btn_seguir.hide()
        self.btn_respaldar.hide()
        self.btn_ver_autor.hide()
        self.btn_responder.hide()
        self.lbl_heart.hide()
        self.lbl_count.hide()
        self.btn_zoom_in.hide()
        self.btn_zoom_out.hide()
        self.btn_quitar_etiqueta.hide()

        splitter.addWidget(panel_izq)
        splitter.addWidget(panel_der)
        splitter.setSizes([250, 950])

        layout_principal = QVBoxLayout(self.tab_leyendo)
        layout_principal.setContentsMargins(0, 0, 0, 0)
        layout_principal.addWidget(splitter)

    def _aumentar_fuente(self):
        self.tamano_fuente_lectura += 1
        self._aplicar_estilo()
        if self.articulo_actual:
            self.mostrar_articulo_completo(self.articulo_actual)

    def _forzar_tamano_redactar(self):
        if not hasattr(self, 'texto_redactar'): return
        
        self.texto_redactar.setViewportMargins(100, 10, 100, 10)
        
        doc_font = QFont("Lora", self.tamano_fuente_lectura)
        self.texto_redactar.document().setDefaultFont(doc_font)
        
        # Forzamos el estilo de los encabezados y párrafos por CSS, sin tocar el HTML
        self.texto_redactar.document().setDefaultStyleSheet("""
            body, p, div { font-family: Lora; }
            h1 { font-size: 24pt; font-weight: bold; font-family: Lora; margin-top: 20px; margin-bottom: 10px; }
            h2 { font-size: 18pt; font-weight: bold; font-family: Lora; margin-top: 15px; margin-bottom: 8px; }
            p { font-size: 16pt; margin-bottom: 10px; }
        """)

    def _registrar_lectura_completada(self):
        if not self.articulo_en_lectura:
            return
        aid = self.articulo_en_lectura["id"]
        
        # Verificar que el artículo sigue abierto
        if not self.articulo_actual or self.articulo_actual["id"] != aid:
            return
            
        art = self.articulo_en_lectura
        if "lecturas" not in art:
            art["lecturas"] = []
            
        if self.network.local_id not in art["lecturas"]:
            art["lecturas"].append(self.network.local_id)
            
            # Actualizar en descubiertos
            for a in self.datos_db["articulos_descubiertos"]:
                if a["id"] == aid:
                    if "lecturas" not in a: a["lecturas"] = []
                    if self.network.local_id not in a["lecturas"]:
                        a["lecturas"].append(self.network.local_id)
                    if self.db:
                        self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", (aid, json.dumps(a, ensure_ascii=False)))
                        self.db.conn.commit()
                    break
                    
            # Actualizar en guardados y propios
            for lista in ["mis_articulos", "articulos_guardados"]:
                if aid in self.datos_db.get(lista, {}):
                    if "lecturas" not in self.datos_db[lista][aid]: self.datos_db[lista][aid]["lecturas"] = []
                    if self.network.local_id not in self.datos_db[lista][aid]["lecturas"]:
                        self.datos_db[lista][aid]["lecturas"].append(self.network.local_id)
                    if self.db:
                        self.db.cursor.execute(f"INSERT OR REPLACE INTO {lista if lista == 'mis_articulos' else 'articulos_guardados'} (id, datos) VALUES (?, ?)", (aid, json.dumps(self.datos_db[lista][aid], ensure_ascii=False)))
                        self.db.conn.commit()
            
            # Enviar a la red
            if self.network:
                self.network.enviar_lectura(aid, art.get("autor"))
                
            self.actualizar_paginacion()
    def actualizar_lectura_en_vivo(self, value):
        aid = value.get("id")
        peer = value.get("peer")
        if not aid or not peer: return
        
        for a in self.datos_db["articulos_descubiertos"]:
            if a["id"] == aid:
                if "lecturas" not in a: a["lecturas"] = []
                if peer not in a["lecturas"]:
                    a["lecturas"].append(peer)
                    if self.db:
                        self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", (aid, json.dumps(a, ensure_ascii=False)))
                        self.db.conn.commit()
                break
                
        if self.articulo_actual and self.articulo_actual["id"] == aid:
            if "lecturas" not in self.articulo_actual: self.articulo_actual["lecturas"] = []
            if peer not in self.articulo_actual["lecturas"]:
                self.articulo_actual["lecturas"].append(peer)
                
        self.actualizar_paginacion()

    def _disminuir_fuente(self):
        if self.tamano_fuente_lectura > 10:
            self.tamano_fuente_lectura -= 1
            self._aplicar_estilo()
            if self.articulo_actual:
                self.mostrar_articulo_completo(self.articulo_actual)

    def _calcular_espacio_usado(self):
        total_bytes = 0
        for art in list(self.datos_db.get("mis_articulos", {}).values()) + list(self.datos_db.get("articulos_guardados", {}).values()):
            total_bytes += len(json.dumps(art, ensure_ascii=False).encode('utf-8'))
        return total_bytes / (1024 * 1024)

    def _actualizar_barra_espacio(self):
        if not hasattr(self, 'barra_espacio'): return
        usado = self._calcular_espacio_usado()
        limite = self.datos_db["config"].get("limite_mb", 100)
        porcentaje = min(int((usado / limite) * 100), 100)
        
        self.barra_espacio.setValue(porcentaje)
        self.lbl_espacio.setText(f"{usado:.1f} MB / {limite} MB")
        
        alerta_mostrada = getattr(self, 'alerta_espacio_mostrada', False)
        if porcentaje >= 90 and not alerta_mostrada:
            self.alerta_espacio_mostrada = True
            QMessageBox.warning(self, self._t("Almacenamiento casi lleno"), 
                self._t("Has usado el {porcentaje}% de tu límite de almacenamiento.\n\nTe recomendamos borrar artículos o aumentar el límite.").format(porcentaje=porcentaje))
        elif porcentaje < 80:
            self.alerta_espacio_mostrada = False

    def _cambiar_limite(self):
        from PyQt6.QtWidgets import QInputDialog
        nuevo, ok = QInputDialog.getInt(self, self._t("Límite de espacio"), self._t("¿Cuántos MB deseas dedicar (mínimo 10)?"), 
                                        self.datos_db["config"].get("limite_mb", 100), 10, 10000)
        if ok:
            self.datos_db["config"]["limite_mb"] = nuevo
            if self.db: self.db.guardar_kv("limite_mb", nuevo)
            self._actualizar_barra_espacio()

    def _abrir_articulo_desde_lista(self, item):
        self.coleccion_actual = None
        self.idioma_lectura_actual = None
        art = item.data(Qt.ItemDataRole.UserRole)
        if art and "id" in art:
            aid = art["id"]
            if aid in self.datos_db["articulos_guardados"]:
                self.tabs.setCurrentWidget(self.tab_leyendo)
                self.mostrar_articulo_completo(self.datos_db["articulos_guardados"][aid])
            elif aid in self.datos_db["mis_articulos"]:
                self.tabs.setCurrentWidget(self.tab_leyendo)
                self.mostrar_articulo_completo(self.datos_db["mis_articulos"][aid])
            else:
                self.abrir_articulo(art)

    def _construir_tab_redactar(self):
        layout_principal = QHBoxLayout(self.tab_redactar)
        layout_principal.setContentsMargins(20, 20, 20, 20)

        # --- PANEL IZQUIERDO (Formulario y Botones) ---
        panel_izq = QWidget()
        panel_izq.setFixedWidth(280) # Ancho fijo para el panel de metadatos
        layout_izq = QVBoxLayout(panel_izq)
        layout_izq.setContentsMargins(0, 0, 15, 0)
        layout_izq.setSpacing(10)

        layout_izq.addWidget(QLabel(self._t("Título:")))
        self.entrada_titulo_ui = QLineEdit()
        layout_izq.addWidget(self.entrada_titulo_ui)

        layout_izq.addWidget(QLabel(self._t("Etiquetas:")))
        self.entrada_etiquetas_ui = QLineEdit()
        layout_izq.addWidget(self.entrada_etiquetas_ui)

        layout_izq.addWidget(QLabel(self._t("Categoría:")))
        self.combo_categoria_redactar = QComboBox()
        self.combo_categoria_redactar.addItems([self._t(t) for t in TEMATICAS])
        layout_izq.addWidget(self.combo_categoria_redactar)

        layout_izq.addWidget(QLabel(self._t("Idioma del artículo:")))
        self.combo_idioma_publicar = QComboBox()
        self.combo_idioma_publicar.addItems([self._t("Automático")] + [self._t(i) for i in IDIOMAS])
        idioma_defecto = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
        idx = self.combo_idioma_publicar.findText(idioma_defecto)
        if idx >= 0: self.combo_idioma_publicar.setCurrentIndex(idx)
        layout_izq.addWidget(self.combo_idioma_publicar)

        layout_izq.addWidget(QLabel(self._t("Serie (opcional):")))
        self.entrada_serie_ui = QComboBox()
        self.entrada_serie_ui.setEditable(True)
        self.entrada_serie_ui.lineEdit().setPlaceholderText(self._t("Ej: Mi viaje por Asia"))
        layout_izq.addWidget(self.entrada_serie_ui)
        
        layout_izq.addWidget(QLabel(self._t("Número en la serie (0 = auto):")))
        self.entrada_serie_num_ui = QSpinBox()
        self.entrada_serie_num_ui.setMinimum(0)
        self.entrada_serie_num_ui.setMaximum(9999)
        self.entrada_serie_num_ui.setValue(0)
        layout_izq.addWidget(self.entrada_serie_num_ui)
        # NUEVO: Selector de idioma de edición y botón de añadir
        layout_izq.addWidget(QLabel(self._t("Idioma de edición:")))
        self.combo_idioma_edicion = QComboBox()
        self.combo_idioma_edicion.blockSignals(True)
        self.combo_idioma_edicion.currentIndexChanged.connect(self._cambiar_idioma_edicion)
        layout_izq.addWidget(self.combo_idioma_edicion)

        self.btn_agregar_traduccion = QPushButton(self._t("🌐 Añadir traducción"))
        self.btn_agregar_traduccion.clicked.connect(self._agregar_idioma_traduccion)
        layout_izq.addWidget(self.btn_agregar_traduccion)

        layout_izq.addStretch() # Empuja los botones hacia abajo

        # Botones de acción en la parte inferior del panel izquierdo
        self.btn_cargar_borrador = QPushButton(self._t("Cargar Borrador"))
        self.btn_cargar_borrador.clicked.connect(self._cargar_borrador)
        layout_izq.addWidget(self.btn_cargar_borrador)

        self.btn_guardar_borrador = QPushButton(self._t("Guardar Borrador"))
        self.btn_guardar_borrador.clicked.connect(self._guardar_borrador)
        layout_izq.addWidget(self.btn_guardar_borrador)
        
        self.btn_publicar = QPushButton(self._t("Publicar artículo"))
        self.btn_publicar.setStyleSheet("background-color: #005a9e; color: white; font-weight: bold; padding: 10px; border-radius: 4px;")
        self.btn_publicar.clicked.connect(self._publicar_articulo_ui)
        layout_izq.addWidget(self.btn_publicar)

        self.btn_descartar = QPushButton(self._t("Descartar"))
        self.btn_descartar.clicked.connect(self._descartar_redaccion)
        layout_izq.addWidget(self.btn_descartar)

        self.lbl_contador_palabras = QLabel(self._t("Palabras: 0  ·  Caracteres: 0"))
        self.lbl_contador_palabras.setObjectName("lblContadorPalabras")
        layout_izq.addWidget(self.lbl_contador_palabras)

        layout_principal.addWidget(panel_izq)

        # --- PANEL DERECHO (Editor y Barra de Herramientas) ---
        panel_der = QWidget()
        layout_der = QVBoxLayout(panel_der)
        layout_der.setContentsMargins(0, 0, 0, 0)

        # Barra de herramientas
        toolbar_layout = QHBoxLayout()
        toolbar_layout.setSpacing(5)
        self.botones_toolbar = []

        # EL EDITOR (Se crea primero para que los botones funcionen)
        self.texto_redactar = CustomArticleEditor()
        self.texto_redactar.setAcceptRichText(True)
        self.texto_redactar.setViewportMargins(100, 10, 100, 10)
        doc_font = QFont("Lora", self.tamano_fuente_lectura)
        self.texto_redactar.document().setDefaultFont(doc_font)
        self.texto_redactar.setFont(doc_font)
        self.texto_redactar.cursorPositionChanged.connect(self._actualizar_selector_fuente)
        self.texto_redactar.selectionChanged.connect(self._actualizar_selector_fuente)
        self.texto_redactar.textChanged.connect(self._actualizar_contador_palabras)

        def crear_btn(icono_qta, tooltip, funcion):
            btn = QPushButton()
            btn.setIcon(qta.icon(icono_qta, color='black' if not self.is_dark_mode else 'white'))
            btn.setToolTip(tooltip)
            btn.setFixedSize(32, 32)
            btn.setProperty("qta_icon", icono_qta)
            btn.clicked.connect(funcion)
            self.botones_toolbar.append(btn)
            return btn

        toolbar_layout.addStretch() # Centra la barra
        
        # Botones de historial
        toolbar_layout.addWidget(crear_btn('fa5s.undo', self._t("Deshacer"), self.texto_redactar.undo))
        toolbar_layout.addWidget(crear_btn('fa5s.redo', self._t("Rehacer"), self.texto_redactar.redo))
        toolbar_layout.addSpacing(10)
        
        # Botones de formato de texto
        toolbar_layout.addWidget(crear_btn('fa5s.bold', self._t("Negrita"), self._formato_negrita))
        toolbar_layout.addWidget(crear_btn('fa5s.italic', self._t("Cursiva"), self._formato_cursiva))
        toolbar_layout.addWidget(crear_btn('fa5s.underline', self._t("Subrayado"), self._formato_subrayado))
        toolbar_layout.addSpacing(10)
        
        # Botones de alineación
        toolbar_layout.addWidget(crear_btn('fa5s.align-left', self._t("Izquierda"), lambda: self._formato_alineacion(Qt.AlignmentFlag.AlignLeft)))
        toolbar_layout.addWidget(crear_btn('fa5s.align-center', self._t("Centrar"), lambda: self._formato_alineacion(Qt.AlignmentFlag.AlignCenter)))
        toolbar_layout.addWidget(crear_btn('fa5s.align-right', self._t("Derecha"), lambda: self._formato_alineacion(Qt.AlignmentFlag.AlignRight)))
        toolbar_layout.addWidget(crear_btn('fa5s.align-justify', self._t("Justificar"), lambda: self._formato_alineacion(Qt.AlignmentFlag.AlignJustify)))
        toolbar_layout.addSpacing(10)
        
        # Botón de interlineado (con menú desplegable)
        self.btn_interlineado = QPushButton()
        self.btn_interlineado.setIcon(qta.icon('fa5s.text-height', color='black' if not self.is_dark_mode else 'white'))
        self.btn_interlineado.setToolTip(self._t("Interlineado"))
        self.btn_interlineado.setFixedSize(32, 32)
        self.btn_interlineado.setProperty("qta_icon", 'fa5s.text-height')
        self.menu_interlineado = QMenu(self)
        for _label, _val in [("1.0", 1.0), ("1.15", 1.15), ("1.5", 1.5), ("2.0", 2.0)]:
            _act = self.menu_interlineado.addAction(_label)
            _act.triggered.connect(lambda checked, v=_val: self._formato_interlineado(v))
        self.btn_interlineado.setMenu(self.menu_interlineado)
        self.botones_toolbar.append(self.btn_interlineado)
        toolbar_layout.addWidget(self.btn_interlineado)
        
        # Botón de limpiar formato (goma de borrar)
        toolbar_layout.addWidget(crear_btn('fa5s.eraser', self._t("Limpiar formato"), self._limpiar_formato))
        toolbar_layout.addSpacing(10)
        
        # Botón de imagen
        toolbar_layout.addWidget(crear_btn('fa5s.image', self._t("Insertar Imagen"), self._insertar_imagen_redactar))
        toolbar_layout.addSpacing(10)

        # NUEVO: Selectores de Tipografía y Tamaño
        toolbar_layout.addSpacing(10)
        
        self.combo_fuente_articulo = QComboBox()
        self.combo_fuente_articulo.addItems(["Lora", "Inter"])
        self.combo_fuente_articulo.setFixedWidth(120)
        self.combo_fuente_articulo.currentIndexChanged.connect(self._aplicar_fuente_articulo)
        toolbar_layout.addWidget(self.combo_fuente_articulo)

        self.combo_tamano_articulo = QComboBox()
        self.combo_tamano_articulo.addItems(["12", "14", "16", "18", "20", "24", "32"])
        self.combo_tamano_articulo.setCurrentText("16")
        self.combo_tamano_articulo.setFixedWidth(50)
        self.combo_tamano_articulo.currentIndexChanged.connect(self._aplicar_fuente_articulo)
        toolbar_layout.addWidget(self.combo_tamano_articulo)
        
        toolbar_layout.addSpacing(10)
        
        # Botones de Título y Subtítulo (AHORA AL FINAL)
        btn_h1 = QPushButton(self._t("Título"))
        btn_h1.setToolTip(self._t("Título"))
        btn_h1.clicked.connect(lambda: self._formato_titulo(1))
        toolbar_layout.addWidget(btn_h1)

        btn_h2 = QPushButton(self._t("Subtítulo"))
        btn_h2.setToolTip(self._t("Subtítulo"))
        btn_h2.clicked.connect(lambda: self._formato_titulo(2))
        toolbar_layout.addWidget(btn_h2)
        
        toolbar_layout.addStretch() # Centra la barra
        
        layout_der.addLayout(toolbar_layout)
        layout_der.addWidget(self.texto_redactar)

        layout_principal.addWidget(panel_der, stretch=1)

    def _actualizar_contador_palabras(self):
        if not hasattr(self, 'lbl_contador_palabras'): return
        texto = self.texto_redactar.toPlainText()
        palabras = len(texto.split())
        caracteres = len(texto)
        self.lbl_contador_palabras.setText(
            f"{self._t('Palabras:')} {palabras}  ·  {self._t('Caracteres:')} {caracteres}"
        )

    def _actualizar_selector_fuente(self):
        if not hasattr(self, 'combo_tamano_articulo'): return
        cursor = self.texto_redactar.textCursor()
        
        # Si hay selección, leer el formato del texto seleccionado
        # Si no, leer el formato en la posición del cursor
        if cursor.hasSelection():
            temp = QTextCursor(cursor)
            temp.setPosition(cursor.selectionEnd())
            fmt = temp.charFormat()
        else:
            fmt = cursor.charFormat()
        
        tamano = int(fmt.fontPointSize())
        if tamano <= 0:
            # El texto no tiene tamaño explícito: usar el tamaño por defecto del documento
            tamano = self.texto_redactar.document().defaultFont().pointSize()
            if tamano <= 0:
                tamano = 16
        
        self.combo_tamano_articulo.blockSignals(True)
        idx = self.combo_tamano_articulo.findText(str(tamano))
        if idx >= 0:
            self.combo_tamano_articulo.setCurrentIndex(idx)
        else:
            self.combo_tamano_articulo.setCurrentText(str(tamano))
        self.combo_tamano_articulo.blockSignals(False)
        
        # Resetear el "formato actual" para que al escribir se use el formato del lugar donde está el cursor
        if not cursor.hasSelection():
            self.texto_redactar.setCurrentCharFormat(fmt)

    def _poblar_series_existentes(self):
        if not hasattr(self, 'entrada_serie_ui'): return
        idioma_ed = getattr(self, 'idioma_edicion_actual', 'original')
        nombres = set()
        for art in self.datos_db.get("mis_articulos", {}).values():
            if idioma_ed == "original":
                sn = str(art.get("serie_nombre", "")).strip()
                if sn:
                    nombres.add(sn)
            else:
                ver = art.get("versiones", {}).get(idioma_ed, {})
                sn = str(ver.get("serie_nombre", "")).strip()
                if sn:
                    nombres.add(sn)
        actual = self.entrada_serie_ui.currentText()
        self.entrada_serie_ui.blockSignals(True)
        self.entrada_serie_ui.clear()
        for n in sorted(nombres):
            self.entrada_serie_ui.addItem(n)
        self.entrada_serie_ui.setCurrentText(actual)
        self.entrada_serie_ui.blockSignals(False)

    def _cambiar_idioma_edicion(self):
        if not getattr(self, 'idioma_edicion_actual', None): 
            self.idioma_edicion_actual = self.combo_idioma_edicion.currentData()
            return
        
        nuevo_idioma = self.combo_idioma_edicion.currentData()
        if not nuevo_idioma or nuevo_idioma == self.idioma_edicion_actual: return
        
        # Guardar el texto del idioma que abandonamos
        if self.idioma_edicion_actual != "original":
            self.versiones_traduccion[self.idioma_edicion_actual] = {
                "titulo": self.entrada_titulo_ui.text().strip(),
                "html": self.texto_redactar.toHtml(),
                "texto": self.texto_redactar.toPlainText(),
                "serie_nombre": self.entrada_serie_ui.currentText().strip(),
                "serie_parte": int(self.entrada_serie_num_ui.value())
            }
        else:
            self.html_original_edicion = self.texto_redactar.toHtml()
            self.titulo_original_edicion = self.entrada_titulo_ui.text().strip()
            self.serie_original_edicion = self.entrada_serie_ui.currentText().strip()
            self.serie_num_original = int(self.entrada_serie_num_ui.value())
            
        # 2. Cargar el texto del nuevo idioma
        self.idioma_edicion_actual = nuevo_idioma
        
        if nuevo_idioma == "original":
            if self.html_original_edicion is not None:
                self.entrada_titulo_ui.setText(self.titulo_original_edicion or "")
                self.texto_redactar.setHtml(self.html_original_edicion)
                self.entrada_serie_ui.setCurrentText(self.serie_original_edicion or "")
                self.entrada_serie_num_ui.setValue(getattr(self, 'serie_num_original', 0))
            elif self.editando_id and self.editando_id in self.datos_db["mis_articulos"]:
                art = self.datos_db["mis_articulos"][self.editando_id]
                self.entrada_titulo_ui.setText(art.get("titulo", ""))
                contenido = art.get("contenido", {})
                self.texto_redactar.setHtml(contenido.get("html", ""))
                self.entrada_serie_ui.setCurrentText(art.get("serie_nombre", ""))
                self.entrada_serie_num_ui.setValue(int(art.get("serie_parte", 0)))
            else:
                self.entrada_titulo_ui.clear()
                self.texto_redactar.clear()
                self.entrada_serie_ui.setCurrentText("")
                self.entrada_serie_num_ui.setValue(0)
        else:
            trad = self.versiones_traduccion.get(nuevo_idioma, {})
            self.entrada_titulo_ui.setText(trad.get("titulo", ""))
            self.texto_redactar.setHtml(trad.get("html", ""))
            self.entrada_serie_ui.setCurrentText(trad.get("serie_nombre", ""))
            self.entrada_serie_num_ui.setValue(int(trad.get("serie_parte", 0)))
        
        self._poblar_series_existentes()
        self._forzar_tamano_redactar()

    def _actualizar_iconos_toolbar(self):
        color = 'white' if self.is_dark_mode else 'black'
        
        # Actualizar botones de la barra de redactar
        if hasattr(self, 'botones_toolbar'):
            for btn in self.botones_toolbar:
                icono_qta = btn.property("qta_icon")
                if icono_qta:
                    btn.setIcon(qta.icon(icono_qta, color=color))
                    
        # NUEVO: Actualizar el botón de refrescar red
        if hasattr(self, 'btn_actualizar_red'):
            self.btn_actualizar_red.setIcon(qta.icon('fa5s.sync-alt', color=color))
        
        # Actualizar el botón de configuración del panel
        if hasattr(self, 'btn_config_widgets'):
            self.btn_config_widgets.setIcon(qta.icon('fa5s.cog', color=color))

    def _formato_negrita(self):
        fmt = QTextCharFormat()
        cursor = self.texto_redactar.textCursor()
        fmt.setFontWeight(QFont.Weight.Bold if cursor.charFormat().fontWeight() != QFont.Weight.Bold else QFont.Weight.Normal)
        self._aplicar_formato_caracter(fmt)

    def _formato_cursiva(self):
        fmt = QTextCharFormat()
        cursor = self.texto_redactar.textCursor()
        fmt.setFontItalic(not cursor.charFormat().fontItalic())
        self._aplicar_formato_caracter(fmt)

    def _formato_subrayado(self):
        fmt = QTextCharFormat()
        cursor = self.texto_redactar.textCursor()
        fmt.setFontUnderline(not cursor.charFormat().fontUnderline())
        self._aplicar_formato_caracter(fmt)

    def _formato_titulo(self, nivel):
        cursor = self.texto_redactar.textCursor()
        cursor.beginEditBlock()
        
        # 1. Seleccionar todo el bloque actual
        cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        
        # 2. Limpiar formato previo del bloque (evita que h1 quede pegado a h2)
        cursor.setCharFormat(QTextCharFormat())
        cursor.setBlockFormat(QTextBlockFormat())
        
        # 3. Aplicar nuevo formato
        char_fmt = QTextCharFormat()
        block_fmt = QTextBlockFormat()
        if nivel == 1:
            char_fmt.setFontPointSize(24)
            char_fmt.setFontWeight(QFont.Weight.Bold)
            block_fmt.setHeadingLevel(1)
        else:
            char_fmt.setFontPointSize(18)
            char_fmt.setFontWeight(QFont.Weight.Bold)
            block_fmt.setHeadingLevel(2)
            
        # 4. Aplicar formatos
        cursor.mergeCharFormat(char_fmt)
        cursor.mergeBlockFormat(block_fmt)
        
        cursor.endEditBlock()
        
        # 5. Limpiar selección y poner el cursor al final del bloque
        cursor.clearSelection()
        self.texto_redactar.setTextCursor(cursor)

    def _aplicar_fuente_articulo(self):
        if not hasattr(self, 'texto_redactar'): return
        
        fuente = self.combo_fuente_articulo.currentText()
        try:
            tamano = int(self.combo_tamano_articulo.currentText())
        except:
            tamano = 16
            
        fmt = QTextCharFormat()
        fmt.setFontFamily(fuente)  # "Lora" o "Inter"
        fmt.setFontPointSize(tamano)
        
        # Aplicar al texto seleccionado o al cursor actual
        cursor = self.texto_redactar.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        cursor.mergeCharFormat(fmt)
        self.texto_redactar.mergeCurrentCharFormat(fmt)

    def _formato_alineacion(self, alineacion):
        cursor = self.texto_redactar.textCursor()
        block_fmt = QTextBlockFormat()
        block_fmt.setAlignment(alineacion)
        cursor.mergeBlockFormat(block_fmt)
        self.texto_redactar.setTextCursor(cursor)

    def _formato_interlineado(self, multiplicador):
        cursor = self.texto_redactar.textCursor()
        cursor.beginEditBlock()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
        bfmt = QTextBlockFormat()
        bfmt.setLineHeight(int(multiplicador * 100), 1)  # 1 = ProportionalHeight
        cursor.mergeBlockFormat(bfmt)
        cursor.endEditBlock()
        self.texto_redactar.setTextCursor(cursor)

    def _limpiar_formato(self):
        cursor = self.texto_redactar.textCursor()
        if not cursor.hasSelection():
            QMessageBox.information(
                self, self._t("Limpiar formato"),
                self._t("Selecciona primero el texto que quieres limpiar.")
            )
            return
        
        cursor.beginEditBlock()
        
        fuente_defecto = self.texto_redactar.document().defaultFont()
        
        fmt = QTextCharFormat()
        fmt.setFontFamily(fuente_defecto.family())
        fmt.setFontPointSize(fuente_defecto.pointSize())
        fmt.setFontWeight(QFont.Weight.Normal)
        fmt.setFontItalic(False)
        fmt.setFontUnderline(False)
        cursor.setCharFormat(fmt)
        
        bfmt = QTextBlockFormat()
        bfmt.setAlignment(Qt.AlignmentFlag.AlignLeft)
        bfmt.setHeadingLevel(0)
        bfmt.setLineHeight(100, 1)  # interlineado normal
        cursor.setBlockFormat(bfmt)
        
        cursor.endEditBlock()
        self.texto_redactar.setTextCursor(cursor)

    def _aplicar_formato_caracter(self, fmt):
        cursor = self.texto_redactar.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        cursor.mergeCharFormat(fmt)
        self.texto_redactar.mergeCurrentCharFormat(fmt)

    def _insertar_imagen_redactar(self):
        ruta, _ = QFileDialog.getOpenFileName(self, self._t("Seleccionar imagen"), "", self._t("Imágenes (*.png *.jpg *.jpeg)"))
        if ruta:
            img = QImage(ruta)
            
            # 1. Validación de seguridad: ¿La imagen se cargó bien?
            if img.isNull():
                QMessageBox.warning(self, self._t("Error"), self._t("No se pudo cargar la imagen. El archivo podría estar dañado."))
                return

            # 2. Escalar limitando AMBOS ejes (máximo 800x800) manteniendo la proporción
            max_size = 800
            if img.width() > max_size or img.height() > max_size:
                img = img.scaled(
                    max_size, max_size, 
                    Qt.AspectRatioMode.KeepAspectRatio, 
                    Qt.TransformationMode.SmoothTransformation
                )
            
            # 3. Guardar con compresión (Calidad 75)
            from PyQt6.QtCore import QBuffer, QIODevice
            buffer = QBuffer()
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            
            # El parámetro '75' es la calidad de compresión JPEG (0-100)
            img.save(buffer, "JPEG", 75) 
            
            b64_data = base64.b64encode(buffer.data().data()).decode('utf-8')
            
            img_fmt = QTextImageFormat()
            img_fmt.setName(f"data:image/jpeg;base64,{b64_data}")
            img_fmt.setWidth(500) # Ancho visual dentro del editor de texto
            self.texto_redactar.textCursor().insertImage(img_fmt)

    def _guardar_borrador(self):
        titulo = self.entrada_titulo_ui.text().strip()
        if not titulo:
            QMessageBox.warning(self, self._t("Error"), self._t("El título es obligatorio para guardar un borrador."))
            return
        
        if "borradores" not in self.datos_db["config"]:
            self.datos_db["config"]["borradores"] = {}
            
        # Guardar la categoría en su forma "real" (minúscula interna), no la traducida
        categoria_sel = self.combo_categoria_redactar.currentText()
        categoria_real = "cultura"
        for t in TEMATICAS:
            if self._t(t) == categoria_sel:
                categoria_real = t
                break
        self.datos_db["config"]["borradores"][titulo] = {
            "titulo": titulo,
            "etiquetas": self.entrada_etiquetas_ui.text().strip(),
            "tematica": categoria_real,
            "html": self.texto_redactar.toHtml()
        }
        
        if self.db:
            self.db.guardar_kv("borradores", self.datos_db["config"]["borradores"])
            
        QMessageBox.information(self, self._t("Borrador"), self._t("Borrador guardado."))
        self.entrada_titulo_ui.clear()
        self.entrada_etiquetas_ui.clear()
        self.texto_redactar.clear()

    def _cargar_borrador(self):
        borradores = self.datos_db["config"].get("borradores", {})
        if not borradores:
            QMessageBox.information(self, self._t("Sin borradores"), self._t("No tienes borradores guardados."))
            return
            
        dialog = QListWidget()
        dialog.setWindowTitle(self._t("Seleccionar borrador para cargar"))
        dialog.setFixedSize(400, 300)
        
        for titulo in borradores.keys():
            dialog.addItem(titulo)
            
        def cargar_seleccionado():
            sel = dialog.currentItem()
            if not sel: return
            titulo = sel.text()
            borrador = borradores[titulo]
            
            self.entrada_titulo_ui.setText(borrador["titulo"])
            self.entrada_etiquetas_ui.setText(borrador["etiquetas"])
            # El borrador guarda la categoría interna (ej "cultura"); hay que mostrarla traducida
            self.combo_categoria_redactar.setCurrentText(self._t(borrador["tematica"]))
            self.texto_redactar.setHtml(borrador["html"])
            dialog.close()
            self._forzar_tamano_redactar()
            
        dialog.itemDoubleClicked.connect(cargar_seleccionado)
        dialog.show()

    def _publicar_articulo_ui(self):
        if not hasattr(self, 'versiones_traduccion'):
            self.versiones_traduccion = {}
        titulo = self.entrada_titulo_ui.text().strip()
        etiquetas_raw = self.entrada_etiquetas_ui.text().strip()
        
        # Traducir la categoría de vuelta a su valor original en minúscula
        categoria_ui = self.combo_categoria_redactar.currentText()
        categoria = "cultura" 
        for t in TEMATICAS:
            if self._t(t) == categoria_ui:
                categoria = t
                break
        
        if not titulo or not etiquetas_raw:
            QMessageBox.warning(self, self._t("Faltan datos"), self._t("El título y las etiquetas son obligatorios."))
            return

        if not self.network:
            QMessageBox.warning(self, self._t("Error"), self._t("La red no está conectada."))
            return

        # --- FILTRO ANTI-TROLL (solo si es una respuesta) ---
        texto_plano = self.texto_redactar.toPlainText()
        if self.respondiendo_a:
            palabras = len(texto_plano.split())
            if palabras < 100:
                QMessageBox.warning(self, self._t("Filtro anti-spam"), self._t("Este artículo da para más conversación. Desarrolla más tu idea (mínimo 100 palabras)."))
                return
            from collections import Counter
            # 1. Chequeo de letras repetidas
            letras = [c.lower() for c in texto_plano if c.isalpha()]
            if letras:
                conteo_letras = Counter(letras)
                letra_mas_comun, cantidad_maxima = conteo_letras.most_common(1)[0]
                proporcion_maxima = cantidad_maxima / len(letras)
                if proporcion_maxima > 0.25:
                    QMessageBox.warning(self, self._t("Filtro anti-spam"), self._t("El texto parece repetitivo. Por favor, escribe una respuesta real."))
                    return
            
            # 2. Chequeo de palabras repetidas (ej. "manzana manzana manzana...")
            palabras_lista = [p.lower() for p in texto_plano.split() if p.isalpha()]
            if palabras_lista:
                conteo_palabras = Counter(palabras_lista)
                palabra_mas_comun, cantidad_maxima_palabra = conteo_palabras.most_common(1)[0]
                proporcion_palabra = cantidad_maxima_palabra / len(palabras_lista)
                # Si una palabra ocupa más del 30% del texto, es spam
                if proporcion_palabra > 0.30:
                    QMessageBox.warning(self, self._t("Filtro anti-spam"), self._t("El texto parece repetitivo. Por favor, escribe una respuesta real."))
                    return
        # -----------------------------------------------------

        # --- CONTROL ANTI-SPAM (Solo para artículos nuevos, no para ediciones) ---
        if not self.editando_id:
            ultimo_post = self.datos_db["config"].get("ultimo_post_ts", 0)
            ahora = time.time()
            if ahora - ultimo_post < 300:
                minutos_restantes = int((300 - (ahora - ultimo_post)) / 60) + 1
                reply = QMessageBox.question(
                    self, 
                    self._t("Límite de publicación"), 
                    self._t("Para evitar el spam, solo puedes publicar un artículo cada 5 minutos.\nDebes esperar {minutos} minuto(s) más.\n\n¿Deseas guardar este texto como borrador mientras tanto?").format(minutos=minutos_restantes),
                    QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
                )
                if reply == QMessageBox.StandardButton.Yes:
                    self._guardar_borrador()
                return
        # -----------------------------------------------------------------------------

        lista_etiquetas = [e.strip() for e in etiquetas_raw.split(',') if e.strip()]
        html_content = self.texto_redactar.toHtml()
        
        if self.editando_id:
            articulo_id = self.editando_id
        else:
            articulo_id = f"{self.network.local_id[:8]}-{int(time.time())}"
        es_edicion = bool(self.editando_id)
        
        # Guardar la versión actual en el diccionario si es una traducción
        if getattr(self, 'idioma_edicion_actual', 'original') != "original":
            self.versiones_traduccion[self.idioma_edicion_actual] = {
                "titulo": titulo,
                "html": self.texto_redactar.toHtml(),
                "texto": texto_plano,
                "serie_nombre": self.entrada_serie_ui.currentText().strip(),
                "serie_parte": int(self.entrada_serie_num_ui.value())
            }
            # Usar el original que guardamos en los atributos (no el de la BD)
            if self.html_original_edicion is not None:
                titulo_final = self.titulo_original_edicion or titulo
                html_final = self.html_original_edicion
                texto_final = re.sub(r'<[^>]*>', '', html_final)
            else:
                original_art = self.datos_db["mis_articulos"].get(articulo_id, {})
                titulo_final = original_art.get("titulo", titulo)
                contenido_original = original_art.get("contenido", {})
                html_final = contenido_original.get("html", "")
                texto_final = contenido_original.get("texto", "")
            idioma_final = self.datos_db["mis_articulos"].get(articulo_id, {}).get("idioma", "Español")
        else:
            titulo_final = titulo
            html_final = self.texto_redactar.toHtml()
            texto_final = texto_plano
            # Actualizar los atributos del original por si acaso
            self.html_original_edicion = html_final
            self.titulo_original_edicion = titulo_final
            idioma_sel = self.combo_idioma_publicar.currentText()
            if idioma_sel == self._t("Automático"):
                idioma_final = self.idioma_actual
            else:
                idioma_final = next((i for i in IDIOMAS if self._t(i) == idioma_sel), self.idioma_actual)
        
        # Datos inmutables que se firmarán
        datos_firma = {
            "id": articulo_id, "titulo": titulo_final, "autor": self.network.local_id,
            "etiquetas": lista_etiquetas, "tematica": categoria, "idioma": idioma_final,
            "contenido_html": html_final,
            "versiones": self.versiones_traduccion
        }
        firma = self.network._firmar_mensaje(datos_firma)
        llave = self.network.llave_publica
        # RECUPERAR DATOS DE RESPUESTA SI ESTAMOS EDITANDO O RESPONDIENDO
        datos_respuesta = {}
        if self.editando_id and self.editando_id in self.datos_db["mis_articulos"]:
            orig = self.datos_db["mis_articulos"][self.editando_id]
            if orig.get("respuesta_a"):
                datos_respuesta = {
                    "respuesta_a": orig["respuesta_a"],
                    "respuesta_a_titulo": orig.get("respuesta_a_titulo", ""),
                    "respuesta_a_autor_nombre": orig.get("respuesta_a_autor_nombre", ""),
                    "respuesta_a_autor_id": orig.get("respuesta_a_autor_id", "")
                }
        elif self.respondiendo_a:
            datos_respuesta = {
                "respuesta_a": self.respondiendo_a["id"],
                "respuesta_a_titulo": self.respondiendo_a.get("titulo", ""),
                "respuesta_a_autor_nombre": self.respondiendo_a.get("autor_nombre", ""),
                "respuesta_a_autor_id": self.respondiendo_a.get("autor", "")
            }

        # RECUPERAR DATOS DE LA SERIE
        idioma_ed_actual = getattr(self, 'idioma_edicion_actual', 'original')
        serie_field_val = self.entrada_serie_ui.currentText().strip()
        if idioma_ed_actual == "original":
            serie_nombre = serie_field_val
            self.serie_original_edicion = serie_nombre
        else:
            serie_nombre = self.serie_original_edicion or ""
            if serie_field_val and not serie_nombre:
                serie_nombre = serie_field_val
                self.serie_original_edicion = serie_nombre
        
        datos_serie = {}
        if serie_nombre:
            parte_manual = int(self.entrada_serie_num_ui.value())
            datos_serie = {
                "serie_nombre": serie_nombre,
                "serie_parte": parte_manual
            }

        anuncio = {
            "id": articulo_id, "titulo": titulo_final, "etiquetas": lista_etiquetas,
            "tematica": categoria, "autor": self.network.local_id,
            "autor_nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo")),
            "autor_descripcion": self.datos_db["config"].get("mi_descripcion", ""),
            "autor_horario": self.datos_db["config"].get("mi_horario", ""),
            "autor_utc_offset": self.datos_db["config"].get("mi_utc_offset", 0.0),
            "idioma": idioma_final,
            "likes": [], "respaldos": 0,
            "host": self.network.obtener_ip_local(), "port": self.network.obtener_puerto(),
            "llave": llave, "firma": firma,
            "versiones": self.versiones_traduccion
        }
        
        # Añadir campos de respuesta si aplica
        if self.respondiendo_a:
            anuncio["respuesta_a"] = self.respondiendo_a["id"]
            anuncio["respuesta_a_titulo"] = self.respondiendo_a.get("titulo", "")
            anuncio["respuesta_a_autor_nombre"] = self.respondiendo_a.get("autor_nombre", "")
            anuncio["respuesta_a_autor_id"] = self.respondiendo_a.get("autor", "")
        
        anuncio.update(datos_respuesta)
        anuncio.update(datos_serie)
        
        art_completo = anuncio.copy()
        art_completo["contenido"] = {"html": html_final, "texto": texto_final, "imagenes": {}, "tags": {}}
        
        self.datos_db["mis_articulos"][articulo_id] = art_completo
        
        if self.db:
            self.db.cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", 
                                   (articulo_id, json.dumps(art_completo, ensure_ascii=False)))
            self.db.conn.commit()
            if es_edicion:
                self.db.limpiar_espacio_muerto()
        
        # --- Enviar avisos de etiquetas ---
        for etiqueta in lista_etiquetas:
            etiqueta_limpia = etiqueta.strip().lower()
            for autor_id, perfil in self.datos_db.get("perfiles_autores", {}).items():
                nombre_autor = perfil.get("nombre", "").strip().lower()
                if nombre_autor and etiqueta_limpia == nombre_autor and autor_id != self.network.local_id:
                    notif = {
                        "articulo_id": articulo_id, "titulo": titulo,
                        "autor": self.network.local_id, "autor_nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo"))
                    }
                    self.network.enviar_tag_notification(autor_id, notif)

        # --- Detectar menciones con @ en el texto ---
        for autor_id in self._extraer_menciones(texto_plano):
            if autor_id == self.network.local_id:
                continue
            notif = {
                "articulo_id": articulo_id, "titulo": titulo,
                "autor": self.network.local_id, 
                "autor_nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo")),
                "es_mencion": True
            }
            self.network.enviar_tag_notification(autor_id, notif)
        
        # Actualizar el timestamp del último post para el anti-spam
        if not es_edicion:
            self.datos_db["config"]["ultimo_post_ts"] = time.time()
            if self.db: self.db.guardar_kv("ultimo_post_ts", self.datos_db["config"]["ultimo_post_ts"])

        # Publicar
        if es_edicion:
            art_completo["is_update"] = True
            self.network.publicar_articulo(art_completo) 
            self.recibir_nuevo_articulo(art_completo)
        else:
            self.network.publicar_articulo(anuncio)
            self.recibir_nuevo_articulo(art_completo)
        
        self._cargar_datos_en_ui()

        QMessageBox.information(self, self._t("Publicado"), self._t("Artículo publicado en la red."))
        self.editando_id = None
        self.coleccion_actual = None
        self.indice_coleccion = 0
        self.respondiendo_a = None
        self.entrada_titulo_ui.setPlaceholderText(self._t("Título:"))
        self.btn_publicar.setText(self._t("Publicar artículo"))
        self.entrada_titulo_ui.clear()
        self.entrada_etiquetas_ui.clear()
        self.entrada_serie_ui.setCurrentText("")
        self.entrada_serie_num_ui.setValue(0)
        
        # Reiniciar el combo de edición con el idioma original por defecto
        self.versiones_traduccion = {}
        self.idioma_edicion_actual = "original"
        self.html_original_edicion = None
        self.titulo_original_edicion = None
        self.serie_original_edicion = None
        self.serie_num_original = 0
        idioma_orig = self.combo_idioma_publicar.currentText()
        self.combo_idioma_edicion.blockSignals(True)
        self.combo_idioma_edicion.clear()
        self.combo_idioma_edicion.addItem(f"{idioma_orig} ({self._t('Original')})", "original")
        self.combo_idioma_edicion.setCurrentIndex(0)
        self.combo_idioma_edicion.blockSignals(False)
        
        self.texto_redactar.clear()

    def _descartar_redaccion(self):
        tiene_contenido = (self.entrada_titulo_ui.text().strip() or
                           self.texto_redactar.toPlainText().strip())
        if tiene_contenido:
            reply = QMessageBox.question(
                self, self._t("Descartar"),
                self._t("¿Seguro que quieres descartar lo que estás escribiendo?"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
        
        self.editando_id = None
        self.coleccion_actual = None
        self.indice_coleccion = 0
        self.respondiendo_a = None
        self.versiones_traduccion = {}
        self.idioma_edicion_actual = "original"
        self.html_original_edicion = None
        self.titulo_original_edicion = None
        self.serie_original_edicion = None
        self.serie_num_original = 0
        
        self.entrada_titulo_ui.clear()
        self.entrada_etiquetas_ui.clear()
        self.entrada_serie_ui.setCurrentText("")
        if hasattr(self, 'entrada_serie_num_ui'):
            self.entrada_serie_num_ui.setValue(0)
        self.texto_redactar.clear()
        
        self.entrada_titulo_ui.setPlaceholderText(self._t("Título:"))
        self.btn_publicar.setText(self._t("Publicar artículo"))
        
        idioma_orig = self.combo_idioma_publicar.currentText()
        self.combo_idioma_edicion.blockSignals(True)
        self.combo_idioma_edicion.clear()
        self.combo_idioma_edicion.addItem(f"{idioma_orig} ({self._t('Original')})", "original")
        self.combo_idioma_edicion.setCurrentIndex(0)
        self.combo_idioma_edicion.blockSignals(False)
        
        self._poblar_series_existentes()
        self._forzar_tamano_redactar()

    def _preparar_respuesta(self):
        if not self.articulo_actual:
            return
        self.editando_id = None
        self.versiones_traduccion = {}
        self.idioma_edicion_actual = "original"
        self.html_original_edicion = None
        self.titulo_original_edicion = None
        self.serie_original_edicion = None
        self.respondiendo_a = self.articulo_actual
        self.tabs.setCurrentWidget(self.tab_redactar)
        self.entrada_titulo_ui.clear()
        self.entrada_titulo_ui.setPlaceholderText(f"{self._t('Respondiendo a:')} {self.articulo_actual.get('titulo', '')}")
        self.entrada_etiquetas_ui.setText(self.articulo_actual.get("autor_nombre", ""))
        self.entrada_serie_ui.setCurrentText("")
        self.entrada_serie_num_ui.setValue(0)
        self.texto_redactar.clear()
        self.btn_publicar.setText(self._t("Publicar respuesta"))
        self._poblar_series_existentes()
        self._forzar_tamano_redactar()

    def _construir_tab_mi_espacio(self):
        layout_principal = QHBoxLayout(self.tab_mi_espacio)
        
        # --- COLUMNA IZQUIERDA (Perfil y Artículos) ---
        panel_izq = QWidget()
        layout_izq = QVBoxLayout(panel_izq)
        
        layout_izq.addWidget(QLabel(self._t("Mi perfil")))
        self.entrada_nombre_ui = QLineEdit()
        self.entrada_nombre_ui.setPlaceholderText(self._t("Nombre:"))
        layout_izq.addWidget(self.entrada_nombre_ui)

        self.texto_desc_perfil_ui = QTextEdit()
        self.texto_desc_perfil_ui.setPlaceholderText(self._t("Descripción:"))
        self.texto_desc_perfil_ui.setMaximumHeight(80)
        layout_izq.addWidget(self.texto_desc_perfil_ui)

        horario_layout = QHBoxLayout()
        horario_layout.addWidget(QLabel(self._t("Horario (ej. 18:00 - 22:00):")))
        self.entrada_hora_inicio = QLineEdit()
        self.entrada_hora_inicio.setFixedWidth(80)
        horario_layout.addWidget(self.entrada_hora_inicio)
        horario_layout.addWidget(QLabel("-"))
        self.entrada_hora_fin = QLineEdit()
        self.entrada_hora_fin.setFixedWidth(80)
        horario_layout.addWidget(self.entrada_hora_fin)
        self.btn_guardar_perfil = QPushButton(self._t("Guardar Perfil"))
        self.btn_guardar_perfil.clicked.connect(self._guardar_perfil_ui)
        horario_layout.addWidget(self.btn_guardar_perfil)

        # --- NUEVO: Botones de Identidad al lado de Guardar Perfil ---
        self.btn_exportar_id = QPushButton(self._t("Exportar Identidad"))
        self.btn_importar_id = QPushButton(self._t("Importar Identidad"))
        
        self.btn_exportar_id.clicked.connect(self._exportar_identidad)
        self.btn_importar_id.clicked.connect(self._importar_identidad)
        
        horario_layout.addWidget(self.btn_exportar_id)
        horario_layout.addWidget(self.btn_importar_id)
        # -------------------------------------------------------------

        horario_layout.addStretch()
        layout_izq.addLayout(horario_layout)

        layout_izq.addWidget(QLabel(self._t("Mis artículos publicados")))
        self.tabla_mis_articulos = QTableWidget()
        self.tabla_mis_articulos.setColumnCount(3)
        self.tabla_mis_articulos.setHorizontalHeaderLabels([self._t("Título"), self._t("Serie"), self._t("Acciones")])
        self.tabla_mis_articulos.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabla_mis_articulos.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabla_mis_articulos.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        self.tabla_mis_articulos.verticalHeader().setVisible(False)
        self.tabla_mis_articulos.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla_mis_articulos.cellDoubleClicked.connect(self._abrir_mi_articulo_desde_tabla)
        layout_izq.addWidget(self.tabla_mis_articulos)

        layout_izq.addWidget(QLabel(self._t("Autores seguidos:")))
        self.lista_autores_seguidos_mi_espacio = QListWidget()
        self.lista_autores_seguidos_mi_espacio.itemDoubleClicked.connect(self._abrir_autor_desde_lista)
        layout_izq.addWidget(self.lista_autores_seguidos_mi_espacio, stretch=1)

        # --- COLUMNA DERECHA (Colecciones) ---
        panel_der = QWidget()
        layout_der = QVBoxLayout(panel_der)
        
        _lbl_cs_mi = QLabel(self._t("Colecciones y series"))
        _lbl_cs_mi.setStyleSheet("font-weight: bold;")
        layout_der.addWidget(_lbl_cs_mi)

        layout_der.addWidget(QLabel(self._t("Colecciones")))
        lbl_desc_col_self = QLabel(self._t("Las colecciones las construyes a partir de los artículos de otros autores que has guardado, puedes ordenarlas como quieras, arrastrándolas con el mouse"))
        lbl_desc_col_self.setWordWrap(True)
        lbl_desc_col_self.setStyleSheet("color: gray; font-size: 13px; margin-top: 2px; margin-bottom: 10px;")
        layout_der.addWidget(lbl_desc_col_self)

        self.tabla_mis_colecciones = QTableWidget()
        self.tabla_mis_colecciones.setColumnCount(2)
        self.tabla_mis_colecciones.setHorizontalHeaderLabels([self._t("Título de la Colección"), self._t("Artículos")])
        self.tabla_mis_colecciones.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabla_mis_colecciones.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla_mis_colecciones.itemDoubleClicked.connect(self._abrir_coleccion_desde_tabla)
        layout_der.addWidget(self.tabla_mis_colecciones)
        
        btns_col_layout = QHBoxLayout()
        self.btn_crear_col = QPushButton(self._t("Crear Colección"))
        self.btn_borrar_col = QPushButton(self._t("Borrar Colección"))
        self.btn_editar_col = QPushButton(self._t("Editar Colección"))
        self.btn_epub_col = QPushButton(self._t("Descargar EPUB"))
        
        self.btn_crear_col.clicked.connect(self._crear_coleccion_ui)
        self.btn_borrar_col.clicked.connect(self._borrar_coleccion_ui)
        self.btn_editar_col.clicked.connect(self._editar_coleccion_ui)
        self.btn_epub_col.clicked.connect(self._descargar_epub_coleccion_ui)
        
        btns_col_layout.addWidget(self.btn_crear_col)
        btns_col_layout.addWidget(self.btn_borrar_col)
        btns_col_layout.addWidget(self.btn_editar_col)
        btns_col_layout.addWidget(self.btn_epub_col)
        layout_der.addLayout(btns_col_layout)

        layout_der.addWidget(QLabel(self._t("Series")))
        self.lista_series_mi_espacio = QListWidget()
        self.lista_series_mi_espacio.itemDoubleClicked.connect(self._abrir_serie_desde_lista)
        layout_der.addWidget(self.lista_series_mi_espacio, stretch=1)

        self.btn_epub_ser_self = QPushButton(self._t("Descargar EPUB"))
        self.btn_epub_ser_self.clicked.connect(self._descargar_epub_serie_mi_espacio_ui)
        layout_der.addWidget(self.btn_epub_ser_self)

        layout_principal.addWidget(panel_izq, stretch=3)
        layout_principal.addWidget(panel_der, stretch=2)

    def _cambiar_idioma_ui(self):
        import traceback
        try:
            self._cambiar_idioma_ui_interno()
        except Exception as e:
            # En Windows, cualquier excepción no capturada cierra la app.
            # La capturamos y la escribimos en un log para diagnóstico.
            log_path = os.path.join("blog_state", "blognet_errors.log")
            os.makedirs("blog_state", exist_ok=True)
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"\n=== Error cambiando idioma UI ({e}) ===\n")
                f.write(traceback.format_exc())
                f.write("\n")
            QMessageBox.warning(self, self._t("Error al cambiar idioma"), 
                self._t("No se pudo cambiar el idioma:\n{e}\n\nSe ha guardado el detalle en blog_state/blognet_errors.log").format(e=e))

    def _cambiar_idioma_ui_interno(self):
        if not hasattr(self, 'combo_idioma_ui'): return
        
        nuevo_codigo = self.combo_idioma_ui.currentData()
        if not nuevo_codigo or nuevo_codigo == self.idioma_actual: return
        
        codigo_anterior = self.idioma_actual
        self.idioma_actual = nuevo_codigo # <-- Primero actualizamos el idioma
        
        if self.db: self.db.guardar_kv("idioma_actual", self.idioma_actual)
        self.datos_db["config"]["idioma_actual"] = self.idioma_actual

        # 1. Traducir el título de la ventana
        self.setWindowTitle(self._t("BlogNet — Red Descentralizada"))

        # 2. Traducir automáticamente botones y textos
        dict_anterior = TRADUCCIONES.get(codigo_anterior, {})
        dict_nuevo = TRADUCCIONES.get(self.idioma_actual, {})
        
        for widget in self.findChildren(QWidget):
            if isinstance(widget, (QLabel, QPushButton)):
                txt = widget.text()
                for key, val in dict_anterior.items():
                    if txt == val:
                        widget.setText(dict_nuevo.get(key, key))
                        break
            elif isinstance(widget, QLineEdit):
                txt = widget.placeholderText()
                if txt:
                    for key, val in dict_anterior.items():
                        if txt == val:
                            widget.setPlaceholderText(dict_nuevo.get(key, key))
                            break

        # 3. Actualizar los menús desplegables (ComboBoxes) con el nuevo idioma
        self.combo_categoria.blockSignals(True)
        self.combo_categoria.clear()
        self.combo_categoria.addItem(self._t("Todas"))
        for t in TEMATICAS:
            self.combo_categoria.addItem(self._t(t))
        self.combo_categoria.blockSignals(False)

        self.combo_idioma.blockSignals(True)
        self.combo_idioma.clear()
        self.combo_idioma.addItem(self._t("Todos los idiomas"))
        for i in IDIOMAS:
            self.combo_idioma.addItem(self._t(i))
        self.combo_idioma.blockSignals(False)

        self.combo_categoria_redactar.blockSignals(True)
        self.combo_categoria_redactar.clear()
        for t in TEMATICAS:
            self.combo_categoria_redactar.addItem(self._t(t))
        self.combo_categoria_redactar.blockSignals(False)

        self.combo_idioma_publicar.blockSignals(True)
        self.combo_idioma_publicar.clear()
        self.combo_idioma_publicar.addItem(self._t("Automático"))
        for i in IDIOMAS:
            self.combo_idioma_publicar.addItem(self._t(i))
        self.combo_idioma_publicar.blockSignals(False)

        # NUEVO: Refrescar el panel derecho dinámico
        self._renderizar_panel_derecho()

        # 4. Actualizar pestañas
        self.tabs.setTabText(0, self._t("Descubrir"))
        self.tabs.setTabText(1, self._t("Leyendo"))
        self.tabs.setTabText(2, self._t("Redactar"))
        self.tabs.setTabText(3, self._t("Mi espacio"))
        self.tabs.setTabText(4, self._t("Autores"))
        self.tabs.setTabText(5, self._t("Avisos"))
        self.btn_tema.setText(self._t("Modo Oscuro") if not self.is_dark_mode else self._t("Modo Claro"))
        if hasattr(self, 'lbl_colecciones_header'):
            self.lbl_colecciones_header.setText(self._t("<b>📚 Colecciones de la comunidad</b>"))
        if hasattr(self, 'lbl_colecciones_desc'):
            self.lbl_colecciones_desc.setText(self._t("Explora las colecciones temáticas creadas por otros usuarios. Cada colección es una recomendación de lecturas."))
        if hasattr(self, 'btn_col_ant'):
            self.btn_col_ant.setText(self._t("◀ Anterior"))
        if hasattr(self, 'btn_col_sig'):
            self.btn_col_sig.setText(self._t("Siguiente ▶"))
        self._actualizar_paginacion_colecciones()
        if hasattr(self, 'lbl_colecciones_header'):
            self.lbl_colecciones_header.setText(self._t("<b>📚 Colecciones de la comunidad</b>"))
        if hasattr(self, 'lbl_colecciones_desc'):
            self.lbl_colecciones_desc.setText(self._t("Explora las colecciones temáticas creadas por otros usuarios. Cada colección es una recomendación de lecturas."))

        # 5. Actualizar encabezados de tablas
        self.tabla_mis_articulos.setHorizontalHeaderLabels([self._t("Título"), self._t("Serie"), self._t("Acciones")])
        self.tabla_mis_colecciones.setHorizontalHeaderLabels([self._t("Título de la Colección"), self._t("Artículos")])
        if hasattr(self, 'tabla_articulos_autor_ui'):
            self.tabla_articulos_autor_ui.setHorizontalHeaderLabels([self._t("Título"), self._t("Serie")])
        if hasattr(self, 'tabla_colecciones_autor_ui'):
            self.tabla_colecciones_autor_ui.setHorizontalHeaderLabels([self._t("Título de la Colección"), self._t("Artículos")])

        # 6. Refrescar listas y tarjetas
        self._poblar_listas_laterales()
        self._poblar_lista_autores_seguidos()
        self._refrescar_notificaciones()
        self.actualizar_paginacion()
        self._cargar_datos_en_ui()
        if getattr(self, 'autor_perfil_actual', None):
            self._abrir_perfil_autor(self.autor_perfil_actual)

    def _abrir_mi_articulo_desde_tabla(self, row, column):
        item = self.tabla_mis_articulos.item(row, 0)
        if not item: return
        articulo_id = item.data(Qt.ItemDataRole.UserRole)
        if articulo_id and articulo_id in self.datos_db["mis_articulos"]:
            art = self.datos_db["mis_articulos"][articulo_id]
            self.tabs.setCurrentWidget(self.tab_leyendo)
            self.mostrar_articulo_completo(art)

    def _editar_mi_articulo(self, articulo_id):
        if articulo_id not in self.datos_db["mis_articulos"]: return
        art = self.datos_db["mis_articulos"][articulo_id]
        
        self.editando_id = articulo_id 
        self.entrada_titulo_ui.setText(art.get("titulo", ""))
        self.entrada_etiquetas_ui.setText(", ".join(art.get("etiquetas", [])))
        self.combo_categoria_redactar.setCurrentText(self._t(art.get("tematica", "cultura")))
        
        idioma_orig = art.get("idioma", "Español")
        if idioma_orig in IDIOMAS:
            idx = IDIOMAS.index(idioma_orig) + 1
            if idx < self.combo_idioma_publicar.count():
                self.combo_idioma_publicar.setCurrentIndex(idx)
        
        self.versiones_traduccion = art.get("versiones", {}).copy()
        self.idioma_edicion_actual = "original"
        
        self.combo_idioma_edicion.blockSignals(True)
        self.combo_idioma_edicion.clear()
        self.combo_idioma_edicion.addItem(f"{idioma_orig} ({self._t('Original')})", "original")
        for cod in self.versiones_traduccion.keys():
            nombre_nativo = MAPEO_IDIOMAS.get(cod, cod)
            self.combo_idioma_edicion.addItem(nombre_nativo, cod)
        self.combo_idioma_edicion.setCurrentIndex(0)
        self.combo_idioma_edicion.blockSignals(False)
        
        contenido = art.get("contenido", {})
        if "html" in contenido:
            self.texto_redactar.setHtml(contenido["html"])
            self.html_original_edicion = contenido["html"]
        else:
            self.texto_redactar.setPlainText(contenido.get("texto", ""))
            self.html_original_edicion = self.texto_redactar.toHtml()
        self.titulo_original_edicion = art.get("titulo", "")
        self.serie_original_edicion = art.get("serie_nombre", "")
        self._poblar_series_existentes()
        self.entrada_serie_ui.setCurrentText(art.get("serie_nombre", ""))
        self.entrada_serie_num_ui.setValue(int(art.get("serie_parte", 0)))
        self._forzar_tamano_redactar()          

        self.tabs.setCurrentWidget(self.tab_redactar)
        self.btn_publicar.setText(self._t("Guardar cambios"))

    def _agregar_idioma_traduccion(self):
        usados = [self.idioma_edicion_actual] + list(self.versiones_traduccion.keys())
        if "original" in usados: usados.remove("original")
        
        idioma_orig = self.combo_idioma_publicar.currentText()
        usados.append(idioma_orig)
        
        disponibles = [i for i in IDIOMAS if i not in usados]
        
        if not disponibles:
            QMessageBox.information(self, self._t("Info"), self._t("Ya has añadido todos los idiomas disponibles."))
            return
            
        from PyQt6.QtWidgets import QInputDialog
        idioma, ok = QInputDialog.getItem(self, self._t("Añadir traducción"), 
                                          self._t("Selecciona el idioma:"), 
                                          disponibles, 0, False)
        if ok and idioma:
            codigo = next((k for k, v in MAPEO_IDIOMAS.items() if self._t(v) == idioma or v == idioma), None)
            if codigo:
                nombre_nativo = MAPEO_IDIOMAS.get(codigo, codigo)
                self.combo_idioma_edicion.addItem(nombre_nativo, codigo)
                self.combo_idioma_edicion.setCurrentIndex(self.combo_idioma_edicion.count() - 1)

    def _borrar_mi_articulo(self, articulo_id):
        reply = QMessageBox.question(self, self._t("Borrar artículo"), 
                                     self._t("¿Seguro que quieres borrar este artículo permanentemente?\nSe enviará una orden a la red."),
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            self._limpiar_articulo_borrado(articulo_id)
            if self.network:
                self.network.enviar_lapida(articulo_id)
            if self.db:
                self.db.limpiar_espacio_muerto() # <-- NUEVO: Limpia la basura al borrar
            
            if self.articulo_actual and self.articulo_actual["id"] == articulo_id:
                self.tabs.setCurrentWidget(self.tab_descubrir)
                self.articulo_actual = None
                
            QMessageBox.information(self, self._t("Borrado"), self._t("Artículo eliminado correctamente."))

    def _guardar_perfil_ui(self):
        self.datos_db["config"]["nombre_usuario"] = self.entrada_nombre_ui.text().strip()
        self.datos_db["config"]["mi_descripcion"] = self.texto_desc_perfil_ui.toPlainText().strip()
        
        hora_inicio = self.entrada_hora_inicio.text().strip()
        hora_fin = self.entrada_hora_fin.text().strip()
        self.datos_db["config"]["mi_horario"] = f"{hora_inicio} - {hora_fin}"
        
        for aid, art in self.datos_db["mis_articulos"].items():
            art["autor_nombre"] = self.datos_db["config"]["nombre_usuario"]
            art["autor_descripcion"] = self.datos_db["config"]["mi_descripcion"]
            art["autor_horario"] = self.datos_db["config"]["mi_horario"]
            if self.db:
                self.db.cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", 
                                       (aid, json.dumps(art, ensure_ascii=False)))
        
        if self.db:
            self.db.guardar_kv("nombre_usuario", self.datos_db["config"]["nombre_usuario"])
            self.db.guardar_kv("mi_descripcion", self.datos_db["config"]["mi_descripcion"])
            self.db.guardar_kv("mi_horario", self.datos_db["config"]["mi_horario"])
            self.db.conn.commit()
        # Avisar a la red del cambio de perfil
        if self.network:
            perfil_data = {
                "nombre": self.datos_db["config"]["nombre_usuario"],
                "descripcion": self.datos_db["config"]["mi_descripcion"],
                "horario": self.datos_db["config"]["mi_horario"],
                "autores_seguidos": self.datos_db["config"].get("autores_seguidos", [])
            }
            self.network.publicar_perfil(perfil_data)
            
        QMessageBox.information(self, self._t("Perfil"), self._t("Perfil guardado correctamente."))

    def _construir_tab_autores(self):
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(4)
        splitter.setChildrenCollapsible(False)

        # --- PANEL IZQUIERDO (Perfil, Artículos, Seguidos) ---
        panel_izq = QWidget()
        layout_izq = QVBoxLayout(panel_izq)

        self.lbl_nombre_autor_ui = QLabel(self._t("Selecciona un autor"))
        self.lbl_nombre_autor_ui.setStyleSheet("font-size: 24px; font-weight: bold;")
        self.lbl_nombre_autor_ui.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_izq.addWidget(self.lbl_nombre_autor_ui)

        self.lbl_estado_autor_ui = QLabel("")
        self.lbl_estado_autor_ui.setStyleSheet("color: gray; font-style: italic;")
        self.lbl_estado_autor_ui.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout_izq.addWidget(self.lbl_estado_autor_ui)

        self.texto_desc_autor_ui = QTextEdit()
        self.texto_desc_autor_ui.setReadOnly(True)
        self.texto_desc_autor_ui.setMaximumHeight(80)
        layout_izq.addWidget(self.texto_desc_autor_ui)

        btns_autor_layout = QHBoxLayout()
        self.btn_seguir_autor_ui = QPushButton(self._t("Seguir"))
        self.btn_respaldar_autor_ui = QPushButton(self._t("Seguir y Respaldar"))
        self.btn_dejar_seguir_ui = QPushButton(self._t("Dejar de seguir"))
        self.btn_dejar_respaldar_ui = QPushButton(self._t("Dejar de respaldar"))

        self.btn_seguir_autor_ui.clicked.connect(self._seguir_autor_actual)
        self.btn_respaldar_autor_ui.clicked.connect(self._seguir_y_respaldar_actual)
        self.btn_dejar_seguir_ui.clicked.connect(self._dejar_de_seguir)
        self.btn_dejar_respaldar_ui.clicked.connect(self._dejar_de_respaldar)

        btns_autor_layout.addWidget(self.btn_seguir_autor_ui)
        btns_autor_layout.addWidget(self.btn_respaldar_autor_ui)
        btns_autor_layout.addWidget(self.btn_dejar_seguir_ui)
        btns_autor_layout.addWidget(self.btn_dejar_respaldar_ui)
        btns_autor_layout.addStretch()
        layout_izq.addLayout(btns_autor_layout)

        layout_izq.addWidget(QLabel(self._t("Artículos publicados:")))
        self.tabla_articulos_autor_ui = QTableWidget()
        self.tabla_articulos_autor_ui.setColumnCount(2)
        self.tabla_articulos_autor_ui.setHorizontalHeaderLabels([self._t("Título"), self._t("Serie")])
        self.tabla_articulos_autor_ui.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabla_articulos_autor_ui.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabla_articulos_autor_ui.verticalHeader().setVisible(False)
        self.tabla_articulos_autor_ui.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla_articulos_autor_ui.cellDoubleClicked.connect(self._abrir_articulo_desde_tabla_autor)
        layout_izq.addWidget(self.tabla_articulos_autor_ui, stretch=1)

        layout_izq.addWidget(QLabel(self._t("Autores que este usuario sigue:")))
        self.lista_autores_seguidos_ui = QListWidget()
        self.lista_autores_seguidos_ui.itemDoubleClicked.connect(self._abrir_autor_desde_lista)
        layout_izq.addWidget(self.lista_autores_seguidos_ui, stretch=1)

        # --- PANEL DERECHO (Colecciones y series) ---
        panel_der = QWidget()
        layout_der = QVBoxLayout(panel_der)

        _lbl_cs_aut = QLabel(self._t("Colecciones y series"))
        _lbl_cs_aut.setStyleSheet("font-weight: bold;")
        layout_der.addWidget(_lbl_cs_aut)

        layout_der.addWidget(QLabel(self._t("Colecciones")))
        lbl_desc_col_vis = QLabel(self._t("Las colecciones son agrupaciones de artículos de varios autores, como un Reader's Digest personal que se comparte"))
        lbl_desc_col_vis.setWordWrap(True)
        lbl_desc_col_vis.setStyleSheet("color: gray; font-size: 13px; margin-top: 2px; margin-bottom: 10px;")
        layout_der.addWidget(lbl_desc_col_vis)

        self.tabla_colecciones_autor_ui = QTableWidget()
        self.tabla_colecciones_autor_ui.setColumnCount(2)
        self.tabla_colecciones_autor_ui.setHorizontalHeaderLabels([self._t("Título de la Colección"), self._t("Artículos")])
        self.tabla_colecciones_autor_ui.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabla_colecciones_autor_ui.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.tabla_colecciones_autor_ui.verticalHeader().setVisible(False)
        self.tabla_colecciones_autor_ui.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla_colecciones_autor_ui.cellDoubleClicked.connect(self._abrir_coleccion_desde_tabla_autor)
        layout_der.addWidget(self.tabla_colecciones_autor_ui, stretch=1)

        self.btn_epub_col_autor = QPushButton(self._t("Descargar EPUB"))
        self.btn_epub_col_autor.clicked.connect(self._descargar_epub_coleccion_autor_ui)
        layout_der.addWidget(self.btn_epub_col_autor)

        layout_der.addWidget(QLabel(self._t("Series")))
        lbl_desc_ser_vis = QLabel(self._t("Las series son artículos que el autor ha marcado como parte de una continuidad"))
        lbl_desc_ser_vis.setWordWrap(True)
        lbl_desc_ser_vis.setStyleSheet("color: gray; font-size: 13px; margin-top: 2px; margin-bottom: 10px;")
        layout_der.addWidget(lbl_desc_ser_vis)
        self.lista_series_autor_ui = QListWidget()
        self.lista_series_autor_ui.itemDoubleClicked.connect(self._abrir_serie_desde_lista)
        layout_der.addWidget(self.lista_series_autor_ui, stretch=1)

        self.btn_epub_ser_autor = QPushButton(self._t("Descargar EPUB"))
        self.btn_epub_ser_autor.clicked.connect(self._descargar_epub_serie_autor_ui)
        layout_der.addWidget(self.btn_epub_ser_autor)

        splitter.addWidget(panel_izq)
        splitter.addWidget(panel_der)
        splitter.setSizes([700, 500])

        layout_principal = QVBoxLayout(self.tab_autores)
        layout_principal.setContentsMargins(20, 20, 20, 20)
        layout_principal.addWidget(splitter)

    def _abrir_autor_desde_lista(self, item):
        autor_id = item.data(Qt.ItemDataRole.UserRole)
        if autor_id:
            self.tabs.setCurrentWidget(self.tab_autores)
            self._abrir_perfil_autor(autor_id)

    def _abrir_articulo_desde_tabla_autor(self, row, column):
        item = self.tabla_articulos_autor_ui.item(row, 0)
        if not item: return
        art = item.data(Qt.ItemDataRole.UserRole)
        if art:
            self.abrir_articulo(art)

    def _abrir_coleccion_desde_tabla_autor(self, row, column):
        item = self.tabla_colecciones_autor_ui.item(row, 0)
        if not item: return
        col_id = item.data(Qt.ItemDataRole.UserRole)
        if col_id:
            self._abrir_coleccion(col_id)

    def _descargar_epub_coleccion_autor_ui(self):
        sel = self.tabla_colecciones_autor_ui.currentRow()
        if sel < 0:
            QMessageBox.warning(self, self._t("Sin selección"), self._t("Selecciona una colección de la tabla."))
            return
        item = self.tabla_colecciones_autor_ui.item(sel, 0)
        if not item: return
        col_id = item.data(Qt.ItemDataRole.UserRole)
        self._descargar_epub_coleccion_por_id(col_id)

    def _abrir_serie_desde_lista(self, item):
        sn = item.data(Qt.ItemDataRole.UserRole)
        if not sn: return
        candidates = []
        all_arts = list(self.datos_db.get("mis_articulos", {}).values()) + list(self.datos_db.get("articulos_guardados", {}).values()) + self.datos_db["articulos_descubiertos"]
        for art in all_arts:
            if str(art.get("serie_nombre", "")).strip().lower() == sn.strip().lower():
                candidates.append(art)
        if candidates:
            def _ts(a):
                try: return int(str(a.get("id","0")).split("-")[-1])
                except: return 0
            candidates.sort(key=_ts)
            self.abrir_articulo(candidates[0])

    def _poblar_lista_autores_seguidos(self):
        # Solo puebla la lista de "Mi espacio". La lista de la pestaña "Autores"
        # se puebla según el autor que se esté viendo (ver _poblar_seguidos_de_autor).
        if not hasattr(self, 'lista_autores_seguidos_mi_espacio'):
            return
        self.lista_autores_seguidos_mi_espacio.clear()
        
        seguidos = self.datos_db["config"].get("autores_seguidos", [])
        respaldados = self.datos_db["config"].get("autores_respaldados", [])
        
        autores_con_fecha = []
        for autor_id in seguidos:
            ultimo_ts = 0
            for art in self.datos_db["articulos_descubiertos"]:
                if art.get("autor") == autor_id:
                    try:
                        ts = int(art["id"].split("-")[-1])
                        if ts > ultimo_ts: ultimo_ts = ts
                    except: pass
            autores_con_fecha.append((autor_id, ultimo_ts))
            
        autores_con_fecha.sort(key=lambda x: x[1], reverse=True)
        
        for autor_id, _ in autores_con_fecha:
            nombre = self._t("Desconocido")
            if autor_id in self.datos_db.get("perfiles_autores", {}):
                nombre = self.datos_db["perfiles_autores"][autor_id].get("nombre", self._t("Desconocido"))
            
            prefix = "🖫 " if autor_id in respaldados else "👤 "
            item2 = QListWidgetItem(f"{prefix} {nombre}")
            item2.setData(Qt.ItemDataRole.UserRole, autor_id)
            self.lista_autores_seguidos_mi_espacio.addItem(item2)

    def _poblar_seguidos_de_autor(self, autor_id):
        """Puebla la lista 'Autores que este usuario sigue' de la pestaña Autores."""
        if not hasattr(self, 'lista_autores_seguidos_ui'):
            return
        self.lista_autores_seguidos_ui.clear()
        
        if self.network and autor_id == self.network.local_id:
            seguidos = self.datos_db["config"].get("autores_seguidos", [])
            respaldados = self.datos_db["config"].get("autores_respaldados", [])
        else:
            perfil = self.datos_db.get("perfiles_autores", {}).get(autor_id, {})
            seguidos = perfil.get("autores_seguidos", [])
            respaldados = []
        
        for seg_id in seguidos:
            nombre = self._t("Desconocido")
            if seg_id in self.datos_db.get("perfiles_autores", {}):
                nombre = self.datos_db["perfiles_autores"][seg_id].get("nombre", self._t("Desconocido"))
            prefix = "🖫 " if seg_id in respaldados else "👤 "
            item = QListWidgetItem(f"{prefix} {nombre}")
            item.setData(Qt.ItemDataRole.UserRole, seg_id)
            self.lista_autores_seguidos_ui.addItem(item)

    def _dejar_de_respaldar(self):
        autor_id = getattr(self, 'autor_perfil_actual', None)
        if not autor_id: return
        
        if "autores_respaldados" in self.datos_db["config"] and autor_id in self.datos_db["config"]["autores_respaldados"]:
            self.datos_db["config"]["autores_respaldados"].remove(autor_id)
            if self.db: self.db.guardar_kv("autores_respaldados", self.datos_db["config"]["autores_respaldados"])
            self._poblar_lista_autores_seguidos()
            QMessageBox.information(self, self._t("Hecho"), self._t("Has dejado de respaldar a este autor.\nLos artículos guardados se mantienen."))

    def _ver_perfil_actual(self):
        if not self.articulo_actual: return
        autor_id = self.articulo_actual.get("autor")
        if autor_id:
            self.tabs.setCurrentWidget(self.tab_autores)
            self._abrir_perfil_autor(autor_id)

    def _abrir_perfil_autor(self, autor_id, highlight_series=None, highlight_collection=None):
        self.tabs.setCurrentWidget(self.tab_autores)
        self.autor_perfil_actual = autor_id
        nombre = self._t("Desconocido")
        desc = ""
        horario = ""
        es_mio = bool(self.network and autor_id == self.network.local_id)
        if hasattr(self, 'btn_seguir_autor_ui'):
            self.btn_seguir_autor_ui.setVisible(not es_mio)
            self.btn_respaldar_autor_ui.setVisible(not es_mio)
            self.btn_dejar_seguir_ui.setVisible(not es_mio)
            self.btn_dejar_respaldar_ui.setVisible(not es_mio)
        
        if self.network and autor_id == self.network.local_id:
            nombre = self.datos_db["config"].get("nombre_usuario", self._t("Yo"))
            desc = self.datos_db["config"].get("mi_descripcion", "")
            horario = self.datos_db["config"].get("mi_horario", "")
        else:
            if autor_id in self.datos_db.get("perfiles_autores", {}):
                perfil = self.datos_db["perfiles_autores"][autor_id]
                nombre = perfil.get("nombre", self._t("Desconocido"))
                desc = perfil.get("descripcion", "")
                horario = perfil.get("horario", "")

        if self.network and autor_id == self.network.local_id:
            texto_estado = self._t("● Tú (en línea ahora)")
        elif self.network and self.network.local_id and autor_id in self.network.node.peer_ids:
            texto_estado = self._t("● En línea ahora")
        else:
            texto_estado = self._t("○ Desconectado")

        if horario and horario.strip() != "" and horario.strip() != "-":
            texto_estado += f"   |   ◷ {self._t('Suele conectarse:')} {horario}"

        self.lbl_estado_autor_ui.setText(texto_estado)
        self.lbl_nombre_autor_ui.setText(nombre)
        self.texto_desc_autor_ui.setPlainText(desc if desc else self._t("Este autor no ha escrito una descripción."))

        self.tabla_articulos_autor_ui.setRowCount(0)
        row_idx = 0
        for art in self.datos_db["articulos_descubiertos"]:
            if art.get("autor") == autor_id:
                self.tabla_articulos_autor_ui.insertRow(row_idx)
                item_t = QTableWidgetItem(art.get("titulo", self._t("Sin título")))
                item_t.setData(Qt.ItemDataRole.UserRole, art)
                self.tabla_articulos_autor_ui.setItem(row_idx, 0, item_t)
                self.tabla_articulos_autor_ui.setItem(row_idx, 1, QTableWidgetItem(self._serie_traducida(art)))
                row_idx += 1
        
        self.tabla_colecciones_autor_ui.setRowCount(0)
        row_idx = 0
        for cid, c in self.datos_db.get("mis_colecciones", {}).items():
            if c.get("autor") == autor_id:
                self.tabla_colecciones_autor_ui.insertRow(row_idx)
                item_t = QTableWidgetItem(self._coleccion_titulo_para_idioma(c))
                item_t.setData(Qt.ItemDataRole.UserRole, cid)
                self.tabla_colecciones_autor_ui.setItem(row_idx, 0, item_t)
                n_arts = len(c.get("articulos", [])) or c.get("num_articulos", 0)
                self.tabla_colecciones_autor_ui.setItem(row_idx, 1, QTableWidgetItem(str(n_arts)))
                row_idx += 1
        for cid, c in self.datos_db.get("colecciones_descubiertas", {}).items():
            if c.get("autor") == autor_id:
                self.tabla_colecciones_autor_ui.insertRow(row_idx)
                item_t = QTableWidgetItem(self._coleccion_titulo_para_idioma(c))
                item_t.setData(Qt.ItemDataRole.UserRole, cid)
                self.tabla_colecciones_autor_ui.setItem(row_idx, 0, item_t)
                n_arts = len(c.get("articulos", [])) or c.get("num_articulos", 0)
                self.tabla_colecciones_autor_ui.setItem(row_idx, 1, QTableWidgetItem(str(n_arts)))
                row_idx += 1

        self.lista_series_autor_ui.clear()
        series_por_orig = {}
        for art in self.datos_db["articulos_descubiertos"]:
            if art.get("autor") == autor_id and art.get("serie_nombre"):
                sn_orig = str(art.get("serie_nombre", "")).strip()
                if sn_orig:
                    key = sn_orig.lower()
                    if key not in series_por_orig:
                        series_por_orig[key] = {"orig": sn_orig, "arts": []}
                    series_por_orig[key]["arts"].append(art)
        for key, data in series_por_orig.items():
            sn_orig = data["orig"]
            arts = data["arts"]
            sn_display = self._serie_nombre_para_idioma(sn_orig, arts)
            item_s = QListWidgetItem(f"{sn_display} ({len(arts)})")
            item_s.setData(Qt.ItemDataRole.UserRole, sn_orig)
            self.lista_series_autor_ui.addItem(item_s)

        if highlight_series:
            target = str(highlight_series).strip().lower()
            for i in range(self.lista_series_autor_ui.count()):
                it = self.lista_series_autor_ui.item(i)
                if str(it.data(Qt.ItemDataRole.UserRole) or "").strip().lower() == target:
                    self.lista_series_autor_ui.setCurrentItem(it)
                    self.lista_series_autor_ui.scrollToItem(it)
                    break
            for r in range(self.tabla_articulos_autor_ui.rowCount()):
                it = self.tabla_articulos_autor_ui.item(r, 0)
                art_r = it.data(Qt.ItemDataRole.UserRole) if it else None
                if art_r and str(art_r.get("serie_nombre", "")).strip().lower() == target:
                    self.tabla_articulos_autor_ui.selectRow(r)
                    break
        if highlight_collection:
            for r in range(self.tabla_colecciones_autor_ui.rowCount()):
                it = self.tabla_colecciones_autor_ui.item(r, 0)
                if it and it.data(Qt.ItemDataRole.UserRole) == highlight_collection:
                    self.tabla_colecciones_autor_ui.selectRow(r)
                    self.tabla_colecciones_autor_ui.scrollToItem(it)
                    break
        self._poblar_seguidos_de_autor(autor_id)

    def _construir_tab_avisos(self):
        layout = QVBoxLayout(self.tab_avisos)
        layout.setContentsMargins(20, 20, 20, 20)
        
        layout.addWidget(QLabel(self._t("Notificaciones y Avisos")))
        
        self.lista_notificaciones_ui = QListWidget()
        self.lista_notificaciones_ui.itemDoubleClicked.connect(self._abrir_desde_notificacion)
        layout.addWidget(self.lista_notificaciones_ui)

        btn_avisos_layout = QHBoxLayout()
        self.btn_quitar_etiqueta_ui = QPushButton(self._t("Quitarme la etiqueta"))
        self.btn_borrar_aviso_ui = QPushButton(self._t("Borrar aviso"))
        self.btn_limpiar_todos_avisos = QPushButton(self._t("Limpiar bandeja")) # <-- NUEVO
        
        self.btn_quitar_etiqueta_ui.clicked.connect(self._quitar_etiqueta_desde_aviso)
        self.btn_borrar_aviso_ui.clicked.connect(self._borrar_aviso)
        self.btn_limpiar_todos_avisos.clicked.connect(self._limpiar_todos_avisos) # <-- NUEVO
        
        btn_avisos_layout.addWidget(self.btn_quitar_etiqueta_ui)
        btn_avisos_layout.addWidget(self.btn_borrar_aviso_ui)
        btn_avisos_layout.addWidget(self.btn_limpiar_todos_avisos) # <-- NUEVO
        layout.addLayout(btn_avisos_layout)
        
        self._refrescar_notificaciones()

    def _construir_tab_colecciones(self):
        layout = QVBoxLayout(self.tab_colecciones)
        layout.setContentsMargins(20, 20, 20, 20)
        
        self.lbl_colecciones_header = QLabel(self._t("<b>📚 Colecciones de la comunidad</b>"))
        layout.addWidget(self.lbl_colecciones_header)
        self.lbl_colecciones_desc = QLabel(self._t("Explora las colecciones temáticas creadas por otros usuarios. Cada colección es una recomendación de lecturas."))
        self.lbl_colecciones_desc.setWordWrap(True)
        layout.addWidget(self.lbl_colecciones_desc)
        
        self.scroll_colecciones = QScrollArea()
        self.scroll_colecciones.setWidgetResizable(True)
        self.widget_colecciones = QWidget()
        self.layout_colecciones = QVBoxLayout(self.widget_colecciones)
        self.layout_colecciones.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.layout_colecciones.setSpacing(15)
        self.scroll_colecciones.setWidget(self.widget_colecciones)
        layout.addWidget(self.scroll_colecciones, stretch=1)
        
        layout_pag = QHBoxLayout()
        self.btn_col_ant = QPushButton(self._t("◀ Anterior"))
        self.btn_col_ant.clicked.connect(self._pagina_colecciones_anterior)
        layout_pag.addWidget(self.btn_col_ant)
        self.lbl_paginacion_col = QLabel(self._t("Página 1 de 1"))
        self.lbl_paginacion_col.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_paginacion_col.setStyleSheet("font-weight: bold;")
        layout_pag.addWidget(self.lbl_paginacion_col, stretch=1)
        self.btn_col_sig = QPushButton(self._t("Siguiente ▶"))
        self.btn_col_sig.clicked.connect(self._paginacion_colecciones_siguiente)
        layout_pag.addWidget(self.btn_col_sig)
        layout.addLayout(layout_pag)
        
        # Inicializar variables de paginación
        self.pagina_colecciones_actual = 1
        self.colecciones_por_pagina = 20
        
        self._actualizar_paginacion_colecciones()

    def _actualizar_paginacion_colecciones(self):
        if not hasattr(self, 'layout_colecciones'):
            return
        # Limpiar el layout
        for i in reversed(range(self.layout_colecciones.count())):
            widget = self.layout_colecciones.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()
        
        # Obtener colecciones descubiertas (todas, incluidas las propias)
        colecciones = list(self.datos_db.get("mis_colecciones", {}).values()) + list(self.datos_db.get("colecciones_descubiertas", {}).values())
        
        # Ordenar por fecha de creación (más recientes primero)
        def fecha_col(c):
            try:
                return int(c["id"].split("-")[-1])
            except:
                return 0
        colecciones.sort(key=fecha_col, reverse=True)
        
        total = len(colecciones)
        total_pags = max(1, (total + self.colecciones_por_pagina - 1) // self.colecciones_por_pagina)
        
        if self.pagina_colecciones_actual > total_pags: self.pagina_colecciones_actual = total_pags
        if self.pagina_colecciones_actual < 1: self.pagina_colecciones_actual = 1
        
        inicio = (self.pagina_colecciones_actual - 1) * self.colecciones_por_pagina
        fin = inicio + self.colecciones_por_pagina
        
        self.lbl_paginacion_col.setText(self._t("Página {pag} de {total_pags}, mostrando {mostrando} de {total} colecciones").format(
            pag=self.pagina_colecciones_actual, total_pags=total_pags, 
            mostrando=min(total, self.colecciones_por_pagina), total=total))
        
        for col in colecciones[inicio:fin]:
            card = self._crear_tarjeta_coleccion(col)
            self.layout_colecciones.addWidget(card)
    
    def _crear_tarjeta_coleccion(self, col):
        frame = QFrame()
        frame.setObjectName("articleCard")
        frame.setCursor(Qt.CursorShape.PointingHandCursor)
        layout = QVBoxLayout(frame)
        layout.setContentsMargins(20, 20, 20, 20)
        
        titulo = QLabel(f"📚 {self._coleccion_titulo_para_idioma(col)}")
        font = QFont("Helvetica", 16, QFont.Weight.Bold)
        titulo.setFont(font)
        titulo.setWordWrap(True)
        titulo.setCursor(Qt.CursorShape.PointingHandCursor)
        def _open_author_profile(event, c=col):
            if event.button() == Qt.MouseButton.LeftButton:
                self._abrir_perfil_autor(c.get("autor"), highlight_collection=c.get("id"))
            event.accept()
        titulo.mousePressEvent = _open_author_profile
        layout.addWidget(titulo)
        
        autor = col.get('autor_nombre', self._t('Desconocido'))
        num_arts = len(col.get('articulos', [])) or col.get('num_articulos', 0)
        desc = self._coleccion_desc_para_idioma(col)
        
        lbl_meta = QLabel(f"👤 {autor}   |   📄 {num_arts} {self._t('artículos')}")
        lbl_meta.setObjectName("lblAutorFecha")
        layout.addWidget(lbl_meta)
        
        if desc:
            lbl_desc = QLabel(desc)
            lbl_desc.setWordWrap(True)
            lbl_desc.setObjectName("lblSnippet")
            layout.addWidget(lbl_desc)
        
        # Guardar el id de la colección en el frame para el clic
        frame.setProperty("col_id", col["id"])
        frame.mousePressEvent = lambda event, c=col: self._abrir_coleccion(c["id"])
        
        return frame
    
    def _pagina_colecciones_anterior(self):
        if self.pagina_colecciones_actual > 1:
            self.pagina_colecciones_actual -= 1
            self._actualizar_paginacion_colecciones()
    
    def _paginacion_colecciones_siguiente(self):
        self.pagina_colecciones_actual += 1
        self._actualizar_paginacion_colecciones()

    def _refrescar_notificaciones(self):
        if not hasattr(self, 'lista_notificaciones_ui'): return
        self.lista_notificaciones_ui.clear()
        notifs = self.datos_db["config"].get("notificaciones_etiquetas", [])
        
        for notif in notifs:
            tipo = notif.get("tipo", "tag")
            autor_nombre = notif.get("autor_nombre", self._t("Desconocido"))
            titulo_art = notif.get("titulo", "")
            
            if tipo == "tag":
                texto = f"🔔 {self._t('Te etiquetaron en:')} {titulo_art} ({self._t('por')} {autor_nombre})"
            elif tipo == "like":
                texto = f"⭐ {self._t('A {autor} le gustó tu artículo:').format(autor=autor_nombre)} {titulo_art}"
            elif tipo == "seguidor":
                accion = notif.get("accion", "seguir")
                if accion == "respaldar":
                    texto = f"👤 {self._t('{autor} te ha empezado a respaldar').format(autor=autor_nombre)}"
                else:
                    texto = f"👤 {self._t('{autor} te ha empezado a seguir').format(autor=autor_nombre)}"
            elif tipo == "backup":
                texto = f"🛡️ {self._t('{autor} está respaldando tu artículo:').format(autor=autor_nombre)} {titulo_art}"
            elif tipo == "mencion":
                texto = f"📢 {self._t('{autor} te mencionó en:').format(autor=autor_nombre)} {titulo_art}"
            elif tipo == "coleccion":
                texto = f"📚 {self._t('Te incluyeron en la colección:')} {notif.get('coleccion_titulo', '')} - {self._t('Artículo:')} {titulo_art}"
            else:
                texto = titulo_art
                
            item = QListWidgetItem(texto)
            item.setData(Qt.ItemDataRole.UserRole, notif)
            self.lista_notificaciones_ui.addItem(item)

    def _abrir_desde_notificacion(self, item):
        notif = item.data(Qt.ItemDataRole.UserRole)
        if not notif or "articulo_id" not in notif: return
        articulo_id = notif["articulo_id"]
        
        # Buscar en mis artículos, guardados o descubiertos
        art = self.datos_db["mis_articulos"].get(articulo_id) or self.datos_db["articulos_guardados"].get(articulo_id) or next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == articulo_id), None)
        
        if art:
            self.abrir_articulo(art)
        else:
            # Si no lo tenemos, lo pedimos a la red
            self.tabs.setCurrentWidget(self.tab_leyendo)
            self.lbl_titulo_lectura.setText(notif.get("titulo", self._t("Cargando...")))
            self.texto_lectura.setPlainText(self._t("Buscando el artículo en la red..."))
            self.btn_guardar.hide()
            self.btn_editar.hide()
            self.btn_borrar.hide()
            self.btn_seguir.hide()
            self.btn_respaldar.hide()
            self.btn_ver_autor.hide()
            self.lbl_heart.hide()
            self.lbl_count.hide()
            self.btn_quitar_etiqueta.hide()
            
            self.articulo_actual = {"id": articulo_id, "titulo": notif.get("titulo", "")}
            if self.network:
                self.network.pedir_articulo(articulo_id, notif.get("autor"))

    def _cargar_datos_en_ui(self):
        # --- MEZCLAR ARTÍCULOS PROPIOS Y GUARDADOS EN DESCUBRIR ---
        for aid, art in self.datos_db.get("mis_articulos", {}).items():
            if not any(a["id"] == aid for a in self.datos_db["articulos_descubiertos"]):
                self.datos_db["articulos_descubiertos"].append(art)
                
        for aid, art in self.datos_db.get("articulos_guardados", {}).items():
            if not any(a["id"] == aid for a in self.datos_db["articulos_descubiertos"]):
                self.datos_db["articulos_descubiertos"].append(art)
        # -----------------------------------------------------------

        # Cargar las revocaciones persistidas en la memoria de la red
        if self.network and "etiquetas_revocadas" in self.datos_db["config"]:
            for aid, nombres in self.datos_db["config"]["etiquetas_revocadas"].items():
                if aid not in self.network.tags_revocadas:
                    self.network.tags_revocadas[aid] = []
                for n in nombres:
                    if n not in self.network.tags_revocadas[aid]:
                        self.network.tags_revocadas[aid].append(n)
        nombre = self.datos_db["config"].get("nombre_usuario", self._t("Usuario Anónimo"))
        desc = self.datos_db["config"].get("mi_descripcion", "")
        horario_completo = self.datos_db["config"].get("mi_horario", "")
        
        hora_inicio = ""
        hora_fin = ""
        if " - " in horario_completo:
            partes = horario_completo.split(" - ")
            hora_inicio = partes[0]
            hora_fin = partes[1] if len(partes) > 1 else ""
        else:
            hora_inicio = horario_completo
            
        self.entrada_nombre_ui.setText(nombre)
        self.texto_desc_perfil_ui.setPlainText(desc)
        self.entrada_hora_inicio.setText(hora_inicio)
        self.entrada_hora_fin.setText(hora_fin)
        
        self.tabla_mis_articulos.setRowCount(0)
        for i, (aid, art) in enumerate(self.datos_db.get("mis_articulos", {}).items()):
            self.tabla_mis_articulos.insertRow(i)
            item_t = QTableWidgetItem(art.get("titulo", ""))
            item_t.setData(Qt.ItemDataRole.UserRole, aid)
            self.tabla_mis_articulos.setItem(i, 0, item_t)
            self.tabla_mis_articulos.setItem(i, 1, QTableWidgetItem(self._serie_traducida(art)))
            
            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)
            action_layout.setSpacing(5)
            
            btn_edit = QToolButton()
            btn_edit.setIcon(qta.icon('fa5s.edit', color='#005a9e'))
            btn_edit.setToolTip(self._t("Editar artículo"))
            btn_edit.clicked.connect(lambda checked, a_id=aid: self._editar_mi_articulo(a_id))
            
            btn_delete = QToolButton()
            btn_delete.setIcon(qta.icon('fa5s.trash-alt', color='#d9534f'))
            btn_delete.setToolTip(self._t("Borrar artículo"))
            btn_delete.clicked.connect(lambda checked, a_id=aid: self._borrar_mi_articulo(a_id))
            
            action_layout.addWidget(btn_edit)
            action_layout.addWidget(btn_delete)
            action_layout.addStretch()
            self.tabla_mis_articulos.setCellWidget(i, 2, action_widget)

        self.tabla_mis_colecciones.setRowCount(0)
        for i, (cid, col) in enumerate(self.datos_db.get("mis_colecciones", {}).items()):
            self.tabla_mis_colecciones.insertRow(i)
            
            # Columna 0: Título traducido
            item_titulo = QTableWidgetItem(self._coleccion_titulo_para_idioma(col))
            item_titulo.setData(Qt.ItemDataRole.UserRole, cid)
            self.tabla_mis_colecciones.setItem(i, 0, item_titulo)
            
            # Columna 1: Cantidad de artículos
            n_arts = len(col.get("articulos", [])) or col.get("num_articulos", 0)
            self.tabla_mis_colecciones.setItem(i, 1, QTableWidgetItem(str(n_arts)))

        if hasattr(self, 'lista_series_mi_espacio'):
            self.lista_series_mi_espacio.clear()
            series_propias = {}
            for aid, art in self.datos_db.get("mis_articulos", {}).items():
                if art.get("serie_nombre"):
                    sn_orig = str(art.get("serie_nombre", "")).strip()
                    if sn_orig:
                        key = sn_orig.lower()
                        if key not in series_propias:
                            series_propias[key] = {"orig": sn_orig, "arts": []}
                        series_propias[key]["arts"].append(art)
            for key, data in series_propias.items():
                sn_orig = data["orig"]
                arts = data["arts"]
                sn_display = self._serie_nombre_para_idioma(sn_orig, arts)
                item_s = QListWidgetItem(f"{sn_display} ({len(arts)})")
                item_s.setData(Qt.ItemDataRole.UserRole, sn_orig)
                self.lista_series_mi_espacio.addItem(item_s)

        self.lista_series_mi_espacio.clear() if hasattr(self, 'lista_series_mi_espacio') else None
        if hasattr(self, 'lista_series_mi_espacio'):
            series_propias = {}
            for aid, art in self.datos_db.get("mis_articulos", {}).items():
                if art.get("serie_nombre"):
                    sn = str(art.get("serie_nombre", "")).strip()
                    if sn:
                        series_propias.setdefault(sn, []).append(art)
            for sn, arts in series_propias.items():
                item_s = QListWidgetItem(f"{sn} ({len(arts)})")
                item_s.setData(Qt.ItemDataRole.UserRole, sn)
                self.lista_series_mi_espacio.addItem(item_s)

        self.actualizar_paginacion()
        self._poblar_listas_laterales()
        self._poblar_lista_autores_seguidos()
        self._refrescar_notificaciones()
        self._actualizar_barra_espacio()

        # Cargar las revocaciones persistidas en la memoria de la red
        if self.network and "etiquetas_revocadas" in self.datos_db["config"]:
            for aid, nombres in self.datos_db["config"]["etiquetas_revocadas"].items():
                if aid not in self.network.tags_revocadas:
                    self.network.tags_revocadas[aid] = []
                for n in nombres:
                    if n not in self.network.tags_revocadas[aid]:
                        self.network.tags_revocadas[aid].append(n)

        # --- NUEVO: Actualizar los widgets del panel derecho ---
        if hasattr(self, 'lista_top_articulos'): self._actualizar_top_articulos()
        if hasattr(self, 'lista_temas'): self._actualizar_temas_populares()
        if hasattr(self, 'lista_top_autores'): self._actualizar_top_autores()
        if hasattr(self, 'lista_colecciones_destacadas'): self._actualizar_colecciones_destacadas()
        if hasattr(self, 'lista_conversaciones'): self._actualizar_conversaciones()

    def _poblar_listas_laterales(self):
        self.lista_autores_ui.clear()
        for autor_id in self.datos_db["config"].get("autores_seguidos", []):
            nombre = self._t("Desconocido")
            if autor_id in self.datos_db["perfiles_autores"]:
                nombre = self.datos_db["perfiles_autores"][autor_id].get("nombre", self._t("Desconocido"))
            item = QListWidgetItem(f"👤 {nombre}")
            item.setData(Qt.ItemDataRole.UserRole, autor_id)
            self.lista_autores_ui.addItem(item)

        self.lista_guardados_ui.clear()
        for aid, art in self.datos_db["articulos_guardados"].items():
            titulo = art.get("titulo", self._t("Sin título"))
            item = QListWidgetItem(f"🖫 {titulo}")
            item.setData(Qt.ItemDataRole.UserRole, art)
            self.lista_guardados_ui.addItem(item)

        self.lista_recientes_ui.clear()
        seguidos = set(self.datos_db["config"].get("autores_seguidos", []))
        lapidas = self.network.lapidas_locales if self.network else set()
        for art in self.datos_db["articulos_descubiertos"]:
            # Ignorar artículos que el autor ya borró (aunque hayan "revivido" por un sync)
            if art.get("id") in lapidas:
                continue
            if art.get("autor") in seguidos:
                item = QListWidgetItem(f"📄 {art.get('titulo', self._t('Sin título'))}")
                item.setData(Qt.ItemDataRole.UserRole, art)
                self.lista_recientes_ui.addItem(item)

    def _guardar_articulo_actual(self):
        if not self.articulo_actual: return
        
        aid = self.articulo_actual["id"]
        if aid in self.datos_db["articulos_guardados"]:
            QMessageBox.information(self, self._t("Ya guardado"), self._t("Este artículo ya está en tus guardados."))
            return

        art_a_guardar = self.articulo_actual.copy()
        
        # Calcular espacio
        tamano_nuevo = len(json.dumps(art_a_guardar).encode('utf-8')) / (1024 * 1024)
        limite = self.datos_db["config"].get("limite_mb", 100)
        if (self._calcular_espacio_usado() + tamano_nuevo) > limite:
            QMessageBox.critical(self, self._t("Sin espacio"), self._t("Has alcanzado tu límite de almacenamiento. Aumenta el límite o borra artículos."))
            return

        self.datos_db["articulos_guardados"][aid] = art_a_guardar
        
        # --- NUEVO: Sumar el respaldo usando una lista de IDs para no duplicar ---
        for a in self.datos_db["articulos_descubiertos"]:
            if a["id"] == aid:
                if "respaldos_peers" not in a: a["respaldos_peers"] = []
                if self.network.local_id not in a["respaldos_peers"]:
                    a["respaldos_peers"].append(self.network.local_id)
                a["respaldos"] = len(a["respaldos_peers"])
                
                art_a_guardar["respaldos"] = a["respaldos"]
                art_a_guardar["respaldos_peers"] = a["respaldos_peers"]
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", (aid, json.dumps(a, ensure_ascii=False)))
                    self.db.conn.commit()
                break
                
        if aid in self.datos_db.get("mis_articulos", {}):
            if "respaldos_peers" not in self.datos_db["mis_articulos"][aid]: self.datos_db["mis_articulos"][aid]["respaldos_peers"] = []
            if self.network.local_id not in self.datos_db["mis_articulos"][aid]["respaldos_peers"]:
                self.datos_db["mis_articulos"][aid]["respaldos_peers"].append(self.network.local_id)
            self.datos_db["mis_articulos"][aid]["respaldos"] = len(self.datos_db["mis_articulos"][aid]["respaldos_peers"])
            
            art_a_guardar["respaldos"] = self.datos_db["mis_articulos"][aid]["respaldos"]
            art_a_guardar["respaldos_peers"] = self.datos_db["mis_articulos"][aid]["respaldos_peers"]
            if self.db:
                self.db.cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", (aid, json.dumps(self.datos_db["mis_articulos"][aid], ensure_ascii=False)))
                self.db.conn.commit()

        if self.db:
            self.db.guardar_articulo_guardado(art_a_guardar)

        autor = art_a_guardar.get("autor")
        if self.network and autor != self.network.local_id:
            self.network.enviar_save_ping(aid, autor, art_a_guardar.get("respaldos_peers", []))
            self.network.publicar_backup(aid, art_a_guardar.get("respaldos_peers", []))

        self._poblar_listas_laterales()
        self._actualizar_barra_espacio()
        self.btn_guardar.hide()
        self.actualizar_paginacion() # Refresca las tarjetas y el Top
        
        QMessageBox.information(self, self._t("Guardado"), self._t("Artículo añadido a tu lista de guardados.\nAhora ayudas a mantenerlo en la red."))

    def _guardar_respaldo_silencioso(self, art):
        aid = art["id"]
        if aid in self.datos_db["articulos_guardados"]:
            return
        self.datos_db["articulos_guardados"][aid] = art
        if self.db:
            self.db.guardar_articulo_guardado(art)
        self._poblar_listas_laterales()
        self._actualizar_barra_espacio()
        self.lbl_titulo_lectura.setText(f"📥 {self._t('Descargando:')} {art.get('titulo', '')}")
        self.actualizar_paginacion()
        # Reiniciar el timer: si pasan 3 segundos sin nuevos respaldos, se restaura el título
        self.timer_respaldo.start(3000)

    def _restaurar_titulo_lectura(self):
        # Si hay un artículo abierto, restaurar su título. Si no, mostrar el mensaje por defecto.
        if self.articulo_actual and self.articulo_actual.get("titulo"):
            self.lbl_titulo_lectura.setText(self.articulo_actual["titulo"])
        else:
            self.lbl_titulo_lectura.setText(self._t("Doble clic para leer"))

    def _borrar_articulo_guardado(self):
        item_sel = self.lista_guardados_ui.currentItem()
        if not item_sel:
            QMessageBox.warning(self, self._t("Sin selección"), self._t("Selecciona un artículo guardado para borrar."))
            return
            
        art = item_sel.data(Qt.ItemDataRole.UserRole)
        aid = art["id"]
        
        if self.db:
            self.db.cursor.execute("DELETE FROM articulos_guardados WHERE id = ?", (aid,))
            self.db.conn.commit()
            
        if aid in self.datos_db["articulos_guardados"]:
            del self.datos_db["articulos_guardados"][aid]
            
        # --- NUEVO: Restar el respaldo en las listas locales ---
        for a in self.datos_db["articulos_descubiertos"]:
            if a["id"] == aid:
                a["respaldos"] = max(0, a.get("respaldos", 0) - 1)
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", (aid, json.dumps(a, ensure_ascii=False)))
                    self.db.conn.commit()
                break
                
        if aid in self.datos_db.get("mis_articulos", {}):
            self.datos_db["mis_articulos"][aid]["respaldos"] = max(0, self.datos_db["mis_articulos"][aid].get("respaldos", 0) - 1)
            if self.db:
                self.db.cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", (aid, json.dumps(self.datos_db["mis_articulos"][aid], ensure_ascii=False)))
                self.db.conn.commit()
            
        if self.network and art.get("autor") != self.network.local_id:
            self.network.enviar_remove_ping(aid, art.get("autor"))
            
        self._poblar_listas_laterales()
        self.actualizar_paginacion() # Refresca las tarjetas y el Top
        
        if self.articulo_actual and self.articulo_actual["id"] == aid:
            self.btn_guardar.show()

    def _exportar_epub(self):
        if not self.datos_db["articulos_guardados"]:
            QMessageBox.warning(self, self._t("Sin artículos"), self._t("No tienes artículos guardados para exportar."))
            return
            
        ruta, _ = QFileDialog.getSaveFileName(self, self._t("Guardar libro"), "Mi_Blog_P2P.epub", self._t("EPUB (*.epub)"))
        if not ruta: return
        
        try:
            from ebooklib import epub
            libro = epub.EpubBook()
            libro.set_identifier("blogp2p_export")
            libro.set_title(self._t("Colección de Blog P2P"))
            libro.set_language(self.idioma_actual)
            libro.add_author(self.datos_db["config"].get("nombre_usuario", self._t("Anónimo")))

            capitulos = []
            for i, (aid, art) in enumerate(self.datos_db["articulos_guardados"].items()):
                titulo = art["titulo"]
                contenido = art.get("contenido", {})
                html = contenido.get("html", f"<p>{contenido.get('texto', '')}</p>")
                
                c = epub.EpubHtml(title=titulo, file_name=f'cap_{i}.xhtml', lang=self.idioma_actual)
                c.content = f"<h1>{titulo}</h1>{html}"
                libro.add_item(c)
                capitulos.append(c)

            libro.toc = tuple(capitulos)
            libro.add_item(epub.EpubNcx())
            libro.add_item(epub.EpubNav())
            libro.spine = ['nav'] + capitulos
            epub.write_epub(ruta, libro, {})
            QMessageBox.information(self, self._t("Exportado"), self._t("Libro generado con éxito en:\n{ruta}").format(ruta=ruta))
        except Exception as e:
            QMessageBox.critical(self, self._t("Error"), self._t("No se pudo exportar:\n{e}").format(e=e))

    def _dar_me_gusta(self, event):
        if not self.articulo_actual or not self.network: return
            
        aid = self.articulo_actual["id"]
        autor = self.articulo_actual.get("autor")
        
        if autor == self.network.local_id:
            QMessageBox.information(self, self._t("Tu artículo"), self._t("No puedes darle 'Me gusta' a tu propio artículo."))
            return

        likes_actuales = self.articulo_actual.get("likes", [])
        
        if self.network.local_id in likes_actuales:
            likes_actuales.remove(self.network.local_id)
            self.lbl_heart.setStyleSheet("color: grey; font-size: 18px;") 
        else:
            likes_actuales.append(self.network.local_id)
            self.lbl_heart.setStyleSheet("color: #D4AF37; font-size: 20px;") 

        self.articulo_actual["likes"] = likes_actuales
        self.lbl_count.setText(f"({len(likes_actuales)})")

        if self.db:
            self.db.guardar_like(aid, likes_actuales)

        # NUEVO: Actualizar la memoria local para que se vea en Descubrir y en el Top
        for a in self.datos_db["articulos_descubiertos"]:
            if a["id"] == aid:
                a["likes"] = likes_actuales
                break
        if aid in self.datos_db.get("mis_articulos", {}):
            self.datos_db["mis_articulos"][aid]["likes"] = likes_actuales
        if aid in self.datos_db.get("articulos_guardados", {}):
            self.datos_db["articulos_guardados"][aid]["likes"] = likes_actuales

        self.actualizar_paginacion()
        self._actualizar_top_articulos()

        self.network.enviar_like(aid, autor)

    def actualizar_like_en_vivo(self, value):
        aid = value.get("id")
        peer = value.get("peer")
        if not aid or not peer: return
        
        # 1. Actualizar en descubiertos
        for a in self.datos_db["articulos_descubiertos"]:
            if a["id"] == aid:
                if "likes" not in a: a["likes"] = []
                if peer not in a["likes"]:
                    a["likes"].append(peer)
                    if self.db:
                        self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", (aid, json.dumps(a, ensure_ascii=False)))
                        self.db.conn.commit()
                break
                
        # 2. Actualizar artículo actual si está abierto
        if self.articulo_actual and self.articulo_actual["id"] == aid:
            if peer not in self.articulo_actual.get("likes", []):
                self.articulo_actual["likes"].append(peer)
                self.lbl_count.setText(f"({len(self.articulo_actual['likes'])})")
                
        # 3. NUEVO: Si el artículo es MÍO, notificar el "Me gusta"
        if aid in self.datos_db["mis_articulos"]:
            nombre_peer = self.datos_db["perfiles_autores"].get(peer, {}).get("nombre", self._t("Alguien"))
            titulo_art = self.datos_db["mis_articulos"][aid].get("titulo", self._t("tu artículo"))
            notif = {
                "tipo": "like",
                "articulo_id": aid,
                "titulo": titulo_art,
                "autor": peer,
                "autor_nombre": nombre_peer
            }
            if "notificaciones_etiquetas" not in self.datos_db["config"]:
                self.datos_db["config"]["notificaciones_etiquetas"] = []
            # Evitar notificaciones duplicadas del mismo peer
            if not any(n.get("tipo") == "like" and n.get("autor") == peer and n.get("articulo_id") == aid for n in self.datos_db["config"]["notificaciones_etiquetas"]):
                self.datos_db["config"]["notificaciones_etiquetas"].append(notif)
                if self.db: self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])
                self._refrescar_notificaciones()
                self.tabs.setTabText(5, self._t("Avisos (¡Nuevo!)"))
                
        self.actualizar_paginacion()
        self._actualizar_top_articulos()

    def _logica_seguir(self, respaldar=False):
        autor_id = getattr(self, 'autor_perfil_actual', None)
        if not autor_id and self.articulo_actual:
            autor_id = self.articulo_actual.get("autor")
            
        if not autor_id or not self.network or autor_id == self.network.local_id: 
            QMessageBox.warning(self, self._t("Error"), self._t("No se pudo identificar al autor."))
            return

        # 1. Guardar el perfil del autor en la base de datos local
        if "perfiles_autores" not in self.datos_db: self.datos_db["perfiles_autores"] = {}
        if autor_id not in self.datos_db["perfiles_autores"]:
            nombre = self._t("Desconocido")
            if self.articulo_actual and self.articulo_actual.get("autor") == autor_id:
                nombre = self.articulo_actual.get("autor_nombre", self._t("Desconocido"))
            self.datos_db["perfiles_autores"][autor_id] = {"nombre": nombre}
            if self.db:
                self.db.cursor.execute("INSERT OR REPLACE INTO perfiles (id, datos) VALUES (?, ?)", 
                                       (autor_id, json.dumps(self.datos_db["perfiles_autores"][autor_id], ensure_ascii=False)))
                self.db.conn.commit()

        # 2. Guardar en Autores Seguidos
        if "autores_seguidos" not in self.datos_db["config"]: 
            self.datos_db["config"]["autores_seguidos"] = []
        
        if autor_id not in self.datos_db["config"]["autores_seguidos"]:
            self.datos_db["config"]["autores_seguidos"].append(autor_id)
            if self.db: 
                self.db.guardar_kv("autores_seguidos", self.datos_db["config"]["autores_seguidos"])
        
        # Asegurar que el perfil del autor esté en la lista (aunque sea con nombre desconocido)
        if autor_id not in self.datos_db["perfiles_autores"]:
            self.datos_db["perfiles_autores"][autor_id] = {"nombre": self._t("Cargando...")}

        # 3. Guardar en Autores Respaldados y pedir artículos
        if respaldar:
            if "autores_respaldados" not in self.datos_db["config"]: 
                self.datos_db["config"]["autores_respaldados"] = []
            
            if autor_id not in self.datos_db["config"]["autores_respaldados"]:
                self.datos_db["config"]["autores_respaldados"].append(autor_id)
                if self.db: 
                    self.db.guardar_kv("autores_respaldados", self.datos_db["config"]["autores_respaldados"])
                QMessageBox.information(self, self._t("Respaldando"), self._t("Has empezado a respaldar a este autor.\nSus artículos se descargarán automáticamente."))
            
            # Pedir los artículos que ya conocemos (silenciosamente)
            for art in self.datos_db["articulos_descubiertos"]:
                if art.get("autor") == autor_id and art["id"] not in self.datos_db["articulos_guardados"]:
                    self.network.pedir_articulo(art["id"], autor_id, es_respaldo=True)
            
            # Solicitar el catálogo completo al autor para descubrir artículos nuevos
            try:
                self.network.node.send_json(autor_id, "sync_request", {
                    "lapidas": [], "is_reply": False, "tags_revocadas": self.network.tags_revocadas
                })
            except Exception:
                pass
            
            # Mostrar estado visual en "Leyendo"
            nombre_autor = self.datos_db["perfiles_autores"].get(autor_id, {}).get("nombre", self._t("autor"))
            self.lbl_titulo_lectura.setText(f"📥 {self._t('Descargando artículos de')} {nombre_autor}...")
            self.tabs.setCurrentWidget(self.tab_leyendo)

        # 4. Avisar a la red (follow_ping)
        tipo = "respaldar" if respaldar else "seguir"
        self.network.publicar_follow_ping(autor_id, {
            "nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo")),
            "descripcion": self.datos_db["config"].get("mi_descripcion", ""),
            "tipo": tipo
        })
        
        # 5. Republicar el perfil para que otros vean nuestra lista actualizada
        if self.network:
            self.network.publicar_perfil({
                "nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo")),
                "descripcion": self.datos_db["config"].get("mi_descripcion", ""),
                "horario": self.datos_db["config"].get("mi_horario", ""),
                "autores_seguidos": self.datos_db["config"].get("autores_seguidos", [])
            })
        
        self._poblar_listas_laterales()
        self._poblar_lista_autores_seguidos()
        if getattr(self, 'autor_perfil_actual', None):
            self._poblar_seguidos_de_autor(self.autor_perfil_actual)

    def _seguir_autor_actual(self):
        self._logica_seguir(respaldar=False)

    def _seguir_y_respaldar_actual(self):
        self._logica_seguir(respaldar=True)

    def _dejar_de_seguir(self):
        autor_id = getattr(self, 'autor_perfil_actual', None)
        if not autor_id and self.articulo_actual:
            autor_id = self.articulo_actual.get("autor")
            
        if not autor_id: return

        if "autores_seguidos" in self.datos_db["config"] and autor_id in self.datos_db["config"]["autores_seguidos"]:
            self.datos_db["config"]["autores_seguidos"].remove(autor_id)
            if self.db: self.db.guardar_kv("autores_seguidos", self.datos_db["config"]["autores_seguidos"])
            
        if "autores_respaldados" in self.datos_db["config"] and autor_id in self.datos_db["config"]["autores_respaldados"]:
            self.datos_db["config"]["autores_respaldados"].remove(autor_id)
            if self.db: self.db.guardar_kv("autores_respaldados", self.datos_db["config"]["autores_respaldados"])

        if self.network:
            self.network.publicar_perfil({
                "nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo")),
                "descripcion": self.datos_db["config"].get("mi_descripcion", ""),
                "horario": self.datos_db["config"].get("mi_horario", ""),
                "autores_seguidos": self.datos_db["config"].get("autores_seguidos", [])
            })
        self._poblar_listas_laterales()
        self._poblar_lista_autores_seguidos()
        if getattr(self, 'autor_perfil_actual', None):
            self._poblar_seguidos_de_autor(self.autor_perfil_actual)
        QMessageBox.information(self, self._t("Hecho"), self._t("Has dejado de seguir/respaldar a este autor."))

    def recibir_nuevo_articulo(self, art):
        # 1. Detección local de etiquetas
        if "autor" in art and art["autor"]:
            mi_nombre = self.datos_db["config"].get("nombre_usuario", "").strip().lower()
            etiquetas_articulo = [e.strip().lower() for e in art.get("etiquetas", [])]
            
            if mi_nombre and mi_nombre in etiquetas_articulo and art["autor"] != self.network.local_id:
                notif = {
                    "articulo_id": art["id"], "titulo": art["titulo"],
                    "autor": art["autor"], "autor_nombre": art.get("autor_nombre", self._t("Desconocido"))
                }
                if "notificaciones_etiquetas" not in self.datos_db["config"]:
                    self.datos_db["config"]["notificaciones_etiquetas"] = []
                
                if not any(n.get("articulo_id") == notif["articulo_id"] for n in self.datos_db["config"]["notificaciones_etiquetas"]):
                    self.datos_db["config"]["notificaciones_etiquetas"].append(notif)
                    if self.db: self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])
                
                self._refrescar_notificaciones()
                self.tabs.setTabText(5, self._t("Avisos (¡Nuevo!)"))

        # 2. Revocación de etiqueta
        if art.get("is_tag_revoked"):
            data = art["data"]
            aid = data.get("id")
            nombre = data.get("nombre_a_quitar")
            
            # NUEVO: Guardar la revocación en la base de datos local para que sea permanente
            if "etiquetas_revocadas" not in self.datos_db["config"]:
                self.datos_db["config"]["etiquetas_revocadas"] = {}
            if aid not in self.datos_db["config"]["etiquetas_revocadas"]:
                self.datos_db["config"]["etiquetas_revocadas"][aid] = []
            if nombre not in self.datos_db["config"]["etiquetas_revocadas"][aid]:
                self.datos_db["config"]["etiquetas_revocadas"][aid].append(nombre)
                if self.db:
                    self.db.guardar_kv("etiquetas_revocadas", self.datos_db["config"]["etiquetas_revocadas"])

            # A) Si yo soy el autor, actualizo mi artículo original y lo vuelvo a publicar (IGNORANDO MAYÚSCULAS)
            if aid in self.datos_db["mis_articulos"]:
                etiquetas_actuales = self.datos_db["mis_articulos"][aid].get("etiquetas", [])
                etiquetas_filtradas = [e for e in etiquetas_actuales if e.strip().lower() != nombre.strip().lower()]
                
                if len(etiquetas_filtradas) != len(etiquetas_actuales):
                    self.datos_db["mis_articulos"][aid]["etiquetas"] = etiquetas_filtradas
                    if self.db:
                        self.db.cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", 
                                               (aid, json.dumps(self.datos_db["mis_articulos"][aid], ensure_ascii=False)))
                        self.db.conn.commit()
                    
                    # RE-PUBLICAR EL ARTÍCULO CORREGIDO A LA RED (CON TEXTO COMPLETO)
                    art_original = self.datos_db["mis_articulos"][aid].copy()
                    art_original["is_update"] = True
                    art_original["host"] = self.network.obtener_ip_local()
                    art_original["port"] = self.network.obtener_puerto()
                    
                    # Firmar solo los datos inmutables
                    datos_firma = {
                        "id": art_original["id"], "titulo": art_original["titulo"], "autor": art_original["autor"],
                        "etiquetas": art_original.get("etiquetas", []), "tematica": art_original.get("tematica", ""),
                        "idioma": art_original.get("idioma", ""), "contenido_html": art_original.get("contenido", {}).get("html", "")
                    }
                    art_original["llave"] = self.network.llave_publica
                    art_original["firma"] = self.network._firmar_mensaje(datos_firma)
                    
                    self.network.publicar_articulo(art_original)
            # B) Actualizar la vista local en todos los listados (IGNORANDO MAYÚSCULAS)
            for a in self.datos_db["articulos_descubiertos"]:
                if a["id"] == aid:
                    a["etiquetas"] = [e for e in a.get("etiquetas", []) if e.strip().lower() != nombre.strip().lower()]
            
            if aid in self.datos_db["articulos_guardados"]:
                self.datos_db["articulos_guardados"][aid]["etiquetas"] = [
                    e for e in self.datos_db["articulos_guardados"][aid].get("etiquetas", []) if e.strip().lower() != nombre.strip().lower()
                ]
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO articulos_guardados (id, datos) VALUES (?, ?)", 
                                           (aid, json.dumps(self.datos_db["articulos_guardados"][aid], ensure_ascii=False)))
                    self.db.conn.commit()

            # REFRESCAR LA PANTALLA AL INSTANTE (Para que el autor vea desaparecer la etiqueta)
            self.actualizar_paginacion()
            if self.articulo_actual and self.articulo_actual["id"] == aid:
                self.mostrar_articulo_completo(self.articulo_actual)
            return

        # 3. Avisos de seguidores
        # 2.5 Notificaciones de etiquetas (NUEVO: Evita el KeyError)
        if art.get("is_tag_notification"):
            data = art.get("data", {})
            if data.get("es_mencion"):
                notif = {
                    "tipo": "mencion",
                    "articulo_id": data.get("articulo_id"),
                    "titulo": data.get("titulo", ""),
                    "autor": data.get("autor"),
                    "autor_nombre": data.get("autor_nombre", self._t("Desconocido"))
                }
                if "notificaciones_etiquetas" not in self.datos_db["config"]:
                    self.datos_db["config"]["notificaciones_etiquetas"] = []
                self.datos_db["config"]["notificaciones_etiquetas"].append(notif)
                if self.db: self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])
                self._refrescar_notificaciones()
                self.tabs.setTabText(5, self._t("Avisos (¡Nuevo!)"))
            return

        # 2.55 Anuncios de colecciones (pestaña "Colecciones de la comunidad")
        if art.get("is_coleccion_anuncio"):
            data = art["data"]
            col_id = data.get("id")
            if col_id and col_id not in self.datos_db["mis_colecciones"]:
                existing = self.datos_db["colecciones_descubiertas"].get(col_id, {})
                self.datos_db["colecciones_descubiertas"][col_id] = {
                    "id": col_id,
                    "titulo": data.get("titulo", existing.get("titulo", "")),
                    "descripcion": data.get("descripcion", existing.get("descripcion", "")),
                    "autor": data.get("autor", existing.get("autor", "")),
                    "autor_nombre": data.get("autor_nombre", existing.get("autor_nombre", self._t("Anónimo"))),
                    "num_articulos": data.get("num_articulos", existing.get("num_articulos", 0)),
                    "idioma": data.get("idioma", existing.get("idioma", "Español")),
                    "versiones": data.get("versiones", existing.get("versiones", {})),
                    "articulos": existing.get("articulos", [])
                }
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO colecciones (id, datos, es_propia) VALUES (?, ?, 0)", 
                                           (col_id, json.dumps(self.datos_db["colecciones_descubiertas"][col_id], ensure_ascii=False)))
                    self.db.conn.commit()
                self._actualizar_paginacion_colecciones()
            return

        if art.get("is_coleccion_completa"):
            data = art["data"]
            col_id = data.get("id")
            if col_id and col_id in self.datos_db["colecciones_descubiertas"]:
                existing = self.datos_db["colecciones_descubiertas"][col_id]
                existing["articulos"] = data.get("articulos", [])
                existing["titulo"] = data.get("titulo", existing.get("titulo", ""))
                existing["descripcion"] = data.get("descripcion", existing.get("descripcion", ""))
                existing["autor"] = data.get("autor", existing.get("autor", ""))
                existing["autor_nombre"] = data.get("autor_nombre", existing.get("autor_nombre", self._t("Anónimo")))
                existing["num_articulos"] = data.get("num_articulos", len(existing["articulos"]))
                existing["idioma"] = data.get("idioma", existing.get("idioma", "Español"))
                existing["versiones"] = data.get("versiones", existing.get("versiones", {}))
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO colecciones (id, datos, es_propia) VALUES (?, ?, 0)",
                                           (col_id, json.dumps(existing, ensure_ascii=False)))
                    self.db.conn.commit()
                self._actualizar_paginacion_colecciones()
                if self.coleccion_actual and self.coleccion_actual.get("id") == col_id:
                    self.coleccion_actual = existing
                    self.indice_coleccion = 0
                    self._prefetch_coleccion_articulos(existing)
                    self._nav_ir_a_articulo()
                if getattr(self, '_pending_epub_col_id', None) == col_id:
                    self._pending_epub_col_id = None
                    self._descargar_epub_coleccion_por_id(col_id)
            return

        if art.get("is_coleccion_completa"):
            data = art["data"]
            col_id = data.get("id")
            if col_id and col_id in self.datos_db["colecciones_descubiertas"]:
                self.datos_db["colecciones_descubiertas"][col_id]["articulos"] = data.get("articulos", [])
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO colecciones (id, datos, es_propia) VALUES (?, ?, 0)",
                                           (col_id, json.dumps(self.datos_db["colecciones_descubiertas"][col_id], ensure_ascii=False)))
                    self.db.conn.commit()
                self._actualizar_paginacion_colecciones()
                if self.coleccion_actual and self.coleccion_actual.get("id") == col_id:
                    self.coleccion_actual = self.datos_db["colecciones_descubiertas"][col_id]
                    self.indice_coleccion = 0
                    self._nav_ir_a_articulo()
            return

        # 2.6 Notificaciones de colecciones
        if art.get("is_collection_notification"):
            data = art["data"]
            notif = {
                "tipo": "coleccion",
                "articulo_id": data.get("articulo_id"),
                "titulo": data.get("titulo", ""),
                "coleccion_titulo": data.get("coleccion_titulo", ""),
                "autor": data.get("autor"),
                "autor_nombre": data.get("autor_nombre", self._t("Desconocido"))
            }
            if "notificaciones_etiquetas" not in self.datos_db["config"]:
                self.datos_db["config"]["notificaciones_etiquetas"] = []
            self.datos_db["config"]["notificaciones_etiquetas"].append(notif)
            if self.db:
                self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])
            self._refrescar_notificaciones()
            self.tabs.setTabText(5, self._t("Avisos (¡Nuevo!)"))
            return
        if art.get("is_follow_ping"):
            notif = {
                "tipo": "seguidor",
                "titulo": "",
                "autor_nombre": art.get('nombre', self._t("Desconocido")),
                "accion": art.get('tipo', 'seguir')
            }
            if "notificaciones_etiquetas" not in self.datos_db["config"]:
                self.datos_db["config"]["notificaciones_etiquetas"] = []
            self.datos_db["config"]["notificaciones_etiquetas"].append(notif)
            if self.db: self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])
            self._refrescar_notificaciones()
            return

        # 4. Avisos de respaldos
        if art.get("is_ping"):
            aid = art["id"]
            tipo = art.get("tipo")
            peer = art.get("peer")
            peers_remotos = art.get("respaldos_peers", [])
            
            # 1. Actualizar en descubiertos
            for a in self.datos_db["articulos_descubiertos"]:
                if a["id"] == aid:
                    if "respaldos_peers" not in a: a["respaldos_peers"] = []
                    if tipo == "save":
                        if peer not in a["respaldos_peers"]: a["respaldos_peers"].append(peer)
                        for p in peers_remotos:
                            if p not in a["respaldos_peers"]: a["respaldos_peers"].append(p)
                    elif tipo == "remove":
                        if peer in a["respaldos_peers"]: a["respaldos_peers"].remove(peer)
                    a["respaldos"] = len(a["respaldos_peers"])
                    if self.db:
                        self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", (aid, json.dumps(a, ensure_ascii=False)))
                        self.db.conn.commit()
                    break
                    
            # 2. Actualizar en mis_articulos
            if aid in self.datos_db.get("mis_articulos", {}):
                a = self.datos_db["mis_articulos"][aid]
                if "respaldos_peers" not in a: a["respaldos_peers"] = []
                if tipo == "save":
                    if peer not in a["respaldos_peers"]: a["respaldos_peers"].append(peer)
                    for p in peers_remotos:
                        if p not in a["respaldos_peers"]: a["respaldos_peers"].append(p)
                elif tipo == "remove":
                    if peer in a["respaldos_peers"]: a["respaldos_peers"].remove(peer)
                a["respaldos"] = len(a["respaldos_peers"])
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", (aid, json.dumps(a, ensure_ascii=False)))
                    self.db.conn.commit()

            # 3. Actualizar en guardados
            if aid in self.datos_db.get("articulos_guardados", {}):
                a = self.datos_db["articulos_guardados"][aid]
                if "respaldos_peers" not in a: a["respaldos_peers"] = []
                if tipo == "save":
                    if peer not in a["respaldos_peers"]: a["respaldos_peers"].append(peer)
                    for p in peers_remotos:
                        if p not in a["respaldos_peers"]: a["respaldos_peers"].append(p)
                elif tipo == "remove":
                    if peer in a["respaldos_peers"]: a["respaldos_peers"].remove(peer)
                a["respaldos"] = len(a["respaldos_peers"])
                if self.db: self.db.guardar_articulo_guardado(a)

            # 4. Actualizar la vista de lectura
            if self.articulo_actual and self.articulo_actual["id"] == aid:
                a = self.articulo_actual
                if "respaldos_peers" not in a: a["respaldos_peers"] = []
                if tipo == "save":
                    if peer not in a["respaldos_peers"]: a["respaldos_peers"].append(peer)
                    for p in peers_remotos:
                        if p not in a["respaldos_peers"]: a["respaldos_peers"].append(p)
                elif tipo == "remove":
                    if peer in a["respaldos_peers"]: a["respaldos_peers"].remove(peer)
                a["respaldos"] = len(a["respaldos_peers"])
                self.mostrar_articulo_completo(a)

            # 5. NUEVO: Notificar al autor si es un respaldo nuevo
            if tipo == "save" and aid in self.datos_db["mis_articulos"]:
                nombre_peer = self.datos_db["perfiles_autores"].get(peer, {}).get("nombre", self._t("Alguien"))
                titulo_art = self.datos_db["mis_articulos"][aid].get("titulo", self._t("tu artículo"))
                notif = {
                    "tipo": "backup",
                    "articulo_id": aid,
                    "titulo": titulo_art,
                    "autor": peer,
                    "autor_nombre": nombre_peer
                }
                if "notificaciones_etiquetas" not in self.datos_db["config"]:
                    self.datos_db["config"]["notificaciones_etiquetas"] = []
                if not any(n.get("tipo") == "backup" and n.get("autor") == peer and n.get("articulo_id") == aid for n in self.datos_db["config"]["notificaciones_etiquetas"]):
                    self.datos_db["config"]["notificaciones_etiquetas"].append(notif)
                    if self.db: self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])
                    self._refrescar_notificaciones()
                    self.tabs.setTabText(5, self._t("Avisos (¡Nuevo!)"))
                
            self.actualizar_paginacion()
            return

        # 5. Actualización de perfil
        if art.get("is_profile_update"):
            if self.articulo_actual and self.articulo_actual.get("autor") == art["data"]["autor"]:
                self._abrir_perfil_autor(art["data"]["autor"])
            return

        # 6. Artículos nuevos normales
        if "autor" in art and art["autor"]:
            autor_id = art["autor"]
            if "perfiles_autores" not in self.datos_db:
                self.datos_db["perfiles_autores"] = {}
            if autor_id not in self.datos_db["perfiles_autores"]:
                self.datos_db["perfiles_autores"][autor_id] = {}
            
            if "autor_nombre" in art: 
                self.datos_db["perfiles_autores"][autor_id]["nombre"] = art["autor_nombre"]
            if "autor_descripcion" in art: 
                self.datos_db["perfiles_autores"][autor_id]["descripcion"] = art["autor_descripcion"]
            if "autor_horario" in art: 
                self.datos_db["perfiles_autores"][autor_id]["horario"] = art["autor_horario"]

            if self.db:
                self.db.cursor.execute("INSERT OR REPLACE INTO perfiles (id, datos) VALUES (?, ?)", 
                                       (autor_id, json.dumps(self.datos_db["perfiles_autores"][autor_id], ensure_ascii=False)))
                self.db.conn.commit()

        # --- FILTRO DE SEGURIDAD AL ENTRAR (Ignorando mayúsculas/minúsculas) ---
        aid = art["id"]
        revocadas = self.network.tags_revocadas.get(aid, []) if self.network else []
        if revocadas:
            revocadas_lower = [r.strip().lower() for r in revocadas]
            art["etiquetas"] = [e for e in art.get("etiquetas", []) if e.strip().lower() not in revocadas_lower]

        # NUEVO: Fusionar datos globales (Likes y Respaldos) al sincronizar
        existing_idx = next((i for i, a in enumerate(self.datos_db["articulos_descubiertos"]) if a["id"] == aid), None)
        
        if existing_idx is not None:
            existing = self.datos_db["articulos_descubiertos"][existing_idx]
            if "likes" not in art: art["likes"] = []
            for like_peer in existing.get("likes", []):
                if like_peer not in art["likes"]: art["likes"].append(like_peer)
            if "respaldos_peers" not in art: art["respaldos_peers"] = []
            for save_peer in existing.get("respaldos_peers", []):
                if save_peer not in art["respaldos_peers"]: art["respaldos_peers"].append(save_peer)
            art["respaldos"] = len(art["respaldos_peers"])
            
            # NUEVO: Si el artículo es una actualización y trae contenido, lo usamos.
            # Si es un anuncio ligero (sin contenido), preservamos el que ya teníamos.
            if art.get("is_update") and art.get("contenido"):
                pass # Usamos el nuevo contenido
            elif "contenido" not in art or not art["contenido"]:
                art["contenido"] = existing.get("contenido", {})
                
            self.datos_db["articulos_descubiertos"][existing_idx] = art
        else:
            if "likes" not in art: art["likes"] = []
            if "respaldos_peers" not in art: art["respaldos_peers"] = []
            art["respaldos"] = len(art["respaldos_peers"])
            self.datos_db["articulos_descubiertos"].append(art)
            
        # Sincronizar también con mis_articulos y guardados si el artículo está allí
        for lista in ["mis_articulos", "articulos_guardados"]:
            if aid in self.datos_db.get(lista, {}):
                local_art = self.datos_db[lista][aid]
                if "likes" not in art: art["likes"] = []
                for like_peer in local_art.get("likes", []):
                    if like_peer not in art["likes"]: art["likes"].append(like_peer)
                if "respaldos_peers" not in art: art["respaldos_peers"] = []
                for save_peer in local_art.get("respaldos_peers", []):
                    if save_peer not in art["respaldos_peers"]: art["respaldos_peers"].append(save_peer)
                art["respaldos"] = len(art["respaldos_peers"])
                
                # NUEVO: Si el artículo entrante no tiene contenido, conservar el local
                if "contenido" not in art or not art["contenido"]:
                    art["contenido"] = local_art.get("contenido", {})
                    
                self.datos_db[lista][aid] = art

        if self.db:
            self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", (aid, json.dumps(art, ensure_ascii=False)))
            if aid in self.datos_db.get("mis_articulos", {}):
                self.db.cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", (aid, json.dumps(self.datos_db["mis_articulos"][aid], ensure_ascii=False)))
            if aid in self.datos_db.get("articulos_guardados", {}):
                self.db.guardar_articulo_guardado(self.datos_db["articulos_guardados"][aid])
            self.db.conn.commit()
        # AUTO-RESPALDO: Si sigo y respaldo a este autor, descargar el artículo automáticamente
        if "autor" in art and art.get("autor") and not art.get("contenido"):
            autor_id = art["autor"]
            if autor_id in self.datos_db["config"].get("autores_respaldados", []):
                if aid not in self.datos_db.get("articulos_guardados", {}) or not self.datos_db["articulos_guardados"][aid].get("contenido"):
                    self.network.pedir_articulo(aid, autor_id, es_respaldo=True)
            
        self.actualizar_paginacion()
        self._poblar_listas_laterales()
        if self.articulo_actual and self.articulo_actual["id"] == aid:
            # NUEVO: Buscar el artículo actualizado con contenido en las listas locales
            art_actualizado = next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == aid), None)
            if not art_actualizado:
                art_actualizado = self.datos_db.get("mis_articulos", {}).get(aid) or self.datos_db.get("articulos_guardados", {}).get(aid)
            
            if art_actualizado:
                self.articulo_actual = art_actualizado
                self.mostrar_articulo_completo(self.articulo_actual)
            else:
                self.mostrar_articulo_completo(art)

    def _limpiar_articulo_borrado(self, aid):
        # 1. Limpiar de la memoria
        self.datos_db["articulos_descubiertos"] = [a for a in self.datos_db["articulos_descubiertos"] if a["id"] != aid]
        if aid in self.datos_db["mis_articulos"]:
            del self.datos_db["mis_articulos"][aid]
        if aid in self.datos_db["articulos_guardados"]:
            del self.datos_db["articulos_guardados"][aid]
            
        # 2. Limpiar de la base de datos
        if self.db:
            self.db.cursor.execute("DELETE FROM articulos_propios WHERE id = ?", (aid,))
            self.db.cursor.execute("DELETE FROM articulos_descubiertos WHERE id = ?", (aid,))
            self.db.cursor.execute("DELETE FROM articulos_guardados WHERE id = ?", (aid,))
            self.db.conn.commit()
            
        # 3. Actualizar la interfaz
        self._cargar_datos_en_ui()
        self._poblar_listas_laterales()  # <-- NUEVO: Actualizar "Recientes de seguidos"
        self.actualizar_paginacion()
        
        # 4. Si estábamos leyendo el artículo borrado, limpiamos la pantalla
        if self.articulo_actual and self.articulo_actual["id"] == aid:
            self.texto_lectura.clear()
            self.lbl_titulo_lectura.setText(self._t("Doble clic para leer"))
            self.articulo_actual = None

    def _coincide_idioma(self, articulo, idioma_filtro_name):
        """idioma_filtro_name es un nombre canónico de IDIOMAS, p.ej. 'English'."""
        codigo_filtro = next((cod for cod, nom in MAPEO_IDIOMAS.items()
                              if nom == idioma_filtro_name), None)
        idioma_articulo = articulo.get("idioma", "Español")
        if idioma_articulo == idioma_filtro_name:
            return True
        if codigo_filtro and idioma_articulo == codigo_filtro:
            return True
        versiones = articulo.get("versiones", {})
        for cod in versiones.keys():
            if MAPEO_IDIOMAS.get(cod, cod) == idioma_filtro_name:
                return True
            if cod == codigo_filtro:
                return True
        return False

    def actualizar_paginacion(self):
        for i in reversed(range(self.layout_tarjetas.count())): 
            widget = self.layout_tarjetas.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        art_filtrados = [a for a in self.datos_db["articulos_descubiertos"] 
                         if a.get("titulo") and a.get("autor") and a.get("id")]
        
        if self.filtro_categoria_actual != "Todas" and self.filtro_categoria_actual != self._t("Todas"):
            art_filtrados = [a for a in art_filtrados if a.get("tematica") == self.filtro_categoria_actual]
        if self.filtro_idioma_actual != "Todos los idiomas" and self.filtro_idioma_actual != self._t("Todos los idiomas"):
            art_filtrados = [a for a in art_filtrados if self._coincide_idioma(a, self.filtro_idioma_actual)]
        if self.filtro_etiqueta_actual:
            busqueda = self.filtro_etiqueta_actual.lower()
            def coincide(articulo):
                # 1. Buscar en el título
                if busqueda in str(articulo.get("titulo", "")).lower(): return True
                # 2. Buscar en las etiquetas
                if any(busqueda in str(e).lower() for e in articulo.get("etiquetas", [])): return True
                # 3. Buscar en el nombre del autor
                if busqueda in str(articulo.get("autor_nombre", "")).lower(): return True
                # 4. Buscar en la categoría (NUEVO)
                if busqueda in str(articulo.get("tematica", "")).lower(): return True
                # 5. Buscar en el texto del contenido (si está disponible)
                contenido = articulo.get("contenido", {})
                if isinstance(contenido, dict) and busqueda in str(contenido.get("texto", "")).lower():
                    return True
                return False
                
            art_filtrados = [a for a in art_filtrados if coincide(a)]

        art_filtrados.sort(key=lambda x: int(x["id"].split("-")[-1]) if "-" in x["id"] else 0, reverse=True)

        total = len(art_filtrados)
        total_pags = max(1, (total + self.articulos_por_pagina - 1) // self.articulos_por_pagina)
        
        if self.pagina_actual > total_pags: self.pagina_actual = total_pags
        if self.pagina_actual < 1: self.pagina_actual = 1

        inicio = (self.pagina_actual - 1) * self.articulos_por_pagina
        fin = inicio + self.articulos_por_pagina

        self.lbl_paginacion.setText(self._t("Página {pag} de {total_pags}, mostrando {mostrando} de {total} artículos").format(pag=self.pagina_actual, total_pags=total_pags, mostrando=min(total, self.articulos_por_pagina), total=total))

        # Agrupar por serie y calcular parte/total para cada artículo
        _series_groups = {}
        for a in self.datos_db["articulos_descubiertos"]:
            sn = str(a.get("serie_nombre", "")).strip().lower()
            if sn:
                key = (sn, a.get("autor"))
                if key not in _series_groups:
                    _series_groups[key] = []
                _series_groups[key].append(a)
        _series_parte_map = {}
        for _key, _arts in _series_groups.items():
            def _ts_calc(x):
                try:
                    return int(str(x.get("id", "0")).split("-")[-1])
                except:
                    return 0
            _all_manual = all(
                isinstance(x.get("serie_parte"), int) and x.get("serie_parte", 0) > 0
                for x in _arts
            )
            _unique_manual = False
            if _all_manual:
                _vp = [x.get("serie_parte", 0) for x in _arts]
                _unique_manual = len(set(_vp)) == len(_vp)
            if _unique_manual:
                _sorted = sorted(_arts, key=lambda x: x.get("serie_parte", 0))
                _total = len(_sorted)
                for _i, _a in enumerate(_sorted):
                    _series_parte_map[_a["id"]] = (_a.get("serie_parte", _i + 1), _total)
            else:
                _sorted = sorted(_arts, key=_ts_calc)
                _total = len(_sorted)
                for _i, _a in enumerate(_sorted):
                    _series_parte_map[_a["id"]] = (_i + 1, _total)

        for art in art_filtrados[inicio:fin]:
            full_art = next((a for a in self.datos_db["articulos_guardados"].values() if a["id"] == art["id"]), None)
            if not full_art:
                full_art = self.datos_db.get("mis_articulos", {}).get(art["id"])
            
            # NUEVO: Contar cuántas respuestas tiene este artículo en los datos locales
            respuestas_count = sum(1 for a in self.datos_db["articulos_descubiertos"] if a.get("respuesta_a") == art["id"])
            
            serie_total = 0
            serie_parte_display = 0
            if art.get("serie_nombre"):
                _spp = _series_parte_map.get(art["id"], (0, 0))
                serie_parte_display = _spp[0]
                serie_total = _spp[1]
            
            card = ArticleCard(art, full_art, self.idioma_actual, respuestas_count, serie_total=serie_total, serie_parte_display=serie_parte_display)
            card.clicked.connect(self.abrir_articulo)
            card.serie_clicked.connect(self._abrir_serie_en_perfil)
            self.layout_tarjetas.addWidget(card)
            
        # NUEVO: Actualizar los tops fuera del bucle para mejor rendimiento
        self._actualizar_top_articulos()
        self._actualizar_top_autores()

    def _pagina_anterior(self):
        if self.pagina_actual > 1:
            self.pagina_actual -= 1
            self.actualizar_paginacion()

    def _pagina_siguiente(self):
        self.pagina_actual += 1
        self.actualizar_paginacion()

    def abrir_articulo(self, art):
        self._esperando_origen_borrado = False
        self.autor_perfil_actual = None
        self.coleccion_actual = None
        self.idioma_lectura_actual = None  # <-- NUEVO: Forzar a elegir el idioma de la interfaz
        aid = art["id"]
        self.articulo_actual = art
        self.tabs.setCurrentWidget(self.tab_leyendo)
        self.lbl_titulo_lectura.setText(art.get("titulo", self._t("Sin título")))
        self.texto_lectura.setPlainText(self._t("Solicitando el artículo a la red..."))
        
        self.lbl_respaldos.hide()
        self.btn_guardar.hide()
        self.btn_editar.hide()
        self.btn_borrar.hide()
        self.btn_seguir.hide()
        self.btn_respaldar.hide()
        self.btn_ver_autor.hide()
        self.lbl_heart.hide()
        self.lbl_count.hide()
        self.btn_quitar_etiqueta.hide()
        
        if aid in self.datos_db["mis_articulos"]:
            self.mostrar_articulo_completo(self.datos_db["mis_articulos"][aid])
        elif aid in self.datos_db["articulos_guardados"]:
            self.mostrar_articulo_completo(self.datos_db["articulos_guardados"][aid])
        else:
            if self.network:
                # NUEVO: Iniciar el temporizador de 5 segundos
                from PyQt6.QtCore import QTimer
                self.timer_busqueda = QTimer(self)
                self.timer_busqueda.setSingleShot(True)
                self.timer_busqueda.timeout.connect(lambda: self._timeout_articulo(aid))
                self.timer_busqueda.start(5000) # 5000 ms = 5 segundos
                
                self.network.pedir_articulo(aid, art.get("autor"))

    def _timeout_articulo(self, articulo_id):
        # Si el artículo que estamos esperando ya se cargó, no hacemos nada
        if self.articulo_actual and self.articulo_actual["id"] == articulo_id:
            if self.texto_lectura.toPlainText() == self._t("Solicitando el artículo a la red..."):
                # Detectar si estamos dentro de una conversación o esperando el origen de una
                en_conversacion = bool(self.coleccion_actual and self.coleccion_actual.get("es_conversacion"))
                es_origen_borrado = getattr(self, '_esperando_origen_borrado', False)
                
                if en_conversacion or es_origen_borrado:
                    self._mostrar_mensaje_origen_borrado()
                else:
                    self.texto_lectura.setPlainText(self._t("No hay nodos disponibles ofreciendo este artículo en este momento.\nIntenta actualizar la red o espera a que el autor se conecte."))
                    QMessageBox.warning(self, self._t("Artículo no disponible"), self._t("No se pudo encontrar el artículo en la red (ni en el autor ni en respaldos)."))
                
                self._esperando_origen_borrado = False

    def _mostrar_mensaje_origen_borrado(self):
        self.texto_lectura.setPlainText(self._t("El artículo que dio origen a esta conversación fue borrado por su autor.\nLas respuestas de otros usuarios siguen disponibles en la red."))
        QMessageBox.warning(self, self._t("Artículo origen borrado"), self._t("El artículo original ya no está disponible, pero la conversación continúa en los demás nodos."))
        self._esperando_origen_borrado = False

    def _texto_mouse_move(self, event):
        cursor = self.texto_lectura.cursorForPosition(event.pos())
        href = cursor.charFormat().anchorHref()
        if href:
            self.texto_lectura.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            self.texto_lectura.viewport().setCursor(Qt.CursorShape.IBeamCursor)
        QTextEdit.mouseMoveEvent(self.texto_lectura, event)

    def _texto_mouse_press(self, event):
        cursor = self.texto_lectura.cursorForPosition(event.pos())
        href = cursor.charFormat().anchorHref()
        
        if href and href.startswith("author:"):
            autor_id = href.replace("author:", "")
            self.tabs.setCurrentWidget(self.tab_autores)
            self._abrir_perfil_autor(autor_id)
            return

        if href and href.startswith("series_author:"):
            payload = href.replace("series_author:", "")
            if "::" in payload:
                autor_id, serie_esc = payload.split("::", 1)
                serie_nombre = html_lib.unescape(serie_esc)
                self._abrir_serie_en_perfil(autor_id, serie_nombre)
            return

        if href and href.startswith("reply_to:"):
            id_original = href.replace("reply_to:", "")
            # Buscar el artículo original localmente
            art_orig = self.datos_db.get("mis_articulos", {}).get(id_original) or self.datos_db.get("articulos_guardados", {}).get(id_original) or next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == id_original), None)
            if art_orig:
                self.abrir_articulo(art_orig)
            else:
                self.tabs.setCurrentWidget(self.tab_leyendo)
                self.lbl_titulo_lectura.setText(self._t("Cargando artículo original..."))
                self.texto_lectura.setPlainText(self._t("Solicitando el artículo a la red..."))
                
                # Si ya sabemos que fue borrado, mostrar mensaje inmediato
                lapidas = self.network.lapidas_locales if self.network else set()
                if id_original in lapidas:
                    self._mostrar_mensaje_origen_borrado()
                    return
                
                # Si no, pedir a la red y esperar con timeout
                self.articulo_actual = {"id": id_original, "titulo": self._t("Artículo original")}
                self._esperando_origen_borrado = True
                
                from PyQt6.QtCore import QTimer
                self.timer_busqueda = QTimer(self)
                self.timer_busqueda.setSingleShot(True)
                self.timer_busqueda.timeout.connect(lambda: self._timeout_articulo(id_original))
                self.timer_busqueda.start(5000)
                
                if self.network:
                    self.network.pedir_articulo(id_original, None)
            return
            
        if href == "next_art":
            self.indice_coleccion += 1
            self._nav_ir_a_articulo()
            return
        elif href == "prev_art":
            self.indice_coleccion -= 1
            self._nav_ir_a_articulo()
            return
            
        QTextEdit.mousePressEvent(self.texto_lectura, event)

        if href and href.startswith("serie:"):
            target_id = href.replace("serie:", "")
            # Buscar el artículo en local
            target_art = next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == target_id), None)
            if not target_art:
                target_art = self.datos_db.get("mis_articulos", {}).get(target_id) or self.datos_db.get("articulos_guardados", {}).get(target_id)
            
            if target_art:
                self.abrir_articulo(target_art)
            else:
                # Si no lo tenemos, pedirlo a la red
                self.lbl_titulo_lectura.setText(self._t("Cargando parte de la serie..."))
                if self.network:
                    autor_id = self.articulo_actual.get("autor") if self.articulo_actual else None
                    self.network.pedir_articulo(target_id, autor_id)
            return

    def _crear_coleccion_ui(self):
        todos_los_articulos = {}
        for aid, art in self.datos_db["mis_articulos"].items():
            todos_los_articulos[aid] = art
        for aid, art in self.datos_db["articulos_guardados"].items():
            todos_los_articulos[aid] = art
            
        if not todos_los_articulos:
            QMessageBox.warning(self, self._t("Sin artículos"), self._t("No tienes artículos publicados ni guardados para crear una colección."))
            return
            
        dialog = QDialog(self)
        dialog.setWindowTitle(self._t("Crear Nueva Colección"))
        dialog.setFixedSize(500, 550)
        layout = QVBoxLayout(dialog)
        
        layout.addWidget(QLabel(self._t("Título:")))
        entrada_titulo = QLineEdit()
        layout.addWidget(entrada_titulo)
        
        layout.addWidget(QLabel(self._t("Descripción:")))
        texto_desc = QTextEdit()
        texto_desc.setMaximumHeight(60)
        layout.addWidget(texto_desc)
        
        layout.addWidget(QLabel(self._t("Selecciona los artículos (Ctrl para varios):")))
        lista = QListWidget()
        lista.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        lista.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        lista.setDragEnabled(True)
        lista.setAcceptDrops(True)
        lista.setDropIndicatorShown(True)
        
        for aid, art in todos_los_articulos.items():
            item = QListWidgetItem(f"{art.get('titulo', self._t('Sin título'))} ({self._t('de')} {art.get('autor_nombre', self._t('Desconocido'))})")
            item.setData(Qt.ItemDataRole.UserRole, aid)
            lista.addItem(item)
            
        layout.addWidget(lista)
        
        def guardar():
            titulo = entrada_titulo.text().strip()
            if not titulo:
                QMessageBox.warning(dialog, self._t("Error"), self._t("El título es obligatorio."))
                return
            seleccionados = []
            for i in range(lista.count()):
                item = lista.item(i)
                if item.isSelected():
                    seleccionados.append(item.data(Qt.ItemDataRole.UserRole))
            seleccionados = list(dict.fromkeys(seleccionados)) # Eliminar duplicados
            if not seleccionados:
                QMessageBox.warning(dialog, self._t("Error"), self._t("Selecciona al menos un artículo."))
                return
                
            col_id = f"col-{self.network.local_id[:6]}-{int(time.time())}"
            idioma_ui_nombre = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
            col = {
                "id": col_id, "titulo": titulo, "descripcion": texto_desc.toPlainText().strip(),
                "articulos": seleccionados, "autor": self.network.local_id, 
                "autor_nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo")), "descargas": 0,
                "idioma": idioma_ui_nombre, "versiones": {}
            }
            self.datos_db["mis_colecciones"][col_id] = col
            
            if self.db: 
                self.db.cursor.execute("INSERT OR REPLACE INTO colecciones (id, datos, es_propia) VALUES (?, ?, 1)", (col_id, json.dumps(col, ensure_ascii=False)))
                self.db.conn.commit()
            
            self.network.publicar_coleccion(col)

            self._actualizar_paginacion_colecciones()
            
            # Notificar a los autores originales de los artículos incluidos
            for aid in seleccionados:
                art_orig = self.datos_db["mis_articulos"].get(aid) or self.datos_db["articulos_guardados"].get(aid) or next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == aid), None)
                if art_orig and art_orig.get("autor") and art_orig["autor"] != self.network.local_id:
                    notif = {
                        "articulo_id": aid,
                        "titulo": art_orig.get("titulo", ""),
                        "coleccion_titulo": titulo,
                        "autor": self.network.local_id,
                        "autor_nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo"))
                    }
                    self.network.enviar_notificacion_coleccion(art_orig["autor"], notif)
            
            self._cargar_datos_en_ui()
            dialog.accept()
            QMessageBox.information(self, self._t("Éxito"), self._t("Colección creada y publicada."))
            
        btn_guardar = QPushButton(self._t("Guardar Colección"))
        btn_guardar.clicked.connect(guardar)
        layout.addWidget(btn_guardar)
        dialog.exec()

    def _editar_coleccion_ui(self):
        sel = self.tabla_mis_colecciones.currentRow()
        if sel < 0:
            QMessageBox.warning(self, self._t("Sin selección"), self._t("Selecciona una colección de la tabla."))
            return
        col_id = self.tabla_mis_colecciones.item(sel, 0).data(Qt.ItemDataRole.UserRole)
        col = self.datos_db["mis_colecciones"].get(col_id)
        if not col: return

        col.setdefault("idioma", "Español")
        col.setdefault("versiones", {})
        idioma_ui_nombre = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
        idioma_orig = col.get("idioma", "Español")
        if idioma_ui_nombre == idioma_orig:
            titulo_actual = col.get("titulo", "")
            desc_actual = col.get("descripcion", "")
        else:
            v = col.get("versiones", {}).get(self.idioma_actual, {})
            titulo_actual = v.get("titulo", col.get("titulo", ""))
            desc_actual = v.get("descripcion", col.get("descripcion", ""))
        dialog = QDialog(self)
        dialog.setWindowTitle(self._t("Editar Colección"))
        dialog.setFixedSize(500, 550)
        layout = QVBoxLayout(dialog)

        layout.addWidget(QLabel(self._t("Título:")))
        entrada_titulo = QLineEdit(titulo_actual)
        layout.addWidget(entrada_titulo)

        layout.addWidget(QLabel(self._t("Descripción:")))
        texto_desc = QTextEdit()
        texto_desc.setMaximumHeight(60)
        texto_desc.setText(desc_actual)
        layout.addWidget(texto_desc)

        layout.addWidget(QLabel(self._t("Selecciona los artículos (Ctrl para varios):")))
        lista = QListWidget()
        lista.setSelectionMode(QAbstractItemView.SelectionMode.MultiSelection)
        lista.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        lista.setDragEnabled(True)
        lista.setAcceptDrops(True)
        lista.setDropIndicatorShown(True)

        todos_los_articulos = {}
        for aid, art in self.datos_db["mis_articulos"].items(): todos_los_articulos[aid] = art
        for aid, art in self.datos_db["articulos_guardados"].items(): todos_los_articulos[aid] = art

        # Primero añadir los artículos en el orden de la colección
        for aid in col.get("articulos", []):
            if aid in todos_los_articulos:
                art = todos_los_articulos[aid]
                item = QListWidgetItem(f"{art.get('titulo', self._t('Sin título'))} ({self._t('de')} {art.get('autor_nombre', self._t('Desconocido'))})")
                item.setData(Qt.ItemDataRole.UserRole, aid)
                item.setSelected(True)
                lista.addItem(item)
        
        # Luego añadir los que no están en la colección
        for aid, art in todos_los_articulos.items():
            if aid not in col.get("articulos", []):
                item = QListWidgetItem(f"{art.get('titulo', self._t('Sin título'))} ({self._t('de')} {art.get('autor_nombre', self._t('Desconocido'))})")
                item.setData(Qt.ItemDataRole.UserRole, aid)
                lista.addItem(item)

        layout.addWidget(lista)

        def guardar():
            titulo = entrada_titulo.text().strip()
            if not titulo:
                QMessageBox.warning(dialog, self._t("Error"), self._t("El título es obligatorio."))
                return
            seleccionados = []
            for i in range(lista.count()):
                item = lista.item(i)
                if item.isSelected():
                    seleccionados.append(item.data(Qt.ItemDataRole.UserRole))
            seleccionados = list(dict.fromkeys(seleccionados)) # Eliminar duplicados
            if not seleccionados:
                QMessageBox.warning(dialog, self._t("Error"), self._t("Selecciona al menos un artículo."))
                return

            if idioma_ui_nombre == idioma_orig:
                col["titulo"] = titulo
                col["descripcion"] = texto_desc.toPlainText().strip()
            else:
                col.setdefault("versiones", {})
                col["versiones"][self.idioma_actual] = {
                    "titulo": titulo,
                    "descripcion": texto_desc.toPlainText().strip()
                }
            col["articulos"] = seleccionados

            if self.db:
                self.db.cursor.execute("INSERT OR REPLACE INTO colecciones (id, datos, es_propia) VALUES (?, ?, 1)", (col_id, json.dumps(col, ensure_ascii=False)))
                self.db.conn.commit()

            self.network.publicar_coleccion(col)
            
            # Notificar a los autores originales (solo a los nuevos que no estaban antes)
            articulos_anteriores = set(col.get("articulos", []))
            for aid in seleccionados:
                if aid in articulos_anteriores:
                    continue # Ya estaba en la colección, no notificar de nuevo
                art_orig = self.datos_db["mis_articulos"].get(aid) or self.datos_db["articulos_guardados"].get(aid) or next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == aid), None)
                if art_orig and art_orig.get("autor") and art_orig["autor"] != self.network.local_id:
                    notif = {
                        "articulo_id": aid,
                        "titulo": art_orig.get("titulo", ""),
                        "coleccion_titulo": titulo,
                        "autor": self.network.local_id,
                        "autor_nombre": self.datos_db["config"].get("nombre_usuario", self._t("Anónimo"))
                    }
                    self.network.enviar_notificacion_coleccion(art_orig["autor"], notif)
            
            self._cargar_datos_en_ui()
            dialog.accept()
            QMessageBox.information(self, self._t("Éxito"), self._t("Colección actualizada."))

        btn_guardar = QPushButton(self._t("Guardar Cambios"))
        btn_guardar.clicked.connect(guardar)
        layout.addWidget(btn_guardar)
        dialog.exec()

    def _borrar_coleccion_ui(self):
        sel = self.tabla_mis_colecciones.currentRow()
        if sel < 0: return
        col_id = self.tabla_mis_colecciones.item(sel, 0).data(Qt.ItemDataRole.UserRole)
        reply = QMessageBox.question(self, self._t("Borrar"), self._t("¿Seguro que quieres borrar esta colección?"), QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            if col_id in self.datos_db["mis_colecciones"]:
                del self.datos_db["mis_colecciones"][col_id]
                if self.db:
                    self.db.cursor.execute("DELETE FROM colecciones WHERE id = ?", (col_id,))
                    self.db.conn.commit()
                self._cargar_datos_en_ui()

    def _abrir_coleccion_desde_tabla(self, item):
        col_id = item.data(Qt.ItemDataRole.UserRole)
        self._abrir_coleccion(col_id)

    def _abrir_coleccion_desde_lista(self, item):
        col_id = item.data(Qt.ItemDataRole.UserRole)
        self._abrir_coleccion(col_id)

    def _abrir_coleccion(self, col_id):
        col = self.datos_db["mis_colecciones"].get(col_id) or self.datos_db["colecciones_descubiertas"].get(col_id)
        if not col:
            QMessageBox.warning(self, self._t("Error"), self._t("Colección vacía o no encontrada."))
            return
        
        if not col.get("articulos"):
            autor_id = col.get("autor")
            if self.network and autor_id and autor_id != self.network.local_id:
                self.coleccion_actual = col
                self.tabs.setCurrentWidget(self.tab_leyendo)
                self.lbl_titulo_lectura.setText(self._t("Cargando..."))
                self.texto_lectura.setPlainText(self._t("Solicitando la colección a la red..."))
                self.network.pedir_coleccion(col_id, autor_id)
                return
            QMessageBox.warning(self, self._t("Error"), self._t("Colección vacía o no encontrada."))
            return
        
        self.coleccion_actual = col
        self.indice_coleccion = 0
        self._prefetch_coleccion_articulos(col)
        self._nav_ir_a_articulo()

    def _prefetch_coleccion_articulos(self, col):
        if not col or not self.network: return
        for aid in col.get("articulos", []):
            found = (aid in self.datos_db.get("mis_articulos", {}) or
                     aid in self.datos_db.get("articulos_guardados", {}) or
                     any(a["id"] == aid for a in self.datos_db["articulos_descubiertos"]))
            if not found:
                self.network.pedir_articulo(aid, col.get("autor"))

    def _nav_ir_a_articulo(self):
        if not self.coleccion_actual: return
        arts = self.coleccion_actual.get("articulos", [])
        if not arts: return
        if self.indice_coleccion < 0: self.indice_coleccion = 0
        if self.indice_coleccion >= len(arts): self.indice_coleccion = len(arts) - 1
        
        aid = arts[self.indice_coleccion]
        art = self.datos_db.get("mis_articulos", {}).get(aid) or self.datos_db["articulos_guardados"].get(aid) or next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == aid), None)
        if art:
            self.tabs.setCurrentWidget(self.tab_leyendo)
            self.mostrar_articulo_completo(art)
        else:
            self.tabs.setCurrentWidget(self.tab_leyendo)
            self.lbl_titulo_lectura.setText(self._t("Cargando..."))
            self.texto_lectura.setPlainText(self._t("Solicitando el artículo a la red..."))
            self.abrir_articulo({"id": aid})

    def _descargar_epub_coleccion_ui(self):
        sel = self.tabla_mis_colecciones.currentRow()
        if sel < 0:
            QMessageBox.warning(self, self._t("Sin selección"), self._t("Selecciona una colección de la tabla."))
            return
        item = self.tabla_mis_colecciones.item(sel, 0)
        if not item: return
        col_id = item.data(Qt.ItemDataRole.UserRole)
        self._descargar_epub_coleccion_por_id(col_id)

    def _descargar_epub_coleccion_por_id(self, col_id):
        col = self.datos_db["mis_colecciones"].get(col_id) or self.datos_db["colecciones_descubiertas"].get(col_id)
        if not col: return
        if not col.get("articulos") and col.get("num_articulos", 0) > 0:
            autor_id = col.get("autor")
            if self.network and autor_id and autor_id != self.network.local_id:
                self._pending_epub_col_id = col_id
                self.network.pedir_coleccion(col_id, autor_id)
                QMessageBox.information(self, self._t("Cargando..."), self._t("Solicitando la colección a la red..."))
                return

        ruta, _ = QFileDialog.getSaveFileName(self, self._t("Guardar libro"), f"{self._coleccion_titulo_para_idioma(col)}.epub", self._t("EPUB (*.epub)"))
        if not ruta: return

        try:
            from ebooklib import epub
            libro = epub.EpubBook()
            libro.set_identifier(col_id)
            libro.set_title(self._coleccion_titulo_para_idioma(col))
            libro.set_language(self.idioma_actual)
            libro.add_author(col.get('autor_nombre', self._t("Anónimo")))

            capitulos = []
            faltantes = 0
            for i, aid in enumerate(col.get("articulos", [])):
                art = self.datos_db["articulos_guardados"].get(aid) or self.datos_db.get("mis_articulos", {}).get(aid)
                if not art:
                    art = next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == aid), None)
                if not art:
                    faltantes += 1
                    continue
                
                html_art = ""
                contenido = art.get("contenido", {})
                if isinstance(contenido, dict) and "html" in contenido:
                    html_art = contenido["html"]
                else:
                    html_art = f"<p>{contenido.get('texto', '')}</p>"

                c = epub.EpubHtml(title=art.get("titulo", self._t("Sin título")), file_name=f'cap_{i}.xhtml', lang=self.idioma_actual)
                c.content = f"<h1>{art.get('titulo', '')}</h1><p><i>{self._t('Por:')} {art.get('autor_nombre', '')}</i></p>{html_art}"
                libro.add_item(c)
                capitulos.append(c)

            libro.toc = tuple(capitulos)
            libro.add_item(epub.EpubNcx())
            libro.add_item(epub.EpubNav())
            libro.spine = ['nav'] + capitulos
            epub.write_epub(ruta, libro, {})
            if faltantes > 0:
                QMessageBox.warning(self, self._t("Falta artículo"), self._t("Algunos artículos no están descargados y se omitieron del EPUB."))
            QMessageBox.information(self, self._t("Éxito"), self._t("EPUB generado con éxito."))
        except Exception as e:
            QMessageBox.critical(self, self._t("Error"), self._t("No se pudo exportar:\n{e}").format(e=e))

    def _descargar_epub_serie_autor_ui(self):
        item = self.lista_series_autor_ui.currentItem()
        if not item:
            QMessageBox.warning(self, self._t("Sin selección"), self._t("Selecciona una serie de la lista."))
            return
        sn_orig = item.data(Qt.ItemDataRole.UserRole)
        if not sn_orig: return
        self._descargar_epub_serie_por_nombre(sn_orig, getattr(self, 'autor_perfil_actual', None))

    def _descargar_epub_serie_mi_espacio_ui(self):
        item = self.lista_series_mi_espacio.currentItem()
        if not item:
            QMessageBox.warning(self, self._t("Sin selección"), self._t("Selecciona una serie de la lista."))
            return
        sn_orig = item.data(Qt.ItemDataRole.UserRole)
        if not sn_orig: return
        autor_local = self.network.local_id if self.network else None
        self._descargar_epub_serie_por_nombre(sn_orig, autor_local)

    def _descargar_epub_serie_por_nombre(self, sn_orig, autor_id=None):
        if not sn_orig: return
        sources = list(self.datos_db.get("mis_articulos", {}).values()) + list(self.datos_db.get("articulos_guardados", {}).values()) + self.datos_db["articulos_descubiertos"]
        found = {}
        for art in sources:
            if str(art.get("serie_nombre", "")).strip().lower() != sn_orig.strip().lower():
                continue
            if autor_id and art.get("autor") != autor_id:
                continue
            if art.get("id"):
                found[art["id"]] = art
        arts = list(found.values())
        if not arts:
            QMessageBox.warning(self, self._t("Sin artículos"), self._t("Ninguno de los artículos de esta serie está descargado."))
            return

        def _ts(a):
            try: return int(str(a.get("id", "0")).split("-")[-1])
            except: return 0

        all_manual = all(isinstance(a.get("serie_parte"), int) and a.get("serie_parte", 0) > 0 for a in arts)
        unique_manual = False
        if all_manual:
            vp = [a.get("serie_parte", 0) for a in arts]
            unique_manual = len(set(vp)) == len(vp)
        if unique_manual:
            arts.sort(key=lambda a: a.get("serie_parte", 0))
        else:
            arts.sort(key=_ts)

        sn_display = self._serie_nombre_para_idioma(sn_orig, arts)
        ruta, _ = QFileDialog.getSaveFileName(self, self._t("Guardar libro"), f"{sn_display or self._t('Serie')}.epub", self._t("EPUB (*.epub)"))
        if not ruta: return

        try:
            from ebooklib import epub
            libro = epub.EpubBook()
            libro.set_identifier(f"serie-{sn_orig}")
            libro.set_title(sn_display or self._t("Serie"))
            libro.set_language(self.idioma_actual)
            autor_nombre = arts[0].get("autor_nombre", self._t("Anónimo"))
            libro.add_author(autor_nombre)

            capitulos = []
            faltantes = 0
            for i, art in enumerate(arts):
                contenido = art.get("contenido", {})
                html_art = ""
                if isinstance(contenido, dict) and "html" in contenido:
                    html_art = contenido["html"]
                elif isinstance(contenido, dict):
                    html_art = f"<p>{contenido.get('texto', '')}</p>"
                if not html_art:
                    faltantes += 1
                    continue

                c = epub.EpubHtml(title=art.get("titulo", self._t("Sin título")), file_name=f'cap_{i}.xhtml', lang=self.idioma_actual)
                c.content = f"<h1>{art.get('titulo', '')}</h1><p><i>{self._t('Por:')} {art.get('autor_nombre', '')}</i></p>{html_art}"
                libro.add_item(c)
                capitulos.append(c)

            if not capitulos:
                QMessageBox.warning(self, self._t("Sin artículos"), self._t("Ninguno de los artículos de esta serie está descargado."))
                return

            libro.toc = tuple(capitulos)
            libro.add_item(epub.EpubNcx())
            libro.add_item(epub.EpubNav())
            libro.spine = ['nav'] + capitulos
            epub.write_epub(ruta, libro, {})
            if faltantes > 0:
                QMessageBox.warning(self, self._t("Falta artículo"), self._t("Algunos artículos no están descargados y se omitieron del EPUB."))
            QMessageBox.information(self, self._t("Éxito"), self._t("EPUB generado con éxito."))
        except Exception as e:
            QMessageBox.critical(self, self._t("Error"), self._t("No se pudo exportar:\n{e}").format(e=e))

    def _exportar_identidad(self):
        ruta, _ = QFileDialog.getSaveFileName(self, self._t("Guardar copia de identidad"), "mi_identidad.blognet", "BlogNet (*.blognet)")
        if not ruta: return
        
        try:
            import zipfile
            with zipfile.ZipFile(ruta, 'w', zipfile.ZIP_DEFLATED) as zipf:
                if os.path.exists("./blog_state/app_data.db"):
                    zipf.write("./blog_state/app_data.db", "app_data.db")
                if os.path.exists("./blog_state/identidad.key"):
                    zipf.write("./blog_state/identidad.key", "identidad.key")
                    
            QMessageBox.information(self, self._t("Éxito"), self._t("Identidad exportada correctamente.\nGuarda este archivo en un lugar seguro. Es la llave de tu cuenta."))
        except Exception as e:
            QMessageBox.critical(self, self._t("Error"), f"{self._t('No se pudo exportar')}:\n{e}")

    def _importar_identidad(self):
        ruta, _ = QFileDialog.getOpenFileName(self, self._t("Seleccionar copia de identidad"), "", "BlogNet (*.blognet)")
        if not ruta: return
        
        reply = QMessageBox.warning(
            self, self._t("Advertencia"), 
            self._t("Esto reemplazará tu identidad actual, tus artículos y tus guardados.\n¿Estás seguro de que quieres continuar?\n\nLa aplicación se cerrará para aplicar los cambios."),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            try:
                import zipfile
                import sys
                os.makedirs("./blog_state", exist_ok=True)
                with zipfile.ZipFile(ruta, 'r') as zipf:
                    zipf.extractall("./blog_state")
                    
                QMessageBox.information(self, self._t("Éxito"), self._t("Identidad importada. La aplicación se reiniciará."))
                os.execl(sys.executable, sys.executable, *sys.argv)
            except Exception as e:
                QMessageBox.critical(self, self._t("Error"), f"{self._t('No se pudo importar')}:\n{e}")

    def mostrar_articulo_completo(self, art):
        # Resetear el idioma de lectura si es un artículo distinto
        if not self.articulo_actual or self.articulo_actual.get("id") != art.get("id"):
            self.idioma_lectura_actual = None
            
        if hasattr(self, 'timer_busqueda') and self.timer_busqueda.isActive():
            self.timer_busqueda.stop()
        self.timer_lectura.stop()
        self.articulo_en_lectura = art
        if art.get("autor") != self.network.local_id:
            if self.network.local_id not in art.get("lecturas", []):
                texto_plano = art.get("contenido", {}).get("texto", "")
                if not texto_plano and "html" in art.get("contenido", {}):
                    texto_plano = re.sub(r'<[^>]*>', '', art["contenido"]["html"])
                palabras = len(texto_plano.split())
                minutos_estimados = palabras / 200
                tiempo_minimo_ms = int((minutos_estimados * 60 * 1000) * 0.5)
                if tiempo_minimo_ms < 5000:
                    tiempo_minimo_ms = 5000
                self.timer_lectura.start(tiempo_minimo_ms)
            
        if not art.get("contenido"):
            art_con_contenido = next((a for a in self.datos_db["articulos_descubiertos"] if a["id"] == art["id"] and a.get("contenido")), None)
            if not art_con_contenido:
                art_con_contenido = self.datos_db.get("mis_articulos", {}).get(art["id"])
            if not art_con_contenido:
                art_con_contenido = self.datos_db.get("articulos_guardados", {}).get(art["id"])
            if art_con_contenido:
                art = art_con_contenido
                
        self.articulo_actual = art
        self.lbl_titulo_lectura.setText(art.get("titulo", self._t("Sin título")))
        
        aid = art["id"]
        revocadas = self.network.tags_revocadas.get(aid, []) if self.network else []
        if revocadas:
            art["etiquetas"] = [e for e in art.get("etiquetas", []) if e not in revocadas]

        for i, a in enumerate(self.datos_db["articulos_descubiertos"]):
            if a["id"] == aid:
                art["respaldos"] = max(art.get("respaldos", 0), a.get("respaldos", 0))
                if len(a.get("likes", [])) > len(art.get("likes", [])):
                    art["likes"] = a["likes"]
                self.datos_db["articulos_descubiertos"][i] = art
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", (aid, json.dumps(art, ensure_ascii=False)))
                    self.db.conn.commit()
                break
                
        if aid in self.datos_db.get("articulos_guardados", {}):
            self.datos_db["articulos_guardados"][aid]["respaldos"] = art.get("respaldos", 0)
            self.datos_db["articulos_guardados"][aid]["likes"] = art.get("likes", [])
            if self.db:
                self.db.guardar_articulo_guardado(self.datos_db["articulos_guardados"][aid])
        
        es_mio = art.get("autor") == self.network.local_id if self.network else False
        if es_mio:
            self.btn_editar.show()
            self.btn_borrar.show()
            self.btn_responder.hide()
        else:
            self.btn_guardar.show()
            self.btn_seguir.show()
            self.btn_respaldar.show()
            self.btn_responder.show()

        mi_nombre = self.datos_db["config"].get("nombre_usuario", "").strip().lower()
        etiquetas_articulo = [e.strip().lower() for e in art.get("etiquetas", [])]
        if mi_nombre and mi_nombre in etiquetas_articulo:
            self.btn_quitar_etiqueta.show()
        else:
            self.btn_quitar_etiqueta.hide()
            
        self.btn_ver_autor.show()
        self.lbl_heart.show()
        self.lbl_count.show()
        self.btn_zoom_in.show()
        self.btn_zoom_out.show()
        
        likes = art.get("likes", [])
        self.lbl_count.setText(f"({len(likes)})")
        
        respaldos = art.get("respaldos", 0)
        if respaldos > 0:
            self.lbl_respaldos.setText(f"🖫 {self._t('Respaldado por')} {respaldos} {self._t('nodo(s) activos')}")
            self.lbl_respaldos.show()
        else:
            self.lbl_respaldos.hide()

        # --- GESTIÓN DE IDIOMAS ---
        versiones = art.get("versiones", {})
        idioma_original = art.get("idioma", "Español")
        
        if versiones:
            self.btn_traducciones.setText(self._t("Traducciones"))
            self.menu_traducciones.clear()
            
            idioma_ui_nombre = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
            
            if (not self.idioma_lectura_actual or 
                (self.idioma_lectura_actual != "original" and self.idioma_lectura_actual not in versiones)):
                
                if idioma_ui_nombre == idioma_original:
                    self.idioma_lectura_actual = "original"
                elif self.idioma_actual in versiones:
                    self.idioma_lectura_actual = self.idioma_actual
                elif "en" in versiones:
                    self.idioma_lectura_actual = "en"
                else:
                    self.idioma_lectura_actual = "original"

            action_orig = self.menu_traducciones.addAction(idioma_original)
            action_orig.triggered.connect(lambda checked: self._cambiar_idioma_lectura("original"))
            
            for cod in versiones.keys():
                nombre_nativo = MAPEO_IDIOMAS.get(cod, cod)
                action_trad = self.menu_traducciones.addAction(nombre_nativo)
                action_trad.triggered.connect(lambda checked, c=cod: self._cambiar_idioma_lectura(c))
                
            self.btn_traducciones.show()
        else:
            self.btn_traducciones.hide()
            self.idioma_lectura_actual = "original"

        if self.idioma_lectura_actual and self.idioma_lectura_actual != "original" and self.idioma_lectura_actual in versiones:
            self.lbl_titulo_lectura.setText(versiones[self.idioma_lectura_actual].get("titulo", self._t("Sin título")))
            contenido = {
                "html": versiones[self.idioma_lectura_actual].get("html", ""),
                "texto": versiones[self.idioma_lectura_actual].get("texto", "")
            }
        else:
            self.lbl_titulo_lectura.setText(art.get("titulo", self._t("Sin título")))
            contenido = art.get("contenido", {})
        
        autor_id = art.get("autor", "")
        autor_nombre = art.get("autor_nombre", self._t("Desconocido"))
        firma_html = f'<p style="text-align:left; margin-bottom:20px; font-size: 14px; color: gray;">{self._t("Por:")} <a href="author:{autor_id}" style="color:#005a9e; text-decoration:none; font-weight:bold;">{autor_nombre}</a></p>'
        
        respuesta_html = ""
        if art.get("respuesta_a"):
            id_original = art.get("respuesta_a")
            titulo_original = art.get("respuesta_a_titulo", self._t("otro artículo"))
            autor_original = art.get("respuesta_a_autor_nombre", self._t("Desconocido"))
            respuesta_html = f'<p style="text-align:left; font-size: 12px; color: #888; margin-bottom: 20px;">{self._t("Este artículo es una respuesta a")} <a href="reply_to:{id_original}" style="color:#005a9e; font-weight:bold; text-decoration:none;">{titulo_original}</a> {self._t("del autor")} {autor_original}</p>'
            
        serie_html = ""
        prev_serie_link = ""
        next_serie_link = ""
        if art.get("serie_nombre"):
            # Determinar idioma de visualización para mostrar la serie traducida si aplica
            _vers_local = art.get("versiones", {})
            _idioma_orig_local = art.get("idioma", "Español")
            _idioma_ui_nombre_local = MAPEO_IDIOMAS.get(self.idioma_actual, "Español")
            _lang_display = self.idioma_lectura_actual
            if _vers_local:
                if (not _lang_display or 
                    (_lang_display != "original" and _lang_display not in _vers_local)):
                    if _idioma_ui_nombre_local == _idioma_orig_local:
                        _lang_display = "original"
                    elif self.idioma_actual in _vers_local:
                        _lang_display = self.idioma_actual
                    elif "en" in _vers_local:
                        _lang_display = "en"
                    else:
                        _lang_display = "original"
            else:
                _lang_display = "original"
            
            serie_nombre = str(art["serie_nombre"]).strip()
            serie_nombre_display = serie_nombre
            if _lang_display and _lang_display != "original":
                _ver_sn_check = _vers_local.get(_lang_display, {})
                _v_sn_check = str(_ver_sn_check.get("serie_nombre", "")).strip()
                if _v_sn_check:
                    serie_nombre_display = _v_sn_check
            
            todos_los_arts = list(self.datos_db["mis_articulos"].values()) + list(self.datos_db["articulos_guardados"].values()) + self.datos_db["articulos_descubiertos"]
            serie_arts_dict = {}
            for a in todos_los_arts:
                if not a.get("id"):
                    continue
                if str(a.get("serie_nombre", "")).strip().lower() == serie_nombre.lower() and a.get("autor") == art.get("autor"):
                    serie_arts_dict[a["id"]] = a
            serie_arts = list(serie_arts_dict.values())
            
            def _ts_serie(a):
                try:
                    return int(str(a.get("id", "0")).split("-")[-1])
                except:
                    return 0
            
            all_manual = all(
                isinstance(a.get("serie_parte"), int) and a.get("serie_parte", 0) > 0
                for a in serie_arts
            )
            unique_manual = False
            if all_manual:
                _vpartes = [a.get("serie_parte", 0) for a in serie_arts]
                unique_manual = len(set(_vpartes)) == len(_vpartes)
            
            if unique_manual:
                serie_arts.sort(key=lambda a: a.get("serie_parte", 0))
                total = len(serie_arts)
                try:
                    idx = next(i for i, a in enumerate(serie_arts) if a.get("id") == art.get("id"))
                except StopIteration:
                    idx = 0
                parte = serie_arts[idx].get("serie_parte", idx + 1)
            else:
                serie_arts.sort(key=_ts_serie)
                total = len(serie_arts)
                try:
                    idx = next(i for i, a in enumerate(serie_arts) if a.get("id") == art.get("id"))
                except StopIteration:
                    idx = 0
                parte = idx + 1
            prev_id = serie_arts[idx - 1]["id"] if idx > 0 else None
            next_id = serie_arts[idx + 1]["id"] if idx < total - 1 else None

            if prev_id:
                prev_serie_link = f'<p><a href="serie:{prev_id}" style="color:#005a9e; font-weight:bold; text-decoration:none;">◀ {self._t("Volver a la parte anterior")}</a></p>'
            if next_id:
                next_serie_link = f'<br><p style="text-align:right;"><a href="serie:{next_id}" style="color:#005a9e; font-weight:bold; text-decoration:none;">{self._t("Leer siguiente parte")} ▶</a></p>'

            _serie_nombre_esc = html_lib.escape(serie_nombre, quote=True)
            _serie_href = f"series_author:{art.get('autor', '')}::{_serie_nombre_esc}"
            _serie_display_esc = html_lib.escape(serie_nombre_display, quote=False)
            serie_html = f'<p style="font-size: 14px; font-weight: bold;">» {self._t("Parte")} {parte} {self._t("de_serie")} {total}: <a href="{_serie_href}">{_serie_display_esc}</a></p>'

        self.texto_lectura.clear()
        
        if isinstance(contenido, dict) and "html" in contenido:
            html_articulo = contenido["html"]
            html_articulo = re.sub(r'</?html.*?>', '', html_articulo)
            html_articulo = re.sub(r'</?body.*?>', '', html_articulo)
            
            html_final = firma_html
            
            if self.coleccion_actual:
                self.btn_seguir.hide()
                self.btn_respaldar.hide()

                es_conversacion = self.coleccion_actual.get("es_conversacion", False)
                
                if es_conversacion:
                    texto_prev = self._t("Volver al artículo anterior en la conversación")
                    texto_next = self._t("Leer siguiente artículo en la conversación")
                else:
                    texto_prev = self._t("Volver al artículo anterior")
                    texto_next = self._t("Leer siguiente artículo de la colección")

                if self.indice_coleccion > 0:
                    prev_link = f'<p><a href="prev_art" style="color:#005a9e; font-weight:bold; text-decoration:none;">◀ {texto_prev}</a></p>'
                    html_final = firma_html + prev_link + html_articulo
                else:
                    html_final = firma_html + html_articulo

                if self.indice_coleccion < len(self.coleccion_actual["articulos"]) - 1:
                    next_link = f'<br><p style="text-align:right;"><a href="next_art" style="color:#005a9e; font-weight:bold; text-decoration:none;">{texto_next} ▶</a></p>'
                    html_final += next_link
            else:
                html_final = firma_html + prev_serie_link + respuesta_html + serie_html + html_articulo + next_serie_link
                
            self.texto_lectura.setHtml(html_final)
            
        elif isinstance(contenido, dict):
            self.texto_lectura.setPlainText(contenido.get("texto", ""))
            cursor = self.texto_lectura.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            cursor.insertHtml(firma_html)
            self.texto_lectura.setTextCursor(cursor)
        else:
            self.texto_lectura.setPlainText(str(contenido))

        self.texto_lectura.setViewportMargins(100, 10, 100, 10)
        
        doc_font = QFont("Lora", self.tamano_fuente_lectura)
        self.texto_lectura.document().setDefaultFont(doc_font)
        
        self.texto_lectura.document().setDefaultStyleSheet("""
            body, p, div { font-family: Lora; }
            h1 { font-size: 24pt; font-weight: bold; font-family: Lora; margin-top: 20px; margin-bottom: 10px; }
            h2 { font-size: 18pt; font-weight: bold; font-family: Lora; margin-top: 15px; margin-bottom: 8px; }
            p { margin-bottom: 10px; }
        """)
        
        cursor = self.texto_lectura.textCursor()
        cursor.clearSelection()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        self.texto_lectura.setTextCursor(cursor)

    def _cambiar_idioma_lectura(self, codigo_idioma):
        if not self.articulo_actual: return
        self.idioma_lectura_actual = codigo_idioma
        self.mostrar_articulo_completo(self.articulo_actual)

    def _abrir_desde_top(self, item):
        art = item.data(Qt.ItemDataRole.UserRole)
        if art: self.abrir_articulo(art)

    def _abrir_autor_desde_top(self, item):
        autor_id = item.data(Qt.ItemDataRole.UserRole)
        if autor_id:
            self.tabs.setCurrentWidget(self.tab_autores)
            self._abrir_perfil_autor(autor_id)

    def _actualizar_top_articulos(self):
        if not hasattr(self, 'lista_top_articulos'): return
        self.lista_top_articulos.clear()
        
        def puntaje(a):
            return len(a.get("likes", [])) + a.get("respaldos", 0)
            
        # Unificar artículos descubiertos y propios para que no falte ninguno
        lapidas = self.network.lapidas_locales if self.network else set()
        unicos = {a["id"]: a for a in self.datos_db["articulos_descubiertos"] if a["id"] not in lapidas}
        for aid, a in self.datos_db.get("mis_articulos", {}).items():
            if aid not in lapidas:
                unicos[aid] = a
            
        top = sorted(unicos.values(), key=puntaje, reverse=True)[:10]
        
        for art in top:
            item = QListWidgetItem(f"★ {len(art.get('likes', []))} | 🖫 {art.get('respaldos', 0)} - {art.get('titulo', '')}")
            item.setData(Qt.ItemDataRole.UserRole, art)
            self.lista_top_articulos.addItem(item)

    def _actualizar_top_autores(self):
        if not hasattr(self, 'lista_top_autores'): return
        self.lista_top_autores.clear()
        
        filtro = self.combo_filtro_autores.currentText()
        conteo = {}
        
        # CORREGIDO: Ahora busca el texto "Reputación global"
        if filtro == self._t("Reputación global"):
            # Calcular reputación global
            for art in self.datos_db["articulos_descubiertos"]:
                autor_id = art.get("autor")
                if autor_id:
                    if autor_id not in conteo:
                        conteo[autor_id] = {"nombre": art.get("autor_nombre", self._t("Desconocido")), "puntos": 0}
                    
                    # Fórmula de reputación
                    puntos = 1 # Por publicar
                    puntos += len(art.get("likes", [])) * 2
                    puntos += len(art.get("lecturas", [])) * 3
                    puntos += art.get("respaldos", 0) * 5
                    
                    conteo[autor_id]["puntos"] += puntos
                    
        else: # En ascenso
            ahora = time.time()
            limite_reciente = ahora - (86400 * 7)
            limite_anterior = ahora - (86400 * 14)
            
            recientes = {}
            anteriores = {}
            for art in self.datos_db["articulos_descubiertos"]:
                try:
                    ts = int(art["id"].split("-")[-1])
                    autor_id = art.get("autor")
                    if not autor_id: continue
                    nombre = art.get("autor_nombre", "Desconocido")
                    if ts >= limite_reciente:
                        if autor_id not in recientes: recientes[autor_id] = 0
                        recientes[autor_id] += 1
                    elif limite_anterior <= ts < limite_reciente:
                        if autor_id not in anteriores: anteriores[autor_id] = 0
                        anteriores[autor_id] += 1
                except: pass
                
            for autor_id, cant in recientes.items():
                prev = anteriores.get(autor_id, 0)
                crecimiento = cant - prev
                if crecimiento > 0:
                    conteo[autor_id] = {"nombre": self.datos_db["perfiles_autores"].get(autor_id, {}).get("nombre", self._t("Desconocido")), "puntos": crecimiento}
                    
        top = sorted(conteo.items(), key=lambda x: x[1]["puntos"], reverse=True)[:10]
        for autor_id, datos in top:
            # Mostrar la insignia si es reputación, o el crecimiento si es ascenso
            if filtro == self._t("Reputación global"):
                item = QListWidgetItem(f"📈 {datos['nombre']} ({datos['puntos']} {self._t('pts')})")
            else:
                item = QListWidgetItem(f"📈 {datos['nombre']} (+{datos['puntos']})")
                
            item.setData(Qt.ItemDataRole.UserRole, autor_id)
            self.lista_top_autores.addItem(item)

    def _quitar_etiqueta_desde_aviso(self):
        item_sel = self.lista_notificaciones_ui.currentItem()
        if not item_sel:
            QMessageBox.warning(self, self._t("Sin selección"), self._t("Selecciona un aviso de etiqueta para quitarte."))
            return
        
        notif = item_sel.data(Qt.ItemDataRole.UserRole)
        if not notif or "articulo_id" not in notif:
            return

        aid = notif["articulo_id"]
        mi_nombre = self.datos_db["config"].get("nombre_usuario", "").strip()

        reply = QMessageBox.question(self, self._t("Quitar etiqueta"), 
                                     self._t("¿Quieres retirar tu nombre de las etiquetas de este artículo?\nLa red respetará tu decisión."),
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            # 1. Buscar el artículo y quitar la etiqueta
            for a in self.datos_db["articulos_descubiertos"]:
                if a["id"] == aid:
                    etiquetas = a.get("etiquetas", [])
                    a["etiquetas"] = [e for e in etiquetas if e.strip().lower() != mi_nombre.lower()]
                    if self.db:
                        self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", 
                                               (aid, json.dumps(a, ensure_ascii=False)))
                        self.db.conn.commit()
                    break

            if aid in self.datos_db["articulos_guardados"]:
                self.datos_db["articulos_guardados"][aid]["etiquetas"] = [
                    e for e in self.datos_db["articulos_guardados"][aid].get("etiquetas", []) if e.strip().lower() != mi_nombre.lower()
                ]
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO articulos_guardados (id, datos) VALUES (?, ?)", 
                                           (aid, json.dumps(self.datos_db["articulos_guardados"][aid], ensure_ascii=False)))
                    self.db.conn.commit()
            # 1.5. Guardar en la base de datos local (persistente)
            if "etiquetas_revocadas" not in self.datos_db["config"]: self.datos_db["config"]["etiquetas_revocadas"] = {}
            if aid not in self.datos_db["config"]["etiquetas_revocadas"]: self.datos_db["config"]["etiquetas_revocadas"][aid] = []
            if mi_nombre not in self.datos_db["config"]["etiquetas_revocadas"][aid]:
                self.datos_db["config"]["etiquetas_revocadas"][aid].append(mi_nombre)
            if self.db: self.db.guardar_kv("etiquetas_revocadas", self.datos_db["config"]["etiquetas_revocadas"])
            
            # 1.6. Actualizar la red localmente (para que el filtro actúe desde ya)
            if aid not in self.network.tags_revocadas: self.network.tags_revocadas[aid] = []
            if mi_nombre not in self.network.tags_revocadas[aid]: self.network.tags_revocadas[aid].append(mi_nombre)

            # 2. Firmar y avisar a la red
            try:
                self.network.enviar_tag_revoked(aid, mi_nombre)
            except Exception as e:
                print(f"Error al emitir revocación: {e}")

            # 3. Borrar el aviso de la lista
            if "notificaciones_etiquetas" in self.datos_db["config"]:
                self.datos_db["config"]["notificaciones_etiquetas"] = [
                    n for n in self.datos_db["config"]["notificaciones_etiquetas"] if n.get("articulo_id") != aid
                ]
                if self.db: 
                    self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])

            self._refrescar_notificaciones()
            self.actualizar_paginacion()
            
            if self.articulo_actual and self.articulo_actual["id"] == aid:
                self.btn_quitar_etiqueta.hide()
                self.mostrar_articulo_completo(self.articulo_actual)

            QMessageBox.information(self, self._t("Etiqueta retirada"), self._t("Tu nombre ya no está asociado a este artículo en la red."))

    def _borrar_aviso(self):
        item_sel = self.lista_notificaciones_ui.currentItem()
        if not item_sel: return
        
        notif = item_sel.data(Qt.ItemDataRole.UserRole)
        if not notif: return

        if notif in self.datos_db["config"].get("notificaciones_etiquetas", []):
            self.datos_db["config"]["notificaciones_etiquetas"].remove(notif)
            if self.db:
                self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])
        
        self._refrescar_notificaciones()

    def _limpiar_todos_avisos(self):
        if not self.datos_db["config"].get("notificaciones_etiquetas"):
            return
            
        reply = QMessageBox.question(
            self, self._t("Limpiar bandeja"), 
            self._t("¿Seguro que quieres borrar todos los avisos?"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.datos_db["config"]["notificaciones_etiquetas"] = []
            if self.db:
                self.db.guardar_kv("notificaciones_etiquetas", [])
            self._refrescar_notificaciones()

    def _quitar_etiqueta_actual(self):
        if not self.articulo_actual or not self.network: return
        
        aid = self.articulo_actual["id"]
        mi_nombre = self.datos_db["config"].get("nombre_usuario", "").strip()
        if not mi_nombre: return
        
        reply = QMessageBox.question(self, self._t("Quitar etiqueta"), 
                                     self._t("¿Quieres retirar tu nombre de este artículo?\nLa red respetará tu decisión automáticamente."),
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            # 1. Guardar en la base de datos local (persistente)
            if "etiquetas_revocadas" not in self.datos_db["config"]: self.datos_db["config"]["etiquetas_revocadas"] = {}
            if aid not in self.datos_db["config"]["etiquetas_revocadas"]: self.datos_db["config"]["etiquetas_revocadas"][aid] = []
            if mi_nombre not in self.datos_db["config"]["etiquetas_revocadas"][aid]:
                self.datos_db["config"]["etiquetas_revocadas"][aid].append(mi_nombre)
            if self.db: self.db.guardar_kv("etiquetas_revocadas", self.datos_db["config"]["etiquetas_revocadas"])

            # 2. Emitir la orden a toda la red (con firma)
            mensaje = {"id": aid, "nombre_a_quitar": mi_nombre}
            try: 
                self.network.enviar_tag_revoked(aid, mi_nombre)
            except: pass

            # 3. Actualizar la red localmente (para que el filtro actúe desde ya)
            if aid not in self.network.tags_revocadas: self.network.tags_revocadas[aid] = []
            if mi_nombre not in self.network.tags_revocadas[aid]: self.network.tags_revocadas[aid].append(mi_nombre)

            # 4. Actualizar la interfaz
            self.recibir_nuevo_articulo({"is_tag_revoked": True, "data": mensaje})

            # 5. Eliminar el aviso de la lista
            if "notificaciones_etiquetas" in self.datos_db["config"]:
                self.datos_db["config"]["notificaciones_etiquetas"] = [
                    n for n in self.datos_db["config"]["notificaciones_etiquetas"] if n.get("articulo_id") != aid
                ]
                if self.db: self.db.guardar_kv("notificaciones_etiquetas", self.datos_db["config"]["notificaciones_etiquetas"])
            
            self._refrescar_notificaciones()
            self.btn_quitar_etiqueta.hide()
            QMessageBox.information(self, self._t("Derecho ejercido"), self._t("Orden enviada. Tu nombre no volverá a aparecer en este artículo."))
