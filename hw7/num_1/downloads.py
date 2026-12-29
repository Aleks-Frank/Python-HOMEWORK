"""Параллельная загрузка адресов с обработкой отдельных ошибок"""

import random
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def fetch(url):
    """Имитирует сетевую загрузку страницы"""
    time.sleep(random.uniform(0.1, 0.5))
    if random.random() < 0.1:
        raise ConnectionError(f"не удалось загрузить {url}")
    return len(url) * 100


def download_all(urls, max_workers):
    """Загружает все адреса и возвращает {url: результат или текст ошибки}"""
    results = {}
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_url = {executor.submit(fetch, url): url for url in urls}
        for future in as_completed(future_to_url):
            url = future_to_url[future]
            try:
                results[url] = future.result()
            except Exception as error:
                results[url] = f"error: {error}"
    return results


if __name__ == "__main__":
    addresses = [f"https://example.com/page/{number}" for number in range(50)]
    for workers in (1, 5, 20, 50):
        started = time.perf_counter()
        download_all(addresses, max_workers=workers)
        elapsed = time.perf_counter() - started
        print(f"max_workers={workers}: {elapsed:.2f} с")
