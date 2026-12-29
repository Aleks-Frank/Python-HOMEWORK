"""Временная подмена атрибутов объекта"""

from contextlib import contextmanager


_MISSING = object()


@contextmanager
def temporary_attrs(obj, **changes):
    """Временно задает атрибуты и восстанавливает прежнее состояние объекта"""
    try:
        namespace = vars(obj)
    except TypeError:
        namespace = None

    original = {}
    for name in changes:
        if namespace is not None:
            if name in namespace:
                original[name] = ("instance", namespace[name])
            else:
                original[name] = ("inherited", getattr(obj, name, _MISSING))
        else:
            original[name] = ("slot", getattr(obj, name, _MISSING))

    attempted = []
    try:
        for name, value in changes.items():
            attempted.append(name)
            setattr(obj, name, value)
        yield obj
    finally:
        for name in reversed(attempted):
            kind, old_value = original[name]
            if kind == "inherited" or old_value is _MISSING:
                try:
                    delattr(obj, name)
                except AttributeError:
                    pass
            else:
                setattr(obj, name, old_value)


# try/finally обязателен: он выполняет восстановление и после нормального выхода,
# и при исключении в теле with или при ошибке установки одного из атрибутов.


if __name__ == "__main__":
    class Settings:
        debug = False

        def __init__(self):
            self.timeout = 10

    settings = Settings()
    with temporary_attrs(settings, timeout=1, debug=True, region="eu") as obj:
        assert obj is settings and (settings.timeout, settings.debug, settings.region) == (1, True, "eu")
    assert settings.timeout == 10 and settings.debug is False and not hasattr(settings, "region")
    assert "debug" not in vars(settings)

    try:
        with temporary_attrs(settings, timeout=0):
            raise RuntimeError("упали")
    except RuntimeError:
        pass
    assert settings.timeout == 10

    class Slotted:
        __slots__ = ("a",)

        def __init__(self):
            self.a = 1

    slotted = Slotted()
    try:
        with temporary_attrs(slotted, a=2, b=3):
            assert False, "тело не должно выполниться"
    except AttributeError:
        pass
    assert slotted.a == 1

    import math
    with temporary_attrs(math, pi=3):
        assert math.pi == 3
    assert math.pi != 3
