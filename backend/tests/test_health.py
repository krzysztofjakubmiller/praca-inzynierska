def test_health_checks_database(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.headers["X-Robots-Tag"] == "noindex"
    assert response.json() == {"status": "ok"}


def test_robots_disallows_the_whole_api(client):
    del client.headers["Authorization"]
    response = client.get("/robots.txt")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.text.splitlines() == ["User-agent: *", "Disallow: /"]
    assert response.headers["X-Robots-Tag"] == "noindex"


def test_api_errors_are_not_indexed(client):
    response = client.get("/api/missing")

    assert response.status_code == 404
    assert response.headers["X-Robots-Tag"] == "noindex"
