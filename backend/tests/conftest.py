import os
import tempfile

# Base SQLite jetable pour les tests d'API (doit être défini avant l'import de app.config)
_tmp = tempfile.mkdtemp(prefix="scic_test_")
os.environ.setdefault("SCIC_DATABASE_URL", f"sqlite:///{_tmp}/test.db")
os.environ.setdefault("SCIC_DATA_DIR", _tmp)


ANONYME = {"Authorization": ""}  # neutralise le jeton par défaut du client de test


def client_connecte(app):
    """TestClient dont les requêtes sans en-tête explicite partent avec le compte « lecture ».

    Toute l'API exige un compte ; les tests gardent ainsi leur forme d'origine.
    Un en-tête Authorization passé à l'appel l'emporte (autre rôle, ou ANONYME).
    """
    from fastapi.testclient import TestClient
    c = TestClient(app)
    c.__enter__()
    r = c.post("/api/auth/login", data={"username": "lecture", "password": "lecture123"})
    assert r.status_code == 200, r.text
    c.headers["Authorization"] = f"Bearer {r.json()['access_token']}"
    return c
