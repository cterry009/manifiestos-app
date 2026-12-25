"""Pruebas de la API (PUT /api/manifiestos/{id}) sobre una base SQLite temporal.

Correr desde backend/:  python -m pytest tests
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import auth  # noqa: E402
import db  # noqa: E402


@pytest.fixture
def client(tmp_path, monkeypatch):
    # La base temporal debe quedar activa antes de importar main, que la inicializa al cargarse.
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    monkeypatch.setenv("COOKIE_SECURE", "false")  # TestClient usa http
    monkeypatch.delenv("ADMIN_USERNAME", raising=False)
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)

    import main

    db.init_db()  # main pudo haberse importado en un test anterior
    return TestClient(main.app)  # sin "with": no arranca el scheduler


@pytest.fixture
def sesion(client):
    db.create_user("prueba", auth.hash_password("clave-de-prueba"))
    r = client.post("/api/auth/login", json={"username": "prueba", "password": "clave-de-prueba"})
    assert r.status_code == 200
    return client


def _nuevo_manifiesto() -> int:
    return db.insert_manifiesto({"archivo_original": "prueba.pdf", "valor_total": 1000000.0})


def test_put_actualiza_valor_total(sesion):
    manifiesto_id = _nuevo_manifiesto()

    r = sesion.put(f"/api/manifiestos/{manifiesto_id}", json={"valor_total": 1500000})
    assert r.status_code == 200

    r = sesion.get("/api/manifiestos")
    assert r.status_code == 200
    [manifiesto] = r.json()
    assert manifiesto["id"] == manifiesto_id
    assert manifiesto["valor_total"] == 1500000
    assert manifiesto["archivo_original"] == "prueba.pdf"  # lo no enviado se conserva


def test_put_id_inexistente_404(sesion):
    r = sesion.put("/api/manifiestos/999999", json={"valor_total": 1500000})
    assert r.status_code == 404


def test_put_sin_sesion_401(client):
    manifiesto_id = _nuevo_manifiesto()

    r = client.put(f"/api/manifiestos/{manifiesto_id}", json={"valor_total": 1500000})
    assert r.status_code == 401
    assert db.get_manifiesto(manifiesto_id)["valor_total"] == 1000000.0
