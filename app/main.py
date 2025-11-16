import os
import sys
import argparse

# Evitar problemas del sandbox de QtWebEngine al empaquetar (especialmente en --onefile)
os.environ.setdefault('QTWEBENGINE_DISABLE_SANDBOX', '1')
try:
    base_dir = getattr(sys, '_MEIPASS', os.path.dirname(__file__))
    qt_proc = os.path.join(base_dir, 'PyQt6', 'Qt6', 'bin', 'QtWebEngineProcess.exe')
    if os.path.exists(qt_proc):
        os.environ.setdefault('QTWEBENGINEPROCESS_PATH', qt_proc)
except Exception:
    pass

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon

from app.view.pyqt.presentation_ide_pyqt import PresentationScriptIDE


def main(argv=None):
    """Lanza el IDE de PresentationScript (PyQt6).

    Opcionalmente permite fijar una carpeta de proyecto inicial y abrir un archivo.
    """
    parser = argparse.ArgumentParser(description='Ejecuta el IDE de PresentationScript')
    parser.add_argument('--project', default=os.getcwd(), help='Carpeta raíz del proyecto a cargar')
    parser.add_argument('--open', default=None, help='Archivo a abrir al iniciar (ruta absoluta o relativa al proyecto)')
    args = parser.parse_args(argv)

    app = QApplication(sys.argv)
    app.setApplicationName('PresentationScript IDE')
    app.setApplicationVersion('2.0')

    # Icono de aplicación si existe en la raíz
    icon_path = os.path.join(os.getcwd(), 'icon.ico')
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    ide = PresentationScriptIDE()

    # Fijar proyecto inicial
    project_dir = os.path.abspath(args.project)
    ide.current_project_path = project_dir
    try:
        if hasattr(ide, 'project_explorer') and ide.project_explorer:
            ide.project_explorer.path_edit.setText(project_dir)
            ide.project_explorer.load_project()
    except Exception:
        pass

    # Abrir archivo inicial si se proporciona
    if args.open:
        open_path = args.open
        if not os.path.isabs(open_path):
            open_path = os.path.join(project_dir, open_path)
        if os.path.exists(open_path):
            try:
                ide.open_file(open_path)
            except Exception:
                pass

    ide.show()
    return app.exec()


if __name__ == '__main__':
    sys.exit(main())