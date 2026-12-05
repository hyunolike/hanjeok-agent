from datetime import datetime
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from guide.api import create_app
from guide.region_brief import RegionBriefRequest, summarize


def body():
    return {
        "runDate": datetime.now(ZoneInfo("Asia/Seoul")).date().isoformat(),
        "regionCode": "11",
        "snapshotHash": "a" * 64,
        "evidence": [
            {"id": "peak:one", "kind": "peak", "text": "확인한 고점", "date": "2026-12-06"}
        ],
    }


class Model:
    settings = {"name": "test"}

    def __init__(self, ids):
        self.ids, self.calls = ids, 0

    def decide_region(self, *args, **kwargs):
        assert "확인한 고점" not in args[1]
        assert "peak:one" not in args[1]
        self.calls += 1
        return {"selectedIds": self.ids}


def test_selection_rejects_fabricated_or_repeated_ids():
    request = RegionBriefRequest.model_validate(body())
    for ids in [["unknown"], [], ["e0", "e0"]]:
        with pytest.raises(ValueError):
            summarize(Model(ids), request)
    model = Model(["e0"])
    assert summarize(model, request)["model"] == "test"
    assert model.calls == 1


def test_internal_route_requires_secret_and_validates_before_model(monkeypatch):
    monkeypatch.setenv("GUIDE_INTERNAL_SECRET", "local-test-only")
    model = Model(["e0"])
    client = TestClient(create_app(SimpleNamespace(model=model), origins=[]))
    assert client.post("/internal/region-brief", json=body()).status_code == 401
    headers = {"authorization": "Bearer local-test-only"}
    wrong = {**body(), "runDate": "2000-01-01"}
    assert client.post("/internal/region-brief", json=wrong, headers=headers).status_code == 400
    assert model.calls == 0
    assert client.post("/internal/region-brief", json=body(), headers=headers).status_code == 200
    assert model.calls == 1
    assert (
        client.post("/internal/region-brief", content=b"x" * 32769, headers=headers).status_code
        == 413
    )
