from collections import deque

"""Лениво читает корректные строки user,amount"""
def read_orders(path):
    with open(path, encoding="utf-8") as file:
        for line in file:
            line = line.strip()
            if not line:
                continue
            fields = line.split(",")
            if len(fields) != 2:
                continue
            try:
                amount = float(fields[1])
            except ValueError:
                continue
            yield fields[0], amount

"""Сумма заказов по каждому пользователю, в любом порядке строк"""
def totals_by_user(orders):
    totals = {}
    for order in orders:
        if len(order) != 2:
            continue
        user, amount = order
        try:
            amount = float(amount)
        except (TypeError, ValueError):
            continue
        totals[user] = totals.get(user, 0.0) + amount
    return totals

"""Есть ли хотя бы один заказ дороже threshold"""
def has_large_orders(orders, threshold=1000):
    for order in orders:
        try:
            if float(order[1]) > threshold:
                return True
        except (TypeError, ValueError, IndexError):
            continue
    return False

"""VIP-клиенты с заданным лимитом, чьи суммы превысили этот лимит.

    Если для пользователя лимит не передан, он не считается нарушителем:
    неизвестное ограничение нельзя трактовать как нулевой лимит"""
def vip_over_limit(totals, vip_users, vip_limits):
    if len(vip_users) != len(vip_limits):
        raise ValueError("для каждой переданной пары VIP/лимит должны быть оба значения")
    return [user for user, limit in zip(vip_users, vip_limits)
            if user in totals and totals[user] > limit]

"""Последние n непустых строк, используя O(n) памяти"""
def last_orders(path, n=5):
    if n <= 0:
        return []
    with open(path, encoding="utf-8") as file:
        lines = deque((line.strip() for line in file if line.strip()), maxlen=n)
    return list(lines)

"""Строит отчет; каждый агрегат читает поток независимо и за один проход"""
def build_report(path, vip_users, vip_limits):
    count = sum(1 for _ in read_orders(path))
    totals = totals_by_user(read_orders(path))
    has_large = has_large_orders(read_orders(path))
    return {
        "orders": count,
        "totals": totals,
        "has_large": has_large,
        "vip_over_limit": vip_over_limit(
            totals, vip_users[:len(vip_limits)], vip_limits[:len(vip_users)]),
        "last": last_orders(path, 3),
    }
