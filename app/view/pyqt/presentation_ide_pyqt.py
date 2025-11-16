import os
import sys
import json
from typing import List, Dict, Optional
from pathlib import Path

from PyQt6.QtCore import Qt, QDir, QFileSystemWatcher, pyqtSignal, QTimer, QSize, QByteArray, QStringListModel, QPoint
from PyQt6.QtGui import (
    QFont, QTextCursor, QColor, QSyntaxHighlighter, QTextCharFormat, 
    QBrush, QIcon, QPixmap, QPainter, QAction, QKeySequence
)
from PyQt6.QtSvg import QSvgRenderer
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QSplitter, QFileDialog, QMessageBox, QPlainTextEdit, QLabel, 
    QTableWidget, QTableWidgetItem, QTabWidget, QToolBar, QPushButton, 
    QTextEdit, QTreeWidget, QTreeWidgetItem, QDockWidget, QMenuBar,
    QMenu, QStatusBar, QMdiArea, QMdiSubWindow, QLineEdit, QComboBox,
    QSpinBox, QCheckBox, QGroupBox, QGridLayout, QFrame, QScrollArea,
    QInputDialog, QFontDialog, QCompleter, QDialog, QColorDialog
)

from app.lexer.presentation_tokenizer import Tokenizer
from app.parser.presentation_parser import PresentationParser
from app.lexer.presentation_lexer_exception import LexerException
from app.parser.presentation_parser_exception import ParserException
from app.lexer.presentation_token import Token
from app.controller.reveal_compiler import compile_to_reveal, CompilationError, KNOWN_THEMES
from app.parser.presentation_grammar import GRAMMAR

# Vista web para previsualización de HTML Reveal (si está disponible)
WEB_ENGINE_AVAILABLE = False
try:
    from PyQt6.QtWebEngineWidgets import QWebEngineView
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QDesktopServices
    WEB_ENGINE_AVAILABLE = True
except Exception:
    from PyQt6.QtCore import QUrl
    from PyQt6.QtGui import QDesktopServices
    WEB_ENGINE_AVAILABLE = False


class IconFactory:
    """Creador de iconos a partir de SVG embebidos."""

    THEME = "dark"

    # SVGs minimalistas (fill="currentColor")
    _svgs = {
        "new": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M4 4h12l4 4v12a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z" opacity=".3"/>
          <path d="M12 7v5H7v2h5v5h2v-5h5v-2h-5V7z"/>
        </svg>
        """,
        "open": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M4 4h7l2 2h7a2 2 0 0 1 2 2v2H4V6a2 2 0 0 1 2-2z"/>
          <path d="M2 10h20l-2.5 9a2 2 0 0 1-2 1.5H6.5a2 2 0 0 1-2-1.5L2 10z" opacity=".8"/>
        </svg>
        """,
        "save": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M5 3h12l4 4v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z"/>
          <rect x="7" y="7" width="7" height="5" fill="currentColor"/>
          <rect x="7" y="14" width="10" height="6" fill="currentColor" opacity=".5"/>
        </svg>
        """,
        "analyze": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M8 5v14l11-7z"/>
        </svg>
        """,
        "tokenize": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <circle cx="10" cy="10" r="6"/>
          <rect x="15" y="15" width="7" height="2" transform="rotate(45 15 15)"/>
        </svg>
        """,
        "compile": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M8 5v14l11-7z"/>
          <rect x="3" y="4" width="3" height="16" opacity=".5"/>
        </svg>
        """,
        "refresh": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M12 6V3l4 4-4 4V8a4 4 0 1 0 4 4h2a6 6 0 1 1-6-6z"/>
        </svg>
        """,
        "folder": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M4 5h7l2 2h7a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z"/>
        </svg>
        """,
        "folder-open": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M4 5h7l2 2h7a2 2 0 0 1 2 2v2H4V7a2 2 0 0 1 2-2z"/>
          <path d="M2 11h20l-2.5 8a2 2 0 0 1-2 1.5H6.5a2 2 0 0 1-2-1.5L2 11z"/>
        </svg>
        """,
        "file": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M6 2h9l5 5v15a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/>
        </svg>
        """,
        "settings": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M12 8a4 4 0 1 1 0 8 4 4 0 0 1 0-8zm9.4 4a7.4 7.4 0 0 0-.2-1.6l2-1.5-2-3.4-2.3.7a7.8 7.8 0 0 0-1.3-1.2l.4-2.4H14l-.7 2.3a7.8 7.8 0 0 0-1.6 0L11 1.9H7.3l.4 2.4c-.5.3-.9.7-1.3 1.2l-2.3-.7-2 3.4 2 1.5c-.1.5-.2 1-.2 1.6s.1 1.1.2 1.6l-2 1.5 2 3.4 2.3-.7c.4.5.8.9 1.3 1.2l-.4 2.4H11l.7-2.3c.5.1 1.1.1 1.6 0l.7 2.3h3.7l-.4-2.4c.5-.3.9-.7 1.3-1.2l2.3.7 2-3.4-2-1.5c.1-.5.2-1 .2-1.6z"/>
        </svg>
        """,
        "zoom-in": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 5 1.5-1.5-5-5zM9.5 14A4.5 4.5 0 1 1 14 9.5 4.5 4.5 0 0 1 9.5 14z"/>
          <path d="M10 8h-1v1H8v1h1v1h1v-1h1V9h-1V8z"/>
        </svg>
        """,
        "zoom-out": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M15.5 14h-.79l-.28-.27A6.471 6.471 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 5 1.5-1.5-5-5zM9.5 14A4.5 4.5 0 1 1 14 9.5 4.5 4.5 0 0 1 9.5 14z"/>
          <rect x="8" y="9" width="3" height="1"/>
        </svg>
        """,
        "rename": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25z"/>
          <path d="M20.71 7.04a1 1 0 0 0 0-1.41l-2.34-2.34a1 1 0 0 0-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"/>
        </svg>
        """,
        "delete": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M6 7h12l-1 14a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2L6 7z" opacity=".7"/>
          <path d="M9 4h6l1 2H8l1-2z"/>
          <rect x="10" y="10" width="2" height="8"/>
          <rect x="14" y="10" width="2" height="8"/>
        </svg>
        """,
        "new-file": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M6 2h9l5 5v15a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2z"/>
          <path d="M12 8v4H8v2h4v4h2v-4h4v-2h-4V8z"/>
        </svg>
        """,
        "new-folder": """
        <svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg" fill="currentColor">
          <path d="M4 4h7l2 2h7a2 2 0 0 1 2 2v2H4V6a2 2 0 0 1 2-2z"/>
          <path d="M2 11h20l-2.5 8a2 2 0 0 1-2 1.5H6.5a2 2 0 0 1-2-1.5L2 11z"/>
          <path d="M12 12v3H9v2h3v3h2v-3h3v-2h-3v-3z"/>
        </svg>
        """,
    }

    _colors = {
        "dark": {
            "text": QColor("#eaeaea"),
            "accent": QColor("#3498db"),
            "success": QColor("#2ecc71"),
            "warning": QColor("#f1c40f"),
            "danger": QColor("#e74c3c"),
            "muted": QColor("#95a5a6"),
        },
        "light": {
            "text": QColor("#2c3e50"),
            "accent": QColor("#2980b9"),
            "success": QColor("#27ae60"),
            "warning": QColor("#f39c12"),
            "danger": QColor("#c0392b"),
            "muted": QColor("#7f8c8d"),
        },
    }

    @classmethod
    def set_theme(cls, theme: str):
        cls.THEME = theme if theme in ("dark", "light") else "dark"

    @classmethod
    def _render_svg(cls, svg: str, color: QColor, size: int = 16) -> QIcon:
        data = svg.replace("currentColor", color.name()).encode("utf-8")
        renderer = QSvgRenderer(QByteArray(data))
        pixmap = QPixmap(QSize(size, size))
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        renderer.render(painter)
        painter.end()
        return QIcon(pixmap)

    @classmethod
    def get_icon(cls, name: str, size: int = 16, color: QColor | None = None) -> QIcon:
        svg = cls._svgs.get(name, cls._svgs["file"])
        if color is None:
            # Elegir color por tipo
            theme = cls._colors[cls.THEME]
            if name in ("new", "save", "new-file", "new-folder"): color = theme["success"]
            elif name in ("open", "folder", "folder-open"): color = theme["warning"]
            elif name in ("analyze", "tokenize", "settings", "zoom-in", "zoom-out", "rename"): color = theme["accent"]
            elif name == "delete": color = theme["danger"]
            elif name == "refresh": color = theme["accent"]
            else: color = theme["muted"]
        return cls._render_svg(svg, color, size)


class ProjectExplorer(QDockWidget):
    """Explorador de proyectos con árbol de archivos"""
    
    file_opened = pyqtSignal(str)  # Señal cuando se abre un archivo
    
    def __init__(self, parent=None):
        super().__init__("Project Explorer", parent)
        self.setObjectName("ProjectExplorer")
        
        # Widget principal
        main_widget = QWidget()
        layout = QVBoxLayout(main_widget)
        
        # Toolbar del explorador
        toolbar_layout = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Ruta del proyecto...")
        self.browse_btn = QPushButton("")
        self.browse_btn.setMaximumWidth(30)
        self.browse_btn.setIcon(IconFactory.get_icon("folder-open", 18))
        self.refresh_btn = QPushButton("")
        self.refresh_btn.setMaximumWidth(30)
        self.refresh_btn.setIcon(IconFactory.get_icon("refresh", 18))
        
        toolbar_layout.addWidget(self.path_edit)
        toolbar_layout.addWidget(self.browse_btn)
        toolbar_layout.addWidget(self.refresh_btn)
        layout.addLayout(toolbar_layout)
        
        # Árbol de archivos
        self.tree = QTreeWidget()
        self.tree.setHeaderLabel("Files")
        self.tree.setRootIsDecorated(True)
        layout.addWidget(self.tree)

        # Menú contextual (clic derecho)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_context_menu)
        
        self.setWidget(main_widget)
        
        # Conectar eventos
        self.browse_btn.clicked.connect(self.browse_folder)
        self.refresh_btn.clicked.connect(self.refresh_tree)
        self.tree.itemDoubleClicked.connect(self.on_item_double_clicked)
        self.path_edit.returnPressed.connect(self.load_project)
        
        # Cargar proyecto actual
        current_dir = os.getcwd()
        self.path_edit.setText(current_dir)
        self.load_project()
    
    def select_path(self, path: str) -> bool:
        """Selecciona en el árbol el item cuya ruta coincide con "path".
        Expande los padres para que quede visible. Devuelve True si lo encontró.
        """
        try:
            root = self.tree.topLevelItem(0)
            if not root:
                return False
            stack = [root]
            found = None
            while stack:
                item = stack.pop()
                if item.data(0, Qt.ItemDataRole.UserRole) == path:
                    found = item
                    break
                for i in range(item.childCount() - 1, -1, -1):
                    stack.append(item.child(i))
            if found:
                self.tree.setCurrentItem(found)
                # Expandir el camino hasta la hoja
                parent = found.parent()
                while parent:
                    parent.setExpanded(True)
                    parent = parent.parent()
                return True
            return False
        except Exception:
            return False
    
    def browse_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta del proyecto")
        if folder:
            self.path_edit.setText(folder)
            self.load_project()
    
    def load_project(self):
        project_path = self.path_edit.text()
        if os.path.exists(project_path):
            # Sincronizar la ruta del proyecto con el IDE padre, si existe
            try:
                parent = self.parent()
                if parent and hasattr(parent, 'current_project_path'):
                    parent.current_project_path = project_path
            except Exception:
                pass
            self.populate_tree(project_path)
    
    def refresh_tree(self):
        self.load_project()
    
    def populate_tree(self, root_path):
        self.tree.clear()
        root_item = QTreeWidgetItem(self.tree)
        root_item.setText(0, os.path.basename(root_path) or root_path)
        root_item.setData(0, Qt.ItemDataRole.UserRole, root_path)
        root_item.setIcon(0, self.get_folder_icon())
        
        self.add_tree_items(root_item, root_path)
        root_item.setExpanded(True)
    
    def add_tree_items(self, parent_item, path):
        try:
            for item_name in sorted(os.listdir(path)):
                if item_name.startswith('.'):
                    continue
                    
                item_path = os.path.join(path, item_name)
                tree_item = QTreeWidgetItem(parent_item)
                tree_item.setText(0, item_name)
                tree_item.setData(0, Qt.ItemDataRole.UserRole, item_path)
                
                if os.path.isdir(item_path):
                    tree_item.setIcon(0, self.get_folder_icon())
                    # Agregar elementos hijos solo si no está vacío
                    try:
                        if os.listdir(item_path):
                            self.add_tree_items(tree_item, item_path)
                    except PermissionError:
                        pass
                else:
                    tree_item.setIcon(0, self.get_file_icon(item_name))
        except PermissionError:
            pass
    
    def get_folder_icon(self):
        return IconFactory.get_icon("folder", 16)
    
    def get_file_icon(self, filename):
        # Seleccionar icono según la extensión
        ext = os.path.splitext(filename)[1].lower()
        if ext in ['.py', '.pyw']:
            return IconFactory.get_icon("file", 16, QColor("#3498db"))
        elif ext in ['.txt', '.md']:
            return IconFactory.get_icon("file", 16, QColor("#7f8c8d"))
        elif ext in ['.ps', '.pscript']:
            return IconFactory.get_icon("file", 16, QColor("#e74c3c"))
        else:
            return IconFactory.get_icon("file", 16)

    def apply_theme(self, theme: str):
        IconFactory.set_theme(theme)
        # Estilo del explorador según tema
        if theme == 'light':
            tree_bg = "#f8f9fa"; tree_fg = "#2c3e50"; border = "#d0d0d0"
        else:
            tree_bg = "#2b2b2b"; tree_fg = "#ffffff"; border = "#555555"
        self.tree.setStyleSheet(f"""
            QTreeWidget {{
                background-color: {tree_bg};
                color: {tree_fg};
                border: 1px solid {border};
            }}
            QTreeWidget::item:selected {{
                background-color: #3399ff;
                color: #ffffff;
            }}
        """)
        # Botones del toolbar
        self.browse_btn.setIcon(IconFactory.get_icon("folder-open", 18))
        self.refresh_btn.setIcon(IconFactory.get_icon("refresh", 18))
    
    def on_item_double_clicked(self, item):
        file_path = item.data(0, Qt.ItemDataRole.UserRole)
        if os.path.isfile(file_path):
            self.file_opened.emit(file_path)

    def show_context_menu(self, pos):
        """Mostrar menú contextual para operaciones de archivos/carpeta"""
        item = self.tree.itemAt(pos)
        if item is None:
            base_dir = self.path_edit.text() or os.getcwd()
            item_path = base_dir
            is_root = True
        else:
            item_path = item.data(0, Qt.ItemDataRole.UserRole)
            # El primer nivel es la raíz del proyecto, no permitir renombrar/eliminar
            root_item = self.tree.topLevelItem(0)
            is_root = (item is root_item)

        menu = QMenu(self)

        # Abrir
        if os.path.isfile(item_path):
            open_action = menu.addAction(IconFactory.get_icon("open", 16), "Open")
            open_action.triggered.connect(lambda: self.file_opened.emit(item_path))

        # Crear nuevos
        target_dir = item_path if os.path.isdir(item_path) else os.path.dirname(item_path)
        new_file_action = menu.addAction(IconFactory.get_icon("new-file", 16), "New File…")
        new_file_action.triggered.connect(lambda: self.create_file(target_dir))
        new_folder_action = menu.addAction(IconFactory.get_icon("new-folder", 16), "New Folder…")
        new_folder_action.triggered.connect(lambda: self.create_folder(target_dir))

        # Renombrar / Eliminar (no para raíz del proyecto)
        if not is_root:
            menu.addSeparator()
            rename_action = menu.addAction(IconFactory.get_icon("rename", 16), "Rename…")
            rename_action.triggered.connect(lambda: self.rename_item(item_path))
            delete_action = menu.addAction(IconFactory.get_icon("delete", 16), "Delete")
            delete_action.triggered.connect(lambda: self.delete_item(item_path))

        menu.exec(self.tree.mapToGlobal(pos))

    def create_file(self, dir_path: str):
        """Crear un archivo vacío en el directorio dado"""
        name, ok = QInputDialog.getText(self, "Nuevo archivo", "Nombre de archivo:")
        if not ok or not name.strip():
            return
        full_path = os.path.join(dir_path, name.strip())
        # Evitar sobrescribir
        if os.path.exists(full_path):
            QMessageBox.warning(self, "Archivo existe", f"Ya existe: {full_path}")
            return
        try:
            with open(full_path, 'w', encoding='utf-8') as f:
                f.write("")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo crear el archivo:\n{e}")
            return
        self.refresh_tree()

    def create_folder(self, dir_path: str):
        """Crear una carpeta en el directorio dado"""
        name, ok = QInputDialog.getText(self, "Nueva carpeta", "Nombre de carpeta:")
        if not ok or not name.strip():
            return
        full_path = os.path.join(dir_path, name.strip())
        if os.path.exists(full_path):
            QMessageBox.warning(self, "Carpeta existe", f"Ya existe: {full_path}")
            return
        try:
            os.makedirs(full_path, exist_ok=False)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo crear la carpeta:\n{e}")
            return
        self.refresh_tree()

    def rename_item(self, path: str):
        """Renombrar archivo o carpeta"""
        base_dir = os.path.dirname(path)
        old_name = os.path.basename(path)
        new_name, ok = QInputDialog.getText(self, "Renombrar", "Nuevo nombre:", text=old_name)
        if not ok or not new_name.strip():
            return
        new_path = os.path.join(base_dir, new_name.strip())
        if os.path.exists(new_path):
            QMessageBox.warning(self, "Existe", f"Ya existe: {new_path}")
            return
        try:
            os.rename(path, new_path)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo renombrar:\n{e}")
            return
        self.refresh_tree()

    def delete_item(self, path: str):
        """Eliminar archivo o carpeta"""
        if os.path.isdir(path):
            kind = "carpeta"
        else:
            kind = "archivo"
        reply = QMessageBox.question(
            self,
            "Eliminar",
            f"¿Desea eliminar esta {kind}?\n{path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        try:
            if os.path.isdir(path):
                import shutil
                shutil.rmtree(path)
            else:
                os.remove(path)
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo eliminar:\n{e}")
            return
        self.refresh_tree()


class LineNumberArea(QWidget):
    """Área lateral para mostrar números de línea del CodeEditor"""
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor
        self.setMinimumWidth(self.editor.line_number_area_width())

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)


class ColorPreviewPopup(QFrame):
    """Popup ligero para mostrar un preview del color y abrir un selector."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet("""
            QFrame { border: 1px solid #666; background-color: #2b2b2b; border-radius: 6px; }
            QLabel { color: #ffffff; padding: 4px; }
            QPushButton { background-color: #3a3a3a; color: #ffffff; border: 1px solid #555; padding: 4px 8px; }
            QPushButton:hover { background-color: #4a4a4a; }
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)
        self.swatch = QLabel()
        self.swatch.setFixedSize(32, 20)
        self.code_label = QLabel("#000000")
        self.pick_btn = QPushButton("Elegir…")
        layout.addWidget(self.swatch)
        layout.addWidget(self.code_label)
        layout.addWidget(self.pick_btn)
        self._current_range = None  # (start, end)
        self._in_quotes = False

    def set_color(self, color_hex: str):
        # Mostrar el código y pintar la muestra con valores RGB explícitos
        self.code_label.setText(color_hex)
        q = QColor(color_hex)
        if not q.isValid():
            # Fallback: intentar parsear manualmente
            self.swatch.setStyleSheet(f"background-color: {color_hex}; border: 1px solid #888; border-radius: 2px;")
        else:
            r, g, b = q.red(), q.green(), q.blue()
            # Usar rgb() para evitar ambigüedad sobre el canal alfa en QSS
            self.swatch.setStyleSheet(
                f"background-color: rgb({r}, {g}, {b}); border: 1px solid #888; border-radius: 2px;"
            )

    def set_range(self, start: int, end: int):
        self._current_range = (start, end)


class CodeEditor(QPlainTextEdit):
    """Editor de código con resaltado de sintaxis y numeración de líneas"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Configurar fuente monoespaciada
        font = QFont("Consolas", 11)
        font.setFixedPitch(True)
        self.setFont(font)
        
        # Aplicar resaltado de sintaxis
        self.highlighter = PresentationSyntaxHighlighter(self.document())
        
        # Área de números de línea
        self.lineNumberArea = LineNumberArea(self)
        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)
        self.update_line_number_area_width(0)
        self.extra_decorations: List[QTextEdit.ExtraSelection] = []
        self.highlight_current_line()
        
        # Tema por defecto
        self.apply_theme('dark')

        # Popup de color
        self.color_popup: ColorPreviewPopup | None = None
        self.cursorPositionChanged.connect(self._maybe_show_color_popup)

        # Autocompletado (Ctrl+Espacio) estilo IDE moderno
        self.completer: QCompleter | None = None
        self._completion_model = QStringListModel(self)
        self._init_completion()

    # ---------------------------
    # Autocompletado
    # ---------------------------
    def _init_completion(self):
        """Inicializa el sistema de sugerencias con vocabulario del DSL."""
        try:
            self.completer = QCompleter(self)
            self.completer.setModel(self._completion_model)
            self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
            self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
            self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
            self.completer.setWidget(self)
            self.completer.activated.connect(self._insert_completion)
        except Exception:
            self.completer = None

        # Construir vocabulario por contexto desde GRAMMAR
        self._vocab = self._build_vocab_from_grammar(GRAMMAR)
        # Cargar vocabulario base en el modelo
        self._set_completion_items(self._vocab.get('global', []))

    def _build_vocab_from_grammar(self, grammar_text: str) -> Dict[str, List[str]]:
        """Extrae literales de tokens y categorías para sugerencias."""
        import re
        literals: Dict[str, str] = {}
        for m in re.finditer(r'^\s*([A-Z_]+)\s*:\s*"(.*?)"', grammar_text, re.MULTILINE):
            token_name, literal = m.group(1), m.group(2)
            literals[token_name] = literal

        # Categorías
        properties = [
            'COLOR','FONT','ALIGN','STYLE','FIT','OPACITY','CLASS','FRAGMENT','FRAGMENT_INDEX'
        ]
        align_vals = ['CENTER','LEFT','RIGHT','TOP','BOTTOM']
        style_vals = ['BOLD','ITALIC','UNDERLINE']
        fit_vals = ['FILL','FIT','STRETCH','TILE','CENTER_FIT']
        layout_helpers = ['STACK','FIT_TEXT','STRETCH','FRAME']
        element_types = ['TITLE','SUBTITLE','TEXT','IMAGE','BULLET']

        # Global keywords relevantes
        global_kws = [
            'PRESENTATION','SLIDE','THEME','LAYOUT','BACKGROUND',
            'TRANSITION','BACKGROUND_TRANSITION','AUTOSLIDE','COMMENT','NOTES'
        ]

        def to_literals(names: List[str]) -> List[str]:
            out = []
            for n in names:
                if n in literals:
                    out.append(literals[n])
            return sorted(set(out))

        vocab = {
            'global': to_literals(global_kws),
            'properties': [literals[n].lower() if n in literals else n.lower() for n in properties],
            'align_values': to_literals(align_vals),
            'style_values': to_literals(style_vals),
            'fit_values': to_literals(fit_vals),
            'layout_helpers': [literals[n] for n in layout_helpers if n in literals],
            'element_types': [literals[n] for n in element_types if n in literals],
        }
        # Asegurar minúsculas de uso habitual
        for k in list(vocab.keys()):
            vocab[k] = sorted(set([str(x) for x in vocab[k]]))
        return vocab

    def _set_completion_items(self, items: List[str]):
        try:
            self._completion_model.setStringList(items)
        except Exception:
            pass

    def _current_word_prefix(self) -> str:
        cursor = self.textCursor()
        block_text = cursor.block().text()
        col = cursor.positionInBlock()
        left = block_text[:col]
        import re
        m = re.search(r'([A-Za-z_][A-Za-z0-9_]*)$', left)
        return m.group(1) if m else ''

    def _detect_context(self) -> str:
        """Heurística simple de contexto para mejorar sugerencias."""
        cursor = self.textCursor()
        doc_text = self.toPlainText()
        pos = cursor.position()
        window = doc_text[max(0, pos-120):pos]
        w = window.lower()
        # Dentro de propiedades: después de '@(' o tras coma
        if '@(' in w and w.rfind('@(') >= w.rfind(')') if ')' in w else True:
            # Si estamos tras ':' sugerir valores según propiedad previa
            if ':' in w and (w.rfind(':') > w.rfind(',')):
                # Buscar nombre antes de ':'
                import re
                name_match = re.search(r'([a-z_]+)\s*:\s*[^,;]*$', w)
                name = name_match.group(1) if name_match else ''
                if name in ('align',):
                    return 'align_values'
                if name in ('style',):
                    return 'style_values'
                if name in ('fit',):
                    return 'fit_values'
                return 'properties'  # fallback
            return 'properties'
        # En contexto de layout
        if 'layout' in w and w.rfind('layout') > w.rfind('{'):
            return 'layout_helpers'
        # Dentro de un slide: sugerir tipos de elementos
        if 'slide' in w and w.rfind('slide') > w.rfind('{'):
            return 'element_types'
        return 'global'

    def _show_completions(self):
        if not self.completer:
            return
        context = self._detect_context()
        items = self._vocab.get(context, self._vocab.get('global', []))
        self._set_completion_items(items)
        prefix = self._current_word_prefix()
        try:
            self.completer.setCompletionPrefix(prefix)
            rect = self.cursorRect()
            rect.setWidth(350)
            self.completer.complete(rect)
        except Exception:
            pass

    def _insert_completion(self, text: str):
        # Reemplaza el prefijo actual por el texto seleccionado
        cursor = self.textCursor()
        prefix = self._current_word_prefix()
        if prefix:
            cursor.movePosition(QTextCursor.MoveOperation.Left, QTextCursor.MoveMode.MoveAnchor, len(prefix))
            cursor.movePosition(QTextCursor.MoveOperation.Right, QTextCursor.MoveMode.KeepAnchor, len(prefix))
        cursor.insertText(text)
        self.setTextCursor(cursor)


    def apply_theme(self, theme: str):
        IconFactory.set_theme(theme)
        if theme == 'light':
            bg = "#ffffff"; fg = "#2c3e50"; border = "#cccccc"; sel = "#cfe8ff"
            self.gutter_bg_color = QColor("#f0f0f0")
            self.gutter_fg_color = QColor("#7f8c8d")
            self.gutter_border_color = QColor("#d0d0d0")
        else:
            bg = "#2b2b2b"; fg = "#ffffff"; border = "#555555"; sel = "#3399ff"
            self.gutter_bg_color = QColor("#3a3a3a")
            self.gutter_fg_color = QColor("#b0b0b0")
            self.gutter_border_color = QColor("#555555")
        self.setStyleSheet(f"""
            QPlainTextEdit {{
                background-color: {bg};
                color: {fg};
                border: 1px solid {border};
                selection-background-color: {sel};
            }}
        """)
        # Actualizar tema del resaltador para colores de símbolos
        if hasattr(self, 'highlighter') and self.highlighter:
            self.highlighter.set_theme(theme)
        # Estilo del popup de autocompletado (si existe)
        try:
            if self.completer and self.completer.popup():
                self.completer.popup().setStyleSheet(f"""
                    QAbstractItemView {{
                        background-color: {bg};
                        color: {fg};
                        border: 1px solid {border};
                        font-family: Consolas, 'Courier New', monospace;
                        font-size: 10pt;
                    }}
                    QAbstractItemView::item:selected {{
                        background-color: {sel};
                        color: {fg};
                    }}
                """)
        except Exception:
            pass

    def set_editor_font(self, family: str, size: int):
        size = max(8, min(size, 48))
        font = QFont(family, size)
        font.setFixedPitch(True)
        self.setFont(font)
        # Forzar actualización de métricas relacionadas
        self.update_line_number_area_width(0)
        self.highlight_current_line()

    def increase_font_size(self, step: int = 1):
        current = self.font()
        self.set_editor_font(current.family(), current.pointSize() + step)

    def decrease_font_size(self, step: int = 1):
        current = self.font()
        self.set_editor_font(current.family(), current.pointSize() - step)

    def keyPressEvent(self, event):
        # Ctrl+Espacio para mostrar sugerencias
        if (event.modifiers() & Qt.KeyboardModifier.ControlModifier) and event.key() == Qt.Key.Key_Space:
            self._show_completions()
            event.accept()
            return
        # Soporte de navegación del popup: Enter/Return para aceptar o Escape para cerrar
        try:
            if self.completer and self.completer.popup().isVisible():
                if event.key() in (Qt.Key.Key_Enter, Qt.Key.Key_Return):
                    idx = self.completer.popup().currentIndex()
                    text = self.completer.popup().model().data(idx)
                    if text:
                        self._insert_completion(str(text))
                    event.accept()
                    return
                elif event.key() in (Qt.Key.Key_Escape,):
                    self.completer.popup().hide()
                    event.accept()
                    return
        except Exception:
            pass
        # Soporte de zoom con Ctrl + y Ctrl -
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            key = event.key()
            if key in (Qt.Key.Key_Plus, Qt.Key.Key_Equal):
                self.increase_font_size()
                event.accept()
                return
            elif key in (Qt.Key.Key_Minus, Qt.Key.Key_Underscore):
                self.decrease_font_size()
                event.accept()
                return
        super().keyPressEvent(event)

    def line_number_area_width(self) -> int:
        digits = len(str(max(1, self.blockCount())))
        space = 6 + self.fontMetrics().horizontalAdvance('9') * digits
        return space

    def update_line_number_area_width(self, _):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.lineNumberArea.scroll(0, dy)
        else:
            self.lineNumberArea.update(0, rect.y(), self.lineNumberArea.width(), rect.height())
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        cr = self.contentsRect()
        self.lineNumberArea.setGeometry(cr.left(), cr.top(), self.line_number_area_width(), cr.height())

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.lineNumberArea)
        painter.fillRect(event.rect(), self.gutter_bg_color)
        painter.setPen(self.gutter_border_color)
        painter.drawLine(self.lineNumberArea.width() - 1, event.rect().top(), self.lineNumberArea.width() - 1, event.rect().bottom())
        
        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())
        
        painter.setPen(self.gutter_fg_color)
        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.drawText(0, top, self.lineNumberArea.width() - 4, self.fontMetrics().height(),
                                 Qt.AlignmentFlag.AlignRight, number)
            block = block.next()
            top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
            bottom = top + int(self.blockBoundingRect(block).height())
            block_number += 1

    def highlight_current_line(self):
        selection = QTextEdit.ExtraSelection()
        color = QColor(51, 153, 255, 40) if IconFactory.THEME == 'dark' else QColor(207, 232, 255, 100)
        selection.format.setBackground(QBrush(color))
        selection.format.setProperty(QTextCharFormat.Property.FullWidthSelection, True)
        selection.cursor = self.textCursor()
        # Combinar con decoraciones extra (por ejemplo, subrayado de error)
        extras = [selection] + (self.extra_decorations or [])
        self.setExtraSelections(extras)
    
    def set_text(self, text: str):
        self.setPlainText(text)
    
    def get_text(self) -> str:
        return self.toPlainText()
    
    def clear_all(self):
        self.clear()
    
    def highlight_error_line(self, line_number: int, column_number: int | None = None):
        cursor = self.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        for _ in range(max(0, line_number - 1)):
            cursor.movePosition(QTextCursor.MoveOperation.Down)

        # Seleccionar el rango a subrayar: toda la línea o desde columna hasta fin
        line_start = QTextCursor(cursor)
        line_start.movePosition(QTextCursor.MoveOperation.StartOfLine)

        line_end = QTextCursor(cursor)
        line_end.movePosition(QTextCursor.MoveOperation.EndOfLine)

        underline_cursor = QTextCursor(line_start)
        if column_number and column_number > 1:
            underline_cursor.movePosition(
                QTextCursor.MoveOperation.Right,
                QTextCursor.MoveMode.MoveAnchor,
                column_number - 1
            )
        underline_cursor.setPosition(line_end.position(), QTextCursor.MoveMode.KeepAnchor)

        # Aplicar formato de subrayado rojo
        selection = QTextEdit.ExtraSelection()
        selection.format.setUnderlineStyle(QTextCharFormat.UnderlineStyle.SingleUnderline)
        selection.format.setUnderlineColor(QColor(220, 50, 50))
        selection.cursor = underline_cursor

        # Guardar decoración y refrescar extras junto con la línea actual
        self.extra_decorations = [selection]
        # Mover el cursor de vista a la línea del error
        self.setTextCursor(line_start)
        self.highlight_current_line()
    
    def clear_error_highlight(self):
        self.extra_decorations = []
        self.highlight_current_line()

    # -- Color preview/picker -------------------------------------------------
    def _find_color_match_in_block(self, text: str, pos_in_block: int):
        """Devuelve (hex, start, end, in_quotes) si el cursor está sobre un color.
        Soporta #RGB, #RRGGBB y rgb(r,g,b).
        Las posiciones start/end son relativas al bloque.
        """
        import re
        # Buscar todas las coincidencias en la línea
        patterns = [
            re.compile(r'#([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})'),
            re.compile(r'rgb\s*\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*\)')
        ]
        for pat in patterns:
            for m in pat.finditer(text):
                s, e = m.span()
                if s <= pos_in_block <= e:
                    if m.re.pattern.startswith('#') or text[s] == '#':
                        val = m.group(0)
                        # Normalizar #RGB a #RRGGBB para preview
                        if len(val) == 4:
                            r, g, b = val[1], val[2], val[3]
                            val = f"#{r}{r}{g}{g}{b}{b}"
                        in_quotes = (s > 0 and e < len(text) and text[s-1] == '"' and text[e] == '"')
                        return (val, s, e, in_quotes)
                    else:
                        # rgb(...) -> convertir a hex
                        r, g, b = int(m.group(1)), int(m.group(2)), int(m.group(3))
                        r = max(0, min(r, 255)); g = max(0, min(g, 255)); b = max(0, min(b, 255))
                        val = f"#{r:02X}{g:02X}{b:02X}"
                        in_quotes = (s > 0 and e < len(text) and text[s-1] == '"' and text[e] == '"')
                        return (val, s, e, in_quotes)
        return None

    def _maybe_show_color_popup(self):
        cursor = self.textCursor()
        block = cursor.block()
        text = block.text()
        pos_in_block = cursor.positionInBlock()
        match = self._find_color_match_in_block(text, pos_in_block)
        if not match:
            self._hide_color_popup()
            return
        color_hex, s, e, in_quotes = match
        # Crear popup si no existe
        if not self.color_popup:
            self.color_popup = ColorPreviewPopup(self)
            self.color_popup.pick_btn.clicked.connect(self._on_pick_color)
        # Rango absoluto en documento
        start = block.position() + s
        end = block.position() + e
        self.color_popup.set_color(color_hex)
        self.color_popup.set_range(start, end)
        self.color_popup._in_quotes = in_quotes
        # Posicionar al lado del cursor
        rect = self.cursorRect()
        global_pos = self.mapToGlobal(rect.bottomRight())
        self.color_popup.move(global_pos + QPoint(8, 8))
        self.color_popup.show()

    def _hide_color_popup(self):
        if self.color_popup and self.color_popup.isVisible():
            self.color_popup.hide()

    def _on_pick_color(self):
        if not self.color_popup or not self.color_popup._current_range:
            return
        current_hex = self.color_popup.code_label.text()
        initial = QColor(current_hex)
        chosen = QColorDialog.getColor(initial, self, "Seleccionar color")
        if not chosen.isValid():
            return
        new_hex = chosen.name().upper()
        # Reemplazar el literal de color en el documento
        start, end = self.color_popup._current_range
        cursor = self.textCursor()
        cursor.setPosition(start)
        cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
        # Mantener comillas SOLO si la selección las incluye
        selected_text = cursor.selectedText()
        if selected_text.startswith('"') and selected_text.endswith('"'):
            replacement = f'"{new_hex}"'
        else:
            replacement = new_hex
        cursor.insertText(replacement)
        self.setTextCursor(cursor)
        # Actualizar preview
        self.color_popup.set_color(new_hex)
        self._hide_color_popup()

    def contextMenuEvent(self, event):
        menu = self.createStandardContextMenu()
        # Añadir acción "Elegir color…" si el cursor está sobre un color
        cursor = self.textCursor()
        block = cursor.block()
        match = self._find_color_match_in_block(block.text(), cursor.positionInBlock())
        if match:
            action = QAction("Elegir color…", self)
            action.setIcon(IconFactory.get_icon("settings", 16))
            action.triggered.connect(self._on_pick_color)
            menu.addSeparator()
            menu.addAction(action)
        menu.exec(event.globalPos())


class PresentationSyntaxHighlighter(QSyntaxHighlighter):
    """Resaltador de sintaxis para PresentationScript"""
    
    def __init__(self, document):
        super().__init__(document)
        self.theme = 'dark'
        self.highlighting_rules = self._build_rules()

    def set_theme(self, theme: str):
        """Actualiza el tema y reconstruye las reglas de resaltado"""
        self.theme = theme if theme in ('dark', 'light') else 'dark'
        self.highlighting_rules = self._build_rules()
        self.rehighlight()
    
    def _color(self, r, g, b):
        color = QColor(r, g, b)
        return color
    
    def _bold_color(self, r, g, b):
        format = QTextCharFormat()
        format.setForeground(QBrush(self._color(r, g, b)))
        format.setFontWeight(QFont.Weight.Bold)
        return format
    
    def _build_rules(self):
        rules = []
        
        # Palabras clave (azul brillante)
        keyword_format = self._bold_color(86, 156, 214)
        keywords = [
            'presentation', 'slide', 'theme', 'layout', 'background',
            'transition', 'background_transition', 'autoslide',
            'notes', 'comment',
            'title', 'subtitle', 'text', 'image', 'bullet'
        ]
        for word in keywords:
            rules.append((f'\\b{word}\\b', keyword_format))
        
        # Helpers/tipos de layout (verde)
        type_format = self._bold_color(78, 201, 176)
        # Antiguos tipos (si aparecen)
        types = [
            'TITLE_CONTENT', 'TWO_COLUMN', 'CONTENT_ONLY', 'BLANK',
            'TITLE_ONLY', 'COMPARISON', 'PICTURE_WITH_CAPTION'
        ]
        for type_name in types:
            rules.append((f'\\b{type_name}\\b', type_format))

        # Layout helpers actuales usados por el DSL
        helpers = ['stack', 'fit_text', 'stretch', 'frame']
        for h in helpers:
            rules.append((f'\\b{h}\\b', type_format))
        
        # Colores hex (magenta)
        color_format = QTextCharFormat()
        color_format.setForeground(QBrush(self._color(214, 157, 133)))
        rules.append((r'#([0-9A-Fa-f]{3}|[0-9A-Fa-f]{6})', color_format))
        # rgb(...) también como color
        rules.append((r'rgb\s*\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\)', color_format))
        
        # Números (verde claro)
        number_format = QTextCharFormat()
        number_format.setForeground(QBrush(self._color(181, 206, 168)))
        rules.append((r'\\b[0-9]+\\b', number_format))

        # Booleanos (verde claro, igual que números para consistencia)
        rules.append((r'\\b(true|false)\\b', number_format))
        
        # Cadenas (naranja)
        string_format = QTextCharFormat()
        string_format.setForeground(QBrush(self._color(206, 145, 120)))
        rules.append((r'"[^"]*"', string_format))
        
        # Funciones conocidas (p.ej. image(...))
        func_format = self._bold_color(86, 156, 214)
        rules.append((r'\\bimage(?=\s*\()', func_format))

        # Propiedades dentro de atributos @(...): align, color, class, style, fit, opacity, fragment, fragment_index
        prop_format = QTextCharFormat()
        prop_format.setForeground(QBrush(self._color(156, 220, 254)))  # azul claro
        prop_names = ['align','color','class','style','fit','opacity','fragment','fragment_index']
        rules.append((r'\\b(' + '|'.join(prop_names) + r')\\b(?=\s*:)', prop_format))

        # Símbolos (color dependiente del tema)
        symbol_format = QTextCharFormat()
        if getattr(self, 'theme', 'dark') == 'light':
            # Usar color de texto del tema claro (#2c3e50)
            symbol_format.setForeground(QBrush(self._color(44, 62, 80)))
        else:
            symbol_format.setForeground(QBrush(self._color(255, 255, 255)))
        symbols = ['{', '}', '(', ')', ':', ';', ',', '@']
        for symbol in symbols:
            rules.append((f'\\{symbol}', symbol_format))
        
        # Comentarios de línea (gris)
        comment_format = QTextCharFormat()
        comment_format.setForeground(QBrush(self._color(106, 153, 85)))
        rules.append((r'//.*', comment_format))
        
        # Comentarios de bloque (gris)
        rules.append((r'/\\*.*\\*/', comment_format))
        
        return rules
    
    def highlightBlock(self, text: str):
        import re
        for pattern, format in self.highlighting_rules:
            for match in re.finditer(pattern, text):
                start, end = match.span()
                self.setFormat(start, end - start, format)


class DocumentTab(QWidget):
    """Pestaña de documento con editor y metadatos"""
    
    def __init__(self, file_path: str = None, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.is_modified = False
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.editor = CodeEditor()
        layout.addWidget(self.editor)
        
        # Conectar cambios para marcar como modificado
        self.editor.textChanged.connect(self.on_text_changed)
        
        if file_path and os.path.exists(file_path):
            self.load_file()
    
    def load_file(self):
        if self.file_path and os.path.exists(self.file_path):
            try:
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                self.editor.set_text(content)
                self.is_modified = False
            except Exception as e:
                QMessageBox.warning(self, "Error", f"No se pudo cargar el archivo:\n{e}")
    
    def save_file(self, file_path: str = None):
        save_path = file_path or self.file_path
        if not save_path:
            return False
            
        try:
            with open(save_path, 'w', encoding='utf-8') as f:
                f.write(self.editor.get_text())
            self.file_path = save_path
            self.is_modified = False
            return True
        except Exception as e:
            QMessageBox.warning(self, "Error", f"No se pudo guardar el archivo:\n{e}")
            return False
    
    def on_text_changed(self):
        self.is_modified = True
    
    def get_display_name(self):
        if self.file_path:
            name = os.path.basename(self.file_path)
            return f"*{name}" if self.is_modified else name
        return "*Nuevo archivo" if self.is_modified else "Nuevo archivo"


class OutputPanel(QDockWidget):
    """Panel de salida con pestañas para diferentes tipos de información"""
    
    def __init__(self, parent=None):
        super().__init__("Output", parent)
        self.setObjectName("OutputPanel")
        
        # Widget principal con pestañas
        self.tab_widget = QTabWidget()
        
        # Pestaña de resultados
        self.results_text = QTextEdit()
        self.results_text.setReadOnly(True)
        
        self.tab_widget.addTab(self.results_text, "Results")
        
        # Pestaña de errores
        self.errors_text = QTextEdit()
        self.errors_text.setReadOnly(True)
        
        self.tab_widget.addTab(self.errors_text, "Errors")
        
        # Pestaña de árbol sintáctico
        self.parse_tree_text = QTextEdit()
        self.parse_tree_text.setReadOnly(True)
        self.tab_widget.addTab(self.parse_tree_text, "Parse Tree")

        # Pestaña de AST
        self.ast_text = QTextEdit()
        self.ast_text.setReadOnly(True)
        self.tab_widget.addTab(self.ast_text, "AST")

        # Pestaña de tokens
        self.token_table = QTableWidget()
        self.token_table.setColumnCount(4)
        self.token_table.setHorizontalHeaderLabels(["Token", "Type", "Line", "Column"])
        
        self.tab_widget.addTab(self.token_table, "Tokens")
        
        self.setWidget(self.tab_widget)

        # Tema por defecto
        self.apply_theme('dark')

    def update_results(self, message: str, is_success: bool = True):
        """Añade una línea a la pestaña de resultados y la muestra."""
        color = "#28a745" if is_success else "#ff6b6b"
        self.results_text.append(f'<span style="color: {color};">{message}</span>')
        self.tab_widget.setCurrentIndex(0)

    def update_errors(self, errors: str):
        self.errors_text.clear()
        if errors:
            self.errors_text.append(errors)
            self.tab_widget.setCurrentIndex(1)

    def clear_results(self):
        self.results_text.clear()

    def clear_parse_tree(self):
        self.parse_tree_text.clear()

    def clear_ast(self):
        self.ast_text.clear()

    def clear_tokens(self):
        self.token_table.setRowCount(0)

    def update_parse_tree(self, parse_tree_str: str):
        self.parse_tree_text.clear()
        if parse_tree_str:
            self.parse_tree_text.setPlainText(parse_tree_str)
            self.tab_widget.setCurrentIndex(2)

    def update_ast(self, ast_obj):
        self.ast_text.clear()
        if ast_obj is not None:
            try:
                formatted = json.dumps(ast_obj, indent=2, ensure_ascii=False)
            except Exception:
                formatted = str(ast_obj)
            self.ast_text.setPlainText(formatted)
            self.tab_widget.setCurrentIndex(3)

    def update_tokens(self, tokens: List[Token]):
        self.token_table.setRowCount(len(tokens))
        for i, token in enumerate(tokens):
            self.token_table.setItem(i, 0, QTableWidgetItem(str(token.lexeme)))
            self.token_table.setItem(i, 1, QTableWidgetItem(token.get_token_name()))
            self.token_table.setItem(i, 2, QTableWidgetItem(str(token.line)))
            self.token_table.setItem(i, 3, QTableWidgetItem(str(token.column)))
        self.token_table.resizeColumnsToContents()
        self.tab_widget.setCurrentIndex(4)

    def apply_theme(self, theme: str):
        """Aplica estilos al panel de salida según el tema actual."""
        if theme == 'light':
            bg = "#ffffff"; fg = "#2c3e50"; border = "#d0d0d0"; accent = "#2c3e50"
        else:
            bg = "#1e1e1e"; fg = "#e0e0e0"; border = "#444444"; accent = "#9cdcfe"

        # Estilos para los QTextEdit
        te_style = f"""
            QTextEdit {{
                background-color: {bg};
                color: {fg};
                border: 1px solid {border};
                font-family: Consolas, 'Courier New', monospace;
                font-size: 10pt;
            }}
        """
        self.results_text.setStyleSheet(te_style)
        self.errors_text.setStyleSheet(te_style)
        self.parse_tree_text.setStyleSheet(te_style)
        self.ast_text.setStyleSheet(te_style)

        # Estilos para la tabla de tokens
        self.token_table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {bg};
                color: {fg};
                gridline-color: {border};
                font-size: 9pt;
            }}
            QHeaderView::section {{
                background-color: {bg};
                color: {accent};
                border: 1px solid {border};
                padding: 4px;
            }}
        """)


class LL1DslDialog(QDockWidget):
    """Ventana para mostrar el DSL/gramática en notación LL(1)."""
    def __init__(self, parent=None):
        super().__init__("DSL LL(1)", parent)
        self.setObjectName("LL1DslDialog")

        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self.text = QTextEdit()
        self.text.setReadOnly(True)
        font = QFont("Consolas", 10)
        self.text.setFont(font)
        self.text.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)

        # Cargar gramática LL(1)
        header = "// PresentationScript DSL (LL(1) notation)\n\n"
        self.text.setPlainText(header + GRAMMAR)

        layout.addWidget(self.text)
        self.setWidget(widget)

        # Tamaño por defecto
        self.resize(800, 600)

    def apply_theme(self, theme: str):
        """Aplica tema al panel LL1 (solo su editor de texto)."""
        IconFactory.set_theme(theme)
        if theme == 'light':
            bg = "#ffffff"; fg = "#2c3e50"
        else:
            bg = "#1e1e1e"; fg = "#e0e0e0"
        self.setStyleSheet(f"""
            QDockWidget {{ background-color: {bg}; color: {fg}; }}
        """)
        self.text.setStyleSheet(f"""
            QTextEdit {{ background-color: {bg}; color: {fg}; font-family: Consolas, 'Courier New', monospace; }}
        """)


class LanguageGuideDialog(QDialog):
    """Ventana con guía del lenguaje: Temas y Layouts (Reveal.js)."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Guía del Lenguaje")
        self.resize(700, 500)

        container = QWidget(self)
        layout = QVBoxLayout(container)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(8)

        self.tabs = QTabWidget()

        # Tab Temas
        self.themes_text = QTextEdit()
        self.themes_text.setReadOnly(True)
        self.themes_text.setFont(QFont("Consolas", 10))
        themes_header = (
            "// Temas Reveal.js disponibles\n"
            "// Usa: theme: \"nombre_tema\"; en la presentación\n\n"
        )
        theme_list = "\n".join(sorted(KNOWN_THEMES))
        self.themes_text.setPlainText(themes_header + theme_list)
        self.tabs.addTab(self.themes_text, "Temas")

        # Tab Layouts
        self.layouts_text = QTextEdit()
        self.layouts_text.setReadOnly(True)
        self.layouts_text.setFont(QFont("Consolas", 10))
        layouts_header = (
            "// Layout helpers (Reveal.js)\n"
            "// Usa: layout: helper; dentro de slide { ... }\n\n"
        )
        layouts = ["stack", "fit_text", "stretch", "frame"]
        layouts_desc = (
            "stack    : agrupa contenido (vertical/horizontal según uso)\n"
            "fit_text : texto que se ajusta al espacio\n"
            "stretch  : estira contenido para ocupar espacio\n"
            "frame    : marco alrededor del contenido\n\n"
            "Ejemplo:\n"
            "slide \"Ejemplo\" {\n"
            "    layout: fit_text;\n"
            "    title \"Hola\" @(align: center);\n"
            "    image \"cat.png\"; // coloca el archivo en assets/\n"
            "}\n"
        )
        self.layouts_text.setPlainText(layouts_header + "\n".join(layouts) + "\n\n" + layouts_desc)
        self.tabs.addTab(self.layouts_text, "Layouts")

        # Tab Lenguaje (resumen breve + referencia al DSL completo)
        self.lang_text = QTextEdit()
        self.lang_text.setReadOnly(True)
        self.lang_text.setFont(QFont("Consolas", 10))
        lang_body = (
            "// Resumen de sintaxis PresentationScript\n\n"
            "presentation \"Título\" {\n"
            "    theme: \"black\";\n"
            "    background: #112233;\n\n"
            "    slide \"Primera\" {\n"
            "        layout: stack;\n"
            "        title \"Bienvenido\" @(align: center, color: \"white\");\n"
            "        text \"Contenido\";\n"
            "        image \"foto.png\"; // assets/foto.png\n"
            "    }\n"
            "}\n\n"
            "// Para la gramática completa abre: View → DSL LL(1)…\n"
        )
        self.lang_text.setPlainText(lang_body)
        self.tabs.addTab(self.lang_text, "Lenguaje")

        layout.addWidget(self.tabs)
        self.setLayout(layout)

    def apply_theme(self, theme: str):
        """Aplicar tema visual coherente con el IDE."""
        IconFactory.set_theme(theme)
        if theme == 'light':
            bg = "#ffffff"; fg = "#2c3e50"; border = "#d0d0d0"
        else:
            bg = "#1e1e1e"; fg = "#e0e0e0"; border = "#444444"
        self.setStyleSheet(f"""
            QDialog {{ background-color: {bg}; color: {fg}; }}
            QTabWidget::pane {{ border: 1px solid {border}; }}
            QTabBar::tab {{ background-color: {bg}; color: {fg}; padding: 6px 10px; }}
            QTabBar::tab:selected {{ border-bottom: 2px solid {border}; }}
        """)
        te_style = f"""
            QTextEdit {{ background-color: {bg}; color: {fg}; font-family: Consolas, 'Courier New', monospace; }}
        """
        for te in (self.themes_text, self.layouts_text, self.lang_text):
            te.setStyleSheet(te_style)

    # Nota: otros métodos de OutputPanel fueron movidos a su clase correcta.
    
    def update_errors(self, errors: str):
        self.errors_text.clear()
        if errors:
            self.errors_text.append(errors)
            self.tab_widget.setCurrentIndex(1)  # Mostrar pestaña de errores

    def clear_results(self):
        """Limpiar el contenido de la pestaña de resultados"""
        self.results_text.clear()

    def clear_parse_tree(self):
        """Limpiar el contenido del árbol sintáctico"""
        self.parse_tree_text.clear()

    def clear_ast(self):
        """Limpiar el contenido del AST"""
        self.ast_text.clear()

    def clear_tokens(self):
        """Limpiar la tabla de tokens"""
        self.token_table.setRowCount(0)

    def update_parse_tree(self, parse_tree_str: str):
        self.parse_tree_text.clear()
        if parse_tree_str:
            self.parse_tree_text.setPlainText(parse_tree_str)
            # Seleccionar automáticamente la pestaña del árbol sintáctico
            # para cumplir con "pestaña nueva" visible
            self.tab_widget.setCurrentIndex(2)

    def update_ast(self, ast_obj):
        self.ast_text.clear()
        if ast_obj is not None:
            try:
                formatted = json.dumps(ast_obj, indent=2, ensure_ascii=False)
            except Exception:
                formatted = str(ast_obj)
            self.ast_text.setPlainText(formatted)
            # AST está después de Parse Tree
            self.tab_widget.setCurrentIndex(3)

    def update_tokens(self, tokens: List[Token]):
        self.token_table.setRowCount(len(tokens))
        for i, token in enumerate(tokens):
            self.token_table.setItem(i, 0, QTableWidgetItem(str(token.lexeme)))
            # Usar el nombre correcto del tipo de token
            self.token_table.setItem(i, 1, QTableWidgetItem(token.get_token_name()))
            self.token_table.setItem(i, 2, QTableWidgetItem(str(token.line)))
            self.token_table.setItem(i, 3, QTableWidgetItem(str(token.column)))
        
        self.token_table.resizeColumnsToContents()
        # Ajustar índice porque AST también está antes que Tokens
        self.tab_widget.setCurrentIndex(4)  # Mostrar pestaña de tokens


class ImagePreviewDock(QDockWidget):
    """Dock para previsualización de imágenes (PNG/JPG/SVG, etc.)"""
    def __init__(self, parent=None):
        super().__init__("Image Preview", parent)
        self.setObjectName("ImagePreviewDock")

        self._pixmap: Optional[QPixmap] = None
        self._current_path: Optional[str] = None

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        self.info_label = QLabel("Selecciona una imagen para previsualizar")
        self.info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.info_label)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.scroll.setWidget(self.image_label)
        layout.addWidget(self.scroll)

        self.setWidget(container)

        # Tema por defecto
        self.apply_theme('dark')

    def apply_theme(self, theme: str):
        IconFactory.set_theme(theme)
        if theme == 'light':
            bg = "#ffffff"; fg = "#2c3e50"; border = "#d0d0d0"
        else:
            bg = "#1e1e1e"; fg = "#ffffff"; border = "#555555"

        self.setStyleSheet(f"""
            QDockWidget {{
                background-color: {bg};
                color: {fg};
            }}
        """)
        self.info_label.setStyleSheet(f"""
            QLabel {{
                background-color: {bg};
                color: {fg};
                font-size: 10pt;
            }}
        """)
        self.scroll.setStyleSheet(f"""
            QScrollArea {{
                background-color: {bg};
                border: 1px solid {border};
            }}
        """)

    def clear_preview(self):
        self._pixmap = None
        self._current_path = None
        self.image_label.clear()
        self.info_label.setText("Sin imagen seleccionada")

    def is_image_file(self, path: str) -> bool:
        ext = os.path.splitext(path)[1].lower()
        return ext in [
            '.png', '.jpg', '.jpeg', '.gif', '.bmp', '.svg', '.webp'
        ]

    def preview_path(self, path: str):
        if not path or not os.path.isfile(path) or not self.is_image_file(path):
            self.clear_preview()
            return

        self._current_path = path
        ext = os.path.splitext(path)[1].lower()
        pixmap: Optional[QPixmap] = None

        try:
            if ext == '.svg':
                renderer = QSvgRenderer(path)
                # Tomar tamaño por defecto del SVG o un tamaño razonable
                size = renderer.defaultSize()
                if not size.isValid() or size.isEmpty():
                    size = QSize(800, 600)
                pixmap = QPixmap(size)
                pixmap.fill(Qt.GlobalColor.transparent)
                painter = QPainter(pixmap)
                renderer.render(painter)
                painter.end()
            else:
                pixmap = QPixmap(path)
        except Exception:
            pixmap = None

        if not pixmap or pixmap.isNull():
            self.clear_preview()
            return

        self._pixmap = pixmap
        name = os.path.basename(path)
        self.info_label.setText(f"{name} ({pixmap.width()}x{pixmap.height()})")
        self._update_scaled_pixmap()

    def resizeEvent(self, event):
        # Re-escalar la imagen cuando cambia el tamaño del dock o del área de scroll
        try:
            self._update_scaled_pixmap()
        except Exception:
            pass
        super().resizeEvent(event)

    def _update_scaled_pixmap(self):
        # Escala el pixmap actual para ajustarse al área visible manteniendo la relación de aspecto
        if not getattr(self, "_pixmap", None) or self._pixmap is None or self._pixmap.isNull():
            self.image_label.clear()
            return

        # Determinar el tamaño disponible dentro del viewport del QScrollArea
        available_size = self.scroll.viewport().size()
        if not available_size.isValid() or available_size.isEmpty():
            # Fallback al tamaño del label si el viewport aún no está listo
            available_size = self.image_label.size()

        target_w = max(1, available_size.width())
        target_h = max(1, available_size.height())

        # Mantener aspecto con transformación suave
        scaled = self._pixmap.scaled(
            target_w,
            target_h,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        )

        self.image_label.setPixmap(scaled)


class HtmlPreviewDock(QDockWidget):
    """Dock para previsualizar el HTML Reveal generado.

    Implementa múltiples estrategias para garantizar que el preview funcione:
    1. QWebEngineView con setHtml + baseUrl (óptimo para recursos locales)
    2. QWebEngineView con setUrl (fallback para setHtml)
    3. Navegador externo como último recurso
    4. Visualización de errores detallados
    """
    def __init__(self, parent=None):
        super().__init__("HTML Preview", parent)
        self.setObjectName("HtmlPreviewDock")
        self._current_url: Optional[QUrl] = None
        self._current_file_path: Optional[str] = None
        # Servidor HTTP persistente para recursos y preview embebido
        self._server_thread = None
        self._server_port: Optional[int] = None
        self._server_base_dir: Optional[str] = None
        
        # Widget principal con layout
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)
        
        # Barra de estado para mostrar información
        self.status_bar = QStatusBar()
        self.status_bar.setSizeGripEnabled(False)
        
        if WEB_ENGINE_AVAILABLE:
            # Usar QWebEngineView como vista principal
            self.view = QWebEngineView()
            self.view.loadStarted.connect(self._on_load_started)
            self.view.loadFinished.connect(self._on_load_finished)
            self.view.loadProgress.connect(self._on_load_progress)
            
            # Layout con vista y barra de estado
            main_widget = QWidget()
            main_layout = QVBoxLayout(main_widget)
            main_layout.setContentsMargins(0, 0, 0, 0)
            main_layout.setSpacing(0)
            # Controles
            controls = QWidget()
            ctrl_layout = QHBoxLayout(controls)
            ctrl_layout.setContentsMargins(6, 6, 6, 6)
            ctrl_layout.setSpacing(6)

            self.btn_open_ext = QPushButton("Abrir en navegador")
            self.btn_open_ext.clicked.connect(self._on_open_external_clicked)
            self.btn_start_srv = QPushButton("Iniciar servidor")
            self.btn_start_srv.clicked.connect(self._on_start_server_clicked)
            self.btn_stop_srv = QPushButton("Detener servidor")
            self.btn_stop_srv.clicked.connect(self._on_stop_server_clicked)
            self.btn_reload = QPushButton("Recargar")
            self.btn_reload.clicked.connect(self._on_reload_clicked)

            ctrl_layout.addWidget(self.btn_open_ext)
            ctrl_layout.addWidget(self.btn_start_srv)
            ctrl_layout.addWidget(self.btn_stop_srv)
            ctrl_layout.addWidget(self.btn_reload)

            main_layout.addWidget(controls)
            main_layout.addWidget(self.view)
            main_layout.addWidget(self.status_bar)
            
            self.setWidget(main_widget)
            
            # Página inicial
            self._show_initial_page()
        else:
            # Modo sin WebEngine - mostrar mensaje y botones
            self.info = QLabel("Qt WebEngine no disponible. Se requiere PyQt6-WebEngine para la vista previa embebida.")
            self.info.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.info.setWordWrap(True)
            
            # Botones de acción
            btn_layout = QHBoxLayout()
            self.open_btn = QPushButton("Abrir en navegador")
            self.open_btn.clicked.connect(self._open_external)
            self.refresh_btn = QPushButton("Reintentar")
            self.refresh_btn.clicked.connect(self._retry_load)
            
            btn_layout.addWidget(self.open_btn)
            btn_layout.addWidget(self.refresh_btn)
            
            layout.addWidget(self.info)
            layout.addWidget(self.status_bar)
            layout.addLayout(btn_layout)
            self.setWidget(container)
            
            self.status_bar.showMessage("WebEngine no disponible")

    def apply_theme(self, theme: str):
        # Aplicar estilos según el tema
        if theme == 'light':
            bg = "#ffffff"; fg = "#2c3e50"; border = "#d0d0d0"
        else:
            bg = "#1e1e1e"; fg = "#ffffff"; border = "#555555"
            
        self.setStyleSheet(f"""
            QDockWidget {{
                background-color: {bg};
                color: {fg};
            }}
            QStatusBar {{
                background-color: {bg};
                color: {fg};
                border-top: 1px solid {border};
                font-size: 9pt;
            }}
        """)

    def load_html_file(self, file_path: str):
        """Carga un archivo HTML - Abre directamente en navegador externo"""
        if not file_path:
            self._show_error("Ruta de archivo no proporcionada")
            return
            
        abs_path = os.path.abspath(file_path)
        if not os.path.isfile(abs_path):
            self._show_error(f"Archivo no encontrado: {abs_path}")
            return
            
        self._current_file_path = abs_path
        
        # Método directo: siempre abrir en navegador externo
        self._open_external()
        
        # Mostrar información en el panel
        if WEB_ENGINE_AVAILABLE and hasattr(self, 'view'):
            info_html = f"""<html><body style='font-family: sans-serif; padding: 20px;'>
                <h3>Vista Previa Externa</h3>
                <p>El archivo se ha abierto en tu navegador predeterminado.</p>
                <p><strong>Archivo:</strong> {os.path.basename(abs_path)}</p>
                <p><strong>Ruta:</strong> {abs_path}</p>
                <p style='color: #666; font-size: 12px;'>
                    Si el navegador no se abrió automáticamente, puedes:<br>
                    1. Hacer clic en "Abrir en navegador" nuevamente<br>
                    2. Abrir manualmente: {abs_path}
                </p>
            </body></html>"""
            self.view.setHtml(info_html)
        
        self.status_bar.showMessage(f"Abierto en navegador: {os.path.basename(abs_path)}")

    def load_url(self, url: QUrl):
        """Carga una URL directamente"""
        self._current_url = url
        
        if WEB_ENGINE_AVAILABLE and hasattr(self, 'view'):
            try:
                self.view.setUrl(url)
                self.status_bar.showMessage(f"Cargando URL: {url.toString()}")
            except Exception as e:
                self.status_bar.showMessage(f"Error cargando URL: {str(e)}")
        else:
            self.status_bar.showMessage(f"URL disponible: {url.toString()}")

    def _show_initial_page(self):
        """Muestra la página inicial"""
        initial_html = """<html><body style='font-family: sans-serif; color: #888; text-align: center;'>
            <div style='margin-top: 100px;'>
                <h2>Vista Previa HTML</h2>
                <p>Selecciona un archivo HTML para previsualizarlo</p>
                <p style='font-size: 11px; color: #aaa;'>
                    PyQt6-WebEngine disponible ✓
                </p>
            </div>
        </body></html>"""
        
        try:
            self.view.setHtml(initial_html)
            self.status_bar.showMessage("Listo")
        except Exception:
            pass

    def _show_error(self, message: str):
        """Muestra un mensaje de error"""
        error_html = f"""<html><body style='font-family: sans-serif; color: #d32f2f;'>
            <div style='margin: 50px; padding: 20px; border: 2px solid #d32f2f; border-radius: 5px;'>
                <h2>Error</h2>
                <p>{message}</p>
            </div>
        </body></html>"""
        
        if WEB_ENGINE_AVAILABLE and hasattr(self, 'view'):
            try:
                self.view.setHtml(error_html)
            except Exception:
                pass
        
        self.status_bar.showMessage(f"Error: {message}")

    def _show_no_webengine_mode(self, file_path: str):
        """Modo cuando WebEngine no está disponible"""
        if hasattr(self, 'info'):
            self.info.setText(f"Archivo: {file_path}")
        self.status_bar.showMessage("Usa 'Abrir en navegador' para ver este archivo")

    def _on_load_started(self):
        self.status_bar.showMessage("Cargando...")

    def _on_load_finished(self, success: bool):
        if success:
            self.status_bar.showMessage("Carga completada")
        else:
            self.status_bar.showMessage("Error en la carga")

    def _on_load_progress(self, progress: int):
        self.status_bar.showMessage(f"Cargando... {progress}%")

    def _open_external(self):
        """Abre el archivo en el navegador externo usando múltiples métodos"""
        # Método 1: QDesktopServices (Qt)
        try:
            if self._current_url:
                QDesktopServices.openUrl(self._current_url)
                self.status_bar.showMessage("Abriendo en navegador externo (Qt)...")
                return
            elif self._current_file_path:
                url = QUrl.fromLocalFile(self._current_file_path)
                QDesktopServices.openUrl(url)
                self.status_bar.showMessage("Abriendo en navegador externo (Qt)...")
                return
        except Exception:
            pass

        # Método 2: Windows: os.startfile (muy fiable)
        try:
            if os.name == 'nt' and self._current_file_path:
                os.startfile(self._current_file_path)  # type: ignore[attr-defined]
                self.status_bar.showMessage("Abriendo con os.startfile (Windows)...")
                return
        except Exception:
            pass

        # Método 3: webbrowser con file://
        try:
            import webbrowser
            if self._current_file_path:
                # Usar esquema file:/// para mayor compatibilidad
                path = self._current_file_path.replace('\\', '/')
                if not path.startswith('/'):
                    path = '/' + path
                file_url = f"file://{path}"
                webbrowser.open(file_url)
                self.status_bar.showMessage("Abriendo con webbrowser (file://)...")
            elif self._current_url:
                webbrowser.open(self._current_url.toString())
                self.status_bar.showMessage("Abriendo con webbrowser (http)...")
        except Exception as e:
            self.status_bar.showMessage(f"Error al abrir navegador: {str(e)}")

    def _retry_load(self):
        """Reintenta cargar el archivo actual"""
        if self._current_file_path:
            self.load_html_file(self._current_file_path)
        elif self._current_url:
            self.load_url(self._current_url)

    # ----- Servidor HTTP persistente -----
    def _start_server(self, base_dir: str):
        """Inicia un servidor HTTP en hilo separado sirviendo el directorio dado."""
        try:
            import http.server
            import socketserver
            import threading

            class StaticHTTPServerThread(threading.Thread):
                def __init__(self, base_dir: str):
                    super().__init__(daemon=True)
                    handler = http.server.SimpleHTTPRequestHandler
                    self.base_dir = base_dir
                    self.httpd = socketserver.TCPServer(("127.0.0.1", 0), handler, bind_and_activate=False)
                    # Asignar directorio en el handler en tiempo de ejecución
                    self.httpd.allow_reuse_address = True
                    self.httpd.server_bind()
                    self.httpd.server_activate()
                    self.port = self.httpd.server_address[1]
                    self.handler = handler

                def run(self):
                    # Cambiar directorio de trabajo del servidor
                    cwd = os.getcwd()
                    os.chdir(self.base_dir)
                    try:
                        self.httpd.serve_forever()
                    finally:
                        os.chdir(cwd)

                def stop(self):
                    try:
                        self.httpd.shutdown()
                        self.httpd.server_close()
                    except Exception:
                        pass

            # Si el servidor ya existe y el directorio es el mismo, salir
            if self._server_thread and self._server_base_dir == base_dir:
                return

            # Detener servidor previo si existe
            self._stop_server()

            # Arrancar nuevo servidor
            srv = StaticHTTPServerThread(base_dir)
            srv.start()
            self._server_thread = srv
            self._server_port = srv.port
            self._server_base_dir = base_dir
            self.status_bar.showMessage(f"Servidor HTTP en puerto {self._server_port}, dir: {base_dir}")
        except Exception as e:
            self.status_bar.showMessage(f"Error iniciando servidor: {e}")

    def _stop_server(self):
        """Detiene el servidor HTTP si está activo."""
        if self._server_thread:
            try:
                self._server_thread.stop()
            except Exception:
                pass
            self._server_thread = None
            self._server_port = None
            self._server_base_dir = None
            self.status_bar.showMessage("Servidor HTTP detenido")

    def _server_url_for(self, file_path: str) -> Optional[str]:
        if not self._server_port:
            return None
        name = os.path.basename(file_path)
        return f"http://127.0.0.1:{self._server_port}/{name}"

    # ----- Handlers de botones -----
    def _on_open_external_clicked(self):
        self._open_external()

    def _on_start_server_clicked(self):
        if not self._current_file_path:
            self.status_bar.showMessage("No hay archivo actual para servir")
            return
        base_dir = os.path.dirname(self._current_file_path)
        self._start_server(base_dir)
        # Si hay WebEngine, cargar embebido
        if WEB_ENGINE_AVAILABLE and hasattr(self, 'view') and self._server_port:
            url = self._server_url_for(self._current_file_path)
            if url:
                self.view.setUrl(QUrl(url))
                self.status_bar.showMessage(f"Cargando embebido: {url}")

    def _on_stop_server_clicked(self):
        self._stop_server()

    def _on_reload_clicked(self):
        if WEB_ENGINE_AVAILABLE and hasattr(self, 'view'):
            try:
                self.view.reload()
            except Exception:
                pass

    def clear_preview(self):
        """Limpia la vista previa"""
        self._current_url = None
        self._current_file_path = None
        
        if WEB_ENGINE_AVAILABLE and hasattr(self, 'view'):
            self._show_initial_page()
        else:
            self.status_bar.showMessage("Vista previa limpiada")



class PresentationScriptIDE(QMainWindow):
    """IDE principal con interfaz MDI estilo NetBeans/IntelliJ"""
    
    def __init__(self):
        super().__init__()
        self.documents: Dict[str, DocumentTab] = {}
        self.current_project_path = os.getcwd()
        # Config de fuente del editor (por defecto)
        self.editor_font_family = "Consolas"
        self.editor_font_size = 11
        
        self.init_ui()
        self.create_menus()
        self.create_toolbars()
        self.create_status_bar()
        self.load_example()
    
    def init_ui(self):
        self.setWindowTitle("PresentationScript IDE")
        self.setGeometry(100, 100, 1400, 900)
        # Tema por defecto
        self.theme = 'dark'
        self.apply_theme(self.theme)
        
        # Área MDI central
        self.mdi_area = QMdiArea()
        self.mdi_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.mdi_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        # Usar interfaz tipo Notepad++ (pestañas arriba)
        self.mdi_area.setViewMode(QMdiArea.ViewMode.TabbedView)
        self.mdi_area.setTabsClosable(True)
        self.mdi_area.setTabsMovable(True)
        self.setCentralWidget(self.mdi_area)
        
        # Crear paneles acoplables
        self.create_dock_widgets()

    def apply_theme(self, theme: str):
        self.theme = theme if theme in ('dark', 'light') else 'dark'
        IconFactory.set_theme(self.theme)
        if self.theme == 'light':
            win_bg = "#f5f6f8"; fg = "#2c3e50"; menubar_bg = "#ffffff"; border = "#d0d0d0"; tab_bg = "#ffffff"; tab_sel_bg = "#f8f9fa"; btn_bg = "#ffffff"; btn_fg = fg; btn_hover = "#f1f1f1"; btn_press = "#e9e9e9"
        else:
            win_bg = "#2b2b2b"; fg = "#ffffff"; menubar_bg = "#3c3c3c"; border = "#555555"; tab_bg = "#3c3c3c"; tab_sel_bg = "#2b2b2b"; btn_bg = "#4a4a4a"; btn_fg = fg; btn_hover = "#5a5a5a"; btn_press = "#3a3a3a"
        self.setStyleSheet(f"""
            QMainWindow {{
                background-color: {win_bg};
                color: {fg};
            }}
            QMenuBar {{
                background-color: {menubar_bg};
                color: {fg};
                border-bottom: 1px solid {border};
            }}
            QMenuBar::item {{
                background-color: transparent;
                padding: 4px 8px;
            }}
            QMenuBar::item:selected {{
                background-color: {btn_hover};
            }}
            QMenu {{
                background-color: {menubar_bg};
                color: {fg};
                border: 1px solid {border};
            }}
            QMenu::item:selected {{
                background-color: {btn_hover};
            }}
            QToolBar {{
                background-color: {menubar_bg};
                border: 1px solid {border};
                spacing: 2px;
            }}
            QPushButton {{
                background-color: {btn_bg};
                color: {btn_fg};
                border: 1px solid {border};
                padding: 6px 12px;
                border-radius: 3px;
            }}
            QPushButton:hover {{
                background-color: {btn_hover};
            }}
            QPushButton:pressed {{
                background-color: {btn_press};
            }}
            QTabWidget::pane {{
                border: 1px solid {border};
                background-color: {win_bg};
            }}
            QTabBar::tab {{
                background-color: {tab_bg};
                color: {fg};
                padding: 8px 16px;
                border: 1px solid {border};
                border-bottom: none;
            }}
            QTabBar::tab:selected {{
                background-color: {tab_sel_bg};
            }}
            QDockWidget {{
                color: {fg};
            }}
            QDockWidget::title {{
                background-color: {menubar_bg};
                padding: 4px;
                border-bottom: 1px solid {border};
            }}
        """)
        # Propagar tema a paneles
        if hasattr(self, 'project_explorer') and self.project_explorer:
            self.project_explorer.apply_theme(self.theme)
        if hasattr(self, 'output_panel') and self.output_panel:
            self.output_panel.apply_theme(self.theme)
        if hasattr(self, 'image_preview') and self.image_preview:
            self.image_preview.apply_theme(self.theme)
        # Propagar a editores abiertos
        if hasattr(self, 'mdi_area') and self.mdi_area:
            for sub in self.mdi_area.subWindowList():
                w = sub.widget()
                if isinstance(w, DocumentTab):
                    w.editor.apply_theme(self.theme)
    
    def create_dock_widgets(self):
        # Explorador de proyectos (izquierda)
        self.project_explorer = ProjectExplorer(self)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.project_explorer)
        self.project_explorer.file_opened.connect(self.open_file)
        # Previsualizar al seleccionar elementos del árbol
        self.project_explorer.tree.itemSelectionChanged.connect(self.on_project_selection_changed)
        
        # Panel de salida (abajo)
        self.output_panel = OutputPanel(self)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.output_panel)

        # Panel de previsualización de imágenes (derecha)
        self.image_preview = ImagePreviewDock(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.image_preview)

        # Panel de previsualización HTML Reveal (derecha)
        self.html_preview = HtmlPreviewDock(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.html_preview)
    
    def create_menus(self):
        menubar = self.menuBar()
        
        # Menú File
        file_menu = menubar.addMenu("File")
        
        new_action = QAction("New", self)
        new_action.setShortcut(QKeySequence.StandardKey.New)
        new_action.triggered.connect(self.new_file)
        file_menu.addAction(new_action)

        # New Project (Java-style structure)
        new_project_action = QAction("New Project…", self)
        new_project_action.setIcon(IconFactory.get_icon("new-folder", 16))
        new_project_action.triggered.connect(self.new_project)
        file_menu.addAction(new_project_action)
        
        open_action = QAction("Open", self)
        open_action.setShortcut(QKeySequence.StandardKey.Open)
        open_action.triggered.connect(self.open_file_dialog)
        file_menu.addAction(open_action)

        # Abrir proyecto (carpeta)
        open_project_action = QAction("Open Project…", self)
        open_project_action.setIcon(IconFactory.get_icon("folder-open", 16))
        open_project_action.triggered.connect(self.open_project_dialog)
        file_menu.addAction(open_project_action)
        
        file_menu.addSeparator()
        
        save_action = QAction("Save", self)
        save_action.setShortcut(QKeySequence.StandardKey.Save)
        save_action.triggered.connect(self.save_file)
        file_menu.addAction(save_action)
        
        save_as_action = QAction("Save As...", self)
        save_as_action.setShortcut(QKeySequence.StandardKey.SaveAs)
        save_as_action.triggered.connect(self.save_file_as)
        file_menu.addAction(save_as_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.setShortcut(QKeySequence.StandardKey.Quit)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Menú Build
        build_menu = menubar.addMenu("Build")
        
        analyze_action = QAction("Analyze (Lexical + Syntactic)", self)
        analyze_action.setShortcut("F5")
        analyze_action.triggered.connect(self.analyze_code)
        build_menu.addAction(analyze_action)
        
        tokenize_action = QAction("Tokenize Only (Lexical)", self)
        tokenize_action.setShortcut("F6")
        tokenize_action.triggered.connect(self.tokenize_only)
        build_menu.addAction(tokenize_action)

        compile_action = QAction("Compile Presentation", self)
        compile_action.setShortcut("F7")
        compile_action.triggered.connect(self.compile_presentation)
        build_menu.addAction(compile_action)

        # Menú Edit
        edit_menu = menubar.addMenu("Edit")
        suggest_action = QAction("Mostrar sugerencias", self)
        suggest_action.setShortcut(QKeySequence("Ctrl+Space"))
        suggest_action.triggered.connect(self.show_suggestions_active_editor)
        edit_menu.addAction(suggest_action)
        
        # Menú View
        view_menu = menubar.addMenu("View")
        view_menu.addAction(self.project_explorer.toggleViewAction())
        view_menu.addAction(self.output_panel.toggleViewAction())
        view_menu.addAction(self.image_preview.toggleViewAction())
        view_menu.addAction(self.html_preview.toggleViewAction())
        view_menu.addSeparator()
        # Visor de DSL LL(1)
        ll1_action = QAction("DSL LL(1)…", self)
        ll1_action.setIcon(IconFactory.get_icon("code", 16))
        ll1_action.triggered.connect(self.show_ll1_dsl)
        view_menu.addAction(ll1_action)
        # Guía del Lenguaje
        guide_action = QAction("Guía del Lenguaje…", self)
        guide_action.setIcon(IconFactory.get_icon("help", 16))
        guide_action.triggered.connect(self.show_language_guide)
        view_menu.addAction(guide_action)
        self.light_theme_action = QAction("Light Theme", self)
        self.light_theme_action.setCheckable(True)
        self.light_theme_action.setChecked(False)
        self.light_theme_action.toggled.connect(self.on_toggle_light_theme)
        view_menu.addAction(self.light_theme_action)
        
        # Menú Help
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

        # Settings menu
        settings_menu = menubar.addMenu("Settings")
        font_action = QAction("Editor Font…", self)
        font_action.setIcon(IconFactory.get_icon("settings", 16))
        font_action.triggered.connect(self.open_font_dialog)
        settings_menu.addAction(font_action)

        zoom_in_action = QAction("Zoom In", self)
        zoom_in_action.setIcon(IconFactory.get_icon("zoom-in", 16))
        zoom_in_action.setShortcuts([QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")])
        zoom_in_action.triggered.connect(self.zoom_in_active_editor)
        settings_menu.addAction(zoom_in_action)

        zoom_out_action = QAction("Zoom Out", self)
        zoom_out_action.setIcon(IconFactory.get_icon("zoom-out", 16))
        zoom_out_action.setShortcuts([QKeySequence("Ctrl+-"), QKeySequence("Ctrl+_")])
        zoom_out_action.triggered.connect(self.zoom_out_active_editor)
        settings_menu.addAction(zoom_out_action)

    def on_toggle_light_theme(self, checked: bool):
        self.apply_theme('light' if checked else 'dark')
    
    def create_toolbars(self):
        toolbar = self.addToolBar("Main")
        toolbar.setMovable(False)
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        
        # Botones principales
        new_btn = QPushButton("New")
        new_btn.setIcon(IconFactory.get_icon("new", 18))
        new_btn.clicked.connect(self.new_file)
        toolbar.addWidget(new_btn)
        
        open_btn = QPushButton("Open")
        open_btn.setIcon(IconFactory.get_icon("open", 18))
        open_btn.clicked.connect(self.open_file_dialog)
        toolbar.addWidget(open_btn)

        open_project_btn = QPushButton("Open Project")
        open_project_btn.setIcon(IconFactory.get_icon("folder-open", 18))
        open_project_btn.clicked.connect(self.open_project_dialog)
        toolbar.addWidget(open_project_btn)
        
        save_btn = QPushButton("Save")
        save_btn.setIcon(IconFactory.get_icon("save", 18))
        save_btn.clicked.connect(self.save_file)
        toolbar.addWidget(save_btn)
        
        toolbar.addSeparator()
        
        analyze_btn = QPushButton("Analyze")
        analyze_btn.setIcon(IconFactory.get_icon("analyze", 18))
        analyze_btn.clicked.connect(self.analyze_code)
        toolbar.addWidget(analyze_btn)
        
        tokenize_btn = QPushButton("Tokenize")
        tokenize_btn.setIcon(IconFactory.get_icon("tokenize", 18))
        tokenize_btn.clicked.connect(self.tokenize_only)
        toolbar.addWidget(tokenize_btn)

        # Botón de compilación directo
        compile_btn = QPushButton("Compile")
        compile_btn.setIcon(IconFactory.get_icon("compile", 18))
        compile_btn.clicked.connect(self.compile_presentation)
        toolbar.addWidget(compile_btn)
    
    def create_status_bar(self):
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("Ready")
        
        # Etiquetas de información
        self.file_label = QLabel("No file")
        self.cursor_label = QLabel("Línea: 1, Col: 1")
        
        self.status_bar.addPermanentWidget(self.file_label)
        self.status_bar.addPermanentWidget(self.cursor_label)
    
    def new_file(self):
        """Crear nuevo archivo"""
        doc_tab = DocumentTab()
        sub_window = self.mdi_area.addSubWindow(doc_tab)
        sub_window.setWindowTitle("New File")
        sub_window.show()
        
        # Conectar eventos del editor
        doc_tab.editor.textChanged.connect(lambda: self.update_window_title(sub_window, doc_tab))
        doc_tab.editor.cursorPositionChanged.connect(self.update_cursor_position)
        # Aplicar fuente configurada
        doc_tab.editor.set_editor_font(self.editor_font_family, self.editor_font_size)
        
        self.status_bar.showMessage("New file created")
    
    def open_file_dialog(self):
        """Abrir archivo mediante diálogo"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open File", self.current_project_path,
            "PresentationScript Files (*.ps *.pscript);;Text Files (*.txt);;All Files (*)"
        )
        if file_path:
            self.open_file(file_path)

    def open_project_dialog(self):
        """Abrir carpeta de proyecto y sincronizar el Explorador y ruta actual."""
        project_dir = QFileDialog.getExistingDirectory(
            self,
            "Open Project Folder",
            self.current_project_path
        )
        if not project_dir:
            return
        # Fijar raíz de proyecto
        self.current_project_path = project_dir
        # Sincronizar Project Explorer
        if hasattr(self, 'project_explorer') and self.project_explorer:
            self.project_explorer.path_edit.setText(project_dir)
            self.project_explorer.load_project()
        # Intentar abrir archivo principal
        candidate = os.path.join(project_dir, "src", "main.ps")
        path_to_open = None
        if os.path.exists(candidate):
            path_to_open = candidate
        else:
            # Buscar la primera coincidencia razonable
            for root, dirs, files in os.walk(project_dir):
                for name in files:
                    if name.lower().endswith((".ps", ".pscript")):
                        path_to_open = os.path.join(root, name)
                        break
                if path_to_open:
                    break
        if path_to_open:
            self.open_file(path_to_open)
        self.status_bar.showMessage(f"Project opened: {project_dir}")
    
    def open_file(self, file_path: str):
        """Abrir archivo específico"""
        # Verificar si ya está abierto
        for sub_window in self.mdi_area.subWindowList():
            doc_tab = sub_window.widget()
            if isinstance(doc_tab, DocumentTab) and doc_tab.file_path == file_path:
                self.mdi_area.setActiveSubWindow(sub_window)
                return
        
        # Crear nueva pestaña
        doc_tab = DocumentTab(file_path)
        sub_window = self.mdi_area.addSubWindow(doc_tab)
        sub_window.setWindowTitle(os.path.basename(file_path))
        sub_window.show()
        
        # Conectar eventos
        doc_tab.editor.textChanged.connect(lambda: self.update_window_title(sub_window, doc_tab))
        doc_tab.editor.cursorPositionChanged.connect(self.update_cursor_position)
        # Aplicar fuente configurada
        doc_tab.editor.set_editor_font(self.editor_font_family, self.editor_font_size)
        
        self.status_bar.showMessage(f"Opened: {file_path}")
        self.file_label.setText(os.path.basename(file_path))
        # Si es imagen, mostrar previsualización
        if hasattr(self, 'image_preview') and self.image_preview and self.image_preview.is_image_file(file_path):
            self.image_preview.preview_path(file_path)

    def on_project_selection_changed(self):
        """Actualizar previsualización en función de la selección del explorador"""
        if not hasattr(self, 'project_explorer'):
            return
        items = self.project_explorer.tree.selectedItems()
        if not items:
            if hasattr(self, 'image_preview') and self.image_preview:
                self.image_preview.clear_preview()
            return
        item = items[0]
        path = item.data(0, Qt.ItemDataRole.UserRole)
        if path and os.path.isfile(path) and hasattr(self, 'image_preview') and self.image_preview.is_image_file(path):
            self.image_preview.preview_path(path)
        else:
            if hasattr(self, 'image_preview') and self.image_preview:
                self.image_preview.clear_preview()
    
    def save_file(self):
        """Guardar archivo actual"""
        active_window = self.mdi_area.activeSubWindow()
        if not active_window:
            return
            
        doc_tab = active_window.widget()
        if isinstance(doc_tab, DocumentTab):
            if doc_tab.file_path:
                if doc_tab.save_file():
                    self.update_window_title(active_window, doc_tab)
                    self.status_bar.showMessage(f"Saved: {doc_tab.file_path}")
            else:
                self.save_file_as()
    
    def save_file_as(self):
        """Guardar archivo como..."""
        active_window = self.mdi_area.activeSubWindow()
        if not active_window:
            return
            
        doc_tab = active_window.widget()
        if isinstance(doc_tab, DocumentTab):
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save File As", self.current_project_path,
                "PresentationScript Files (*.ps *.pscript);;Text Files (*.txt);;All Files (*)"
            )
            if file_path:
                if doc_tab.save_file(file_path):
                    self.update_window_title(active_window, doc_tab)
                    self.status_bar.showMessage(f"Saved as: {file_path}")
                    self.file_label.setText(os.path.basename(file_path))
    
    def update_window_title(self, sub_window, doc_tab):
        """Actualizar título de ventana"""
        sub_window.setWindowTitle(doc_tab.get_display_name())
    
    def update_cursor_position(self):
        """Actualizar posición del cursor en la barra de estado"""
        active_window = self.mdi_area.activeSubWindow()
        if active_window:
            doc_tab = active_window.widget()
            if isinstance(doc_tab, DocumentTab):
                cursor = doc_tab.editor.textCursor()
                line = cursor.blockNumber() + 1
                col = cursor.columnNumber() + 1
                self.cursor_label.setText(f"Línea: {line}, Col: {col}")
    
    def get_current_editor(self) -> Optional[CodeEditor]:
        """Obtener editor actual"""
        active_window = self.mdi_area.activeSubWindow()
        if active_window:
            doc_tab = active_window.widget()
            if isinstance(doc_tab, DocumentTab):
                return doc_tab.editor
        return None
    
    def analyze_code(self):
        """Análisis léxico y sintáctico completo"""
        editor = self.get_current_editor()
        if not editor:
            self.output_panel.update_results("No hay archivo abierto para analizar", False)
            return
        
        # Limpiar resultados de análisis anteriores (otro archivo u otra ejecución)
        self.output_panel.clear_results()
        self.output_panel.clear_parse_tree()
        self.output_panel.clear_ast()
        self.output_panel.clear_tokens()

        code = editor.get_text().strip()
        if not code:
            self.output_panel.update_results("El editor está vacío", False)
            return
        
        try:
            # Limpiar resaltado previo
            editor.clear_error_highlight()
            
            # Análisis léxico
            tokenizer = Tokenizer()
            tokens = tokenizer.tokenize(code)
            
            self.output_panel.update_tokens(tokens)
            self.output_panel.update_results(f"Análisis léxico completado: {len(tokens)} tokens encontrados")
            
            # Análisis sintáctico
            # Recargar módulo del parser para tomar cambios sin reiniciar la app
            try:
                import importlib
                from app.parser import presentation_parser as pp_mod
                importlib.reload(pp_mod)
                from app.parser.presentation_parser import PresentationParser as ReloadedPresentationParser
                parser = ReloadedPresentationParser()
            except Exception:
                parser = PresentationParser()
            result = parser.parse(tokens)
            
            if result:
                self.output_panel.update_results("Análisis sintáctico completado: Código válido")
                self.output_panel.update_errors("")
                # Mostrar árbol sintáctico en nueva pestaña
                try:
                    tree_str = result.pretty() if hasattr(result, 'pretty') else str(result)
                except Exception:
                    tree_str = str(result)
                self.output_panel.update_parse_tree(tree_str)

                # Generar y mostrar AST
                try:
                    ast_obj = parser.transform_to_ast()
                    if ast_obj is not None:
                        self.output_panel.update_ast(ast_obj)
                        self.output_panel.update_results("AST generado correctamente")
                        # Guardar AST en memoria para compilación
                        self._last_ast = ast_obj
                except Exception as ast_err:
                    self.output_panel.update_results(f"No se pudo generar el AST: {ast_err}", False)
            else:
                self.output_panel.update_results("Análisis sintáctico falló", False)
                
        except (LexerException, ParserException) as e:
            error_msg = self._format_error_message(e)
            self.output_panel.update_errors(error_msg)
            self.output_panel.update_results(f"Error en análisis: {str(e)}", False)
            # Limpiar paneles de árbol y tokens al ocurrir error
            self.output_panel.clear_parse_tree()
            self.output_panel.clear_ast()
            self.output_panel.clear_tokens()
            
            # Resaltar línea de error si está disponible
            if hasattr(e, 'line') and e.line:
                editor.highlight_error_line(e.line, getattr(e, 'column', None))
                
        except Exception as e:
            error_msg = f"Error inesperado: {str(e)}"
            self.output_panel.update_errors(error_msg)
            self.output_panel.update_results(error_msg, False)

    def _get_current_ast(self) -> Optional[dict]:
        """Obtiene y genera SIEMPRE el AST del editor activo.

        Evita usar caché para asegurar que la compilación refleje el contenido actual.
        """
        editor = self.get_current_editor()
        if not editor:
            return None
        code = editor.get_text().strip()
        if not code:
            return None
        try:
            # Realizar doble parse: texto directo y desde tokens.
            # Recargar módulo del parser para tomar cambios sin reiniciar la app
            import importlib
            from app.parser import presentation_parser as pp_mod
            importlib.reload(pp_mod)
            from app.parser.presentation_parser import PresentationParser as ReloadedPresentationParser

            parser_text = ReloadedPresentationParser()
            parse_tree_text = parser_text.parse_from_text(code)
            ast_text = parser_text.transform_to_ast() if parse_tree_text else None

            tokenizer = Tokenizer()
            tokens = tokenizer.tokenize(code)
            parser_tokens = ReloadedPresentationParser()
            parse_tree_tokens = parser_tokens.parse(tokens)
            ast_tokens = parser_tokens.transform_to_ast() if parse_tree_tokens else None

            chosen = ast_text or ast_tokens

            # Si ambos existen y difieren en título o número de slides, informar y elegir el de texto.
            try:
                if ast_text and ast_tokens:
                    t_title = ast_text.get('title')
                    k_title = ast_tokens.get('title')
                    t_slides = len(ast_text.get('slides', []) or [])
                    k_slides = len(ast_tokens.get('slides', []) or [])
                    # Traza valores comparados
                    self.output_panel.update_results(f"DEBUG comparación: texto title='{t_title}' slides={t_slides} | tokens title='{k_title}' slides={k_slides}")
                    if t_title != k_title or t_slides != k_slides:
                        self.output_panel.update_results(
                            f"Aviso: discrepancia AST (texto vs tokens): title='{t_title}'/{k_title}, slides={t_slides}/{k_slides}"
                        )
                        chosen = ast_text
            except Exception:
                pass

            self._last_ast = chosen
            return chosen
        except Exception as e:
            # Mostrar error en el panel para facilitar diagnóstico
            try:
                self.output_panel.update_results(f"No se pudo generar AST: {str(e)}", False)
            except Exception:
                pass
            return None

    def _presentation_has_images(self, ast: dict) -> bool:
        """Detecta si la presentación usa imágenes (elementos o fondos)."""
        if not ast:
            return False
        if isinstance(ast.get('background'), dict) and ast['background'].get('kind') == 'image':
            return True
        for slide in ast.get('slides', []):
            settings = slide.get('settings', {}) or {}
            bg = settings.get('background')
            if isinstance(bg, dict) and bg.get('kind') == 'image':
                return True
            for el in slide.get('elements', []):
                if el.get('type') == 'image':
                    return True
        return False

    def _prompt_for_image_folder(self) -> Optional[str]:
        """Solicita la carpeta de imágenes al usuario y la valida."""
        folder = QFileDialog.getExistingDirectory(self, "Selecciona la carpeta de imágenes")
        if folder and os.path.isdir(folder):
            return folder
        return None

    def _suggest_output_path(self) -> str:
        """Sugiere una ruta de salida para el PPTX junto al proyecto/archivo actual."""
        # Usar SIEMPRE la raíz del proyecto si está disponible, para evitar guardar en src/out
        base_dir = self.current_project_path or os.getcwd()
        out_dir = os.path.join(base_dir, "out")
        os.makedirs(out_dir, exist_ok=True)
        return os.path.join(out_dir, "presentation.pptx")

    def compile_presentation(self):
        """Compila la presentación actual a HTML Reveal y muestra preview."""
        try:
            # Mostrar tokens del editor para diagnóstico previo
            try:
                editor = self.get_current_editor()
                if editor:
                    code_for_tokens = editor.get_text().strip()
                    if code_for_tokens:
                        tokenizer = Tokenizer()
                        tokens_preview = tokenizer.tokenize(code_for_tokens)
                        self.output_panel.update_tokens(tokens_preview)
                        self.output_panel.update_results(f"Tokenización previa: {len(tokens_preview)} tokens")
            except Exception:
                # No bloquear compilación si hay fallo al tokenizar para vista previa
                pass

            ast_obj = self._get_current_ast()
            if not ast_obj or ast_obj.get('type') != 'presentation':
                self.output_panel.update_results("No se puede compilar: AST inválido o inexistente", False)
                self.status_bar.showMessage("No se puede compilar: AST inválido o inexistente")
                return

            # Traza debug: AST completo elegido
            try:
                import json
                debug_ast = json.dumps(ast_obj, indent=2, ensure_ascii=False)
                self.output_panel.update_results("DEBUG AST elegido completo:")
                self.output_panel.update_results(debug_ast)
            except Exception:
                pass

            # Mostrar una línea corta con el AST elegido (título y número de slides)
            try:
                pres_title = ast_obj.get('title')
                slide_count = len(ast_obj.get('slides', []) or [])
                self.output_panel.update_results(f"AST elegido: title='{pres_title}', slides={slide_count}")
            except Exception:
                pass

            # Resumen previo del AST para diagnóstico
            try:
                summary_lines = []
                pres_title = ast_obj.get('title') or '(sin título)'
                slides = ast_obj.get('slides', [])
                summary_lines.append(f"Presentación: {pres_title} | Diapositivas: {len(slides)}")
                for idx, s in enumerate(slides, 1):
                    s_title = s.get('title') or '(sin título)'
                    # Si el layout existe pero está vacío/None, usar marcador
                    layout = ((s.get('settings', {}) or {}).get('layout') or '(sin layout)')
                    elements = s.get('elements', []) or []
                    summary_lines.append(f"  Slide {idx}: '{s_title}' | layout={layout} | elementos={len(elements)}")
                    # Mostrar un resumen compacto de elementos
                    for el in elements[:5]:
                        et = el.get('type')
                        if et == 'text':
                            summary_lines.append(f"    • text(kind={el.get('kind')}, value={el.get('value')})")
                        elif et == 'bullet':
                            summary_lines.append(f"    • bullet(items={len(el.get('items', []))})")
                        elif et == 'image':
                            summary_lines.append(f"    • image(src={el.get('src')})")
                self.output_panel.update_results("Resumen AST previo a compilación:")
                for line in summary_lines:
                    self.output_panel.update_results(line)
            except Exception:
                pass

            # Validaciones básicas
            if not ast_obj.get('slides'):
                self.output_panel.update_results("No se puede compilar: la presentación no contiene diapositivas", False)
                self.status_bar.showMessage("Compilación cancelada: sin diapositivas")
                return

            # Directorios del proyecto
            base_dir = self.current_project_path or os.getcwd()
            src_dir = os.path.join(base_dir, 'src')
            assets_dir = os.path.join(base_dir, 'assets')
            out_dir = os.path.join(base_dir, 'out')
            os.makedirs(out_dir, exist_ok=True)

            # Compilar a HTML Reveal
            try:
                out_index = compile_to_reveal(ast_obj, base_dir, src_dir, assets_dir, out_dir)
            except CompilationError as ce:
                self.output_panel.update_results(f"Error de compilación: {str(ce)}", False)
                self.status_bar.showMessage(f"Error de compilación: {str(ce)}")
                return

            self.output_panel.update_results(f"Compilación exitosa: {out_index}")
            self.status_bar.showMessage(f"Compilación exitosa: {out_index}")

            # Refrescar y sincronizar Project Explorer con el archivo generado
            try:
                if hasattr(self, 'project_explorer') and self.project_explorer:
                    self.project_explorer.refresh_tree()
                    self.project_explorer.select_path(out_index)
            except Exception:
                pass

            # Mostrar preview dentro del IDE si es posible
            try:
                if hasattr(self, 'html_preview') and self.html_preview:
                    self.html_preview.load_html_file(out_index)
            except Exception:
                # Fallback: abrir en navegador externo
                try:
                    QDesktopServices.openUrl(QUrl.fromLocalFile(out_index))
                except Exception:
                    pass
        except Exception as e:
            self.output_panel.update_results(f"Error de compilación: {str(e)}", False)
            self.status_bar.showMessage(f"Error de compilación: {str(e)}")

    def new_project(self):
        """Crea un proyecto con carpetas src, assets y out, y un archivo main.ps."""
        base_dir = QFileDialog.getExistingDirectory(self, "Selecciona carpeta base para el proyecto")
        if not base_dir:
            return
        project_name, ok = QInputDialog.getText(self, "Nuevo Proyecto", "Nombre del proyecto:")
        if not ok or not project_name:
            return
        project_dir = os.path.join(base_dir, project_name)
        src_dir = os.path.join(project_dir, "src")
        assets_dir = os.path.join(project_dir, "assets")
        out_dir = os.path.join(project_dir, "out")
        try:
            os.makedirs(src_dir, exist_ok=True)
            os.makedirs(assets_dir, exist_ok=True)
            os.makedirs(out_dir, exist_ok=True)
            main_path = os.path.join(src_dir, "main.ps")
            if not os.path.exists(main_path):
                with open(main_path, 'w', encoding='utf-8') as f:
                    f.write('''presentation "Nueva Presentación" {
    theme: "modern";

    slide "Título" {
        layout: fit_text;
        background: #2c3e50;
        title "Título de ejemplo" @(color: "white");
        text "Contenido de ejemplo";
        image "cat.png";
    }
}

''')
            # Actualizar Project Explorer y abrir archivo
            if hasattr(self, 'project_explorer') and self.project_explorer:
                self.project_explorer.path_edit.setText(project_dir)
                self.project_explorer.load_project()
            # Fijar raíz de proyecto actual para compilaciones y guardados
            self.current_project_path = project_dir
            self.open_file(main_path)
            self.status_bar.showMessage(f"Proyecto creado en: {project_dir}")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo crear el proyecto: {str(e)}")
            self.status_bar.showMessage("Error al crear proyecto")

    def show_language_guide(self):
        """Abrir la Guía del Lenguaje en una ventana separada."""
        try:
            if not hasattr(self, '_language_guide') or self._language_guide is None:
                self._language_guide = LanguageGuideDialog(self)
            self._language_guide.apply_theme(self.theme)
            self._language_guide.setModal(False)
            self._language_guide.show()
            self._language_guide.raise_()
        except Exception:
            QMessageBox.information(self, "Guía del Lenguaje", "No se pudo abrir la guía.")
    
    def tokenize_only(self):
        """Solo análisis léxico"""
        editor = self.get_current_editor()
        if not editor:
            self.output_panel.update_results("No hay archivo abierto para tokenizar", False)
            return
        
        code = editor.get_text().strip()
        if not code:
            self.output_panel.update_results("El editor está vacío", False)
            return
        
        try:
            editor.clear_error_highlight()
            
            tokenizer = Tokenizer()
            tokens = tokenizer.tokenize(code)
            
            self.output_panel.update_tokens(tokens)
            self.output_panel.update_results(f"Tokenización completada: {len(tokens)} tokens encontrados")
            self.output_panel.update_errors("")
            
        except LexerException as e:
            error_msg = self._format_error_message(e)
            self.output_panel.update_errors(error_msg)
            self.output_panel.update_results(f"Error léxico: {str(e)}", False)
            
            if hasattr(e, 'line') and e.line:
                editor.highlight_error_line(e.line, getattr(e, 'column', None))
                
        except Exception as e:
            error_msg = f"Error inesperado: {str(e)}"
            self.output_panel.update_errors(error_msg)
            self.output_panel.update_results(error_msg, False)
    
    def _format_error_message(self, error):
        """Formatear mensaje de error"""
        error_info = {
            'type': type(error).__name__,
            'message': str(error),
            'line': getattr(error, 'line', 'N/A'),
            'column': getattr(error, 'column', 'N/A')
        }
        
        return f"""
Error Type: {error_info['type']}
Message: {error_info['message']}
Line: {error_info['line']}
Column: {error_info['column']}
        """.strip()
    
    def show_about(self):
        """Mostrar diálogo Acerca de"""
        QMessageBox.about(self, "About PresentationScript IDE",
            "PresentationScript IDE v2.0\n\n"
            "IDE moderno para PresentationScript\n"
            "Desarrollado con PyQt6\n\n"
            "Características:\n"
            "• Interfaz MDI estilo NetBeans/IntelliJ\n"
            "• Explorador de proyectos\n"
            "• Resaltado de sintaxis\n"
            "• Análisis léxico y sintáctico\n"
            "• Paneles acoplables\n"
            "• Tema oscuro profesional"
        )

    def show_ll1_dsl(self):
        """Mostrar ventana con el DSL en notación LL(1)."""
        # Crear o mostrar un dock independiente con la gramática
        try:
            if not hasattr(self, 'll1_dsl_view') or self.ll1_dsl_view is None:
                self.ll1_dsl_view = LL1DslDialog(self)
                self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.ll1_dsl_view)
            self.ll1_dsl_view.show()
            self.ll1_dsl_view.raise_()
        except Exception as e:
            QMessageBox.warning(self, "Error", f"No se pudo mostrar DSL LL(1):\n{e}")
    def open_font_dialog(self):
        """Abrir diálogo para elegir familia y tamaño de fuente del editor"""
        ok, font = False, None
        try:
            font, ok = QFontDialog.getFont(QFont(self.editor_font_family, self.editor_font_size), self, "Fuente del editor")
        except Exception:
            ok = False
        if ok and font:
            self.editor_font_family = font.family()
            self.editor_font_size = font.pointSize() or self.editor_font_size
            self.apply_editor_font_to_all()

    def get_active_editor(self) -> CodeEditor | None:
        active_window = self.mdi_area.activeSubWindow()
        if active_window:
            doc_tab = active_window.widget()
            if isinstance(doc_tab, DocumentTab):
                return doc_tab.editor
        return None

    def zoom_in_active_editor(self):
        editor = self.get_active_editor()
        if editor:
            editor.increase_font_size()
            # Actualizar valores configurados para coherencia
            self.editor_font_family = editor.font().family()
            self.editor_font_size = editor.font().pointSize()

    def zoom_out_active_editor(self):
        editor = self.get_active_editor()
        if editor:
            editor.decrease_font_size()
            self.editor_font_family = editor.font().family()
            self.editor_font_size = editor.font().pointSize()

    def show_suggestions_active_editor(self):
        """Mostrar el popup de sugerencias en el editor activo."""
        editor = self.get_active_editor()
        if editor:
            try:
                # Usa el sistema de autocompletado del editor
                editor._show_completions()
            except Exception:
                pass
        else:
            QMessageBox.information(self, "Sugerencias", "No hay un editor activo.")

    def apply_editor_font_to_all(self):
        """Aplicar la fuente configurada a todos los editores abiertos"""
        if hasattr(self, 'mdi_area') and self.mdi_area:
            for sub in self.mdi_area.subWindowList():
                w = sub.widget()
                if isinstance(w, DocumentTab):
                    w.editor.set_editor_font(self.editor_font_family, self.editor_font_size)
    
    def load_example(self):
        """Cargar ejemplo inicial"""
        example_code = '''presentation "Demo" {
    theme: "modern";

    slide "Introducción" {
        layout: frame;
        background: #2c3e50;

        title "Bienvenidos a PresentationScript";
        text "Este es un ejemplo simple y válido" @ (color: "#ecf0f1");

        bullet {
            "Punto 1"; "Punto 2"; "Punto 3";
        };
    }
}'''
        
        # Crear documento con ejemplo
        doc_tab = DocumentTab()
        doc_tab.editor.set_text(example_code)
        sub_window = self.mdi_area.addSubWindow(doc_tab)
        sub_window.setWindowTitle("Example.ps")
        sub_window.show()
        
        # Conectar eventos
        doc_tab.editor.textChanged.connect(lambda: self.update_window_title(sub_window, doc_tab))
        doc_tab.editor.cursorPositionChanged.connect(self.update_cursor_position)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("PresentationScript IDE")
    app.setApplicationVersion("2.0")
    
    # Configurar icono de aplicación si existe
    if os.path.exists("icon.ico"):
        app.setWindowIcon(QIcon("icon.ico"))
    
    ide = PresentationScriptIDE()
    ide.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()