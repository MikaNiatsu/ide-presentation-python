import re
from typing import Optional

class Token:
    """Clase que representa un token en el análisis léxico de PresentationScript"""
    
    # Tokens terminales de la gramática PresentationScript
    EPSILON = 0
    
    # Palabras clave principales
    PRESENTATION = 1
    SLIDE = 2
    THEME = 3
    LAYOUT = 4
    BACKGROUND = 5
    
    # Tipos de elementos
    TEXT = 6
    IMAGE = 7
    TITLE = 8
    SUBTITLE = 9
    BULLET = 10
    COMMENT = 11
    
    # Tipos de fondo
    GRADIENT = 12
    LINEAR = 13
    RADIAL = 14
    RGB = 15
    FIT = 16
    OPACITY = 17
    DIRECTION = 18
    
    # Tipos de layout
    TITLE_SLIDE = 19
    TITLE_CONTENT = 20
    TWO_COLUMN = 21
    CONTENT_ONLY = 22
    BLANK = 23
    COMPARISON = 24
    PICTURE_CAPTION = 25
    
    # Posiciones y alineaciones
    LEFT_TITLE = 26
    LEFT_CONTENT = 27
    RIGHT_TITLE = 28
    RIGHT_CONTENT = 29
    CENTER = 30
    LEFT = 31
    RIGHT = 32
    TOP = 33
    BOTTOM = 34
    BOTTOM_RIGHT = 35
    
    # Propiedades
    COLOR = 36
    SIZE = 37
    POSITION = 38
    STYLE = 39
    ALIGN = 40
    FONT = 41
    # Nuevos tokens de propiedades y características
    CLASS = 92  # actualizado más abajo en secuencia de nombres
    FRAGMENT = 93
    FRAGMENT_INDEX = 94
    
    # Estilos de texto
    BOLD = 42
    ITALIC = 43
    UNDERLINE = 44
    SMALL = 45
    MEDIUM = 46
    LARGE = 47
    
    # Colores predefinidos
    WHITE = 48
    BLACK = 49
    RED = 50
    GREEN = 51
    BLUE = 52
    NAVY = 53
    GOLD = 54
    SILVER = 55
    DARK_BLUE = 56
    LIGHT_GRAY = 57
    YELLOW = 58
    PURPLE = 59
    ORANGE = 60
    PINK = 61
    
    # Tipos de ajuste
    FILL = 62
    TILE = 63
    STRETCH = 64
    CENTER_FIT = 65
    
    # Direcciones
    HORIZONTAL = 66
    VERTICAL = 67
    DIAGONAL = 68
    DIAGONAL_REVERSE = 69
    
    # Símbolos
    LBRACE = 70          # {
    RBRACE = 71          # }
    LPAREN = 72          # (
    RPAREN = 73          # )
    COLON = 74           # :
    SEMICOLON = 75       # ;
    COMMA = 76           # ,
    DOT = 77             # .
    AT = 78              # @
    COMMENT_LINE = 79    # //
    COMMENT_BLOCK_START = 80  # /*
    COMMENT_BLOCK_END = 81    # */
    QUOTE = 82           # "
    HASH = 83            # #
    
    # Tipos de datos
    STRING = 84
    HEX_COLOR = 85
    RGB_COLOR = 86
    FLOAT = 87
    INTEGER = 88
    IDENTIFIER = 89
    DEGREE = 90
    # Declarativas de slide / nuevas keywords
    TRANSITION = 91
    BACKGROUND_TRANSITION = 95
    AUTOSLIDE = 96
    NOTES = 97

    # Layout helpers (Reveal.js)
    STACK = 98
    FIT_TEXT = 99
    FRAME = 100
    
    def __init__(self, token_type: int, lexeme: str, position: int, line: int = 1, column: int = 1):
        """
        Inicializa un token
        
        Args:
            token_type: Tipo de token (constante de clase)
            lexeme: Texto literal del token
            position: Posición en el texto original
            line: Número de línea
            column: Número de columna
        """
        self.token = token_type
        self.lexeme = lexeme
        self.pos = position
        self.line = line
        self.column = column
    
    def clone(self) -> 'Token':
        """Crea una copia del token"""
        return Token(self.token, self.lexeme, self.pos, self.line, self.column)
    
    def __str__(self) -> str:
        return f"Token({self.get_token_name()}, '{self.lexeme}', pos={self.pos}, line={self.line}, col={self.column})"
    
    def __repr__(self) -> str:
        return self.__str__()
    
    def get_token_name(self) -> str:
        """Obtiene el nombre del tipo de token"""
        token_names = {
            self.EPSILON: "EPSILON",
            self.PRESENTATION: "PRESENTATION",
            self.SLIDE: "SLIDE",
            self.THEME: "THEME",
            self.LAYOUT: "LAYOUT",
            self.BACKGROUND: "BACKGROUND",
            self.TEXT: "TEXT",
            self.IMAGE: "IMAGE",
            self.TITLE: "TITLE",
            self.SUBTITLE: "SUBTITLE",
            self.BULLET: "BULLET",
            self.COMMENT: "COMMENT",
            self.GRADIENT: "GRADIENT",
            self.LINEAR: "LINEAR",
            self.RADIAL: "RADIAL",
            self.RGB: "RGB",
            self.FIT: "FIT",
            self.OPACITY: "OPACITY",
            self.DIRECTION: "DIRECTION",
            self.TITLE_SLIDE: "TITLE_SLIDE",
            self.TITLE_CONTENT: "TITLE_CONTENT",
            self.TWO_COLUMN: "TWO_COLUMN",
            self.CONTENT_ONLY: "CONTENT_ONLY",
            self.BLANK: "BLANK",
            self.COMPARISON: "COMPARISON",
            self.PICTURE_CAPTION: "PICTURE_CAPTION",
            self.STACK: "STACK",
            self.FIT_TEXT: "FIT_TEXT",
            self.FRAME: "FRAME",
            self.LEFT_TITLE: "LEFT_TITLE",
            self.LEFT_CONTENT: "LEFT_CONTENT",
            self.RIGHT_TITLE: "RIGHT_TITLE",
            self.RIGHT_CONTENT: "RIGHT_CONTENT",
            self.CENTER: "CENTER",
            self.LEFT: "LEFT",
            self.RIGHT: "RIGHT",
            self.TOP: "TOP",
            self.BOTTOM: "BOTTOM",
            self.BOTTOM_RIGHT: "BOTTOM_RIGHT",
            self.COLOR: "COLOR",
            self.SIZE: "SIZE",
            self.POSITION: "POSITION",
            self.STYLE: "STYLE",
            self.ALIGN: "ALIGN",
            self.FONT: "FONT",
            self.CLASS: "CLASS",
            self.BOLD: "BOLD",
            self.ITALIC: "ITALIC",
            self.UNDERLINE: "UNDERLINE",
            self.SMALL: "SMALL",
            self.MEDIUM: "MEDIUM",
            self.LARGE: "LARGE",
            self.WHITE: "WHITE",
            self.BLACK: "BLACK",
            self.RED: "RED",
            self.GREEN: "GREEN",
            self.BLUE: "BLUE",
            self.NAVY: "NAVY",
            self.GOLD: "GOLD",
            self.SILVER: "SILVER",
            self.DARK_BLUE: "DARK_BLUE",
            self.LIGHT_GRAY: "LIGHT_GRAY",
            self.YELLOW: "YELLOW",
            self.PURPLE: "PURPLE",
            self.ORANGE: "ORANGE",
            self.PINK: "PINK",
            self.FILL: "FILL",
            self.TILE: "TILE",
            self.STRETCH: "STRETCH",
            self.CENTER_FIT: "CENTER_FIT",
            self.HORIZONTAL: "HORIZONTAL",
            self.VERTICAL: "VERTICAL",
            self.DIAGONAL: "DIAGONAL",
            self.DIAGONAL_REVERSE: "DIAGONAL_REVERSE",
            self.LBRACE: "LBRACE",
            self.RBRACE: "RBRACE",
            self.LPAREN: "LPAREN",
            self.RPAREN: "RPAREN",
            self.COLON: "COLON",
            self.SEMICOLON: "SEMICOLON",
            self.COMMA: "COMMA",
            self.DOT: "DOT",
            self.AT: "AT",
            self.COMMENT_LINE: "COMMENT_LINE",
            self.COMMENT_BLOCK_START: "COMMENT_BLOCK_START",
            self.COMMENT_BLOCK_END: "COMMENT_BLOCK_END",
            self.QUOTE: "QUOTE",
            self.HASH: "HASH",
            self.STRING: "STRING",
            self.HEX_COLOR: "HEX_COLOR",
            self.RGB_COLOR: "RGB_COLOR",
            self.FLOAT: "FLOAT",
            self.INTEGER: "INTEGER",
            self.IDENTIFIER: "IDENTIFIER",
            self.DEGREE: "DEGREE"
            ,
            self.TRANSITION: "TRANSITION",
            self.BACKGROUND_TRANSITION: "BACKGROUND_TRANSITION",
            self.AUTOSLIDE: "AUTOSLIDE",
            self.NOTES: "NOTES",
            self.FRAGMENT: "FRAGMENT",
            self.FRAGMENT_INDEX: "FRAGMENT_INDEX",
            self.CLASS: "CLASS",
        }
        return token_names.get(self.token, f"UNKNOWN({self.token})")