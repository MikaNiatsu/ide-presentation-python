class LexerException(Exception):
    """Excepción personalizada para errores del analizador léxico"""
    
    def __init__(self, message: str, line: int = -1, column: int = -1, position: int = -1):
        """
        Inicializa la excepción del lexer
        
        Args:
            message: Mensaje de error
            line: Número de línea donde ocurrió el error
            column: Número de columna donde ocurrió el error
            position: Posición absoluta en el texto
        """
        super().__init__(message)
        self.message = message
        self.line = line
        self.column = column
        self.position = position
    
    def __str__(self) -> str:
        if self.line > 0 and self.column > 0:
            return f"Error léxico en línea {self.line}, columna {self.column}: {self.message}"
        elif self.position >= 0:
            return f"Error léxico en posición {self.position}: {self.message}"
        else:
            return f"Error léxico: {self.message}"
    
    def get_error_info(self) -> dict:
        """Retorna información del error en formato diccionario"""
        return {
            'type': 'LexerError',
            'message': self.message,
            'line': self.line,
            'column': self.column,
            'position': self.position
        }