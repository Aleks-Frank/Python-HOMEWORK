"""Повторно итерируемый диапазон дат с шагом в днях"""

from datetime import date, timedelta
from operator import index


class DateRange:
    """Диапазон дат [start, stop) с положительным шагом в днях"""

    def __init__(self, start, stop, step=1):
        if not isinstance(start, date) or isinstance(start, __import__("datetime").datetime):
            raise TypeError("start должен быть объектом datetime.date")
        if not isinstance(stop, date) or isinstance(stop, __import__("datetime").datetime):
            raise TypeError("stop должен быть объектом datetime.date")
        step = index(step)
        if step <= 0:
            raise ValueError("step должен быть положительным")
        self.start = start
        self.stop = stop
        self.step = step

        distance = (stop - start).days
        self._length = (distance + step - 1) // step if distance > 0 else 0

    def __len__(self):
        return self._length

    def __getitem__(self, item):
        item = index(item)
        if item < 0:
            item += self._length
        if item < 0 or item >= self._length:
            raise IndexError("DateRange index out of range")
        return self.start + timedelta(days=item * self.step)

    def __contains__(self, value):
        if not isinstance(value, date) or isinstance(value, __import__("datetime").datetime):
            return False
        offset = (value - self.start).days
        return 0 <= offset < (self.stop - self.start).days and offset % self.step == 0

    def __iter__(self):
        return _DateRangeIterator(self.start, self.step, self._length)

    def __reversed__(self):
        if not self._length:
            return iter(())
        return _DateRangeIterator(
            self.start + timedelta(days=(self._length - 1) * self.step),
            -self.step,
            self._length,
        )

    def __repr__(self):
        return f"DateRange({self.start!r}, {self.stop!r}, {self.step!r})"

    def __eq__(self, other):
        if not isinstance(other, DateRange):
            return NotImplemented
        return (self.start, self.stop, self.step) == (other.start, other.stop, other.step)

"""Однонаправленный итератор, хранящий только текущую дату и остаток"""
class _DateRangeIterator:

    def __init__(self, current, step, remaining):
        self._current = current
        self._step = step
        self._remaining = remaining

    def __iter__(self):
        return self

    def __next__(self):
        if self._remaining <= 0:
            raise StopIteration
        result = self._current
        self._remaining -= 1
        if self._remaining:
            self._current += timedelta(days=self._step)
        return result


if __name__ == "__main__":
    from datetime import date

    r = DateRange(date(2026, 10, 1), date(2026, 10, 11), 3)
    assert list(r) == [date(2026, 10, 1), date(2026, 10, 4), date(2026, 10, 7), date(2026, 10, 10)]
    assert list(r) == list(r)
    assert sum(1 for a in r for b in r) == 16
    assert len(r) == 4
    assert len(DateRange(date(2026, 1, 1), date(2026, 1, 1))) == 0
    assert len(DateRange(date(2026, 1, 5), date(2026, 1, 1))) == 0
    assert r[0] == date(2026, 10, 1) and r[-1] == date(2026, 10, 10)
    try:
        r[4]
        assert False, "ожидали IndexError"
    except IndexError:
        pass
    assert date(2026, 10, 7) in r
    assert date(2026, 10, 8) not in r and date(2026, 10, 13) not in r
    assert list(reversed(r))[0] == date(2026, 10, 10)
    assert repr(r) == "DateRange(datetime.date(2026, 10, 1), datetime.date(2026, 10, 11), 3)"
    assert DateRange(date(2026, 1, 1), date(2026, 1, 3)) == DateRange(date(2026, 1, 1), date(2026, 1, 3))
    big = DateRange(date(1, 1, 1), date(9999, 12, 31))
    assert date(2026, 10, 17) in big and len(big) == 3652058
