"""Чтение простых конфигурационных файлов с проверкой схемы"""


class ConfigError(Exception):
    """Базовая ошибка конфигурации"""

"""Файл конфигурации не найден"""
class ConfigNotFoundError(ConfigError, FileNotFoundError):

    def __init__(self, path):
        self.path = path
        # Инициализируем как обычное сообщение, иначе OSError может форматировать
        # args как (errno, strerror, filename) и показать неожиданный текст.
        ConfigError.__init__(self, f"файл конфигурации не найден: {path}")

"""Строка не соответствует синтаксису key = value"""
class ConfigSyntaxError(ConfigError):

    def __init__(self, lineno, line):
        self.lineno = lineno
        self.line = line
        super().__init__(f"ошибка синтаксиса в строке {lineno}: {line}")

"""В конфигурации отсутствует обязательный ключ"""
class MissingKeyError(ConfigError):

    def __init__(self, key):
        self.key = key
        super().__init__(f"отсутствует обязательный ключ: {key}")

"""Значение ключа не приводится к ожидаемому типу"""
class InvalidValueError(ConfigError, ValueError):

    def __init__(self, key, value, expected):
        self.key = key
        self.value = value
        self.expected = expected
        super().__init__(f"некорректное значение {value!r} для {key!r}; ожидался {expected}")


def _convert(key, value, expected):
    if expected is bool:
        normalized = value.casefold()
        if normalized in ("true", "yes", "1"):
            return True
        if normalized in ("false", "no", "0"):
            return False
        raise ValueError(f"неизвестное логическое значение: {value!r}")
    return expected(value)

"""Читает key=value, игнорируя комментарии и ключи вне schema.

    Сначала проверяется синтаксис каждой значимой строки, затем наличие ключей
    и преобразование значений в порядке, заданном schema"""
def load_config(path, schema):
    values = {}
    try:
        with open(path, encoding="utf-8") as file:
            for lineno, raw_line in enumerate(file, start=1):
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    raise ConfigSyntaxError(lineno, line)
                key, value = (part.strip() for part in line.split("=", 1))
                if not key:
                    raise ConfigSyntaxError(lineno, line)
                values[key] = value
    except FileNotFoundError as error:
        raise ConfigNotFoundError(path) from error

    result = {}
    for key, expected in schema.items():
        if key not in values:
            raise MissingKeyError(key)
        value = values[key]
        try:
            result[key] = _convert(key, value, expected)
        except (TypeError, ValueError) as error:
            raise InvalidValueError(key, value, expected) from error
    return result


# Нужен from e, чтобы исходный FileNotFoundError сохранился в __cause__ для
# диагностики; from None скрыл бы эту причину.
#
# У OSError-ошибки с errno, текстом
# и именем файла str(e) выглядит как [Errno 2] No such file or directory: 'nope.cfg'; поэтому задаем наше сообщение через ConfigError.__init__, а не OSError.


if __name__ == "__main__":
    SCHEMA = {"host": str, "port": int, "debug": bool, "timeout": float}

    with open("good.cfg", "w", encoding="utf-8") as file:
        file.write("# сервер\nhost = localhost\nport = 8080\n\ndebug = yes\ntimeout = 2.5\nextra = ignored\n")
    assert load_config("good.cfg", SCHEMA) == {
        "host": "localhost", "port": 8080, "debug": True, "timeout": 2.5}

    try:
        load_config("nope.cfg", SCHEMA)
        assert False
    except ConfigNotFoundError as error:
        assert isinstance(error, FileNotFoundError) and isinstance(error, ConfigError)
        assert isinstance(error.__cause__, FileNotFoundError) and "nope.cfg" in str(error)

    with open("bad.cfg", "w", encoding="utf-8") as file:
        file.write("host = localhost\nport = eighty\nэто не строка конфига\ndebug = maybe\n")
    try:
        load_config("bad.cfg", SCHEMA)
        assert False
    except ConfigSyntaxError as error:
        assert (error.lineno, error.line) == (3, "это не строка конфига")

    with open("bad2.cfg", "w", encoding="utf-8") as file:
        file.write("host = localhost\nport = eighty\ndebug = no\n")
    try:
        load_config("bad2.cfg", SCHEMA)
        assert False
    except InvalidValueError as error:
        assert (error.key, error.value, error.expected) == ("port", "eighty", int)
        assert isinstance(error.__cause__, ValueError) and isinstance(error, ValueError)

    with open("bad3.cfg", "w", encoding="utf-8") as file:
        file.write("host = localhost\nport = 80\ndebug = no\n")
    try:
        load_config("bad3.cfg", SCHEMA)
        assert False
    except MissingKeyError as error:
        assert error.key == "timeout"
