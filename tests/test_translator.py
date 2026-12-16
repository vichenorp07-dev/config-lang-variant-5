"""Exercise language constructs, errors, examples and CLI."""
import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

from src.main import main
from src.translator import parse, translate


class TranslatorTests(unittest.TestCase):
    """Regression tests for the variant 24 translator."""

    def test_numbers(self):
        """Check numbers behavior."""
        self.assertEqual(parse('123'), 123)

    def test_comments(self):
        """Check comments behavior."""
        self.assertEqual(parse('/* first\nsecond */ 7 /* end */'), 7)

    def test_nested(self):
        """Check nested behavior."""
        self.assertEqual(parse('dict(a_1 = dict(b = 2), c = 3,)'),
                         {'a_1': {'b': 2}, 'c': 3})

    def test_empty(self):
        """Check empty behavior."""
        self.assertEqual(parse('dict()'), {})

    def test_constants(self):
        """Check constants behavior."""
        source = 'var a 5 var b dict(x = ?{a}) dict(y = ?{b})'
        self.assertEqual(parse(source), {'y': {'x': 5}})
        self.assertEqual(parse('var a 9 ?{a}'), 9)

    def test_invalid_syntax(self):
        """Check invalid syntax behavior."""
        for source in ('0', '01', '-1', 'dict(A = 1)', 'dict(a = 2',
                       'dict(a = 2 b = 3)', '/* unfinished', '1 2', ''):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    parse(source)

    def test_invalid_constants(self):
        """Check invalid constants behavior."""
        for source in ('?{missing}', 'var a 1 var a 2 ?{a}',
                       'dict(a = 1, a = 2)', 'var a ?{b} var b 1 ?{a}'):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    parse(source)

    def test_xml(self):
        """Check xml behavior."""
        root = ET.fromstring(translate('dict(a = dict(b = 7))'))
        self.assertEqual(root.tag, 'config')
        self.assertEqual(root.find('a/b').text, '7')
        self.assertEqual(root.find('a/b').get('type'), 'int')
        self.assertEqual(root.get('type'), 'dict')

    def test_examples(self):
        """Check examples behavior."""
        cases = [('network', 'http/port', '8080'),
                 ('greenhouse', 'irrigation/interval', '15'),
                 ('library', 'adult/days', '21')]
        for name, key, expected in cases:
            source = Path(f'examples/{name}.cfg').read_text()
            root = ET.fromstring(translate(source))
            self.assertEqual(root.find(key).text, expected)

    def test_cli(self):
        """Check cli behavior."""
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

    def test_token_boundaries(self):
        """Reject merged keywords and number/identifier tokens."""
        for source in ('vara 5 ?{a}', 'var a 5var b 6 ?{b}',
                       'var a 5dict(x=?{a})', 'var1 5 1'):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    parse(source)
        self.assertEqual(parse('var/* comment */a 5 ?{a}'), 5)
        self.assertEqual(parse('dict(var=1, dict=2)'),
                         {'var': 1, 'dict': 2})

    def test_more_invalid_tokens(self):
        """Reject invalid names, numbers and incomplete constructs."""
        for source in ('+1', '1.0', '1e2', 'dict(_a=1)',
                       'dict(a-b=1)', 'dict(a=1,,)', 'dict(,)',
                       'var a 1', '?{a', '/* outer /* inner */ */ 1'):
            with self.subTest(source=source):
                with self.assertRaises(ValueError):
                    parse(source)

    def test_isolated_constants(self):
        """Do not retain constants across separate translations."""
        self.assertEqual(parse('var a 1 ?{a}'), 1)
        with self.assertRaises(ValueError):
            parse('?{a}')

    def test_file_errors(self):
        """Protect input files and report filesystem failures."""
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'source.cfg'
            alias = Path(folder) / 'alias.cfg'
            source.write_text('7', encoding='utf-8')
            os.link(source, alias)
            with contextlib.redirect_stderr(io.StringIO()):
                for target in (source, alias, Path(folder)):
                    args = ['-i', str(source), '-o', str(target)]
                    self.assertEqual(main(args), 1)
                args = ['-i', str(source.with_suffix('.missing')),
                        '-o', str(alias)]
                self.assertEqual(main(args), 1)
            self.assertEqual(source.read_text(), '7')

    def test_xml_names(self):
        """Preserve all legal names, including XML-like names."""
        root = ET.fromstring(translate('dict(xml=1, xmlns=2, a_1=3)'))
        self.assertEqual(root.find('xmlns').text, '2')
        self.assertEqual(root.find('a_1').text, '3')
