from PyQt6.QtWidgets import (QMainWindow, QTabWidget, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QLineEdit, 
                             QComboBox, QListWidget, QTextEdit, QSplitter, 
                             QScrollArea, QFrame, QListWidgetItem, QGridLayout, 
                             QFileDialog, QMessageBox, QToolBar, QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView, QToolButton)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QTextCursor, QTextCharFormat, QTextBlockFormat, QImage, QTextImageFormat, QPixmap, QAction, QIcon
from config import TEMATICAS, IDIOMAS
from translations import TRADUCCIONES
import time
import base64
import re
import json
import qtawesome as qta

# --- CLASE PARA LAS TARJETAS ESTILO MEDIUM ---
class ArticleCard(QFrame):
    clicked = pyqtSignal(dict)

    def __init__(self, art, full_art=None):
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

        autor = art.get("autor_nombre", "Desconocido")
        fecha_str = art.get("id", "").split("-")[-1]
        try:
            fecha = time.strftime('%d de %b', time.localtime(int(fecha_str)))
        except:
            fecha = "Hace poco"
        
        lbl_autor = QLabel(f"👤 {autor}  ·  {fecha}")
        lbl_autor.setObjectName("lblAutorFecha")
        text_layout.addWidget(lbl_autor)

        lbl_titulo = QLabel(art.get("titulo", "Sin título"))
        font_titulo = QFont("Helvetica", 18, QFont.Weight.Bold)
        lbl_titulo.setFont(font_titulo)
        lbl_titulo.setWordWrap(True)
        lbl_titulo.setObjectName("lblTituloCard")
        text_layout.addWidget(lbl_titulo)

        snippet = "Abre el artículo para leer más..."
        if full_art and isinstance(full_art.get("contenido"), dict):
            if "html" in full_art["contenido"]:
                texto_completo = re.sub('<[^<]+?>', '', full_art["contenido"]["html"])
            else:
                texto_completo = full_art["contenido"].get("texto", "")
            texto_limpio = re.sub(r'\[IMG_\d+\]', '', texto_completo)
            texto_limpio = " ".join(texto_limpio.split())
            snippet = (texto_limpio[:180] + "...") if len(texto_limpio) > 180 else texto_limpio
        
        lbl_snippet = QLabel(snippet)
        lbl_snippet.setObjectName("lblSnippet")
        lbl_snippet.setWordWrap(True)
        text_layout.addWidget(lbl_snippet)

        likes = len(art.get("likes", []))
        respaldos = art.get("respaldos", 0)
        meta = f"Categoría: {art.get('tematica', 'N/A').capitalize()}   |   ★ {likes}   ⚡ {respaldos} respaldos"
        lbl_metricas = QLabel(meta)
        lbl_metricas.setObjectName("lblMetricas")
        text_layout.addWidget(lbl_metricas)

        layout.addLayout(text_layout, stretch=1)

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

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self.art)
        super().mousePressEvent(event)

class BlogNetWindow(QMainWindow):
    def __init__(self, db, datos_db, network=None):
        super().__init__()
        self.db = db
        self.datos_db = datos_db
        self.network = network
        self.idioma_actual = "es"
        
        self.setWindowTitle("BlogNet — Red Descentralizada")
        self.resize(1200, 800)
        self.is_dark_mode = False
        self.pagina_actual = 1
        self.articulos_por_pagina = 20
        
        self.articulo_actual = None
        self.tamano_fuente_lectura = 16
        self.filtro_categoria_actual = "Todas"
        self.filtro_idioma_actual = "Todos"
        self.filtro_etiqueta_actual = ""

        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self.btn_tema = QPushButton(self._t("Cambiar Tema"))
        self.btn_tema.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_tema.setObjectName("btnTema")
        self.btn_tema.clicked.connect(self.toggle_dark_mode)
        corner_widget = QWidget()
        corner_layout = QHBoxLayout(corner_widget)
        corner_layout.setContentsMargins(5, 0, 5, 0)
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
        self.btn_guardar.clicked.connect(self._guardar_articulo_actual)
        self.btn_borrar_guardado.clicked.connect(self._borrar_articulo_guardado)
        self.btn_ver_autor.clicked.connect(self._ver_perfil_actual)
        self.btn_editar.clicked.connect(lambda: self._editar_mi_articulo(self.articulo_actual["id"]) if self.articulo_actual else None)
        self.btn_borrar.clicked.connect(lambda: self._borrar_mi_articulo(self.articulo_actual["id"]) if self.articulo_actual else None)
        self.lbl_heart.mousePressEvent = self._dar_me_gusta
        self.lbl_count.mousePressEvent = self._dar_me_gusta

        self._aplicar_estilo()

    def _t(self, texto):
        return TRADUCCIONES.get(self.idioma_actual, {}).get(texto, texto)

    def _aplicar_estilo(self):
        # Eliminamos el padding de QTextEdit y dejamos el margen al documento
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
                QLabel#lblAutorFecha {{ color: #888; font-size: 12px; }}
                QLabel#lblTituloCard {{ color: #ffffff; }}
                QLabel#lblSnippet {{ color: #bbb; font-style: italic; font-size: 14px; }}
                QLabel#lblMetricas {{ color: #777; font-size: 11px; margin-top: 5px; }}
                QLabel#lblTituloLectura {{ font-size: 22px; font-weight: bold; color: #ffffff; margin-bottom: 5px; }}
                QLabel#lblRespaldos {{ color: #4caf50; font-weight: bold; font-size: 11px; border: 1px solid #4caf50; border-radius: 4px; padding: 2px 6px; }}
                QTextEdit {{ background: #1e1e1e; color: #e0e0e0; border: none; border-radius: 8px; font-size: {self.tamano_fuente_lectura}px; }}
                QLineEdit, QComboBox {{ background: #1e1e1e; color: white; border: 1px solid #444; padding: 5px; border-radius: 4px; }}
                QListWidget {{ background: #1e1e1e; color: white; border: none; border-radius: 8px; padding: 5px; }}
                QPushButton {{ background: #333; color: white; border: none; border-radius: 4px; padding: 4px 8px; }}
                QPushButton:hover {{ background: #444; }}
                QToolBar {{ border: none; background: transparent; spacing: 2px; }}
                QToolButton {{ padding: 4px; border-radius: 4px; }}
                QToolButton:hover {{ background: #333; }}
                QTableWidget {{ background: #1e1e1e; color: white; border: none; }}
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
                QLabel#lblAutorFecha {{ color: #666; font-size: 12px; }}
                QLabel#lblTituloCard {{ color: #000; }}
                QLabel#lblSnippet {{ color: #444; font-style: italic; font-size: 14px; }}
                QLabel#lblMetricas {{ color: #777; font-size: 11px; margin-top: 5px; }}
                QLabel#lblTituloLectura {{ font-size: 22px; font-weight: bold; color: #000; margin-bottom: 5px; }}
                QLabel#lblRespaldos {{ color: #2e7d32; font-weight: bold; font-size: 11px; border: 1px solid #2e7d32; border-radius: 4px; padding: 2px 6px; }}
                QTextEdit {{ background: #ffffff; color: #111; border: none; border-radius: 8px; font-size: {self.tamano_fuente_lectura}px; }}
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

        # Márgenes laterales nativos (Izquierda, Arriba, Derecha, Abajo)
        if hasattr(self, 'texto_lectura'):
            self.texto_lectura.setViewportMargins(100, 10, 100, 10) # 100px a los lados
        if hasattr(self, 'texto_redactar'):
            self.texto_redactar.setViewportMargins(100, 10, 100, 10)

    def toggle_dark_mode(self):
        self.is_dark_mode = not self.is_dark_mode
        self._aplicar_estilo()
        self._actualizar_iconos_toolbar()

    def _actualizar_iconos_toolbar(self):
        color_icono = 'white' if self.is_dark_mode else 'black'
        iconos = {
            'Deshacer': 'fa5s.undo', 'Rehacer': 'fa5s.redo', 'Negrita': 'fa5s.bold',
            'Cursiva': 'fa5s.italic', 'Subrayado': 'fa5s.underline',
            'Alinear Izquierda': 'fa5s.align-left', 'Centrar': 'fa5s.align-center',
            'Alinear Derecha': 'fa5s.align-right', 'Justificar Texto': 'fa5s.align-justify',
            'Insertar Imagen': 'fa5s.image'
        }
        for accion in self.toolbar_redactar.actions():
            if accion.toolTip() in iconos:
                accion.setIcon(qta.icon(iconos[accion.toolTip()], color=color_icono))

    def _construir_tab_descubrir(self):
        layout = QVBoxLayout(self.tab_descubrir)
        layout.setContentsMargins(20, 20, 20, 20)

        layout_filtros = QHBoxLayout()
        layout_filtros.addWidget(QLabel(self._t("Categoría:")))
        self.combo_categoria = QComboBox()
        self.combo_categoria.addItems([self._t("Todas")] + TEMATICAS)
        layout_filtros.addWidget(self.combo_categoria)

        layout_filtros.addWidget(QLabel(self._t("Etiqueta:")))
        self.entrada_etiqueta_ui = QLineEdit()
        self.entrada_etiqueta_ui.setFixedWidth(150)
        layout_filtros.addWidget(self.entrada_etiqueta_ui)

        layout_filtros.addWidget(QLabel(self._t("Idioma:")))
        self.combo_idioma = QComboBox()
        self.combo_idioma.addItems([self._t("Todos")] + IDIOMAS)
        layout_filtros.addWidget(self.combo_idioma)

        self.btn_buscar = QPushButton(self._t("Buscar"))
        self.btn_buscar.clicked.connect(self._aplicar_filtros)
        layout_filtros.addWidget(self.btn_buscar)

        self.btn_sorprendeme = QPushButton("¡Sorpréndeme!")
        layout_filtros.addWidget(self.btn_sorprendeme)
        
        layout_filtros.addStretch()
        layout.addLayout(layout_filtros)

        self.scroll_descubrir = QScrollArea()
        self.scroll_descubrir.setWidgetResizable(True)
        
        self.widget_tarjetas = QWidget()
        self.layout_tarjetas = QVBoxLayout(self.widget_tarjetas)
        self.layout_tarjetas.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.layout_tarjetas.setSpacing(15) 
        
        self.scroll_descubrir.setWidget(self.widget_tarjetas)
        layout.addWidget(self.scroll_descubrir)

        layout_pag = QHBoxLayout()
        self.btn_pag_ant = QPushButton("◀ Anterior")
        self.btn_pag_ant.clicked.connect(self._pagina_anterior)
        layout_pag.addWidget(self.btn_pag_ant)

        self.lbl_paginacion = QLabel("Página 1 de 1")
        self.lbl_paginacion.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_paginacion.setStyleSheet("font-weight: bold;")
        layout_pag.addWidget(self.lbl_paginacion, stretch=1)

        self.btn_pag_sig = QPushButton("Siguiente ▶")
        self.btn_pag_sig.clicked.connect(self._pagina_siguiente)
        layout_pag.addWidget(self.btn_pag_sig)

        layout.addLayout(layout_pag)

    def _aplicar_filtros(self):
        self.filtro_categoria_actual = self.combo_categoria.currentText()
        self.filtro_idioma_actual = self.combo_idioma.currentText()
        self.filtro_etiqueta_actual = self.entrada_etiqueta_ui.text().strip().lower()
        self.pagina_actual = 1
        self.actualizar_paginacion()

    def _construir_tab_leyendo(self):
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)

        panel_izq = QWidget()
        layout_izq = QVBoxLayout(panel_izq)
        layout_izq.setContentsMargins(10, 10, 10, 10)
        
        layout_izq.addWidget(QLabel(self._t("Autores seguidos")))
        self.lista_autores_ui = QListWidget()
        layout_izq.addWidget(self.lista_autores_ui, stretch=1)
        
        layout_izq.addWidget(QLabel(self._t("Artículos guardados")))
        self.lista_guardados_ui = QListWidget()
        layout_izq.addWidget(self.lista_guardados_ui, stretch=1)

        btn_guardados_layout = QHBoxLayout()
        self.btn_borrar_guardado = QPushButton(self._t("Borrar"))
        self.btn_exportar_epub = QPushButton("Guardar EPUB")
        btn_guardados_layout.addWidget(self.btn_borrar_guardado)
        btn_guardados_layout.addWidget(self.btn_exportar_epub)
        layout_izq.addLayout(btn_guardados_layout)

        layout_izq.addWidget(QLabel(self._t("Recientes de seguidos")))
        self.lista_recientes_ui = QListWidget()
        layout_izq.addWidget(self.lista_recientes_ui, stretch=1)
        
        self.lista_guardados_ui.itemDoubleClicked.connect(self._abrir_articulo_desde_lista)
        self.lista_recientes_ui.itemDoubleClicked.connect(self._abrir_articulo_desde_lista)
        
        panel_der = QWidget()
        layout_der = QVBoxLayout(panel_der)
        layout_der.setContentsMargins(10, 5, 10, 5) 
        
        self.lbl_titulo_lectura = QLabel(self._t("Doble clic para leer"))
        self.lbl_titulo_lectura.setObjectName("lblTituloLectura")
        self.lbl_titulo_lectura.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_titulo_lectura.setWordWrap(True)
        layout_der.addWidget(self.lbl_titulo_lectura)
        
        self.lbl_respaldos = QLabel()
        self.lbl_respaldos.setObjectName("lblRespaldos")
        self.lbl_respaldos.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_respaldos.hide()
        layout_der.addWidget(self.lbl_respaldos, alignment=Qt.AlignmentFlag.AlignCenter)
        
        self.texto_lectura = QTextEdit()
        self.texto_lectura.setReadOnly(True)
        layout_der.addWidget(self.texto_lectura)

        self.frame_botones_lectura = QHBoxLayout()
        self.frame_botones_lectura.setContentsMargins(0, 5, 0, 0) 
        
        self.btn_guardar = QPushButton(self._t("Guardar"))
        self.btn_editar = QPushButton(self._t("Editar"))
        self.btn_borrar = QPushButton(self._t("Borrar"))
        self.btn_seguir = QPushButton(self._t("Seguir autor"))
        self.btn_ver_autor = QPushButton(self._t("Ver autor"))
        
        self.lbl_heart = QLabel("★")
        self.lbl_heart.setStyleSheet("color: #D4AF37; font-size: 18px;")
        self.lbl_heart.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lbl_count = QLabel("(0)")
        self.lbl_count.setStyleSheet("font-weight: bold; font-size: 13px;")
        self.lbl_count.setCursor(Qt.CursorShape.PointingHandCursor)

        self.btn_zoom_in = QPushButton("A+")
        self.btn_zoom_in.setFixedWidth(35)
        self.btn_zoom_in.clicked.connect(self._aumentar_fuente)
        self.btn_zoom_out = QPushButton("A-")
        self.btn_zoom_out.setFixedWidth(35)
        self.btn_zoom_out.clicked.connect(self._disminuir_fuente)

        self.frame_botones_lectura.addStretch()
        self.frame_botones_lectura.addWidget(self.btn_guardar)
        self.frame_botones_lectura.addWidget(self.btn_editar)
        self.frame_botones_lectura.addWidget(self.btn_borrar)
        self.frame_botones_lectura.addWidget(self.btn_seguir)
        self.frame_botones_lectura.addWidget(self.btn_ver_autor)
        self.frame_botones_lectura.addSpacing(10)
        self.frame_botones_lectura.addWidget(self.lbl_heart)
        self.frame_botones_lectura.addWidget(self.lbl_count)
        self.frame_botones_lectura.addSpacing(10)
        self.frame_botones_lectura.addWidget(self.btn_zoom_out)
        self.frame_botones_lectura.addWidget(self.btn_zoom_in)
        self.frame_botones_lectura.addStretch()

        layout_der.addLayout(self.frame_botones_lectura)

        self.btn_guardar.hide()
        self.btn_editar.hide()
        self.btn_borrar.hide()
        self.btn_seguir.hide()
        self.btn_ver_autor.hide()
        self.lbl_heart.hide()
        self.lbl_count.hide()
        self.btn_zoom_in.hide()
        self.btn_zoom_out.hide()

        splitter.addWidget(panel_izq)
        splitter.addWidget(panel_der)
        splitter.setSizes([250, 950])

        layout_principal = QVBoxLayout(self.tab_leyendo)
        layout_principal.setContentsMargins(0, 0, 0, 0)
        layout_principal.addWidget(splitter)

    def _abrir_articulo_desde_lista(self, item):
        art = item.data(Qt.ItemDataRole.UserRole)
        if art:
            self.tabs.setCurrentWidget(self.tab_leyendo)
            self.mostrar_articulo_completo(art)

    def _aumentar_fuente(self):
        self.tamano_fuente_lectura += 1
        self._aplicar_estilo()
        if self.articulo_actual:
            self.mostrar_articulo_completo(self.articulo_actual)

    def _disminuir_fuente(self):
        if self.tamano_fuente_lectura > 10:
            self.tamano_fuente_lectura -= 1
            self._aplicar_estilo()
            if self.articulo_actual:
                self.mostrar_articulo_completo(self.articulo_actual)

    def _construir_tab_redactar(self):
        layout_principal = QHBoxLayout(self.tab_redactar)
        layout_principal.setContentsMargins(0, 0, 0, 0)
        
        contenedor = QWidget()
        layout = QVBoxLayout(contenedor)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.setSpacing(10)

        form_layout = QGridLayout()
        form_layout.addWidget(QLabel("Título:"), 0, 0)
        self.entrada_titulo_ui = QLineEdit()
        form_layout.addWidget(self.entrada_titulo_ui, 0, 1)

        form_layout.addWidget(QLabel("Etiquetas:"), 1, 0)
        self.entrada_etiquetas_ui = QLineEdit()
        form_layout.addWidget(self.entrada_etiquetas_ui, 1, 1)

        form_layout.addWidget(QLabel("Categoría:"), 2, 0)
        self.combo_categoria_redactar = QComboBox()
        self.combo_categoria_redactar.addItems(TEMATICAS)
        form_layout.addWidget(self.combo_categoria_redactar, 2, 1)
        layout.addLayout(form_layout)

        self.texto_redactar = QTextEdit()
        self.texto_redactar.setAcceptRichText(True)
        layout.addWidget(self.texto_redactar)

        self.toolbar_redactar = self._crear_toolbar()
        layout.insertWidget(1, self.toolbar_redactar)

        bottom_layout = QHBoxLayout()
        bottom_layout.addStretch()
        
        self.btn_cargar_borrador = QPushButton("Cargar Borrador")
        self.btn_cargar_borrador.clicked.connect(self._cargar_borrador)
        self.btn_guardar_borrador = QPushButton("Guardar Borrador")
        self.btn_guardar_borrador.clicked.connect(self._guardar_borrador)
        self.btn_publicar = QPushButton("Publicar artículo")
        self.btn_publicar.clicked.connect(self._publicar_articulo_ui)
        
        bottom_layout.addWidget(self.btn_cargar_borrador)
        bottom_layout.addWidget(self.btn_guardar_borrador)
        bottom_layout.addWidget(self.btn_publicar)
        layout.addLayout(bottom_layout)

        layout_principal.addStretch(1)
        layout_principal.addWidget(contenedor, stretch=8)
        layout_principal.addStretch(1)

    def _crear_toolbar(self):
        toolbar = QToolBar("Formato de Texto")
        toolbar.setIconSize(QSize(20, 20))
        toolbar.setMovable(False)
        
        color_icono = 'white' if self.is_dark_mode else 'black'

        def crear_accion(icono_qta, tooltip, funcion):
            icono = qta.icon(icono_qta, color=color_icono)
            accion = QAction(icono, "", self)
            accion.setToolTip(tooltip)
            accion.triggered.connect(funcion)
            toolbar.addAction(accion)

        crear_accion('fa5s.undo', "Deshacer", self.texto_redactar.undo)
        crear_accion('fa5s.redo', "Rehacer", self.texto_redactar.redo)
        toolbar.addSeparator()
        crear_accion('fa5s.bold', "Negrita", self._formato_negrita)
        crear_accion('fa5s.italic', "Cursiva", self._formato_cursiva)
        crear_accion('fa5s.underline', "Subrayado", self._formato_subrayado)
        toolbar.addSeparator()
        
        accion_h1 = QAction("H1", self)
        accion_h1.setToolTip("Título 1")
        accion_h1.triggered.connect(lambda: self._formato_titulo(24))
        toolbar.addAction(accion_h1)
        
        accion_h2 = QAction("H2", self)
        accion_h2.setToolTip("Título 2")
        accion_h2.triggered.connect(lambda: self._formato_titulo(18))
        toolbar.addAction(accion_h2)
        toolbar.addSeparator()
        
        crear_accion('fa5s.align-left', "Alinear Izquierda", lambda: self._formato_alineacion(Qt.AlignmentFlag.AlignLeft))
        crear_accion('fa5s.align-center', "Centrar", lambda: self._formato_alineacion(Qt.AlignmentFlag.AlignCenter))
        crear_accion('fa5s.align-right', "Alinear Derecha", lambda: self._formato_alineacion(Qt.AlignmentFlag.AlignRight))
        crear_accion('fa5s.align-justify', "Justificar Texto", lambda: self._formato_alineacion(Qt.AlignmentFlag.AlignJustify))
        toolbar.addSeparator()
        
        crear_accion('fa5s.image', "Insertar Imagen", self._insertar_imagen_redactar)
        
        return toolbar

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

    def _formato_titulo(self, tamano):
        fmt = QTextCharFormat()
        fmt.setFontPointSize(tamano)
        fmt.setFontWeight(QFont.Weight.Bold)
        self._aplicar_formato_caracter(fmt)

    def _formato_alineacion(self, alineacion):
        self.texto_redactar.setAlignment(alineacion)

    def _aplicar_formato_caracter(self, fmt):
        cursor = self.texto_redactar.textCursor()
        if not cursor.hasSelection():
            cursor.select(QTextCursor.SelectionType.WordUnderCursor)
        cursor.mergeCharFormat(fmt)
        self.texto_redactar.mergeCurrentCharFormat(fmt)

    def _insertar_imagen_redactar(self):
        ruta, _ = QFileDialog.getOpenFileName(self, "Seleccionar imagen", "", "Imágenes (*.png *.jpg *.jpeg)")
        if ruta:
            img = QImage(ruta)
            if img.width() > 600:
                img = img.scaledToWidth(600, Qt.TransformationMode.SmoothTransformation)
            
            from PyQt6.QtCore import QBuffer, QIODevice
            buffer = QBuffer()
            buffer.open(QIODevice.OpenModeFlag.WriteOnly)
            img.save(buffer, "JPEG")
            b64_data = base64.b64encode(buffer.data().data()).decode('utf-8')
            
            img_fmt = QTextImageFormat()
            img_fmt.setName(f"data:image/jpeg;base64,{b64_data}")
            img_fmt.setWidth(500)
            self.texto_redactar.textCursor().insertImage(img_fmt)

    def _guardar_borrador(self):
        titulo = self.entrada_titulo_ui.text().strip()
        if not titulo:
            QMessageBox.warning(self, "Error", "El título es obligatorio para guardar un borrador.")
            return
        
        if "borradores" not in self.datos_db["config"]:
            self.datos_db["config"]["borradores"] = {}
            
        self.datos_db["config"]["borradores"][titulo] = {
            "titulo": titulo,
            "etiquetas": self.entrada_etiquetas_ui.text().strip(),
            "tematica": self.combo_categoria_redactar.currentText(),
            "html": self.texto_redactar.toHtml()
        }
        
        if self.db:
            self.db.guardar_kv("borradores", self.datos_db["config"]["borradores"])
            
        QMessageBox.information(self, "Borrador", "Borrador guardado.")
        self.entrada_titulo_ui.clear()
        self.entrada_etiquetas_ui.clear()
        self.texto_redactar.clear()

    def _cargar_borrador(self):
        borradores = self.datos_db["config"].get("borradores", {})
        if not borradores:
            QMessageBox.information(self, "Sin borradores", "No tienes borradores guardados.")
            return
            
        dialog = QListWidget()
        dialog.setWindowTitle("Seleccionar borrador para cargar")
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
            self.combo_categoria_redactar.setCurrentText(borrador["tematica"])
            self.texto_redactar.setHtml(borrador["html"])
            dialog.close()
            
        dialog.itemDoubleClicked.connect(cargar_seleccionado)
        dialog.show()

    def _publicar_articulo_ui(self):
        titulo = self.entrada_titulo_ui.text().strip()
        etiquetas_raw = self.entrada_etiquetas_ui.text().strip()
        categoria = self.combo_categoria_redactar.currentText()
        
        if not titulo or not etiquetas_raw:
            QMessageBox.warning(self, "Faltan datos", "El título y las etiquetas son obligatorios.")
            return

        if not self.network:
            QMessageBox.warning(self, "Error", "La red no está conectada.")
            return

        lista_etiquetas = [e.strip() for e in etiquetas_raw.split(',') if e.strip()]
        html_content = self.texto_redactar.toHtml()
        texto_plano = self.texto_redactar.toPlainText()
        
        if hasattr(self, 'editando_id') and self.editando_id:
            articulo_id = self.editando_id
        else:
            articulo_id = f"{self.network.local_id[:8]}-{int(time.time())}"
        
        anuncio = {
            "id": articulo_id, "titulo": titulo, "etiquetas": lista_etiquetas,
            "tematica": categoria, "autor": self.network.local_id,
            "autor_nombre": self.datos_db["config"].get("nombre_usuario", "Anónimo"),
            "autor_descripcion": self.datos_db["config"].get("mi_descripcion", ""),
            "autor_horario": self.datos_db["config"].get("mi_horario", ""),
            "autor_utc_offset": self.datos_db["config"].get("mi_utc_offset", 0.0),
            "idioma": "Español", "likes": [], "respaldos": 0,
            "host": self.network.obtener_ip_local(), "port": self.network.obtener_puerto()
        }
        
        art_completo = anuncio.copy()
        art_completo["contenido"] = {"html": html_content, "texto": texto_plano, "imagenes": {}, "tags": {}}
        
        self.datos_db["mis_articulos"][articulo_id] = art_completo
        
        if self.db:
            self.db.cursor.execute("INSERT OR REPLACE INTO articulos_propios (id, datos) VALUES (?, ?)", 
                                   (articulo_id, json.dumps(art_completo, ensure_ascii=False)))
            self.db.conn.commit()

        self.network.publicar_articulo(anuncio)
        self.recibir_nuevo_articulo(anuncio)
        
        self._cargar_datos_en_ui()

        QMessageBox.information(self, "Publicado", "Artículo publicado en la red.")
        self.editando_id = None
        self.btn_publicar.setText("Publicar artículo")
        self.entrada_titulo_ui.clear()
        self.entrada_etiquetas_ui.clear()
        self.texto_redactar.clear()

    def _construir_tab_mi_espacio(self):
        layout = QVBoxLayout(self.tab_mi_espacio)
        layout.setContentsMargins(40, 20, 40, 20)
        
        layout.addWidget(QLabel(self._t("Mi perfil")))
        self.entrada_nombre_ui = QLineEdit()
        self.entrada_nombre_ui.setPlaceholderText(self._t("Nombre:"))
        layout.addWidget(self.entrada_nombre_ui)

        self.texto_desc_perfil_ui = QTextEdit()
        self.texto_desc_perfil_ui.setPlaceholderText(self._t("Descripción:"))
        self.texto_desc_perfil_ui.setMaximumHeight(80)
        layout.addWidget(self.texto_desc_perfil_ui)

        horario_layout = QHBoxLayout()
        horario_layout.addWidget(QLabel("Horario de conexión:"))
        self.entrada_hora_inicio = QLineEdit()
        self.entrada_hora_inicio.setPlaceholderText("Inicio (ej: 18:00)")
        self.entrada_hora_inicio.setFixedWidth(100)
        horario_layout.addWidget(self.entrada_hora_inicio)
        
        horario_layout.addWidget(QLabel("a"))
        
        self.entrada_hora_fin = QLineEdit()
        self.entrada_hora_fin.setPlaceholderText("Fin (ej: 22:00)")
        self.entrada_hora_fin.setFixedWidth(100)
        horario_layout.addWidget(self.entrada_hora_fin)
        
        self.btn_guardar_perfil = QPushButton(self._t("Guardar Perfil"))
        self.btn_guardar_perfil.clicked.connect(self._guardar_perfil_ui)
        horario_layout.addWidget(self.btn_guardar_perfil)
        horario_layout.addStretch()
        layout.addLayout(horario_layout)
        
        tip_horario = QLabel("El sistema traducirá esta hora automáticamente a la hora local de quien visite tu perfil.")
        tip_horario.setStyleSheet("font-style: italic; font-size: 11px; color: gray;")
        layout.addWidget(tip_horario)

        layout.addWidget(QLabel(self._t("Mis artículos publicados")))
        self.tabla_mis_articulos = QTableWidget()
        self.tabla_mis_articulos.setColumnCount(4) # Ahora son 4 columnas
        self.tabla_mis_articulos.setHorizontalHeaderLabels(["Título", "Categoría", "ID", "Acciones"])
        # El título se estira, las acciones se ajustan a su contenido
        self.tabla_mis_articulos.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.tabla_mis_articulos.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.tabla_mis_articulos.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.tabla_mis_articulos)

        layout.addWidget(QLabel("Mis Colecciones"))
        self.lista_mis_colecciones = QListWidget()
        layout.addWidget(self.lista_mis_colecciones)

    def _abrir_mi_articulo_desde_tabla(self, row, column):
        articulo_id = self.tabla_mis_articulos.item(row, 2).text()
        if articulo_id in self.datos_db["mis_articulos"]:
            art = self.datos_db["mis_articulos"][articulo_id]
            self.tabs.setCurrentWidget(self.tab_leyendo)
            self.mostrar_articulo_completo(art)

    def _editar_mi_articulo(self, articulo_id):
        if articulo_id not in self.datos_db["mis_articulos"]: return
        art = self.datos_db["mis_articulos"][articulo_id]
        
        self.editando_id = articulo_id # Guardamos el ID para saber que estamos editando
        self.entrada_titulo_ui.setText(art.get("titulo", ""))
        self.entrada_etiquetas_ui.setText(", ".join(art.get("etiquetas", [])))
        self.combo_categoria_redactar.setCurrentText(art.get("tematica", "cultura"))
        
        contenido = art.get("contenido", {})
        if "html" in contenido:
            self.texto_redactar.setHtml(contenido["html"])
        else:
            self.texto_redactar.setPlainText(contenido.get("texto", ""))
            
        self.tabs.setCurrentWidget(self.tab_redactar)
        self.btn_publicar.setText("Guardar cambios")

    def _borrar_mi_articulo(self, articulo_id):
        reply = QMessageBox.question(self, "Borrar artículo", 
                                     "¿Seguro que quieres borrar este artículo permanentemente?\nSe enviará una orden a la red.",
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            # Limpiamos localmente de inmediato
            self._limpiar_articulo_borrado(articulo_id)
            # Avisamos a la red
            if self.network:
                self.network.enviar_lapida(articulo_id)
            
            # Si estábamos viendo el artículo, volvemos a Descubrir
            if self.articulo_actual and self.articulo_actual["id"] == articulo_id:
                self.tabs.setCurrentWidget(self.tab_descubrir)
                self.articulo_actual = None
                
            QMessageBox.information(self, "Borrado", "Artículo eliminado correctamente.")

    def _guardar_perfil_ui(self):
        self.datos_db["config"]["nombre_usuario"] = self.entrada_nombre_ui.text().strip()
        self.datos_db["config"]["mi_descripcion"] = self.texto_desc_perfil_ui.toPlainText().strip()
        
        hora_inicio = self.entrada_hora_inicio.text().strip()
        hora_fin = self.entrada_hora_fin.text().strip()
        self.datos_db["config"]["mi_horario"] = f"{hora_inicio} - {hora_fin}"
        
        # Actualizar también mis artículos publicados con el nuevo perfil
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
            
        QMessageBox.information(self, "Perfil", "Perfil guardado correctamente.")

    def _construir_tab_autores(self):
        layout = QVBoxLayout(self.tab_autores)
        layout.setContentsMargins(20, 20, 20, 20)

        self.lbl_nombre_autor_ui = QLabel("Selecciona un autor")
        self.lbl_nombre_autor_ui.setStyleSheet("font-size: 24px; font-weight: bold;")
        self.lbl_nombre_autor_ui.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_nombre_autor_ui)

        self.lbl_estado_autor_ui = QLabel("")
        self.lbl_estado_autor_ui.setStyleSheet("color: gray; font-style: italic;")
        self.lbl_estado_autor_ui.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.lbl_estado_autor_ui)

        self.texto_desc_autor_ui = QTextEdit()
        self.texto_desc_autor_ui.setReadOnly(True)
        self.texto_desc_autor_ui.setMaximumHeight(80)
        layout.addWidget(self.texto_desc_autor_ui)

        layout.addWidget(QLabel("Artículos publicados:"))
        self.lista_articulos_autor_ui = QListWidget()
        self.lista_articulos_autor_ui.itemDoubleClicked.connect(self._abrir_articulo_desde_lista)
        layout.addWidget(self.lista_articulos_autor_ui)

        layout.addWidget(QLabel("Colecciones públicas:"))
        self.lista_colecciones_autor_ui = QListWidget()
        layout.addWidget(self.lista_colecciones_autor_ui)

        btns_autor_layout = QHBoxLayout()
        self.btn_seguir_autor_ui = QPushButton("Seguir")
        self.btn_respaldar_autor_ui = QPushButton("Seguir y Respaldar")
        self.btn_dejar_seguir_ui = QPushButton("Dejar de seguir")
        btns_autor_layout.addWidget(self.btn_seguir_autor_ui)
        btns_autor_layout.addWidget(self.btn_respaldar_autor_ui)
        btns_autor_layout.addWidget(self.btn_dejar_seguir_ui)
        layout.addLayout(btns_autor_layout)

    def _ver_perfil_actual(self):
        if not self.articulo_actual:
            return
        autor_id = self.articulo_actual.get("autor")
        if not autor_id:
            return
            
        self.tabs.setCurrentWidget(self.tab_autores)
        self._abrir_perfil_autor(autor_id)

    def _abrir_perfil_autor(self, autor_id):
        nombre = "Desconocido"
        desc = ""
        horario = ""
        
        # 1. Recopilar los datos del autor
        if self.network and autor_id == self.network.local_id:
            nombre = self.datos_db["config"].get("nombre_usuario", "Yo")
            desc = self.datos_db["config"].get("mi_descripcion", "")
            horario = self.datos_db["config"].get("mi_horario", "")
        else:
            if autor_id in self.datos_db.get("perfiles_autores", {}):
                perfil = self.datos_db["perfiles_autores"][autor_id]
                nombre = perfil.get("nombre", "Desconocido")
                desc = perfil.get("descripcion", "")
                horario = perfil.get("horario", "")

        # 2. Determinar el estado de conexión
        if self.network and autor_id == self.network.local_id:
            texto_estado = "● Tú (en línea ahora)"
        elif self.network and self.network.local_id and autor_id in self.network.node.peer_ids:
            texto_estado = "● En línea ahora"
        else:
            texto_estado = "○ Desconectado"

        # 3. Añadir el horario SIEMPRE (si es que tiene uno configurado)
        if horario and horario.strip() != "" and horario.strip() != "-":
            texto_estado += f"   |   ◷ Suele conectarse: {horario}"

        # 4. Actualizar la interfaz
        self.lbl_estado_autor_ui.setText(texto_estado)
        self.lbl_nombre_autor_ui.setText(nombre)
        self.texto_desc_autor_ui.setPlainText(desc if desc else "Este autor no ha escrito una descripción.")

        # 5. Cargar los artículos del autor
        self.lista_articulos_autor_ui.clear()
        for art in self.datos_db["articulos_descubiertos"]:
            if art.get("autor") == autor_id:
                item = QListWidgetItem(f"📄 {art.get('titulo', 'Sin título')}")
                item.setData(Qt.ItemDataRole.UserRole, art)
                self.lista_articulos_autor_ui.addItem(item)
                
        self.lista_colecciones_autor_ui.clear()

    def _construir_tab_avisos(self):
        layout = QVBoxLayout(self.tab_avisos)
        layout.setContentsMargins(20, 20, 20, 20)
        
        layout.addWidget(QLabel("Notificaciones y Avisos"))
        
        self.lista_notificaciones_ui = QListWidget()
        layout.addWidget(self.lista_notificaciones_ui)

        btn_avisos_layout = QHBoxLayout()
        self.btn_quitar_etiqueta_ui = QPushButton("Quitarme la etiqueta")
        self.btn_borrar_aviso_ui = QPushButton("Borrar aviso")
        btn_avisos_layout.addWidget(self.btn_quitar_etiqueta_ui)
        btn_avisos_layout.addWidget(self.btn_borrar_aviso_ui)
        layout.addLayout(btn_avisos_layout)

    def _cargar_datos_en_ui(self):
        nombre = self.datos_db["config"].get("nombre_usuario", "Usuario Anónimo")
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
            self.tabla_mis_articulos.setItem(i, 0, QTableWidgetItem(art.get("titulo", "")))
            self.tabla_mis_articulos.setItem(i, 1, QTableWidgetItem(art.get("tematica", "")))
            self.tabla_mis_articulos.setItem(i, 2, QTableWidgetItem(aid))
            
            # --- NUEVOS BOTONES DE ACCIÓN ---
            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(0, 0, 0, 0)
            action_layout.setSpacing(5)
            
            btn_edit = QToolButton()
            btn_edit.setIcon(qta.icon('fa5s.edit', color='#005a9e'))
            btn_edit.setToolTip("Editar artículo")
            btn_edit.clicked.connect(lambda checked, a_id=aid: self._editar_mi_articulo(a_id))
            
            btn_delete = QToolButton()
            btn_delete.setIcon(qta.icon('fa5s.trash-alt', color='#d9534f'))
            btn_delete.setToolTip("Borrar artículo")
            btn_delete.clicked.connect(lambda checked, a_id=aid: self._borrar_mi_articulo(a_id))
            
            action_layout.addWidget(btn_edit)
            action_layout.addWidget(btn_delete)
            action_layout.addStretch()
            self.tabla_mis_articulos.setCellWidget(i, 3, action_widget)

        self.lista_mis_colecciones.clear()
        for cid, col in self.datos_db.get("mis_colecciones", {}).items():
            self.lista_mis_colecciones.addItem(f"{col.get('titulo', '')} ({len(col.get('articulos', []))} artículos)")

        self.actualizar_paginacion()
        self._poblar_listas_laterales()

    def _poblar_listas_laterales(self):
        self.lista_autores_ui.clear()
        for autor_id in self.datos_db["config"].get("autores_seguidos", []):
            nombre = "Desconocido"
            if autor_id in self.datos_db["perfiles_autores"]:
                nombre = self.datos_db["perfiles_autores"][autor_id].get("nombre", "Desconocido")
            self.lista_autores_ui.addItem(f"👤 {nombre}")

        self.lista_guardados_ui.clear()
        for aid, art in self.datos_db["articulos_guardados"].items():
            titulo = art.get("titulo", "Sin título")
            item = QListWidgetItem(f"💾 {titulo}")
            item.setData(Qt.ItemDataRole.UserRole, art)
            self.lista_guardados_ui.addItem(item)

        self.lista_recientes_ui.clear()
        seguidos = set(self.datos_db["config"].get("autores_seguidos", []))
        for art in self.datos_db["articulos_descubiertos"]:
            if art.get("autor") in seguidos:
                item = QListWidgetItem(f"📄 {art.get('titulo', 'Sin título')}")
                item.setData(Qt.ItemDataRole.UserRole, art)
                self.lista_recientes_ui.addItem(item)

    def _guardar_articulo_actual(self):
        if not self.articulo_actual:
            return
        
        aid = self.articulo_actual["id"]
        if aid in self.datos_db["articulos_guardados"]:
            QMessageBox.information(self, "Ya guardado", "Este artículo ya está en tus guardados.")
            return

        art_a_guardar = self.articulo_actual.copy()
        self.datos_db["articulos_guardados"][aid] = art_a_guardar
        
        if self.db:
            self.db.guardar_articulo_guardado(art_a_guardar)

        if self.network and art_a_guardar.get("autor") != self.network.local_id:
            self.network.enviar_save_ping(aid, art_a_guardar["autor"])

        self._poblar_listas_laterales()
        self.btn_guardar.hide()
        
        QMessageBox.information(self, "Guardado", "Artículo añadido a tu lista de guardados.\nAhora ayudas a mantenerlo en la red.")

    def _borrar_articulo_guardado(self):
        item_sel = self.lista_guardados_ui.currentItem()
        if not item_sel:
            QMessageBox.warning(self, "Sin selección", "Selecciona un artículo guardado para borrar.")
            return
            
        art = item_sel.data(Qt.ItemDataRole.UserRole)
        aid = art["id"]
        
        if self.db:
            self.db.cursor.execute("DELETE FROM articulos_guardados WHERE id = ?", (aid,))
            self.db.conn.commit()
            
        if aid in self.datos_db["articulos_guardados"]:
            del self.datos_db["articulos_guardados"][aid]
            
        if self.network and art.get("autor") != self.network.local_id:
            self.network.enviar_remove_ping(aid, art.get("autor"))
            
        self._poblar_listas_laterales()
        if self.articulo_actual and self.articulo_actual["id"] == aid:
            self.btn_guardar.show()

    def _dar_me_gusta(self, event):
        if not self.articulo_actual or not self.network:
            return
            
        aid = self.articulo_actual["id"]
        autor = self.articulo_actual.get("autor")
        
        if autor == self.network.local_id:
            QMessageBox.information(self, "Tu artículo", "No puedes darle 'Me gusta' a tu propio artículo.")
            return

        likes_actuales = self.articulo_actual.get("likes", [])
        if self.network.local_id in likes_actuales:
            QMessageBox.information(self, "Ya votaste", "Ya le has dado 'Me gusta' a este artículo.")
            return

        likes_actuales.append(self.network.local_id)
        self.articulo_actual["likes"] = likes_actuales
        
        self.lbl_count.setText(f"({len(likes_actuales)})")
        self.lbl_heart.setStyleSheet("color: #D4AF37; font-size: 20px;") 

        if self.db:
            self.db.guardar_like(aid, likes_actuales)

        self.network.enviar_like(aid, autor)

    def actualizar_like_en_vivo(self, value):
        aid = value.get("id")
        peer_que_vota = value.get("peer")
        
        if self.articulo_actual and self.articulo_actual["id"] == aid:
            likes = self.articulo_actual.get("likes", [])
            if peer_que_vota not in likes:
                likes.append(peer_que_vota)
                self.articulo_actual["likes"] = likes
                self.lbl_count.setText(f"({len(likes)})")
                if self.db:
                    self.db.guardar_like(aid, likes)

    def recibir_nuevo_articulo(self, art):
        # 1. GUARDAR EL PERFIL DEL AUTOR (Nombre, descripción y horario)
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
            if "autor_utc_offset" in art: 
                self.datos_db["perfiles_autores"][autor_id]["utc_offset"] = art["autor_utc_offset"]

        # 2. Manejo de avisos del sistema (respaldos y likes)
        if art.get("is_ping"):
            aid = art["id"]
            if self.articulo_actual and self.articulo_actual["id"] == aid:
                if art["tipo"] == "save":
                    self.articulo_actual["respaldos"] = self.articulo_actual.get("respaldos", 0) + 1
                elif art["tipo"] == "remove":
                    self.articulo_actual["respaldos"] = max(0, self.articulo_actual.get("respaldos", 0) - 1)
                self.mostrar_articulo_completo(self.articulo_actual)
            return

        # 3. Manejo de avisos de nuevos seguidores
        if art.get("is_follow_ping"):
            msg = f"👤 {art.get('nombre')} te ha empezado a {art.get('tipo')}"
            self.lista_notificaciones_ui.addItem(msg)
            return

        # 4. Manejo de artículos nuevos
        if not any(a["id"] == art["id"] for a in self.datos_db["articulos_descubiertos"]):
            self.datos_db["articulos_descubiertos"].append(art)
            if self.db:
                self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", 
                                       (art["id"], json.dumps(art, ensure_ascii=False)))
                self.db.conn.commit()
            self.actualizar_paginacion()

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
        self.actualizar_paginacion()
        
        # Si estábamos leyendo el artículo borrado, limpiamos la pantalla
        if self.articulo_actual and self.articulo_actual["id"] == aid:
            self.texto_lectura.clear()
            self.lbl_titulo_lectura.setText("Doble clic para leer")
            self.articulo_actual = None

    def actualizar_paginacion(self):
        for i in reversed(range(self.layout_tarjetas.count())): 
            widget = self.layout_tarjetas.itemAt(i).widget()
            if widget is not None:
                widget.deleteLater()

        # IGNORAR ARTÍCULOS CORRUPTOS O VACÍOS (Fantasmas)
        art_filtrados = [a for a in self.datos_db["articulos_descubiertos"] 
                         if a.get("titulo") and a.get("autor") and a.get("id")]
        
        if self.filtro_categoria_actual != "Todas" and self.filtro_categoria_actual != self._t("Todas"):
            art_filtrados = [a for a in art_filtrados if a.get("tematica") == self.filtro_categoria_actual]
        if self.filtro_idioma_actual != "Todos" and self.filtro_idioma_actual != self._t("Todos"):
            art_filtrados = [a for a in art_filtrados if a.get("idioma", "Español") == self.filtro_idioma_actual]
        if self.filtro_etiqueta_actual:
            art_filtrados = [a for a in art_filtrados if any(self.filtro_etiqueta_actual in str(e).lower() for e in a.get("etiquetas", []))]

        art_filtrados.sort(key=lambda x: int(x["id"].split("-")[-1]) if "-" in x["id"] else 0, reverse=True)

        total = len(art_filtrados)
        total_pags = max(1, (total + self.articulos_por_pagina - 1) // self.articulos_por_pagina)
        
        if self.pagina_actual > total_pags: self.pagina_actual = total_pags
        if self.pagina_actual < 1: self.pagina_actual = 1

        inicio = (self.pagina_actual - 1) * self.articulos_por_pagina
        fin = inicio + self.articulos_por_pagina

        self.lbl_paginacion.setText(f"Página {self.pagina_actual} de {total_pags}, mostrando {min(total, self.articulos_por_pagina)} de {total} artículos")

        for art in art_filtrados[inicio:fin]:
            full_art = next((a for a in self.datos_db["articulos_guardados"].values() if a["id"] == art["id"]), None)
            card = ArticleCard(art, full_art)
            card.clicked.connect(self.abrir_articulo)
            self.layout_tarjetas.addWidget(card)

    def _pagina_anterior(self):
        if self.pagina_actual > 1:
            self.pagina_actual -= 1
            self.actualizar_paginacion()

    def _pagina_siguiente(self):
        self.pagina_actual += 1
        self.actualizar_paginacion()

    def abrir_articulo(self, art):
        aid = art["id"]
        self.articulo_actual = art
        self.tabs.setCurrentWidget(self.tab_leyendo)
        self.lbl_titulo_lectura.setText(art.get("titulo", "Sin título"))
        self.texto_lectura.setPlainText("Solicitando el artículo a la red...")
        
        self.lbl_respaldos.hide()
        self.btn_guardar.hide()
        self.btn_editar.hide()
        self.btn_borrar.hide()
        self.btn_seguir.hide()
        self.btn_ver_autor.hide()
        self.lbl_heart.hide()
        self.lbl_count.hide()
        self.btn_zoom_in.hide()
        self.btn_zoom_out.hide()
        
        # 1. ¿Es un artículo mío? Lo sacamos de mis_articulos
        if aid in self.datos_db["mis_articulos"]:
            self.mostrar_articulo_completo(self.datos_db["mis_articulos"][aid])
            
        # 2. ¿Lo tengo guardado (respaldado)? Lo sacamos de guardados
        elif aid in self.datos_db["articulos_guardados"]:
            self.mostrar_articulo_completo(self.datos_db["articulos_guardados"][aid])
            
        # 3. Si no lo tengo, lo pido a la red
        else:
            if self.network:
                self.network.pedir_articulo(aid, art.get("autor"))

    def mostrar_articulo_completo(self, art):
        self.articulo_actual = art
        self.lbl_titulo_lectura.setText(art.get("titulo", "Sin título"))
        
        aid = art["id"]
        # Guardar en base de datos para que no tengamos que pedirlo de nuevo
        for i, a in enumerate(self.datos_db["articulos_descubiertos"]):
            if a["id"] == aid:
                self.datos_db["articulos_descubiertos"][i] = art
                if self.db:
                    self.db.cursor.execute("INSERT OR REPLACE INTO articulos_descubiertos (id, datos) VALUES (?, ?)", 
                                           (aid, json.dumps(art, ensure_ascii=False)))
                    self.db.conn.commit()
                break
        
        es_mio = art.get("autor") == self.network.local_id if self.network else False
        
        if es_mio:
            self.btn_editar.show()
            self.btn_borrar.show()
        else:
            self.btn_guardar.show()
            self.btn_seguir.show()
            
        self.btn_ver_autor.show()
        self.lbl_heart.show()
        self.lbl_count.show()
        self.btn_zoom_in.show()
        self.btn_zoom_out.show()
        
        likes = art.get("likes", [])
        self.lbl_count.setText(f"({len(likes)})")
        
        respaldos = art.get("respaldos", 0)
        if respaldos > 0:
            self.lbl_respaldos.setText(f"⚡ Respaldado por {respaldos} nodo(s) activos")
            self.lbl_respaldos.show()
        else:
            self.lbl_respaldos.hide()

        contenido = art.get("contenido", {})
        self.texto_lectura.clear()
        
        if isinstance(contenido, dict) and "html" in contenido:
            self.texto_lectura.setHtml(contenido["html"])
            # Restaurar márgenes y fuente
            self.texto_lectura.setViewportMargins(100, 10, 100, 10)
            cursor = self.texto_lectura.textCursor()
            cursor.select(QTextCursor.SelectionType.Document)
            fmt = QTextCharFormat()
            fmt.setFontPointSize(self.tamano_fuente_lectura)
            cursor.mergeCharFormat(fmt)
            self.texto_lectura.setTextCursor(cursor)
            return
            
        if not isinstance(contenido, dict):
            self.texto_lectura.setPlainText(str(contenido))
            return

        # (El resto de la función de renderizado de texto_plano se mantiene igual)
        texto_plano = contenido.get("texto", "")
        imagenes = contenido.get("imagenes", {})
        tags = contenido.get("tags", {})
        tag_configs = contenido.get("tag_configs", {})

        self.texto_lectura.setPlainText(texto_plano)
        self.texto_lectura.setViewportMargins(100, 10, 100, 10)
        cursor = self.texto_lectura.textCursor()

        def tk_index_to_abs(tk_idx):
            try:
                linea, col = map(int, tk_idx.split('.'))
                lineas = texto_plano.split('\n')
                offset = sum(len(l) + 1 for l in lineas[:linea-1])
                return offset + col
            except:
                return 0

        for tag, rangos in tags.items():
            fmt = QTextCharFormat()
            block_fmt = QTextBlockFormat()
            has_char_fmt = False
            has_block_fmt = False

            if tag == "bold": fmt.setFontWeight(QFont.Weight.Bold); has_char_fmt = True
            elif tag == "italic": fmt.setFontItalic(True); has_char_fmt = True
            elif tag == "underline": fmt.setFontUnderline(True); has_char_fmt = True
            elif tag in tag_configs:
                config = tag_configs[tag]
                if "font" in config:
                    parts = config["font"].split()
                    if len(parts) >= 2:
                        try: fmt.setFontPointSize(int(parts[-1])); has_char_fmt = True
                        except: pass
                if "justify" in config:
                    if config["justify"] == "center": block_fmt.setAlignment(Qt.AlignmentFlag.AlignCenter)
                    elif config["justify"] == "right": block_fmt.setAlignment(Qt.AlignmentFlag.AlignRight)
                    elif config["justify"] == "left": block_fmt.setAlignment(Qt.AlignmentFlag.AlignLeft)
                    has_block_fmt = True

            for i in range(0, len(rangos), 2):
                start = tk_index_to_abs(rangos[i])
                end = tk_index_to_abs(rangos[i+1])
                if start >= len(texto_plano): continue

                cursor.setPosition(start)
                cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
                if has_char_fmt: cursor.mergeCharFormat(fmt)
                if has_block_fmt: cursor.mergeBlockFormat(block_fmt)

        for img_id, b64 in imagenes.items():
            img_fmt = QTextImageFormat()
            img_fmt.setName(f"data:image/jpeg;base64,{b64}")
            img_fmt.setWidth(600) 
            
            cursor = self.texto_lectura.textCursor()
            cursor.movePosition(QTextCursor.MoveOperation.Start)
            doc = self.texto_lectura.document()
            
            while True:
                cursor = doc.find(f"[{img_id}]", cursor)
                if cursor.isNull(): break
                cursor.insertImage(img_fmt)
