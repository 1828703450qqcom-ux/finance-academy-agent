import asyncio
import io
import os
import sys
import pytest
from fastapi import HTTPException, UploadFile

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from cache import TTLCache
from routers.file_analysis import _resolve_upload_path, upload_file


def test_ttl_cache_instances_are_isolated():
    c1 = TTLCache(ttl_seconds=60, max_size=2)
    c2 = TTLCache(ttl_seconds=60, max_size=2)
    c1.set("k", "v1")
    c2.set("k", "v2")
    assert c1.get("k") == "v1"
    assert c2.get("k") == "v2"
    c1.clear()
    assert c1.get("k") is None
    assert c2.get("k") == "v2"


def test_ttl_cache_updating_existing_key_does_not_evict_other_key():
    cache = TTLCache(ttl_seconds=60, max_size=2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("b", 3)
    assert cache.get("a") == 1
    assert cache.get("b") == 3


def test_resolve_upload_path_rejects_traversal():
    for bad in ("", ".", "..", "../secret.txt", "..\\secret.txt", "sub/file.csv"):
        with pytest.raises(HTTPException) as exc:
            _resolve_upload_path(bad)
        assert exc.value.status_code == 400


def test_upload_file_rejects_unsafe_session_id():
    upload = UploadFile(filename="data.csv", file=io.BytesIO(b"a,b\n1,2\n"))
    with pytest.raises(HTTPException) as exc:
        asyncio.run(upload_file(session_id="../../etc", file=upload))
    assert exc.value.status_code == 400
