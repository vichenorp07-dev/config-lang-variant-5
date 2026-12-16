"""Translate the variant 24 configuration language to XML."""
from pathlib import Path
from xml.etree import ElementTree as ET

from lark import Lark, Transformer, v_args
from lark.exceptions import UnexpectedInput, VisitError

PARSER = Lark.open(str(Path(__file__).with_name('config.lark')),
                   parser='lalr', maybe_placeholders=False)


@v_args(inline=True)
class Evaluator(Transformer):
    """Evaluate constants in declaration order and construct values."""

    def __init__(self):
        """Initialize an isolated constant environment."""
        super().__init__()
        self.constants = {}

    def number(self, token):
        """Convert a positive decimal literal."""
        return int(token)

    def reference(self, name):
        """Resolve a previously declared constant."""
        if name not in self.constants:
            raise ValueError(f'Unknown constant: {name}')
        return self.constants[name]

    def declaration(self, name, value):
        """Register a unique compile-time constant."""
        if name in self.constants:
            raise ValueError(f'Duplicate constant: {name}')
        self.constants[name] = value

    def pair(self, name, value):
        """Represent a dictionary entry."""
        return str(name), value

    def dictionary(self, *pairs):
        """Construct a dictionary, rejecting duplicate keys."""
        result = {}
        for name, value in pairs:
            if name in result:
                raise ValueError(f'Duplicate key: {name}')
            result[name] = value
        return result

    def start(self, *items):
        """Return the root value, excluding constant declarations."""
        return items[-1]


def parse(source):
    """Parse source and report syntax or evaluation errors."""
    try:
        return Evaluator().transform(PARSER.parse(source))
    except UnexpectedInput as exc:
        context = exc.get_context(source).strip()
        raise ValueError(f'Line {exc.line}, column {exc.column}: '
                         f'{context}') from exc
    except RecursionError as exc:
        raise ValueError("Configuration nesting is too deep") from exc
    except VisitError as exc:
        raise ValueError(str(exc.orig_exc)) from exc


def append_value(element, value):
    """Serialize nested dictionaries and integers as XML elements."""
    if isinstance(value, dict):
        element.set('type', 'dict')
        for key, child in value.items():
            append_value(ET.SubElement(element, key), child)
    else:
        element.set('type', 'int')
        element.text = str(value)


def translate(source):
    """Return a UTF-8 XML document for the input configuration."""
    root = ET.Element('config')
    append_value(root, parse(source))
    ET.indent(root, space='  ')
    return ET.tostring(root, encoding='utf-8', xml_declaration=True) + b'\n'
