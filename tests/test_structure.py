"""Le squelette de l'application démarre et affiche l'avertissement du sujet."""


def test_page_accueil_repond(client):
    reponse = client.get("/")
    assert reponse.status_code == 200
    assert "WHO-5" in reponse.get_data(as_text=True)


def test_avertissement_educatif_present(client):
    """Le sujet impose de rappeler que l'application n'établit aucun diagnostic."""
    html = client.get("/").get_data(as_text=True)
    assert "aucun diagnostic" in html
    assert "fins éducatives" in html
