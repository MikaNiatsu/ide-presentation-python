# PresentationScript IDE (PyQt6)

Un IDE moderno escrito en Python + PyQt6 para trabajar con el lenguaje DSL PresentationScript y compilarlo a presentaciones HTML basadas en Reveal.js. Incluye editor con resaltado, explorador de proyectos, previsualización HTML embebida (Qt WebEngine), paneles acoplables y utilidades para empaquetar el IDE como ejecutable.

## Características
- Interfaz MDI con paneles acoplables (editor, salida, vista de HTML, imágenes, explorador).
- Explorador de proyectos con crear/renombrar/eliminar archivos y carpetas.
- Resaltado básico de sintaxis y utilidades de análisis léxico/sintáctico.
- Compilación de PresentationScript a HTML Reveal (`compile_to_reveal`).
- Previsualización HTML:
  - Embebida vía `QWebEngineView` si está disponible.
  - Fallback a navegador externo en caso de no disponer de WebEngine.
  - Botones para iniciar/detener servidor local y recargar.
- Script de build para generar `.exe` con PyInstaller respetando el entorno virtual.

## Estructura del Proyecto

```
PS-IDE/
├── app/
│   ├── main.py                      # Punto de entrada del IDE
│   ├── controller/reveal_compiler.py# Compilador a HTML Reveal
│   ├── lexer/                       # Tokenización y excepciones
│   ├── parser/                      # Gramática y parser
│   └── view/pyqt/presentation_ide_pyqt.py # UI principal y docks
├── Project/Example/                 # Ejemplo de proyecto
│   ├── src/                         # Fuentes DSL
│   ├── assets/                      # Recursos
│   └── out/                         # Salida HTML
├── out/                             # Salida global (ejemplo Demo.html)
├── examples/examples/               # Varios .ps de ejemplo
├── build_exe.ps1                    # Script de empaquetado (PyInstaller)
├── PS-IDE.spec                      # Especificación generada por PyInstaller
└── venv/                            # Entorno virtual de Python
```

## Instalación y Requisitos

- Python 3.11+ recomendado.
- Entorno virtual (`venv`) activo.
- Paquetes:

```
pip install PyQt6 PyQt6-WebEngine
# Opcional para empaquetar
pip install pyinstaller
```

Si prefieres archivo de requisitos, puedes instalar con:

```
pip install -r requirements.txt
```

## Uso

### Ejecutar el IDE desde código

```
python app/main.py --project "ruta/al/proyecto" --open "archivo.ps"
```

Parámetros:

| Parámetro | Descripción |
|---|---|
| `--project` | Carpeta raíz del proyecto a cargar. Por defecto, el `cwd`. |
| `--open` | Archivo (absoluto o relativo al proyecto) para abrir al iniciar. |

### Previsualización HTML
- Si `PyQt6-WebEngine` está disponible, la vista embebida se habilita automáticamente.
- Si no lo está, se mostrará un mensaje y podrás abrir el HTML con el navegador externo.
- El dock de preview incluye botones para abrir en navegador, iniciar/detener servidor y recargar.

### Compilación a HTML Reveal
La función `compile_to_reveal(...)` genera un HTML a partir de un archivo PresentationScript. La salida suele ubicarse en `Project/Example/out` o en `out/` del proyecto.

## Lenguaje DSL: PresentationScript

PresentationScript es un DSL pensado para describir presentaciones de forma estructurada. Su compilación genera un HTML basado en Reveal.js con temas, fondos, fragmentos y recursos.

Ejemplo esquemático (consulta más ejemplos en `examples/examples/*.ps`):

```
presentation "Demo"
  theme: "black"
  background: image("assets/bg.jpg")

slide "Introducción"
  fragment: "Primero"
  fragment: "Segundo"

slide "Imagen"
  background: color(#222)
  content:
    image("assets/logo.png") size(256, 256)

slide "Código"
  content:
    code(language="python"):
      print("Hola PresentationScript")
```

Puntos clave del DSL:
- Declaración de presentación, temas (`KNOWN_THEMES` en `reveal_compiler`).
- Secciones/diapositivas con `fragment`s para mostrar progresivamente.
- Fondos por color/imagen y assets empaquetables.
- Bloques de contenido (texto, imagen, código, etc.).

## Empaquetado con PyInstaller (Windows)

Este proyecto incluye `build_exe.ps1` para generar un ejecutable `onefile` usando el entorno virtual local.

1) Ejecuta:

```
PowerShell -ExecutionPolicy Bypass -File .\build_exe.ps1
```

2) El ejecutable se genera en:

```
dist\PS-IDE.exe
```

El script:
- Invoca `venv\Scripts\python.exe -m PyInstaller`.
- Fuerza `--hidden-import` de `PyQt6.QtWebEngineWidgets` y `PyQt6.QtWebEngineCore`.
- Recolecta binarios/datos y añade recursos de Qt (`resources`, `translations`, `plugins`, `bin`).
- Incluye `icon.ico` y usa `--onefile` y `--noconsole` por defecto.

Notas WebEngine en ejecutables:
- Se define `QTWEBENGINE_DISABLE_SANDBOX=1` en `app/main.py`.
- Se intenta resolver `QTWEBENGINEPROCESS_PATH` al binario `QtWebEngineProcess.exe` dentro del bundle.
- Si el preview embebido no está disponible, el IDE abre el HTML en tu navegador.

## Desarrollo

- Punto de entrada: `app/main.py` (establece icono y lanza `PresentationScriptIDE`).
- UI principal y lógica de preview: `app/view/pyqt/presentation_ide_pyqt.py`.
- Compilación a HTML Reveal: `app/controller/reveal_compiler.py`.
- Léxico y gramática: `app/lexer/*`, `app/parser/*` (consulta `presentation_grammar.py`).
- Ejemplos de DSL: `examples/examples/*.ps`.

## Servidor local para preview

El dock de HTML puede arrancar un servidor HTTP local para servir tu carpeta, útil para evitar restricciones de archivos locales en algunos navegadores.
- Botón "Iniciar servidor" levanta el servicio en un puerto libre y carga la URL generada.
- "Detener servidor" para el servicio.
- "Abrir en navegador" abre `file://` o la URL `http://127.0.0.1:<puerto>/Demo.html` según corresponda.

## Problemas conocidos

- Antivirus puede interferir con la actualización del PE checksum al generar el `.exe`; PyInstaller reintenta y finaliza.
- Falta de DLLs opcionales (como plugins Qt SQL/3D) no afecta al preview HTML.
- Si los assets no aparecen en la vista embebida, asegúrate de usar rutas relativas y, si empaquetas, añade `--add-data` en el build.

## Contribuir

1. Crea un entorno virtual y activa.
2. Instala dependencias.
3. Ejecuta el IDE y prueba con los ejemplos.
4. Abre PRs con mejoras puntuales (UI, compilación, gramática, ejemplos).

## Licencia

Pendiente de especificar. Si aportas código, hazlo bajo una licencia compatible (p.ej. MIT/BSD/Apache-2.0).