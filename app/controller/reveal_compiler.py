import os
import shutil
from typing import Dict, List, Optional


REVEAL_CDN = {
    'css': 'https://cdn.jsdelivr.net/npm/reveal.js@4/dist/reveal.css',
    'js': 'https://cdn.jsdelivr.net/npm/reveal.js@4/dist/reveal.js',
    'theme_base': 'https://cdn.jsdelivr.net/npm/reveal.js@4/dist/theme/',
}

# Temas conocidos de reveal.js (https://revealjs.com/themes/)
KNOWN_THEMES = {
    'black', 'white', 'league', 'beige', 'night', 'serif', 'simple',
    'solarized', 'moon', 'dracula', 'sky', 'blood'
}


class CompilationError(Exception):
    pass


def _safe_theme(theme: Optional[str]) -> str:
    if not theme:
        return 'black'
    t = theme.strip().lower()
    return t if t in KNOWN_THEMES else 'black'


def _ensure_dirs(out_dir: str, out_assets_dir: str):
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(out_assets_dir, exist_ok=True)


def _safe_filename(name: Optional[str]) -> str:
    """Genera un nombre de archivo seguro a partir del título de la presentación.

    - Permite espacios y caracteres Unicode comunes.
    - Reemplaza caracteres inválidos en Windows: \\ / : * ? " < > |
    - Recorta extremos y elimina doble espacio.
    - Si el nombre es vacío o nulo, retorna 'index'.
    """
    if not name or not isinstance(name, str):
        return 'index'
    s = name.strip()
    if not s:
        return 'index'
    invalid = set('\\/:*?"<>|')
    safe_chars = []
    for ch in s:
        safe_chars.append('_' if ch in invalid else ch)
    safe = ''.join(safe_chars)
    # Compactar espacios múltiples
    safe = ' '.join(safe.split())
    # Evitar nombres reservados problemáticos
    if safe.lower() in {'con', 'prn', 'aux', 'nul', 'com1', 'lpt1'}:
        safe = f"{safe}_file"
    return safe


def _validate_and_copy_asset(name: str, assets_dir: str, out_assets_dir: str) -> str:
    """Verifica que el archivo exista en assets y lo copia a out/assets.
    Retorna la ruta relativa desde out (ej: 'assets/foo.png').
    """
    if not name:
        raise CompilationError("Nombre de asset vacío")
    src_path = os.path.join(assets_dir, name)
    if not os.path.isfile(src_path):
        raise CompilationError(f"Asset no encontrado en assets: {name}")
    dst_path = os.path.join(out_assets_dir, name)
    os.makedirs(os.path.dirname(dst_path), exist_ok=True)
    shutil.copy2(src_path, dst_path)
    return f"assets/{name}"


def _build_background_attrs(bg: Optional[Dict], assets_dir: str, out_assets_dir: str) -> Dict[str, str]:
    """Convierte el background del AST en atributos data-* apropiados para reveal."""
    attrs = {}
    if not bg or not isinstance(bg, dict):
        return attrs
    kind = bg.get('kind')
    props = bg.get('props', {}) or {}

    if kind == 'color':
        val = bg.get('value')
        if val:
            attrs['data-background-color'] = val
    elif kind == 'image':
        src = bg.get('src')
        if src:
            rel = _validate_and_copy_asset(src, assets_dir, out_assets_dir)
            attrs['data-background-image'] = rel
            fit = props.get('fit')
            if fit:
                # Mapear a CSS background-size a través de data-background-size
                size_map = {
                    'fill': 'cover',
                    'fit': 'contain',
                    'stretch': '100% 100%',
                    'tile': 'auto',
                    'center_fit': 'contain',
                }
                attrs['data-background-size'] = size_map.get(str(fit).lower(), 'cover')
            if 'opacity' in props:
                try:
                    attrs['data-background-opacity'] = str(float(props['opacity']))
                except Exception:
                    pass
    # Gradientes eliminados: no se soporta kind == 'gradient'
    return attrs


def _map_direction(direction: str) -> str:
    d = str(direction).lower()
    if d in ('horizontal', 'left', 'right'):
        return 'to right'
    if d in ('vertical', 'top', 'bottom'):
        return 'to bottom'
    if d in ('diagonal'):
        return '45deg'
    if d in ('diagonal_reverse'):
        return '135deg'
    # Angle literal como '45°' o '45'
    try:
        d_clean = d.replace('°', '')
        angle = float(d_clean)
        return f"{angle}deg"
    except Exception:
        return 'to bottom'


def _el_props_to_classes_and_style(props: Dict) -> (List[str], Dict[str, str]):
    classes: List[str] = []
    style: Dict[str, str] = {}

    if not props:
        return classes, style

    # Clase directa
    cls = props.get('class')
    if isinstance(cls, str):
        classes.append(cls)

    # Fragment como clase de reveal
    frag = props.get('fragment')
    if frag is not None:
        try:
            if isinstance(frag, bool) and frag:
                classes.append('fragment')
            else:
                if str(frag).lower() in ('true', 'yes', '1', 'fragment'):
                    classes.append('fragment')
        except Exception:
            pass

    # Mapear SIZE a tamaños simples
    # Eliminado: el lenguaje ya no define tamaño

    # ALIGN básico
    align = str(props.get('align', '')).lower()
    if align in ('left', 'center', 'right'):
        style['text-align'] = align

    # COLOR
    color = props.get('color')
    if isinstance(color, str):
        style['color'] = color

    # STYLE: usar como clase adicional si coincide con helper de reveal
    sty = props.get('style')
    if isinstance(sty, str):
        # Permitir pasar 'r-frame', etc.
        if sty.startswith('r-'):
            classes.append(sty)

    return classes, style


def _render_style(style: Dict[str, str]) -> str:
    if not style:
        return ''
    return '; '.join(f"{k}: {v}" for k, v in style.items())


def _html_escape(text: str) -> str:
    return (text or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def _render_element(el: Dict) -> str:
    etype = el.get('type')
    props = el.get('properties', {}) or {}
    classes, style = _el_props_to_classes_and_style(props)
    cls_attr = f" class=\"{' '.join(classes)}\"" if classes else ''
    style_attr = f" style=\"{_render_style(style)}\"" if style else ''
    idx = props.get('fragment_index')
    idx_attr = f" data-fragment-index=\"{idx}\"" if idx is not None else ''

    if etype == 'text':
        kind = (el.get('kind') or '').lower()
        content = _html_escape(el.get('value') or '')
        if kind == 'title':
            return f"<h1{cls_attr}{style_attr}{idx_attr}>{content}</h1>"
        if kind == 'subtitle':
            return f"<h3{cls_attr}{style_attr}{idx_attr}>{content}</h3>"
        # default text
        return f"<p{cls_attr}{style_attr}{idx_attr}>{content}</p>"
    if etype == 'image':
        # La ruta se resuelve más tarde en copy phase; aquí solo el nombre
        src = _html_escape(el.get('src') or '')
        return f"<img src=\"{src}\"{cls_attr}{style_attr}{idx_attr} />"
    if etype == 'bullet':
        items = el.get('items', [])
        lis = ''.join(f"<li>{_html_escape(i)}</li>" for i in items)
        return f"<ul{cls_attr}{style_attr}{idx_attr}>{lis}</ul>"
    return f"<div{cls_attr}{style_attr}></div>"


def _normalize_elements(elements: List[Dict]) -> List[Dict]:
    out = []
    for el in elements or []:
        if el.get('type') == 'image':
            out.append(el)
        elif el.get('type') == 'bullet':
            out.append(el)
        elif isinstance(el, dict):
            out.append(el)
    return out


def _collect_asset_names(ast: Dict) -> List[str]:
    names: List[str] = []
    # Fondo global
    bg = (ast or {}).get('background')
    if isinstance(bg, dict) and bg.get('kind') == 'image' and bg.get('src'):
        names.append(bg['src'])
    # Por slide
    for s in (ast or {}).get('slides', []) or []:
        sbg = (s.get('settings') or {}).get('background')
        if isinstance(sbg, dict) and sbg.get('kind') == 'image' and sbg.get('src'):
            names.append(sbg['src'])
        for el in s.get('elements', []) or []:
            if el.get('type') == 'image' and el.get('src'):
                names.append(el['src'])
    # Unificar
    uniq = []
    for n in names:
        if n not in uniq:
            uniq.append(n)
    return uniq


def _apply_layout_wrapper(layout: Optional[str], inner_html: str) -> str:
    l = (layout or '').lower()
    if l == 'fit_text':
        return f"<div class=\"r-fit-text\">{inner_html}</div>"
    if l == 'stack':
        return f"<div class=\"r-stack\">{inner_html}</div>"
    if l == 'frame':
        return f"<div class=\"r-frame\">{inner_html}</div>"
    if l == 'stretch':
        # Nota: Reveal recomienda un único descendiente con r-stretch; aquí envolvemos todo.
        return f"<div class=\"r-stretch\">{inner_html}</div>"
    return inner_html


def _render_slide(section: Dict, assets_dir: str, out_assets_dir: str) -> str:
    settings = section.get('settings', {}) or {}
    elements = _normalize_elements(section.get('elements', []) or [])

    bg_attrs = _build_background_attrs(settings.get('background'), assets_dir, out_assets_dir)
    # Atributos de transición y autoslide
    if isinstance(settings.get('transition'), str) and settings.get('transition'):
        bg_attrs['data-transition'] = settings.get('transition')
    if isinstance(settings.get('background_transition'), str) and settings.get('background_transition'):
        bg_attrs['data-background-transition'] = settings.get('background_transition')
    if settings.get('autoslide') is not None:
        try:
            bg_attrs['data-autoslide'] = str(int(settings.get('autoslide')))
        except Exception:
            pass
    # Añadir título del slide como atributo para JS y no renderizarlo dentro del contenido
    title = section.get('title')
    if isinstance(title, str) and title:
        bg_attrs['data-title'] = _html_escape(title)
    attrs_str = ' '.join(f"{k}=\"{v}\"" for k, v in bg_attrs.items())

    parts = []
    for el in elements:
        if el.get('type') == 'image':
            # Resolver y copiar imagen a out/assets
            try:
                name = el.get('src') or ''
                rel = _validate_and_copy_asset(name, assets_dir, out_assets_dir)
                el = {**el, 'src': rel}
            except Exception:
                pass
        parts.append(_render_element(el))

    # Notas del presentador
    notes = section.get('notes')
    if isinstance(notes, str) and notes:
        parts.append(f"<aside class=\"notes\">{_html_escape(notes)}</aside>")
    inner = ''.join(parts)
    inner = _apply_layout_wrapper(settings.get('layout'), inner)
    return f"<section {attrs_str}>{inner}</section>"


def _transform_elements_for_render(slide: Dict) -> List[Dict]:
    out: List[Dict] = []
    for el in slide.get('elements', []) or []:
        # image_element ya está normalizado
        if el.get('type') == 'image':
            out.append(el)
            continue
        # bullet
        if 'items' in el:
            out.append(el)
            continue
        # text elements: convertir del AST nativo del transformer
        # El AST actual no empaqueta text_type+STRING como objeto distinto,
        # así que detectaremos claves conocidas.
        if isinstance(el, dict) and ('text_type' in el or 'content' in el):
            out.append(el)
            continue
        # fallback: mantener
        out.append(el)
    return out


def _prepare_slides(ast: Dict) -> List[Dict]:
    slides = []
    for s in ast.get('slides', []) or []:
        # Mantener estructura y elementos tal cual del AST
        slides.append(s)
    return slides


def compile_to_reveal(ast: Dict, project_root: str, src_dir: str, assets_dir: str, out_dir: str) -> str:
    """Compila el AST a un archivo HTML Reveal.js dentro de out_dir.

    Retorna la ruta absoluta del archivo HTML generado.
    """
    if not ast or ast.get('type') != 'presentation':
        raise CompilationError('AST inválido para compilación')

    out_assets_dir = os.path.join(out_dir, 'assets')
    _ensure_dirs(out_dir, out_assets_dir)

    # Validar y copiar assets usados
    for name in _collect_asset_names(ast):
        _validate_and_copy_asset(name, assets_dir, out_assets_dir)

    theme = _safe_theme(ast.get('theme'))

    # Construir HTML
    head = f"""
<!doctype html>
<html lang=\"en\">
<head>
  <meta charset=\"utf-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\" />
  <title>{_html_escape(ast.get('title') or 'Presentation')}</title>
  <link rel=\"stylesheet\" href=\"{REVEAL_CDN['css']}\" />
  <link rel=\"stylesheet\" href=\"{REVEAL_CDN['theme_base']}{theme}.css\" id=\"theme\" />
  <style>
    /* Límites de tamaño por defecto para imágenes de elementos */
    .reveal section img {{
      max-width: 50vw;
      max-height: 50vh;
      width: auto;
      height: auto;
      object-fit: contain;
      min-width: 128px;
      min-height: 96px;
    }}
    /* En marcos, permitir que la imagen ocupe el contenedor respetando límites */
    .reveal section .r-frame img {{
      max-width: 50%;
      max-height: 50%;
    }}
  </style>
</head>
<body>
<div class=\"reveal\">
  <div class=\"slides\">
"""

    # Fondo global por data attrs en wrapper reveal root? Reveal aplica por section; opcionalmente ignoramos global
    slide_html_parts = []
    for slide in _prepare_slides(ast):
        slide_html_parts.append(_render_slide(slide, assets_dir, out_assets_dir))

    slides_html = '\n'.join(slide_html_parts)

    tail = f"""
  </div>
</div>
<script src=\"{REVEAL_CDN['js']}\"></script>
<script>
  const originalTitle = "" + {_html_escape(ast.get('title') or 'Presentation')!r};
  let deck = new Reveal();
  deck.initialize({{
    hash: true,
    slideNumber: true,
    navigationMode: 'default'
  }});
  function updateTabTitle(evt) {{
    try {{
      const s = deck.getCurrentSlide();
      const t = s ? s.getAttribute('data-title') : '';
      document.title = t && t.length ? t : originalTitle;
    }} catch (e) {{
      document.title = originalTitle;
    }}
  }}
  deck.on('ready', updateTabTitle);
  deck.on('slidechanged', updateTabTitle);
</script>
</body>
</html>
"""

    html = head + slides_html + tail

    # Nombrar archivo según el título de la presentación
    file_base = _safe_filename(ast.get('title'))
    out_path = os.path.join(out_dir, f"{file_base}.html")
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)

    return out_path