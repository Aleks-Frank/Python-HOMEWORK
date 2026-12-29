"""Ленивая обработка выгрузки продаж в CSV"""

import heapq


def read_sales(path, errors=None):
    """Читает корректные строки продаж; ошибки записывает с номером строки"""
    with open(path, encoding="utf-8") as file:
        header_seen = False
        for line_no, raw_line in enumerate(file, start=1):
            text = raw_line.strip()
            if not text or text.startswith("#"):
                continue
            if not header_seen:
                header_seen = True
                continue
            fields = text.split(",")
            try:
                if len(fields) != 5:
                    raise ValueError("ожидалось 5 полей")
                day, category, product, qty_text, price_text = fields
                qty = int(qty_text)
                price = float(price_text)
            except ValueError:
                if errors is not None:
                    errors.append((line_no, text))
                continue
            yield {"date": day, "category": category, "product": product,
                   "qty": qty, "price": price}


"""Суммирует выручку соседних строк одного дня (вход упорядочен по дате)"""
def daily_revenue(rows):
    current_day = None
    total = 0.0
    for row in rows:
        day = row["date"]
        if current_day is not None and day != current_day:
            yield current_day, round(total, 2)
            total = 0.0
        current_day = day
        total += row["qty"] * row["price"]
    if current_day is not None:
        yield current_day, round(total, 2)


"""Выдаёт накопленную выручку по дням"""
def running_revenue(daily):
    total = 0.0
    for day, revenue in daily:
        total += revenue
        yield day, round(total, 2)

"""Возвращает выручку по категориям"""
def revenue_by_category(rows):
    totals = {}
    for row in rows:
        category = row["category"]
        totals[category] = totals.get(category, 0.0) + row["qty"] * row["price"]
    return {category: round(total, 2) for category, total in totals.items()}

"""Возвращает до n самых прибыльных дней по убыванию выручки"""
def best_days(daily, n=3):
    if n <= 0:
        return []
    return heapq.nlargest(n, daily, key=lambda item: item[1])


if __name__ == "__main__":
    import random
    import tracemalloc
    from datetime import date, timedelta
    from pathlib import Path
    import types

    SAMPLE = """# выгрузка продаж
date,category,product,qty,price

2026-10-01,books,Dune,2,500
2026-10-01,food,tea,3,120.5
2026-10-02,books,Solaris,1,450
# комментарий посреди файла
2026-10-02,food,coffee,много,300
2026-10-02,toys,ball,4,250
2026-10-03,food,tea,10,120.5
2026-10-03,books,Dune
"""
    sample_path = Path("sales_sample.csv")
    sample_path.write_text(SAMPLE, encoding="utf-8")
    errors = []
    rows = list(read_sales(sample_path, errors))
    assert len(rows) == 5
    assert rows[1] == {"date": "2026-10-01", "category": "food", "product": "tea", "qty": 3, "price": 120.5}
    assert [no for no, _ in errors] == [8, 11]
    daily = list(daily_revenue(read_sales(sample_path)))
    assert daily == [("2026-10-01", 1361.5), ("2026-10-02", 1450.0), ("2026-10-03", 1205.0)]
    assert list(running_revenue(iter(daily))) == [
        ("2026-10-01", 1361.5), ("2026-10-02", 2811.5), ("2026-10-03", 4016.5)]
    assert revenue_by_category(read_sales(sample_path)) == {
        "books": 1450.0, "food": 1566.5, "toys": 1000.0}
    assert best_days(daily_revenue(read_sales(sample_path)), 2) == [
        ("2026-10-02", 1450.0), ("2026-10-01", 1361.5)]
    assert isinstance(read_sales(sample_path), types.GeneratorType)
    assert isinstance(daily_revenue([]), types.GeneratorType)

    def make_big(path="sales_big.csv", days=365, rows_per_day=3000):
        random.seed(0)
        cats = {"books": ["Dune", "Solaris"], "food": ["tea", "coffee"],
                "toys": ["ball", "lego"]}
        start = date(2025, 1, 1)
        with open(path, "w", encoding="utf-8") as file:
            file.write("date,category,product,qty,price\n")
            for offset in range(days):
                day = (start + timedelta(days=offset)).isoformat()
                for _ in range(rows_per_day):
                    category = random.choice(list(cats))
                    qty = random.randint(1, 5) if random.random() > 0.001 else "oops"
                    file.write(f"{day},{category},{random.choice(cats[category])},{qty},{random.randint(50, 900)}\n")

    make_big()
    tracemalloc.start()
    result = best_days(daily_revenue(read_sales("sales_big.csv")))
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    print(f"Пиковая память: {peak / 1024:.1f} KiB; лучшие дни: {result}")
    # Замер на 1 095 000 строках: 155.7 KiB (Python 3.14, Windows).
