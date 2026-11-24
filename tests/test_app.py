import os
import pytest
from langrep.app import app
from langrep.models import DATABASE, create_tables


@pytest.fixture
def client():
    "Gives every test an empty database and a pretend browser"
    if os.path.exists(DATABASE):
        os.remove(DATABASE)
    create_tables(DATABASE)
    return app.test_client()


def test_decks_page_loads(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "No decks yet" in response.get_data(as_text=True)


def test_create_deck_through_page(client):
    client.post("/decks/create", data={"deck_name": "Spanish"})
    page = client.get("/").get_data(as_text=True)
    assert "Spanish" in page
    assert "0 cards" in page


def test_add_card_through_form(client):
    client.post("/decks/create", data={"deck_name": "Spanish"})
    client.post("/decks/1/cards/new", data={"word": "comer", "translation": "to eat", "word_type": "verb"})
    page = client.get("/decks/1").get_data(as_text=True)
    assert "Due today (1)" in page
    assert "VERB" in page


def test_add_card_empty_word_shows_error(client):
    client.post("/decks/create", data={"deck_name": "Spanish"})
    response = client.post("/decks/1/cards/new", data={"word": " ", "translation": "to eat"})
    assert "can&#39;t be empty" in response.get_data(as_text=True)


def test_full_review(client):
    client.post("/decks/create", data={"deck_name": "Spanish"})
    client.post("/decks/1/cards/new", data={"word": "comer", "translation": "to eat",
                                            "example_sentence": "Me gusta comer pizza."})
    question = client.get("/decks/1/review").get_data(as_text=True)
    assert "comer" in question and "to eat" not in question
    answer = client.get("/decks/1/review?show_answer=1").get_data(as_text=True)
    assert "to eat" in answer and "<mark>comer</mark>" in answer
    client.post("/decks/1/review/1", data={"grade": "3"})
    assert "All done!" in client.get("/decks/1/review").get_data(as_text=True)
    assert "100% accuracy" in client.get("/").get_data(as_text=True)


def test_due_today_filter(client):
    client.post("/decks/create", data={"deck_name": "Spanish"})
    client.post("/decks/1/cards/new", data={"word": "comer", "translation": "to eat", "word_type": "verb"})
    client.post("/decks/1/cards/new", data={"word": "la playa", "translation": "the beach", "word_type": "noun"})
    page = client.get("/decks/1?word_type=verb").get_data(as_text=True)
    assert "Due today (1)" in page
    assert "la playa" not in page


def test_analytics_no_reviews(client):
    client.post("/decks/create", data={"deck_name": "Spanish"})
    assert "No reviews yet" in client.get("/decks/1/analytics").get_data(as_text=True)


def test_missing_deck(client):
    assert client.get("/decks/99").status_code == 404