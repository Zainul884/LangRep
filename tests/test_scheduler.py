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