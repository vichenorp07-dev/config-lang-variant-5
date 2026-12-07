"""Синтаксический разбор и вычисление констант при трансляции."""

from pathlib import Path

from lark import Lark, Transformer, v_args
from lark.exceptions import UnexpectedInput, UnexpectedToken, VisitError


_PARSER = Lark.open(
    str(Path(__file__).with_name("config.lark")),
    parser="lalr",
    maybe_placeholders=False,
)


class ConfigError(ValueError):
    """Ошибка исходного текста с позицией для вывода в терминале."""

    def __init__(self, message, line, column):
        super().__init__(f"строка {line}, столбец {column}: {message}")


@v_args(inline=True)
class _Evaluator(Transformer):
    """Преобразует дерево в данные, вычисляя константы по порядку."""

    def __init__(self):
        super().__init__()
        self.constants = {}

    def start(self, *items):
        """Возвращает корневое значение, которому предшествуют объявления."""
        return items[-1]

    def declaration(self, name, value):
        """Запоминает вычисленное значение константы."""
        if name in self.constants:
            message = f"константа «{name}» уже объявлена"
            raise ConfigError(message, name.line, name.column)
        self.constants[name] = value

    def reference(self, name):
        """Возвращает значение ранее объявленной константы."""
        if name not in self.constants:
            message = f"константа «{name}» не объявлена"
            raise ConfigError(message, name.line, name.column)
        return self.constants[name]

    def integer(self, token):
        """Читает десятичное целое со знаком или без знака."""
        try:
            return int(token)
        except ValueError:
            message = "слишком длинное целое число"
            raise ConfigError(message, token.line, token.column) from None

    def string(self, token):
        """Оставляет содержимое между открывающим q( и закрывающей )."""
        return str(token)[len("q("):-len(")")]

    def pair(self, name, value):
        """Возвращает имя поля и уже вычисленное значение."""
        return name, value

    def dictionary(self, _keyword, *pairs):
        """Собирает словарь и проверяет уникальность имён в нём."""
        result = {}
        for name, value in pairs:
            if name in result:
                message = f"повторяющийся ключ «{name}»"
                raise ConfigError(message, name.line, name.column)
            result[str(name)] = value
        return result


def _syntax_error(error, source):
    """Показывает место синтаксической ошибки или конца ввода."""
    if isinstance(error, UnexpectedToken) and error.token.type == "$END":
        line = source.count("\n") + 1
        column = len(source.rsplit("\n", 1)[-1]) + 1
        return ConfigError("неожиданный конец ввода", line, column)
    context = error.get_context(source).rstrip("\n")
    message = f"синтаксическая ошибка\n{context}"
    return ConfigError(message, error.line, error.column)


def parse(source):
    """Разбирает исходный текст и возвращает число, строку или словарь."""
    try:
        tree = _PARSER.parse(source)
    except UnexpectedInput as error:
        raise _syntax_error(error, source) from None

    try:
        return _Evaluator().transform(tree)
    except VisitError as error:
        if isinstance(error.orig_exc, ConfigError):
            raise error.orig_exc from None
        raise
