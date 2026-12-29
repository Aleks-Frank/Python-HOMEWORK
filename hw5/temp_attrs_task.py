"""Решение задания с временной подменой атрибутов объекта"""

from contextlib import contextmanager


_MISSING = object()


@contextmanager
def temporary_attrs(obj, **changes):
    """Временно задает атрибуты и всегда восстанавливает прежнее состояние"""
    try:
        namespace = vars(obj)
    except TypeError:
        namespace = None

    original = {}
    for name in changes:
        if namespace is not None and name in namespace:
            original[name] = ("instance", namespace[name])
        elif namespace is not None:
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


# Одного getattr недостаточно. Settings.debug читается из класса, хотя его
# значения нет в vars(s). Если восстановить его через setattr, появится
# собственный атрибут экземпляра, который будет затенять атрибут класса.


if __name__ == "__main__":
    class Settings:
        debug = False

        def __init__(self):
            self.timeout = 10

    s = Settings()
    with temporary_attrs(s, timeout=1, debug=True, region="eu") as current:
        assert current is s
        assert (s.timeout, s.debug, s.region) == (1, True, "eu")

    assert s.timeout == 10
    assert s.debug is False
    assert not hasattr(s, "region")
    assert "debug" not in vars(s)

    try:
        with temporary_attrs(s, timeout=0):
            raise RuntimeError("упали")
    except RuntimeError:
        pass
    assert s.timeout == 10

    class Slotted:
        __slots__ = ("a",)

        def __init__(self):
            self.a = 1

    sl = Slotted()
    try:
        with temporary_attrs(sl, a=2, b=3):
            assert False, "тело не должно выполниться"
    except AttributeError:
        pass
    assert sl.a == 1

    print("задание 1: OK")
