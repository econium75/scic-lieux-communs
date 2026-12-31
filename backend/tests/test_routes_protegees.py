"""Toute l'API exige un compte (sauf /api/auth/login et /api/health) ; l'audit garde l'IP et le navigateur."""
import pytest
from fastapi.testclient import TestClient
from sqlmodel import Session, select

from app.main import app
from app.db import engine
from app.models import AuditLog


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _jeton(client, user, pwd):
    r = client.post("/api/auth/login", data={"username": user, "password": pwd})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _derniere_ligne(action):
    with Session(engine) as s:
        return s.exec(select(AuditLog).where(AuditLog.action == action).order_by(AuditLog.id.desc())).first()


def test_sans_compte_tout_est_refuse(client):
    assert client.get("/api/health").status_code == 200
    anonymes = [
        ("get", "/api/operations"), ("get", "/api/operations/1/scenarios"), ("get", "/api/scenarios/1"),
        ("post", "/api/calculs/bilan/1"), ("post", "/api/calculs/exploitation/1"),
        ("delete", "/api/scenarios/1"), ("put", "/api/scenarios/1/hypotheses"),
        ("get", "/api/exports/synthese/1.pdf"), ("get", "/api/referentiels"), ("get", "/api/audit"),
        ("get", "/api/simulations/operation/1"), ("get", "/api/agenda/export.ics"),
    ]
    for methode, url in anonymes:
        r = getattr(client, methode)(url)
        assert r.status_code == 401, f"{methode.upper()} {url} -> {r.status_code}"
    assert client.get("/api/operations", headers={"Authorization": "Bearer n-importe-quoi"}).status_code == 401


def test_lecture_suffit_pour_lire_et_calculer(client):
    hl = _jeton(client, "lecture", "lecture123")
    ops = client.get("/api/operations", headers=hl)
    assert ops.status_code == 200 and ops.json()
    sid = client.get(f"/api/operations/{ops.json()[0]['id']}/scenarios", headers=hl).json()[0]["id"]
    r = client.post(f"/api/calculs/bilan/{sid}", headers={**hl, "X-Forwarded-For": "203.0.113.9, 10.1.2.3"})
    assert r.status_code == 200, r.text
    ligne = _derniere_ligne("calcul_bilan")
    assert ligne.user == "lecture"
    assert ligne.payload["ip"] == "203.0.113.9"
    assert ligne.payload["chaine_ip"] == "203.0.113.9, 10.1.2.3"
    # les rôles restent contrôlés route par route
    assert client.delete(f"/api/scenarios/{sid}", headers=hl).status_code in (400, 403)


def test_lecture_ne_modifie_pas_les_scenarios_ni_ne_lit_le_journal(client):
    """Audit de sécurité du 2026-12-31 (C1, C2, E3) : écriture des scénarios réservée au rôle saisie,
    journal d'audit réservé à l'admin, plus de création libre de notifications."""
    hl = _jeton(client, "lecture", "lecture123")
    ops = client.get("/api/operations", headers=hl).json()
    sid = client.get(f"/api/operations/{ops[0]['id']}/scenarios", headers=hl).json()[0]["id"]
    assert client.put(f"/api/scenarios/{sid}/hypotheses", json={"x": 1}, headers=hl).status_code == 403
    assert client.patch(f"/api/scenarios/{sid}/hypotheses", json={"x": 1}, headers=hl).status_code == 403
    assert client.post(f"/api/scenarios/{sid}/duplicate", headers=hl).status_code == 403
    assert client.delete(f"/api/scenarios/{sid}", headers=hl).status_code == 403
    assert client.get("/api/audit", headers=hl).status_code == 403
    assert client.get("/api/audit/export.csv", headers=hl).status_code == 403
    assert client.post("/api/notifications", json={"destinataire": "admin", "titre": "x", "url_action": "javascript:1"},
                       headers=hl).status_code == 405
    # le rôle saisie, lui, écrit et la trace est journalisée
    hs = _jeton(client, "saisie", "saisie123")
    r = client.post(f"/api/scenarios/{sid}/duplicate", params={"nom": "Variante test"}, headers=hs)
    assert r.status_code == 200, r.text
    ligne = _derniere_ligne("scenario_duplicate")
    assert ligne.user == "saisie" and ligne.payload["source_id"] == sid
    assert client.delete(f"/api/scenarios/{r.json()['id']}", headers=hs).status_code == 200
    assert _derniere_ligne("scenario_delete").user == "saisie"
    ha = _jeton(client, "admin", "admin123")
    assert client.get("/api/audit", headers=ha).status_code == 200


def test_connexions_gardent_ip_et_navigateur(client):
    entetes = {"X-Forwarded-For": "198.51.100.7", "User-Agent": "NavigateurTest/1.0"}
    r = client.post("/api/auth/login", data={"username": "admin", "password": "faux"}, headers=entetes)
    assert r.status_code == 401
    echec = _derniere_ligne("login_failed")
    assert echec.user == "admin" and echec.payload["reason"] == "credentials"
    assert echec.payload["ip"] == "198.51.100.7" and echec.payload["navigateur"] == "NavigateurTest/1.0"
    assert "chaine_ip" not in echec.payload

    r = client.post("/api/auth/login", data={"username": "admin", "password": "admin123"}, headers=entetes)
    assert r.status_code == 200
    ok = _derniere_ligne("login_success")
    assert ok.user == "admin" and ok.payload["ip"] == "198.51.100.7" and ok.payload["navigateur"] == "NavigateurTest/1.0"

    # sans proxy : l'adresse du client direct
    client.post("/api/auth/login", data={"username": "personne", "password": "x"})
    assert _derniere_ligne("login_failed").payload["ip"] == "testclient"
