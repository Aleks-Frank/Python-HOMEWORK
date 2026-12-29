"""Учет складских остатков с транзакционным откатом"""

from contextlib import contextmanager


class InventoryError(Exception):
    """Базовая ошибка складского учета"""

"""Запрошенный SKU отсутствует на складе"""
class UnknownItemError(InventoryError, LookupError):

    def __init__(self, sku):
        self.sku = sku
        super().__init__(f"товар {sku!r} не найден на складе")

"""Остатка товара недостаточно для списания"""
class InsufficientStockError(InventoryError):

    def __init__(self, sku, requested, available):
        self.sku = sku
        self.requested = requested
        self.available = available
        super().__init__(
            f"недостаточно товара {sku!r}: запрошено {requested}, доступно {available}"
        )

    @property
    def shortage(self):
        return self.requested - self.available


class InvalidQuantityError(InventoryError, ValueError):
    """Количество должно быть положительным целым числом, кроме bool."""

"""Склад, хранящий положительные остатки по SKU"""
class Inventory:

    def __init__(self):
        self._stock = {}

    @staticmethod
    def _validate_quantity(qty):
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise InvalidQuantityError(f"некорректное количество: {qty!r}")

    """Добавляет положительное целое количество товара"""
    def add(self, sku, qty):
        self._validate_quantity(qty)
        self._stock[sku] = self._stock.get(sku, 0) + qty

    """Списывает количество, неизвестный SKU и нехватка имеют разные ошибки"""
    def remove(self, sku, qty):
        self._validate_quantity(qty)
        try:
            available = self._stock[sku]
        except KeyError:
            raise UnknownItemError(sku) from None
        if qty > available:
            raise InsufficientStockError(sku, qty, available)
        self._stock[sku] = available - qty

    """Возвращает остаток либо поднимает UnknownItemError"""
    def quantity(self, sku):
        try:
            return self._stock[sku]
        except KeyError:
            raise UnknownItemError(sku) from None

    """Откатывает все изменения блока при любом исключении"""
    @contextmanager
    def transaction(self):
        snapshot = self._stock.copy()
        try:
            yield self
        except BaseException:
            self._stock = snapshot
            raise


# UnknownItemError полезно наследовать от LookupError, чтобы вызывающий код мог
# отдельно перехватывать стандартные ошибки поиска ключа/элемента. Нехватка
# остатка не означает ошибку поиска, SKU найден, поэтому InsufficientStockError
# наследуется только от InventoryError и не маскируется широким LookupError.


if __name__ == "__main__":
    inv = Inventory()
    inv.add("apple", 10)
    inv.add("pear", 3)
    inv.add("apple", 5)
    assert inv.quantity("apple") == 15

    for bad in (0, -1, 2.5, "3", True):
        try:
            inv.add("apple", bad)
            assert False, f"ожидали InvalidQuantityError для {bad!r}"
        except InvalidQuantityError as e:
            assert isinstance(e, ValueError) and isinstance(e, InventoryError)

    try:
        inv.remove("kiwi", 1)
        assert False
    except UnknownItemError as e:
        assert e.sku == "kiwi" and isinstance(e, LookupError) and "kiwi" in str(e)
        assert e.__suppress_context__ or e.__context__ is None

    try:
        inv.remove("pear", 5)
        assert False
    except InsufficientStockError as e:
        assert (e.sku, e.requested, e.available, e.shortage) == ("pear", 5, 3, 2)
    assert inv.quantity("pear") == 3

    with inv.transaction():
        inv.remove("apple", 5)
        inv.add("kiwi", 7)
    assert inv.quantity("apple") == 10 and inv.quantity("kiwi") == 7

    try:
        with inv.transaction():
            inv.remove("apple", 4)
            inv.add("plum", 2)
            inv.remove("pear", 100)
        assert False
    except InsufficientStockError:
        pass
    assert inv.quantity("apple") == 10 and inv.quantity("pear") == 3
    try:
        inv.quantity("plum")
        assert False
    except UnknownItemError:
        pass

    try:
        with inv.transaction():
            inv.remove("apple", 1)
            raise KeyboardInterrupt
    except KeyboardInterrupt:
        pass
    assert inv.quantity("apple") == 10
