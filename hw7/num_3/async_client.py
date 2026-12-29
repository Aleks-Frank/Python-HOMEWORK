"""Асинхронный клиент с ограничением параллелизма, таймаутом и повторами"""

import asyncio
import random
import time


async def fake_api(request_id):
    delay = random.uniform(0.1, 2.0)
    await asyncio.sleep(delay)
    if random.random() < 0.1:
        raise ConnectionError(f"запрос {request_id}: сервер вернул 500")
    return {"id": request_id, "delay": round(delay, 2)}


async def fetch_with_retry(request_id, semaphore=None, retry_counter=None):
    """Выполняет запрос с таймаутом 1 с и максимум тремя повторами"""
    if semaphore is None:
        semaphore = asyncio.Semaphore(5)

    for attempt in range(4):
        try:
            async with semaphore:
                return await asyncio.wait_for(fake_api(request_id), timeout=1)
        except Exception:
            if attempt == 3:
                raise
            if retry_counter is not None:
                retry_counter["retries"] += 1
            await asyncio.sleep(0.1 * (2 ** attempt))


async def main():
    """Запускает 50 запросов и печатает итоговую статистику"""
    semaphore = asyncio.Semaphore(5)
    retry_counter = {"retries": 0}
    started = time.perf_counter()
    tasks = [fetch_with_retry(i, semaphore, retry_counter) for i in range(50)]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    elapsed = time.perf_counter() - started
    successful = sum(not isinstance(result, BaseException) for result in results)
    failed = len(results) - successful
    print(
        f"Успешно: {successful}; окончательно упало: {failed}; "
        f"повторов: {retry_counter['retries']}; время: {elapsed:.2f} с"
    )
    return {
        "successful": successful,
        "failed": failed,
        "retries": retry_counter["retries"],
        "elapsed": elapsed,
    }


if __name__ == "__main__":
    asyncio.run(main())
