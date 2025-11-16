import re
import unicodedata
from typing import List
from .presentation_token import Token
from .presentation_lexer_exception import LexerException
from lark import Lark, UnexpectedInput, UnexpectedCharacters, UnexpectedToken, Token as LarkToken
from app.parser.presentation_grammar import GRAMMAR

class Tokenizer:
    """Analizador léxico para PresentationScript basado en Lark."""

    def __init__(self):
        self.tokens: List[Token] = []
        # Instancia de Lark con la gramática compartida
        # Para usar el método lex() necesitamos un lexer compatible
        # Usamos Earley con lexer dinámico completo para tokenización robusta
        self._lark = Lark(GRAMMAR, parser='earley', lexer='dynamic_complete', propagate_positions=True)
    
    def tokenize(self, input_text: str) -> List[Token]:
        """Tokeniza el texto usando el lexer de Lark y mapea a Token."""
        self.tokens.clear()
        try:
            for lt in self._lark.lex(input_text):
                # Mapear tipo de token de Lark al entero de Token
                token_type_name = lt.type
                if not hasattr(Token, token_type_name):
                    # Ignorar los tokens anónimos o no declarados
                    # (no deberían aparecer gracias a la gramática)
                    raise LexerException(
                        f"Token desconocido del lexer: {token_type_name}",
                        getattr(lt, 'line', -1),
                        getattr(lt, 'column', -1),
                        getattr(lt, 'pos_in_stream', -1)
                    )
                token_type = getattr(Token, token_type_name)

                # Crear Token del proyecto con posiciones
                t = Token(
                    token_type,
                    lt.value,
                    getattr(lt, 'pos_in_stream', -1),
                    getattr(lt, 'line', -1),
                    getattr(lt, 'column', -1)
                )
                self.tokens.append(t)

            return self.tokens

        except UnexpectedCharacters as e:
            # Construir mensaje detallado con el carácter y contexto
            ch = getattr(e, 'char', None)
            if not ch:
                pos = getattr(e, 'pos_in_stream', None)
                if isinstance(pos, int) and 0 <= pos < len(input_text):
                    ch = input_text[pos]

            def _esc(c: str) -> str:
                if c == '\n':
                    return "\\n"
                if c == '\t':
                    return "\\t"
                if c == '\r':
                    return "\\r"
                return c

            if ch:
                esc = _esc(ch)
                code = f"U+{ord(ch):04X}"
                try:
                    name = unicodedata.name(ch)
                    code += f" ({name})"
                except Exception:
                    pass
                msg = f"Carácter inesperado: '{esc}' [{code}]"
            else:
                msg = "Caracteres inesperados"

            try:
                ctx = e.get_context(input_text, span=40)
                if ctx:
                    msg += f"\nContexto:\n{ctx}"
            except Exception:
                pass

            raise LexerException(msg, getattr(e, 'line', -1), getattr(e, 'column', -1), getattr(e, 'pos_in_stream', -1))
        except UnexpectedInput as e:
            # Fallback general
            raise LexerException("Entrada inesperada", getattr(e, 'line', -1), getattr(e, 'column', -1), getattr(e, 'pos_in_stream', -1))
    
    def get_tokens(self) -> List[Token]:
        """Obtiene la lista de tokens generados"""
        return self.tokens
    
    def print_tokens(self):
        """Imprime todos los tokens para depuración"""
        print("\n=== TOKENS GENERADOS ===")
        for i, token in enumerate(self.tokens):
            print(f"{i+1:3d}: {token}")
        print("========================\n")