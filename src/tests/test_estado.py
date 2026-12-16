def test_raiz(client):
    assert client.get("/").json() == {"message": "task-api funcionando"}


def test_health(client):
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}


def test_ruta_inexistente_es_problema_rfc9457(client):
    r = client.get("/api/no-existe")
    assert r.status_code == 404
    assert r.headers["content-type"].startswith("application/problem+json")
    cuerpo = r.json()
    assert cuerpo["type"] == "about:blank"
    assert cuerpo["title"] == "Not Found"
    assert cuerpo["instance"] == "/api/no-existe"


def test_cors_permite_flutter_web_en_localhost(client):
    r = client.options("/api/tareas", headers={
        "Origin": "http://localhost:53124", "Access-Control-Request-Method": "GET",
    })
    assert r.headers["access-control-allow-origin"] == "http://localhost:53124"


def test_cors_rechaza_otros_origenes(client):
    r = client.options("/api/tareas", headers={
        "Origin": "https://sitio-malicioso.com", "Access-Control-Request-Method": "GET",
    })
    assert "access-control-allow-origin" not in r.headers
