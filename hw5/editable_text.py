"""Текстовый документ с контекстным менеджером блокировки редактирования"""


class EditableText:
    def __init__(self, text):
        self.text = text
        self._locked = False

    """Заменяет все вхождения подстроки, если документ не заблокирован"""
    def replace(self, old, new):
        if self._locked:
            raise RuntimeError("документ заблокирован")
        self.text = self.text.replace(old, new)

    """Возвращает контекст-менеджер, временно запрещающий replace"""
    def locked(self):
        return _LockContext(self)


class _LockContext:
    def __init__(self, document):
        self.document = document
        self._was_locked = None

    def __enter__(self):
        self._was_locked = self.document._locked
        self.document._locked = True
        return self.document

    def __exit__(self, exc_type, exc_value, traceback):
        self.document._locked = self._was_locked
        return False


if __name__ == "__main__":
    doc = EditableText("кот и котенок")
    doc.replace("кот", "пёс")
    assert doc.text == "пёс и пёсенок"

    try:
        with doc.locked() as current:
            assert current is doc
            doc.replace("пёс", "кот")
        assert False, "ожидали RuntimeError"
    except RuntimeError as error:
        assert str(error) == "документ заблокирован"

    assert doc.text == "пёс и пёсенок"
    doc.replace("пёс", "кот")
    assert doc.text == "кот и котенок"

    try:
        with doc.locked():
            raise ValueError("ошибка в другом коде")
    except ValueError:
        pass
    doc.replace("котенок", "щенок")
    assert doc.text == "кот и щенок"

    print("задание 2: OK")
