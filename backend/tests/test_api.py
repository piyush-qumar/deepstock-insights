import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # runs lifespan -> loads artifacts
        yield c


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["predictions"] > 1000


def test_list_sorted_and_filtered(client):
    body = client.get("/stocks", params={"signal": "bullish", "limit": 20}).json()
    probs = [i["probability"] for i in body["items"]]
    assert probs == sorted(probs, reverse=True)
    assert all(i["signal"] == "bullish" for i in body["items"])


def test_search(client):
    items = client.get("/stocks", params={"q": "lupin"}).json()["items"]
    assert any(i["symbol"] == "LUPIN" for i in items)


def test_detail_and_404(client):
    detail = client.get("/stocks/lupin").json()
    assert detail["symbol"] == "LUPIN"
    assert 0 <= detail["probability"] <= 1
    assert detail["history"]["years"]
    assert client.get("/stocks/NOPE").status_code == 404


def test_model_card(client):
    card = client.get("/model").json()
    assert card["backtest"]["mean_auc_by_year"]["gbm"] > 0.55
