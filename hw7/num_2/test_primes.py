import unittest

from hw7.num_2.prime_counter import (
    count_primes,
    count_primes_processes,
    count_primes_threads,
)


class PrimeCountingTests(unittest.TestCase):
    def test_known_counts(self):
        self.assertEqual(count_primes(0, 100), 25)
        self.assertEqual(count_primes(0, 1_000_000), 78_498)

    def test_all_approaches_agree_on_small_range(self):
        expected = count_primes(0, 10_000)
        self.assertEqual(count_primes_threads(10_000, max_workers=2, chunks=4), expected)
        self.assertEqual(count_primes_processes(10_000, max_workers=2, chunks=4), expected)


if __name__ == "__main__":
    unittest.main()
