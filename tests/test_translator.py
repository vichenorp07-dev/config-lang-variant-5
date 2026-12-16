"""Exercise language constructs, errors, examples and CLI."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from src.main import main
from src.translator import parse, translate


class TranslatorTests(unittest.TestCase):
    def test_numbers(self):
        self.assertEqual(parse('123'), 123)

    def test_comments(self):
        self.assertEqual(parse('/* first\nsecond */ 7 /* end */'), 7)

    def test_nested(self):
        self.assertEqual(parse('dict(a_1 = dict(b = 2), c = 3,)'),
                         {'a_1': {'b': 2}, 'c': 3})

    def test_empty(self):
        self.assertEqual(parse('dict()'), {})

    def test_constants(self):
        source = 'var a 5 var b dict(x = ?{a}) dict(y = ?{b})'
        self.assertEqual(parse(source), {'y': {'x': 5}})
        self.assertEqual(parse('var a 9 ?{a}'), 9)

    def test_invalid_syntax(self):
        for source in ('0', '01', '-1', 'dict(A = 1)', 'dict(a = 2',
                       'dict(a = 2 b = 3)', '/* unfinished', '1 2', ''):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    parse(source)

    def test_invalid_constants(self):
        for source in ('?{missing}', 'var a 1 var a 2 ?{a}',
                       'dict(a = 1, a = 2)', 'var a ?{b} var b 1 ?{a}'):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    parse(source)

    def test_xml(self):
        root = ET.fromstring(translate('dict(a = dict(b = 7))'))
        self.assertEqual(root.tag, 'config')
        self.assertEqual(root.find('a/b').text, '7')
        self.assertEqual(root.find('a/b').get('type'), 'int')
        self.assertEqual(root.get('type'), 'dict')

    def test_examples(self):
        cases = [('network', 'http/port', '8080'),
                 ('greenhouse', 'irrigation/interval', '15'),
                 ('library', 'adult/days', '21')]
        for name, key, expected in cases:
            source = Path(f'examples/{name}.cfg').read_text()
            root = ET.fromstring(translate(source))
            self.assertEqual(root.find(key).text, expected)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'source.cfg'
            output = Path(folder) / 'result.xml'
            args = ['-i', str(source), '-o', str(output)]
            source.write_text('dict(a = 9)')
            self.assertEqual(main(args), 0)
            before = output.read_bytes()
            source.write_text('0')
            with contextlib.redirect_stderr(io.StringIO()) as errors:
                self.assertEqual(main(args), 1)
            self.assertIn('Line', errors.getvalue())
            self.assertEqual(output.read_bytes(), before)
