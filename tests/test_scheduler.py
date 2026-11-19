from datetime import date
import pytest
from langrep.scheduler import schedule_next_review, AGAIN, HARD, GOOD, EASY, MAX_GAP_DAYS

TODAY = date(2026, 11, 18)


def new_card():
    "A card that has never been reviewed"
    return {"current_gap": 0, "card_difficulty": 0}


def test_new_card_good():
    result = schedule_next_review(new_card(), GOOD, TODAY)
    assert result["current_gap"] == 1
    assert result["due_date"] == "2026-11-19"


def test_new_card_easy():
    result = schedule_next_review(new_card(), EASY, TODAY)
    assert result["current_gap"] == 4
    assert result["card_difficulty"] == -1

def test_repeated_failures():
    card = new_card()
    difficulties = []
    for _ in range(3):
        card = schedule_next_review(card, AGAIN, TODAY)
        assert card["current_gap"] == 1
        difficulties.append(card["card_difficulty"])
    assert difficulties == [2, 4, 6]

def test_long_overdue_card():
    # This card was due on Oct 1 but is only being reviewed on Nov 18
    card = {"current_gap": 15, "card_difficulty": 0, "due_date": "2026-10-01"}
    result = schedule_next_review(card, GOOD, TODAY)
    assert result["current_gap"] == 38
    assert result["due_date"] == "2026-12-26"

def test_interval_ceiling():
    card = new_card()
    for _ in range(20):
        card = schedule_next_review(card, GOOD, TODAY)
        assert card["current_gap"] <= MAX_GAP_DAYS
    assert card["current_gap"] == MAX_GAP_DAYS

def test_wrong_grade():
    with pytest.raises(ValueError):
        schedule_next_review(new_card(), 5, TODAY)