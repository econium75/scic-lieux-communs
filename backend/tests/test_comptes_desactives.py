"""Un compte désactivé perd tout accès, y compris avec un jeton délivré avant sa désactivation."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _connexion(client, user, pwd):
    return client.post("/api/auth/login", data={"username": user, "password": pwd})


def test_jeton_d_un_compte_desactive_refuse(client):
    ha = {"Authorization": f"Bearer {_connexion(client, 'admin', 'admin123').json()['access_token']}"}
    r = client.post("/api/users", headers=ha, json={"username": "compte_temporaire", "password": "provisoire-1", "role": "saisie"})
    assert r.status_code == 200, r.text
    uid = r.json()["id"]
    ht = {"Authorization": f"Bearer {_connexion(client, 'compte_temporaire', 'provisoire-1').json()['access_token']}"}
    # Endpoints protégés par get_current_user seul, puis par require_role
    routes = ["/api/auth/me", "/api/taches", "/api/notifications", "/api/projets", "/api/documents", "/api/accueil"]
    for route in routes:
        assert client.get(route, headers=ht).status_code == 200, route

    assert client.put(f"/api/users/{uid}", headers=ha, json={"actif": False}).status_code == 200
    for route in routes:
        assert client.get(route, headers=ht).status_code == 401, route
    assert _connexion(client, "compte_temporaire", "provisoire-1").status_code == 403
    assert "compte_temporaire" not in [u["username"] for u in client.get("/api/users/annuaire", headers=ha).json()]

    # Réactivé, le compte retrouve ses accès
    assert client.put(f"/api/users/{uid}", headers=ha, json={"actif": True}).status_code == 200
    assert client.get("/api/auth/me", headers=ht).status_code == 200
    assert _connexion(client, "compte_temporaire", "provisoire-1").status_code == 200
