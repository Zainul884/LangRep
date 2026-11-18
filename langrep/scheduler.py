from datetime import date, timedelta

STARTING_MULTIPLIER = 2.5
MINIMUM_MULTIPLIER = 1.3
MAX_GAP_DAYS = 180
HARD_MULTIPLIER = 1.2
EASY_BONUS = 1.3

AGAIN = 1
HARD = 2
GOOD = 3
EASY = 4

def schedule_next_review(card, grade, today=None):
    "Calculates a card's next due date, gap, and difficulty from the grade the learner has given"
    if today is None:
        today = date.today()

    gap = card["current_gap"]
    difficulty = card["card_difficulty"]
    # Harder cards get a smaller multiplier so they come back sooner
    multiplier = max(MINIMUM_MULTIPLIER, STARTING_MULTIPLIER - 0.1 * difficulty)

    if gap == 0:
        good_gap = 1
    elif gap == 1:
        good_gap = 6
    else:
        good_gap = gap * multiplier

    if grade == AGAIN:
        new_gap = 1
        difficulty += 2
    elif grade == HARD:
        new_gap = 1 if gap == 0 else gap * HARD_MULTIPLIER
        difficulty += 1
    elif grade == GOOD:
        new_gap = good_gap
    elif grade == EASY:
        new_gap = 4 if gap == 0 else good_gap * EASY_BONUS
        difficulty -= 1
    else:
        raise ValueError("grade must be 1 (Again), 2 (Hard), 3 (Good) or 4 (Easy)")

    new_gap = round(new_gap)
    # Any grade other than Again should always push the card further out than before
    if grade != AGAIN and gap > 0:
        new_gap = max(new_gap, gap + 1)
    new_gap = min(new_gap, MAX_GAP_DAYS)

    return {
        "due_date": (today + timedelta(days=new_gap)).isoformat(),
        "current_gap": new_gap,
        "card_difficulty": difficulty,
    }