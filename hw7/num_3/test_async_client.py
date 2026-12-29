import asyncio
import unittest
from unittest.mock import patch

from hw7.num_3 import async_client


class AsyncClientTests(unittest.TestCase):
    def test_concurrency_is_limited_to_five(self):
        active = 0
        maximum = 0

        async def fake_api(request_id):
            nonlocal active, maximum
            active += 1
            maximum = max(maximum, active)
            await asyncio.sleep(0.01)
            active -= 1
            return {"id": request_id}

        async def run_requests():
            semaphore = asyncio.Semaphore(5)
            return await asyncio.gather(*(
                async_client.fetch_with_retry(i, semaphore) for i in range(20)
            ))

        with patch.object(async_client, "fake_api", fake_api):
            results = asyncio.run(run_requests())
        self.assertEqual(len(results), 20)
        self.assertLessEqual(maximum, 5)

    def test_retries_until_third_attempt_succeeds(self):
        calls = 0

        async def flaky_api(request_id):
            nonlocal calls
            calls += 1
            if calls < 3:
                raise ConnectionError("temporary failure")
            return {"id": request_id, "ok": True}

        async def run_request():
            counter = {"retries": 0}
            result = await async_client.fetch_with_retry(
                7, asyncio.Semaphore(5), counter
            )
            return result, counter["retries"]

        with patch.object(async_client, "fake_api", flaky_api):
            result, retries = asyncio.run(run_request())
        self.assertEqual(result, {"id": 7, "ok": True})
        self.assertEqual(calls, 3)
        self.assertEqual(retries, 2)


if __name__ == "__main__":
    unittest.main()
