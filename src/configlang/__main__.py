"""Читает учебную конфигурацию из stdin и записывает YAML в stdout."""

import argparse
import sys

import yaml

from .parser import ConfigError, parse


class _ConfigDumper(yaml.SafeDumper):
    """Печатает подставленные значения без YAML-ссылок."""

    def ignore_aliases(self, data):
        """Записывает значение словаря целиком в каждом месте подстановки."""
        return True


def main(argv=None):
    """Выполняет трансляцию и возвращает код завершения для терминала."""
    parser = argparse.ArgumentParser(
        prog="configlang",
        description="Преобразует конфигурацию из stdin в YAML в stdout.",
    )
    parser.parse_args(argv)

    try:
        value = parse(sys.stdin.read())
    except ConfigError as error:
        print(f"configlang: {error}", file=sys.stderr)
        return 1

    output = yaml.dump(
        value, Dumper=_ConfigDumper, allow_unicode=True, sort_keys=False,
    )
    sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
