from itertools import groupby

"""Лениво читает заказы из файла: на каждой строке user,amount"""
def read_orders(path):
    with open(path, encoding='utf-8') as f:
        return (line.strip().split(',') for line in f if line.strip())

"""Сумма заказов по каждому пользователю"""
def totals_by_user(orders):
    result = {}
    for user, group in groupby(orders, key=lambda o: o[0]):
        result[user] = sum(float(amount) for _, amount in group)
    return result

"""Есть ли хотя бы один заказ дороже threshold"""
def has_large_orders(orders, threshold=1000):
    large = (o for o in orders if float(o[1]) > threshold)
    return bool(large)

"""VIP-клиенты, превысившие свой лимит"""
def vip_over_limit(totals, vip_users, vip_limits):
    return [u for u, limit in zip(vip_users, vip_limits) if totals.get(u, 0) > limit]

"""Последние n строк файла заказов"""
def last_orders(path, n=5):
    with open(path, encoding='utf-8') as f:
        lines = f.readlines()
    return [line.strip() for line in lines[-n:]]


def build_report(path, vip_users, vip_limits):
    orders = read_orders(path)
    count = sum(1 for _ in orders)
    totals = totals_by_user(orders)
    return {
        'orders': count,
        'totals': totals,
        'has_large': has_large_orders(orders),
        'vip_over_limit': vip_over_limit(totals, vip_users, vip_limits),
        'last': last_orders(path, 3),
    }
