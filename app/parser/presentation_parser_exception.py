class ParserException(Exception):
    """Excepción personalizada para errores del analizador sintáctico"""
    
    def __init__(self, message: str, token=None, line: int = -1, column: int = -1, position: int = -1):
        """
        Inicializa la excepción del parser
        
        Args:
            message: Mensaje de error
            token: Token donde ocurrió el error (opcional)
            line: Número de línea donde ocurrió el error
            column: Número de columna donde ocurrió el error
            position: Posición absoluta en el texto
        """
        super().__init__(message)
        self.message = message
        self.token = token
        self.line = line if line > 0 else (token.line if token else -1)
        self.column = column if column > 0 else (token.column if token else -1)
        self.position = position if position >= 0 else (token.pos if token else -1)
    
    def __str__(self) -> str:
        """Representación en cadena de la excepción con manejo seguro"""
        try:
            # Construir mensaje base
            base_message = str(self.message) if self.message else "Error sintáctico"
            
            # Información de posición - mejorada para mostrar información válida
            position_info = ""
            if self.line > 0 and self.column > 0:
                position_info = f" en línea {self.line}, columna {self.column}"
            elif self.position >= 0:
                position_info = f" en posición {self.position}"
            elif self.token and hasattr(self.token, 'line') and hasattr(self.token, 'column'):
                # Usar información del token directamente si está disponible
                if self.token.line > 0 and self.token.column > 0:
                    position_info = f" en línea {self.token.line}, columna {self.token.column}"
                elif hasattr(self.token, 'pos') and self.token.pos >= 0:
                    position_info = f" en posición {self.token.pos}"
            
            # Información del token
            token_info = ""
            if self.token:
                try:
                    if hasattr(self.token, 'lexeme'):
                        lexeme = str(self.token.lexeme) if self.token.lexeme is not None else "None"
                        # Obtener nombre del token de manera segura
                        if hasattr(self.token, 'get_token_name'):
                            try:
                                token_type = self.token.get_token_name()
                            except:
                                token_type = f"tipo_{self.token.token}" if hasattr(self.token, 'token') else "desconocido"
                        else:
                            token_type = f"tipo_{self.token.token}" if hasattr(self.token, 'token') else "desconocido"
                        token_info = f". Token encontrado: '{lexeme}' ({token_type})"
                except Exception as e:
                    token_info = f". Token: información no disponible ({str(e)})"
            
            return f"Error sintáctico{position_info}: {base_message}{token_info}"
            
        except Exception as e:
            # Fallback ultra-seguro
            return f"Error sintáctico: {getattr(self, 'message', 'Error desconocido')} (Error en formato: {str(e)})"
    
    def get_error_info(self) -> dict:
        """Retorna información del error en formato diccionario"""
        return {
            'type': 'ParserError',
            'message': self.message,
            'line': self.line,
            'column': self.column,
            'position': self.position,
            'token': {
                'lexeme': self.token.lexeme if self.token else None,
                'type': self.token.get_token_name() if self.token else None
            } if self.token else None
        }