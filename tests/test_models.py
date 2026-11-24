from datetime import date
import pytest
from langrep.models import create_tables, create_deck, remove_deck, get_all_decks, count_cards, get_card, Deck

TODAY = date(2026, 11, 24)


@pytest.fixture
def db_path(tmp_path):
    "Makes a fresh, empty test database for each test so the real one is never touched"
    path = str(tmp_path / "test.db")
    create_tables(path)
    return path


def make_deck(db_path, name="Spanish"):
    "Quickly makes a deck to test with"
    return Deck(create_deck(name, db_path), name, db_path)


def test_create_deck(db_path):
    deck_id = create_deck("Spanish", db_path)
    decks = get_all_decks(db_path)
    assert len(decks) == 1
    assert decks[0].deck_id == deck_id
    assert decks[0].deck_name == "Spanish"


def test_empty_deck_name(db_path):
    with pytest.raises(ValueError):
        create_deck("   ", db_path)


def test_remove_deck_removes_cards(db_path):
    deck = make_deck(db_path)
    deck.add_card("comer", "to eat")
    remove_deck(deck.deck_id, db_path)
    assert get_all_decks(db_path) == []
    assert count_cards(deck.deck_id, db_path) == 0


def test_add_card(db_path):
    deck = make_deck(db_path)
    card_id = deck.add_card("comer", "to eat", "verb", "Me gusta comer pizza.", "food", today=TODAY)
    card = get_card(card_id, db_path)
    assert card.word == "comer"
    assert card.word_type == "verb"
    assert card.theme == "food"
    assert card.due_date == "2026-11-24"
    assert card.current_gap == 0


def test_if_duplicate_card_blocked(db_path):
    deck = make_deck(db_path)
    deck.add_card("comer", "to eat")
    with pytest.raises(ValueError):
        deck.add_card("Comer", "To Eat")


def test_same_word_different_meaning(db_path):
    deck = make_deck(db_path)
    deck.add_card("banco", "bank")
    deck.add_card("banco", "bench")
    assert count_cards(deck.deck_id, db_path) == 2