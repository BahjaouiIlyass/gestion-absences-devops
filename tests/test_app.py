import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def connecter(client):
    return client.post("/api/login", json={"login": "admin", "mot_de_passe": "admin123"})


def test_accueil_redirige_vers_login(client):
    r = client.get("/")
    assert r.status_code == 302
    assert r.headers["Location"].endswith("/login")


def test_page_login_accessible(client):
    assert client.get("/login").status_code == 200


def test_api_protegee_sans_connexion(client):
    assert client.get("/api/departements").status_code == 401


def test_login_champs_obligatoires(client):
    r = client.post("/api/login", json={})
    assert r.status_code == 400
    assert "login" in r.get_json()["erreurs"]


def test_login_mauvais_mot_de_passe(client):
    r = client.post("/api/login", json={"login": "admin", "mot_de_passe": "faux"})
    assert r.status_code == 401


def test_login_admin_ok(client):
    r = connecter(client)
    assert r.status_code == 200
    assert r.get_json()["login"] == "admin"


def test_liste_departements_apres_connexion(client):
    connecter(client)
    r = client.get("/api/departements")
    assert r.status_code == 200
    assert isinstance(r.get_json(), list)


def test_creation_departement_invalide(client):
    connecter(client)
    r = client.post("/api/departements", json={"nom": "", "specialite": ""})
    assert r.status_code == 400
    assert "nom" in r.get_json()["erreurs"]


def test_metrics_disponibles(client):
    r = client.get("/metrics")
    assert r.status_code == 200
    assert b"flask_exporter_info" in r.data
