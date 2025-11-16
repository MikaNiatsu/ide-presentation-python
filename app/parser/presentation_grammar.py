"""
Gramática Lark para PresentationScript.

Los nombres de tokens coinciden con los definidos en Token,
para permitir mapear fácilmente desde Lark.Token a app.model.Token.
"""

# Nota: La gramática está diseñada para cubrir las construcciones usadas
# en el analizador y los ejemplos actuales. Se puede extender progresivamente.

GRAMMAR = r'''
// Palabras clave y tokens
PRESENTATION: "presentation"
SLIDE: "slide"
THEME: "theme"
LAYOUT: "layout"
BACKGROUND: "background"
TRANSITION: "transition"
BACKGROUND_TRANSITION: "background_transition"
AUTOSLIDE: "autoslide"
TITLE: "title"
SUBTITLE: "subtitle"
TEXT: "text"
IMAGE: "image"
BULLET: "bullet"
COMMENT: "comment"
NOTES: "notes"
OPACITY: "opacity"
FIT: "fit"

// Layout helpers según Reveal.js
STACK: "stack"
FIT_TEXT: "fit_text"
STRETCH: "stretch"  // compartido con fit_type
FRAME: "frame"

CENTER: "center"
LEFT: "left"
RIGHT: "right"
TOP: "top"
BOTTOM_RIGHT: "bottom_right"
BOTTOM: "bottom"

COLOR: "color"
STYLE: "style"
ALIGN: "align"
FONT: "font"
CLASS: "class"
FRAGMENT: "fragment"
FRAGMENT_INDEX: "fragment_index"

BOLD: "bold"
ITALIC: "italic"
UNDERLINE: "underline"


FILL: "fill"
TILE: "tile"
CENTER_FIT: "center_fit"

STRING: /"[^"]*"/
HEX_COLOR: /#[0-9a-fA-F]{6}\b/
RGB_COLOR: /rgb\s*\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*\)/
FLOAT: /\d+\.\d+/
INTEGER: /\d+/
IDENTIFIER: /[a-zA-Z_][a-zA-Z0-9_]*/

LBRACE: "{"
RBRACE: "}"
LPAREN: "("
RPAREN: ")"
COLON: ":"
SEMICOLON: ";"
COMMA: ","
DOT: "."
AT: "@"

COMMENT_LINE: /\/\/[^\n]*/
COMMENT_BLOCK: /\/\*[\s\S]*?\*\//

%import common.WS
%ignore WS
%ignore COMMENT_LINE
%ignore COMMENT_BLOCK

// Reglas
start: presentation

presentation: PRESENTATION STRING? LBRACE presentation_body RBRACE

presentation_body: global_settings slide_list

global_settings: theme_decl? global_background?

theme_decl: THEME COLON STRING SEMICOLON

global_background: BACKGROUND COLON background_value SEMICOLON

slide_list: slide*

slide: SLIDE STRING? LBRACE slide_body RBRACE

slide_body: slide_settings? element_list notes_decl? comment_decl?

// Permitir configuración flexible en cualquier orden
slide_settings: (layout_decl | slide_background | transition_decl | background_transition_decl | autoslide_decl)*

layout_decl: LAYOUT COLON layout_type SEMICOLON

layout_type: STACK
           | FIT_TEXT
           | STRETCH
           | FRAME

slide_background: BACKGROUND COLON background_value SEMICOLON

background_value: IMAGE LPAREN STRING RPAREN background_props?
                | HEX_COLOR background_props?
                | RGB_COLOR background_props?
                | STRING background_props?

color: HEX_COLOR | RGB_COLOR | STRING

background_props: AT LPAREN background_prop_list RPAREN

background_prop_list: background_prop (COMMA background_prop)*

background_prop: OPACITY COLON FLOAT
               | FIT COLON fit_type
               

fit_type: FILL | FIT | STRETCH | TILE | CENTER_FIT | STRING

element_list: element+

element: text_element
       | image_element
       | bullet_element

text_element: text_type STRING properties? SEMICOLON

text_type: TITLE | SUBTITLE | TEXT

image_element: IMAGE STRING properties? SEMICOLON

bullet_element: BULLET LBRACE bullet_items RBRACE properties? SEMICOLON?

bullet_items: STRING (SEMICOLON STRING)* SEMICOLON?

comment_decl: COMMENT STRING SEMICOLON?

notes_decl: NOTES STRING SEMICOLON?

properties: AT LPAREN property_list RPAREN

property_list: property (COMMA property)*

property: property_name COLON property_value

property_name: COLOR | FONT | ALIGN | STYLE | FIT | OPACITY
             | CLASS | FRAGMENT | FRAGMENT_INDEX

property_value: STRING
              | number
              | HEX_COLOR
              | RGB_COLOR
              | align_value
              | style_value
              | fit_value
              | IDENTIFIER

number: INTEGER | FLOAT

align_value: CENTER | LEFT | RIGHT | TOP | BOTTOM

style_value: BOLD | ITALIC | UNDERLINE

fit_value: FILL | FIT | STRETCH | TILE | CENTER_FIT

// Nuevos declarativos de slide
transition_decl: TRANSITION COLON STRING SEMICOLON
background_transition_decl: BACKGROUND_TRANSITION COLON STRING SEMICOLON
autoslide_decl: AUTOSLIDE COLON INTEGER SEMICOLON
'''