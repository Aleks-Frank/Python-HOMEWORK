import pytest

from hw7.num_1 import downloads


def test_successful_download(monkeypatch):
    monkeypatch.setattr(downloads, "fetch", lambda url: 123)
    assert downloads.download_all(["ok"], max_workers=1) == {"ok": 123}


def test_download_error_is_returned_for_that_url(monkeypatch):
    def fake_fetch(url):
        raise ConnectionError(f"не удалось загрузить {url}")

    monkeypatch.setattr(downloads, "fetch", fake_fetch)
    assert downloads.download_all(["broken"], max_workers=1) == {
        "broken": "error: не удалось загрузить broken"
    }


def test_every_url_is_present(monkeypatch):
    urls = ["one", "two", "three"]
    monkeypatch.setattr(downloads, "fetch", lambda url: len(url) * 100)
    result = downloads.download_all(urls, max_workers=2)
    assert set(result) == set(urls)
    assert result == {"one": 300, "two": 300, "three": 500}
