import re
from typing import Pattern

class TokenInfo:
    """Clase que almacena información sobre un patrón de token y su tipo"""
    
    def __init__(self, regex: Pattern[str], token_type: int):
        """
        Inicializa la información del token
        
        Args:
            regex: Patrón compilado de expresión regular
            token_type: Tipo de token (constante de Token)
        """
        self.regex = regex
        self.token = token_type
    
    def __str__(self) -> str:
        return f"TokenInfo(pattern={self.regex.pattern}, token={self.token})"
    
    def __repr__(self) -> str:
        return self.__str__()