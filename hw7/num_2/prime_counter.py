"""Подсчет простых чисел последовательно, потоками и процессами"""

import math
import os
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def _base_primes(limit):
    if limit < 2:
        return []
    flags = bytearray(b"\x01") * (limit + 1)
    flags[0:2] = b"\x00\x00"
    for prime in range(2, math.isqrt(limit) + 1):
        if flags[prime]:
            start = prime * prime
            flags[start:limit + 1:prime] = b"\x00" * (((limit - start) // prime) + 1)
    return [number for number in range(2, limit + 1) if flags[number]]


def count_primes(start, end):
    """Считает простые числа на полуинтервале [start, end)"""
    if end <= start or end <= 2:
        return 0
    start = max(start, 0)
    size = end - start
    candidates = bytearray(b"\x01") * size
    if start == 0:
        candidates[0:min(2, size)] = b"\x00" * min(2, size)
    elif start == 1:
        candidates[0] = 0

    for prime in _base_primes(math.isqrt(end - 1)):
        first = max(prime * prime, ((start + prime - 1) // prime) * prime)
        if first < end:
            offset = first - start
            candidates[offset::prime] = b"\x00" * (((size - 1 - offset) // prime) + 1)
    return sum(candidates)


def split_range(start, end, chunks):
    """Делит [start, end) на не более чем chunks непустых отрезков"""
    if chunks <= 0:
        raise ValueError("chunks должен быть положительным")
    length = max(0, end - start)
    if not length:
        return []
    count = min(chunks, length)
    quotient, remainder = divmod(length, count)
    result = []
    cursor = start
    for index in range(count):
        width = quotient + (index < remainder)
        result.append((cursor, cursor + width))
        cursor += width
    return result


def _parallel_count(end, max_workers, chunks, executor_type):
    ranges = split_range(0, end, chunks)
    with executor_type(max_workers=max_workers) as executor:
        return sum(executor.map(_count_range, ranges))


def _count_range(bounds):
    return count_primes(*bounds)


def count_primes_threads(end, max_workers, chunks=None):
    """Считает простые в [0, end) через ThreadPoolExecutor"""
    return _parallel_count(end, max_workers, chunks or max_workers * 4, ThreadPoolExecutor)


def count_primes_processes(end, max_workers, chunks=None):
    """Считает простые в [0, end) через ProcessPoolExecutor"""
    return _parallel_count(end, max_workers, chunks or max_workers * 4, ProcessPoolExecutor)


def benchmark(n=5_000_000):
    """Печатает замеры последовательного, потокового и процессного запусков"""
    cpu_count = os.cpu_count() or 1
    timings = []

    started = time.perf_counter()
    answer = count_primes(0, n)
    timings.append(("sequential", 1, None, time.perf_counter() - started, answer))

    for workers in sorted({2, 4, cpu_count}):
        started = time.perf_counter()
        answer = count_primes_threads(n, workers, chunks=100)
        timings.append(("threads", workers, 100, time.perf_counter() - started, answer))

    for workers in sorted({2, 4, cpu_count}):
        started = time.perf_counter()
        answer = count_primes_processes(n, workers, chunks=100)
        timings.append(("processes", workers, 100, time.perf_counter() - started, answer))

    for chunks in (4, 100, 10_000):
        started = time.perf_counter()
        answer = count_primes_processes(n, min(4, cpu_count), chunks=chunks)
        timings.append(("processes/chunks", min(4, cpu_count), chunks,
                        time.perf_counter() - started, answer))

    for method, workers, chunks, elapsed, answer in timings:
        print(f"{method:16} workers={workers:>3} chunks={str(chunks):>5} "
              f"time={elapsed:.3f}s count={answer}")
    return timings


if __name__ == "__main__":
    benchmark()
