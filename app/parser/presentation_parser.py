from typing import List, Optional
import unicodedata
from lark import Lark, UnexpectedInput, UnexpectedToken, UnexpectedCharacters, Transformer, Tree

from app.lexer.presentation_token import Token
from .presentation_parser_exception import ParserException
from .presentation_grammar import GRAMMAR


class PresentationParser:
    """Parser de PresentationScript basado exclusivamente en Lark.

    - No usa pila ni métodos recursivos manuales.
    - Construye el árbol sintáctico (parse tree) con Lark y lo retorna en parse().
    - Opcionalmente puede transformar el árbol sintáctico a un AST con PresentationTransformer.
    """

    def __init__(self):
        self.debug_mode: bool = False
        self.parse_tree: Optional[Tree] = None
        self.ast = None
        # Instancia Lark (Earley + lexer dinámico completo) con posiciones
        self._lark = Lark(GRAMMAR, parser='earley', lexer='dynamic_complete', propagate_positions=True)

    def set_debug_mode(self, debug: bool):
        self.debug_mode = debug

    def _debug_print(self, message: str):
        if self.debug_mode:
            print(f"[PARSER DEBUG] {message}")

    def _escape_char(self, ch: str) -> str:
        """Devuelve una representación segura y legible del carácter."""
        if ch == '\n':
            return "\\n"
        if ch == '\t':
            return "\\t"
        if ch == '\r':
            return "\\r"
        return ch

    def _build_unexpected_char_message(self, e: UnexpectedCharacters, text: str) -> str:
        """Construye un mensaje detallado para caracteres inesperados, con contexto."""
        ch = getattr(e, 'char', None)
        if not ch:
            pos = getattr(e, 'pos_in_stream', None)
            if isinstance(pos, int) and 0 <= pos < len(text):
                ch = text[pos]

        if ch:
            esc = self._escape_char(ch)
            code = f"U+{ord(ch):04X}"
            try:
                name = unicodedata.name(ch)
                code += f" ({name})"
            except Exception:
                pass
            msg = f"Carácter inesperado: '{esc}' [{code}]"
        else:
            msg = "Caracteres inesperados"

        # Añadir contexto si está disponible
        try:
            ctx = e.get_context(text, span=40)
            if ctx:
                msg += f"\nContexto:\n{ctx}"
        except Exception:
            pass
        return msg

    def _build_unexpected_token_message(self, e: UnexpectedToken, text: str) -> str:
        """Construye un mensaje detallado para tokens inesperados, con contexto."""
        tok = getattr(e, 'token', None)
        value = None
        ttype = None
        if tok is not None:
            value = getattr(tok, 'value', None)
            ttype = getattr(tok, 'type', None)
        value_str = str(value) if value is not None else str(tok)
        ttype_str = ttype if ttype is not None else 'TOKEN'
        msg = f"Token inesperado: '{value_str}' ({ttype_str})"

        try:
            expected = getattr(e, 'expected', None)
            if expected:
                # expected puede ser un set; lo ordenamos para legibilidad
                exp_list = sorted(list(expected))
                msg += f". Esperado: {', '.join(exp_list)}"
        except Exception:
            pass

        # Añadir contexto si está disponible
        try:
            ctx = e.get_context(text, span=40)
            if ctx:
                msg += f"\nContexto:\n{ctx}"
        except Exception:
            pass
        return msg

    def parse(self, tokens: List[Token]) -> Tree:
        """Analiza sintácticamente usando Lark y retorna el árbol sintáctico.

        Recibe la lista de tokens del lexer (Tokenizer), reconstruye el texto
        preservando líneas y columnas y delega el análisis a Lark.

        Args:
            tokens: Lista de tokens provenientes del Tokenizer.

        Returns:
            Tree: Árbol sintáctico de Lark.

        Raises:
            ParserException: Si ocurre algún error sintáctico.
        """
        if not tokens:
            raise ParserException("No hay tokens para analizar")

        try:
            # Reconstruir el texto original conservando line/column
            current_line = 1
            current_col = 1
            builder: List[str] = []

            for t in tokens:
                # Añadir saltos de línea si el token está más abajo
                while current_line < t.line:
                    builder.append('\n')
                    current_line += 1
                    current_col = 1

                # Espacios hasta la columna del token
                if t.column > current_col:
                    builder.append(' ' * (t.column - current_col))
                    current_col = t.column

                # Añadir el lexema
                lex = t.lexeme or ''
                builder.append(lex)
                current_col += len(lex)

            reconstructed_text = ''.join(builder)
            self._debug_print("Iniciando análisis con Lark (texto reconstruido)")
            tree = self._lark.parse(reconstructed_text)
            self.parse_tree = tree
            return tree

        except UnexpectedToken as e:
            msg = self._build_unexpected_token_message(e, reconstructed_text)
            raise ParserException(
                msg,
                None,
                getattr(e, 'line', -1),
                getattr(e, 'column', -1),
                getattr(e, 'pos_in_stream', -1)
            )
        except UnexpectedCharacters as e:
            msg = self._build_unexpected_char_message(e, reconstructed_text)
            raise ParserException(
                msg,
                None,
                getattr(e, 'line', -1),
                getattr(e, 'column', -1),
                getattr(e, 'pos_in_stream', -1)
            )
        except UnexpectedInput as e:
            # Intentar mostrar contexto aunque no haya token/char específico
            msg = "Entrada inesperada"
            try:
                ctx = e.get_context(reconstructed_text, span=40)
                if ctx:
                    msg += f"\nContexto:\n{ctx}"
            except Exception:
                pass
            raise ParserException(
                msg,
                None,
                getattr(e, 'line', -1),
                getattr(e, 'column', -1),
                getattr(e, 'pos_in_stream', -1)
            )
        except ParserException:
            raise
        except Exception as e:
            raise ParserException(f"Error interno del parser: {str(e)}")

    def parse_from_text(self, text: str) -> Tree:
        """Analiza directamente desde texto crudo y retorna el árbol sintáctico."""
        try:
            tree = self._lark.parse(text)
            self.parse_tree = tree
            return tree
        except UnexpectedToken as e:
            msg = self._build_unexpected_token_message(e, text)
            raise ParserException(
                msg,
                None,
                getattr(e, 'line', -1),
                getattr(e, 'column', -1),
                getattr(e, 'pos_in_stream', -1)
            )
        except UnexpectedCharacters as e:
            msg = self._build_unexpected_char_message(e, text)
            raise ParserException(
                msg,
                None,
                getattr(e, 'line', -1),
                getattr(e, 'column', -1),
                getattr(e, 'pos_in_stream', -1)
            )
        except UnexpectedInput as e:
            msg = "Entrada inesperada"
            try:
                ctx = e.get_context(text, span=40)
                if ctx:
                    msg += f"\nContexto:\n{ctx}"
            except Exception:
                pass
            raise ParserException(
                msg,
                None,
                getattr(e, 'line', -1),
                getattr(e, 'column', -1),
                getattr(e, 'pos_in_stream', -1)
            )

    def get_parse_tree(self) -> Optional[Tree]:
        """Retorna el árbol sintáctico (parse tree) más reciente."""
        return self.parse_tree

    def transform_to_ast(self) -> Optional[dict]:
        """Transforma el árbol sintáctico a un AST de alto nivel.

        Retorna el AST generado o None si no hay árbol disponible.
        """
        if not self.parse_tree:
            return None
        transformer = PresentationTransformer()
        self.ast = transformer.transform(self.parse_tree)
        return self.ast


class PresentationTransformer(Transformer):
    """Transformer que construye una estructura de alto nivel desde el árbol de Lark.

    Este Transformer es opcional y permite obtener un AST. Si solo necesitas
    el árbol sintáctico, usa el resultado de parse() directamente.
    """

    # Utilidad interna: distinguir cadenas literales (STRING) de tokens de Lark
    def _is_plain_string(self, value) -> bool:
        # En Lark, Token hereda de str, por lo que isinstance(Token, str) == True.
        # Para evitar confundir tokens (PRESENTATION, LBRACE, RBRACE, etc.) con cadenas
        # literales, comprobamos que NO tenga atributos típicos de Token.
        return isinstance(value, str) and not hasattr(value, 'type') and not hasattr(value, 'value')

    # Tokens simples
    def STRING(self, token):
        v = token.value
        return v[1:-1] if len(v) >= 2 and v[0] == '"' and v[-1] == '"' else v

    def INTEGER(self, token):
        return int(token.value)

    def FLOAT(self, token):
        return float(token.value)

    def HEX_COLOR(self, token):
        return token.value

    def RGB_COLOR(self, token):
        return token.value

    def IDENTIFIER(self, token):
        return token.value

    # Regla inicial
    def start(self, children):
        return children[0] if children else {}

    # Presentación
    def presentation(self, children):
        title = None
        body = None
        # TRAZA: ver qué strings llegan y en qué orden
        strings = [c for c in children if isinstance(c, str) or hasattr(c, 'type')]
        if strings:
            print(f'[TRANSFORMER presentation] strings recibidos: {strings}')
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'presentation_body':
                body = c
            # Solo asignar título con la PRIMERA cadena literal (STRING), ignorando tokens
            elif self._is_plain_string(c) and title is None:
                title = c
        return {
            'type': 'presentation',
            'title': title,
            'theme': body.get('theme') if body else None,
            'background': body.get('background') if body else None,
            'slides': body.get('slides', []) if body else []
        }

    def presentation_body(self, children):
        settings = {}
        slides = []
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'global_settings':
                settings = c
            elif isinstance(c, list):
                slides = c
        return {
            'type': 'presentation_body',
            'theme': settings.get('theme'),
            'background': settings.get('background'),
            'slides': slides
        }

    def global_settings(self, children):
        result = {'type': 'global_settings'}
        for c in children:
            if isinstance(c, tuple) and len(c) == 2:
                k, v = c
                result[k] = v
        return result

    def theme_decl(self, children):
        theme = None
        for c in children:
            # Tomar únicamente la cadena literal (STRING) y no sobrescribir si ya está
            if self._is_plain_string(c) and theme is None:
                theme = c
        return ('theme', theme)

    def global_background(self, children):
        bg = None
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'background':
                bg = c
        return ('background', bg)

    def slide_list(self, children):
        return [c for c in children if isinstance(c, dict)]

    def slide(self, children):
        title = None
        body = None
        # TRAZA: ver qué strings llegan y en qué orden
        strings = [c for c in children if isinstance(c, str) or hasattr(c, 'type')]
        if strings:
            print(f'[TRANSFORMER slide] strings recibidos: {strings}')
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'slide_body':
                body = c
            # Solo asignar título con la PRIMERA cadena literal (STRING)
            elif self._is_plain_string(c) and title is None:
                title = c
        return {
            'type': 'slide',
            'title': title,
            'settings': body.get('settings', {}) if body else {},
            'elements': body.get('elements', []) if body else [],
            'comment': body.get('comment') if body else None,
            'notes': body.get('notes') if body else None
        }

    def slide_body(self, children):
        settings = {}
        elements = []
        comment = None
        notes = None
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'slide_settings':
                settings = c
            elif isinstance(c, list):
                elements = c
            elif isinstance(c, dict) and c.get('type') == 'notes':
                notes = c.get('text')
            elif isinstance(c, str):
                comment = c
        return {'type': 'slide_body', 'settings': settings, 'elements': elements, 'comment': comment, 'notes': notes}

    def slide_settings(self, children):
        result = {'type': 'slide_settings'}
        for c in children:
            if isinstance(c, dict) and 'layout' in c:
                result['layout'] = c['layout']
            elif isinstance(c, dict) and c.get('type') == 'background':
                result['background'] = c
            elif isinstance(c, dict) and ('transition' in c or 'background_transition' in c or 'autoslide' in c):
                result.update(c)
        return result

    def layout_decl(self, children):
        # Evitar capturar tokens de ':' o ';' como layout.
        allowed = {'stack', 'fit_text', 'stretch', 'frame'}
        layout = None
        for c in children:
            if isinstance(c, str) and c in allowed:
                layout = c
            elif hasattr(c, 'value') and str(getattr(c, 'value')) in allowed:
                layout = str(getattr(c, 'value'))
        return {'layout': layout}

    def layout_type(self, children):
        # Los tipos de layout (TITLE_SLIDE, BLANK, etc.) vienen como tokens
        # de Lark sin método específico en el transformer. Aseguramos devolver
        # su valor de texto.
        for c in children:
            # Si ya es cadena, usarla directamente
            if isinstance(c, str):
                return c
            # Si es Token de Lark, tomar su .value
            if hasattr(c, 'value'):
                return c.value
        return None

    def slide_background(self, children):
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'background':
                return c
        return {'type': 'background'}

    def background_value(self, children):
        # Soporta únicamente fondo de imagen o color; gradientes eliminados del lenguaje
        src = None
        props = None
        color_val = None
        found_image_kw = False
        try:
            from lark import Token as LarkToken
        except Exception:
            LarkToken = None
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'background_props':
                props = c
                continue
            if LarkToken is not None and hasattr(c, 'type') and getattr(c, 'type', None) == 'IMAGE':
                found_image_kw = True
                continue
            if self._is_plain_string(c):
                if found_image_kw and src is None:
                    src = c
                elif color_val is None:
                    color_val = c
        if found_image_kw and src is not None:
            return {'type': 'background', 'kind': 'image', 'src': src, 'props': props or {}}
        return {'type': 'background', 'kind': 'color', 'value': color_val, 'props': props or {}}

    # gradient_type eliminado: ya no se soportan gradientes

    def color(self, children):
        for c in children:
            if isinstance(c, str):
                return c
        return None

    def background_props(self, children):
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'background_props':
                return c
            if isinstance(c, dict) and c.get('props'):
                return c
            if isinstance(c, dict) and ('opacity' in c or 'fit' in c):
                return {'type': 'background_props', **c}
        merged = {}
        for c in children:
            if isinstance(c, dict):
                merged.update(c)
        merged['type'] = 'background_props'
        return merged

    def background_prop_list(self, children):
        merged = {}
        for c in children:
            if isinstance(c, dict):
                merged.update(c)
        return {'type': 'background_props', **merged}

    def background_prop(self, children):
        key = None; val = None
        for c in children:
            if isinstance(c, str) and c in ('opacity', 'fit'):
                key = c
            elif isinstance(c, (str, int, float)):
                val = c
        return {key: val} if key else {}

    def transition_decl(self, children):
        val = None
        for c in children:
            if self._is_plain_string(c) and val is None:
                val = c
        return {'transition': val}

    def background_transition_decl(self, children):
        val = None
        for c in children:
            if self._is_plain_string(c) and val is None:
                val = c
        return {'background_transition': val}

    def autoslide_decl(self, children):
        val = None
        for c in children:
            if isinstance(c, int) and val is None:
                val = c
        return {'autoslide': val}

    def notes_decl(self, children):
        text = None
        for c in children:
            if self._is_plain_string(c) and text is None:
                text = c
        return {'type': 'notes', 'text': text}

    def fit_type(self, children):
        for c in children:
            if isinstance(c, str):
                return c
        return None

    def direction_value(self, children):
        for c in children:
            if isinstance(c, str):
                return c
        return None

    def element_list(self, children):
        # children puede incluir Trees 'element' que envuelven dicts.
        out = []
        for c in children:
            if isinstance(c, dict):
                out.append(c)
            else:
                # Desempaquetar si es Tree con un único dict hijo
                try:
                    from lark import Tree as LarkTree
                    if isinstance(c, LarkTree):
                        for ch in c.children:
                            if isinstance(ch, dict):
                                out.append(ch)
                except Exception:
                    pass
        return out

    def text_element(self, children):
        kind = None; value = None; props = {}
        for c in children:
            # propiedades
            if isinstance(c, dict) and c.get('type') == 'properties':
                props = c.get('props', {})
                continue
            # tipo de texto (title|subtitle|text)
            if isinstance(c, str) and c in ('title', 'subtitle', 'text') and kind is None:
                kind = c
                continue
            # contenido literal: ignorar tokens como ';' ':'
            if self._is_plain_string(c) and value is None:
                value = c
        return {'type': 'text', 'kind': kind, 'value': value, 'properties': props}

    def text_type(self, children):
        for c in children:
            if hasattr(c, 'lower'):
                return c
            if hasattr(c, 'value'):
                return c.value
        return None

    def image_element(self, children):
        src = None; props = {}
        for c in children:
            # Capturar SOLO la primera cadena literal (STRING) como src (ej. "cat.png")
            # Evitar tratar tokens de Lark como strings (p.ej. el token IMAGE)
            if self._is_plain_string(c) and src is None:
                src = c
                continue
            # Propiedades empaquetadas
            if isinstance(c, dict) and c.get('type') == 'properties':
                props = c.get('props', {})
        return {'type': 'image', 'src': src, 'properties': props}

    def bullet_element(self, children):
        items = []; props = {}
        for c in children:
            if isinstance(c, list):
                items = c
            elif isinstance(c, dict) and c.get('type') == 'properties':
                props = c.get('props', {})
        return {'type': 'bullet', 'items': items, 'properties': props}

    def element(self, children):
        # Desempaquetar nodo genérico 'element' para que element_list reciba dicts
        for c in children:
            if isinstance(c, dict):
                return c
        return None

    def bullet_items(self, children):
        # Filtrar solo cadenas literales, ignorar tokens como ';'
        return [c for c in children if isinstance(c, str) and not hasattr(c, 'type')]

    def comment_decl(self, children):
        for c in children:
            if isinstance(c, str):
                return c
        return None

    def properties(self, children):
        merged = {}
        for c in children:
            if isinstance(c, dict) and c.get('type') == 'properties':
                merged.update(c.get('props', {}))
            elif isinstance(c, dict):
                merged.update(c)
        return {'type': 'properties', 'props': merged}

    def property_list(self, children):
        merged = {}
        for c in children:
            if isinstance(c, dict):
                merged.update(c)
        return {'type': 'properties', 'props': merged}

    def property(self, children):
        name = None; value = None
        for c in children:
            # nombre: primera cadena (ya normalizada por property_name)
            if isinstance(c, str) and name is None and c not in (':', ';', ','):
                name = c
                continue
            # valor: ignorar tokens estructurales, aceptar sólo cadena literal o número
            if self._is_plain_string(c) and value is None:
                value = c
                continue
            if isinstance(c, (int, float)) and value is None:
                value = c
        return {name: value} if name else {}

    def property_name(self, children):
        for c in children:
            if hasattr(c, 'lower'):
                return c.lower()
            if hasattr(c, 'value'):
                return c.value.lower()
        return None

    def property_value(self, children):
        for c in children:
            if isinstance(c, (str, int, float)):
                return c
        return None

    def number(self, children):
        for c in children:
            if isinstance(c, (int, float)):
                return c
        return None

    def align_value(self, children):
        for c in children:
            if hasattr(c, 'lower'):
                return c.lower()
            if hasattr(c, 'value'):
                return c.value.lower()
        return None

    def style_value(self, children):
        for c in children:
            if hasattr(c, 'lower'):
                return c.lower()
            if hasattr(c, 'value'):
                return c.value.lower()
        return None

    def size_value(self, children):
        for c in children:
            if hasattr(c, 'lower'):
                return c.lower()
            if hasattr(c, 'value'):
                return c.value.lower()
        return None

    def fit_value(self, children):
        for c in children:
            if hasattr(c, 'lower'):
                return c.lower()
            if hasattr(c, 'value'):
                return c.value.lower()
        return None

    def simple_color(self, children):
        for c in children:
            if hasattr(c, 'lower'):
                return c.lower()
            if hasattr(c, 'value'):
                return c.value.lower()
        return None