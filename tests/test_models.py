from datetime import date
import pytest
from langrep.models import create_tables, create_deck, remove_deck, get_all_decks, count_cards, get_card, save_review, Deck
from langrep.scheduler import AGAIN, GOOD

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

def test_due_cards_include_overdue(db_path):
    deck = make_deck(db_path)
    deck.add_card("comer", "to eat", today=date(2026, 11, 17))
    deck.add_card("la playa", "the beach", today=date(2026, 12, 1))
    due_words = [card.word for card in deck.get_due_cards(TODAY)]
    assert due_words == ["comer"]


def test_filter_by_word_type(db_path):
    deck = make_deck(db_path)
    deck.add_card("comer", "to eat", "verb", today=TODAY)
    deck.add_card("la playa", "the beach", "noun", today=TODAY)
    verbs = [card.word for card in deck.get_cards_by_word_type("verb", TODAY)]
    assert verbs == ["comer"]


def test_filter_by_theme(db_path):
    deck = make_deck(db_path)
    deck.add_card("comer", "to eat", theme="food", today=TODAY)
    deck.add_card("la playa", "the beach", theme="travel", today=TODAY)
    food = [card.word for card in deck.get_cards_by_theme("food", TODAY)]
    assert food == ["comer"]


def test_save_review_moves_card(db_path):
    deck = make_deck(db_path)
    card_id = deck.add_card("comer", "to eat", today=TODAY)
    save_review(get_card(card_id, db_path), GOOD, TODAY)
    card = get_card(card_id, db_path)
    assert card.due_date == "2026-11-25"
    assert card.current_gap == 1
    assert deck.get_due_cards(TODAY) == []


def test_edit_keeps_due_date(db_path):
    deck = make_deck(db_path)
    card_id = deck.add_card("comr", "to eat", today=TODAY)
    save_review(get_card(card_id, db_path), GOOD, TODAY)
    get_card(card_id, db_path).edit("comer", "to eat")
    card = get_card(card_id, db_path)
    assert card.word == "comer"
    assert card.due_date == "2026-11-25"


def test_accuracy(db_path):
    deck = make_deck(db_path)
    for word in ["comer", "la playa", "trabajar"]:
        deck.add_card(word, "x", today=TODAY)
    cards = deck.get_due_cards(TODAY)
    save_review(cards[0], GOOD, TODAY)
    save_review(cards[1], GOOD, TODAY)
    save_review(cards[2], AGAIN, TODAY)
    assert deck.get_accuracy()["overall"] == 67


def test_no_reviews_no_accuracy(db_path):
    deck = make_deck(db_path)
    deck.add_card("comer", "to eat")
    assert deck.get_accuracy() is None


def test_weakest_word_types(db_path):
    deck = make_deck(db_path)
    deck.add_card("comer", "to eat", "verb", today=TODAY)
    deck.add_card("la playa", "the beach", "noun", today=TODAY)
    for card in deck.get_due_cards(TODAY):
        save_review(card, AGAIN if card.word_type == "verb" else GOOD, TODAY)
    assert deck.get_weakest_word_types() == [("verb", 100), ("noun", 0)]