"""Очистка таблицы заказов с помощью pandas"""

import re

import pandas as pd


_CITY_NAMES = {
    "москва": "Москва",
    "санкт-петербург": "Санкт-Петербург",
    "санкт петербург": "Санкт-Петербург",
    "казань": "Казань",
}

"""Преобразует цену с валютными знаками и разделителями в число"""
def _parse_price(value):
    if pd.isna(value):
        return float("nan")
    text = str(value).strip().replace("\u00a0", " ")
    text = re.sub(r"[^\d,.-]", "", text)
    if not text or text in {"-", ".", ","}:
        return float("nan")

    if "," in text and "." in text:
        text = text.replace(",", "")
    elif "," in text:
        if text.count(",") == 1 and len(text.rsplit(",", 1)[1]) in (1, 2):
            text = text.replace(",", ".")
        else:
            text = text.replace(",", "")
    try:
        return float(text)
    except ValueError:
        return float("nan")

"""Возвращает очищенную копию таблицы заказов"""
def clean_orders(raw):
    clean = raw.copy(deep=True)

    clean["created_at"] = pd.to_datetime(clean["created_at"], errors="coerce")

    city_text = clean["city"].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    clean["city"] = city_text.map(
        lambda value: _CITY_NAMES.get(value.casefold(), value) if pd.notna(value) else pd.NA
    )

    clean["quantity"] = pd.to_numeric(clean["quantity"], errors="coerce")
    clean["price"] = clean["price"].map(_parse_price)
    clean["status"] = clean["status"].astype("string").str.strip().str.lower()

    valid = (
        clean["created_at"].notna()
        & clean["city"].notna()
        & clean["city"].ne("")
        & clean["quantity"].notna()
        & clean["price"].notna()
        & clean["quantity"].gt(0)
        & clean["price"].gt(0)
    )
    clean = clean.loc[valid].copy()
    clean["revenue"] = clean["quantity"] * clean["price"]
    return clean.reset_index(drop=True)

"""Строит отчет по оплаченным заказам для каждого города"""
def city_report(orders, targets):
    paid = orders.loc[
        orders["status"].astype("string").str.strip().str.lower().eq("оплачен")
    ]
    report = (
        paid.groupby("city", as_index=False)
        .agg(
            orders=("order_id", "count"),
            customers=("customer_id", "nunique"),
            revenue=("revenue", "sum"),
            avg_check=("revenue", "mean"),
        )
    )
    report = report.merge(targets[["city", "manager", "target"]],
                          on="city", how="left", validate="one_to_one")
    report["target_gap"] = report["revenue"] - report["target"]
    return report.sort_values("revenue", ascending=False).reset_index(drop=True)


if __name__ == "__main__":
    raw = pd.DataFrame({
        "order_id": [101, 102, 103, 104, 105],
        "created_at": ["2026-10-01", "2026-10-02", "2026-10-03", "неизвестно", "2026-10-05"],
        "city": [" Москва ", "санкт-петербург", "Казань", "Москва", None],
        "category": ["книги", "игры", "книги", "игры", "книги"],
        "quantity": ["2", "1", "—", "3", "1"],
        "price": ["1 250 ₽", "990 ₽", "800 ₽", "0 ₽", "500 ₽"],
        "status": [" Оплачен ", "ОПЛАЧЕН", "оплачен", "отменен", "оплачен"],
        "customer_id": [1, 2, 3, 4, 5],
    })
    source = raw.copy(deep=True)
    clean = clean_orders(raw)

    assert raw.equals(source)
    assert clean["order_id"].tolist() == [101, 102]
    assert clean["city"].tolist() == ["Москва", "Санкт-Петербург"]
    assert clean["status"].tolist() == ["оплачен", "оплачен"]
    assert clean["revenue"].tolist() == [2500, 990]
    assert str(clean["created_at"].dtype).startswith("datetime64")

    orders = pd.DataFrame({
        "order_id": [1, 2, 3, 4],
        "city": ["Москва", "Москва", "Казань", "Санкт-Петербург"],
        "customer_id": [10, 11, 10, 12],
        "status": ["оплачен", "оплачен", "оплачен", "отменен"],
        "revenue": [1500, 500, 700, 900],
    })
    targets = pd.DataFrame({
        "city": ["Москва", "Санкт-Петербург", "Казань"],
        "manager": ["Алина", "Борис", "Вера"],
        "target": [1800, 1000, 800],
    })
    report = city_report(orders, targets)
    assert report["city"].tolist() == ["Москва", "Казань"]
    moscow = report.loc[report["city"] == "Москва"].iloc[0]
    assert (moscow["orders"], moscow["customers"], moscow["revenue"]) == (2, 2, 2000)
    assert moscow["manager"] == "Алина" and moscow["target_gap"] == 200
    print("задание: OK")
