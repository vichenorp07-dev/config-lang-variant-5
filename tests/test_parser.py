"""Проверки конструкций языка, вложенности и диагностики."""

import unittest

from configlang.parser import ConfigError, parse


class ParserTests(unittest.TestCase):
    """Проверяет преобразование исходного текста в значения."""

    def test_integers(self):
        for source, value in [("0", 0), ("42", 42), ("+7", 7), ("-8", -8)]:
            with self.subTest(source=source):
                self.assertEqual(parse(source), value)

    def test_comment_and_string(self):
        value = " пробелы, ! и struct { сохраняются "
        source = f"! первая строка\nq({value}) ! конец"
        self.assertEqual(parse(source), value)
        self.assertEqual(parse("q()"), "")

    def test_dictionary_keys_and_nesting(self):
        source = """struct {
            _one2 = +1,
            Parent = struct ! комментарий перед открывающей скобкой
                { Title = q(Язык), child = struct {} },
            struct = -2,
        }"""
        expected = {
            "_one2": 1,
            "Parent": {"Title": "Язык", "child": {}},
            "struct": -2,
        }
        self.assertEqual(parse(source), expected)

    def test_constants_with_all_value_types(self):
        source = """n := -7;
        text := q(рабочий режим);
        item := struct { n = $[n], nested = struct { mode = $[text] } };
        struct := $[item];
        struct { data = $[struct], number = $[n], label = $[text] }"""
        expected = {
            "data": {"n": -7, "nested": {"mode": "рабочий режим"}},
            "number": -7,
            "label": "рабочий режим",
        }
        self.assertEqual(parse(source), expected)
        self.assertEqual(parse("x := q(корень); $[x]"), "корень")

    def test_syntax_errors(self):
        sources = (
            "", "n := 1;", "q(нет скобки", "12.5", "--1",
            "x := 1 struct {}", "$[x", "struct {bad-key = 2}",
            "struct {1key = 1}", "struct {кириллица = 1}",
            "struct {x = 1 y = 2}", "struct {x = 1", "12 13",
        )
        for source in sources:
            with self.subTest(source=source):
                position = r"строка \d+, столбец"
                with self.assertRaisesRegex(ConfigError, position):
                    parse(source)

    def test_unexpected_end_reports_actual_position(self):
        with self.assertRaisesRegex(ConfigError, "строка 3, столбец 1"):
            parse("struct {\n    a = 1,\n")

    def test_incorrect_constant_references(self):
        sources = ("$[missing]", "a := $[b]; b := 2; $[a]", "a := $[a]; $[a]")
        for source in sources:
            with self.subTest(source=source):
                with self.assertRaisesRegex(ConfigError, "не объявлена"):
                    parse(source)

    def test_duplicate_keys_and_constant_declarations(self):
        with self.assertRaisesRegex(ConfigError, "повторяющийся ключ «a»"):
            parse("struct {a = 1, a = 2}")
        with self.assertRaisesRegex(ConfigError, "константа «a» уже объявлена"):
            parse("a := 1; a := 2; $[a]")

    def test_translations_have_independent_constants(self):
        self.assertEqual(parse("a := 1; $[a]"), 1)
        with self.assertRaisesRegex(ConfigError, "не объявлена"):
            parse("$[a]")
