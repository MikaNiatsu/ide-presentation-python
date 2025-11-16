"""Paquete de parser para PresentationScript."""

from .presentation_parser import PresentationParser
from .presentation_parser_exception import ParserException

__all__ = [
    "PresentationParser",
    "ParserException",
]