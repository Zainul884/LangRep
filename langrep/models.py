import os
import sqlite3
from datetime import date

from langrep.scheduler import schedule_next_review

# Lets the tests use their own database instead of the real one
DATABASE = os.environ.get("LANGREP_DB", os.path.join(os.path.dirname(__file__), "langrep.db"))

def get_connection(db_path=DATABASE):
    "Opens connection with LangRep database"
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    # SQLite doesn't check the links between the tables unless this is turned on
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_tables(db_path=DATABASE):
    "Creates the decks, cards, and reviews tables if they don't exist yet"
    connection = get_connection(db_path)
    connection.executescript("""
        CREATE TABLE IF NOT EXISTS decks (
            deck_id     INTEGER PRIMARY KEY AUTOINCREMENT,
            deck_name   TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS cards (
            card_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            deck_id           INTEGER NOT NULL REFERENCES decks(deck_id) ON DELETE CASCADE,
            word              TEXT NOT NULL,
            translation       TEXT NOT NULL,
            word_type         TEXT,
            example_sentence  TEXT,
            theme             TEXT,
            due_date          TEXT NOT NULL,
            current_gap       INTEGER NOT NULL DEFAULT 0,
            card_difficulty   INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS reviews (
            review_id           INTEGER PRIMARY KEY AUTOINCREMENT,
            card_id             INTEGER NOT NULL REFERENCES cards(card_id) ON DELETE CASCADE,
            when_card_reviewed  TEXT NOT NULL,
            grade_given         INTEGER NOT NULL CHECK (grade_given BETWEEN 1 AND 4)
        );
    """)
    connection.commit()
    connection.close()

def create_deck(deck_name, db_path=DATABASE):
    "Creates a new deck and returns its deck_id"
    # The deck name is required so an empty name is not allowed
    if not deck_name or not deck_name.strip():
        raise ValueError("deck name can't be empty")
    connection = get_connection(db_path)
    cursor = connection.execute("INSERT INTO decks (deck_name) VALUES (?)", (deck_name.strip(),))
    connection.commit()
    deck_id = cursor.lastrowid
    connection.close()
    return deck_id


def remove_deck(deck_id, db_path=DATABASE):
    "Deletes a deck, along with all of its cards and reviews"
    connection = get_connection(db_path)
    connection.execute("DELETE FROM decks WHERE deck_id = ?", (deck_id,))
    connection.commit()
    connection.close()

class Card:
    "One vocabulary card"

    def __init__(self, card_id, deck_id, word, translation, word_type, example_sentence, theme,
                 due_date, current_gap, card_difficulty, db_path=DATABASE):
        self.card_id = card_id
        self.deck_id = deck_id
        self.word = word
        self.translation = translation
        self.word_type = word_type
        self.example_sentence = example_sentence
        self.theme = theme
        self.due_date = due_date
        self.current_gap = current_gap
        self.card_difficulty = card_difficulty
        self.db_path = db_path

    def edit(self, word, translation, word_type=None, example_sentence=None, theme=None):
        "Changes the details of this card without changing when it is due"
        if not word or not word.strip() or not translation or not translation.strip():
            raise ValueError("word and translation can't be empty")
        self.word = word.strip()
        self.translation = translation.strip()
        self.word_type = word_type or None
        self.example_sentence = example_sentence or None
        self.theme = theme or None
        connection = get_connection(self.db_path)
        connection.execute(
            """UPDATE cards SET word = ?, translation = ?, word_type = ?, example_sentence = ?, theme = ?
               WHERE card_id = ?""",
            (self.word, self.translation, self.word_type, self.example_sentence, self.theme, self.card_id),
        )
        connection.commit()
        connection.close()

class Deck:
    "Deck of cards for one language"
    def __init__(self, deck_id, deck_name, db_path=DATABASE):
        self.deck_id = deck_id
        self.deck_name = deck_name
        self.db_path = db_path

    def add_card(self, word, translation, word_type=None, example_sentence=None, theme=None, today=None):
        "Adds a new card to this deck and returns its card_id"
        # Word and translation are required, but the other details are optional
        if not word or not word.strip() or not translation or not translation.strip():
            raise ValueError("word and translation can't be empty")
        if today is None:
            today = date.today()
        connection = get_connection(self.db_path)
        # The same word can have different meanings, so only a matching word and translation is counted as a duplicate
        duplicate = connection.execute(
            "SELECT 1 FROM cards WHERE deck_id = ? AND LOWER(word) = LOWER(?) AND LOWER(translation) = LOWER(?)",
            (self.deck_id, word.strip(), translation.strip()),
        ).fetchone()
        if duplicate:
            connection.close()
            raise ValueError(f"{word.strip()} is already in this deck")
        cursor = connection.execute(
            """INSERT INTO cards (deck_id, word, translation, word_type, example_sentence, theme, due_date)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (self.deck_id, word.strip(), translation.strip(),
             word_type or None, example_sentence or None, theme or None, today.isoformat()),
        )
        connection.commit()
        card_id = cursor.lastrowid
        connection.close()
        return card_id
        connection.commit()
        card_id = cursor.lastrowid
        connection.close()
        return card_id
    
    def remove_card(self, card_id):
        "Deletes a card from this deck, along with its reviews"
        connection = get_connection(self.db_path)
        # Checking the deck_id too means a card can only be removed from the deck it belongs to
        connection.execute("DELETE FROM cards WHERE card_id = ? AND deck_id = ?", (card_id, self.deck_id))
        connection.commit()
        connection.close()

    def get_due_cards(self, today=None):
        "Returns every card in this deck that is due today, including overdue ones"
        if today is None:
            today = date.today()
        connection = get_connection(self.db_path)
        rows = connection.execute(
            "SELECT * FROM cards WHERE deck_id = ? AND due_date <= ? ORDER BY due_date",
            (self.deck_id, today.isoformat()),
        ).fetchall()
        connection.close()
        return [Card(**dict(row), db_path=self.db_path) for row in rows]

    def get_cards_by_word_type(self, word_type, today=None):
        "Returns the due cards in this deck that have the chosen word type"
        return [card for card in self.get_due_cards(today) if card.word_type == word_type]

    def get_cards_by_theme(self, theme, today=None):
        "Returns the due cards in this deck that have the chosen theme"
        return [card for card in self.get_due_cards(today) if card.theme == theme]

    def get_accuracy(self):
        "Returns the overall accuracy and the accuracy for each day, or None if there are no reviews yet"
        connection = get_connection(self.db_path)
        # A review counts as correct for any grade except Again
        rows = connection.execute(
            """SELECT reviews.when_card_reviewed AS day,
                      COUNT(*) AS total,
                      SUM(CASE WHEN reviews.grade_given > 1 THEN 1 ELSE 0 END) AS correct
               FROM reviews JOIN cards ON reviews.card_id = cards.card_id
               WHERE cards.deck_id = ?
               GROUP BY reviews.when_card_reviewed
               ORDER BY reviews.when_card_reviewed""",
            (self.deck_id,),
        ).fetchall()
        connection.close()
        if not rows:
            return None
        total = sum(row["total"] for row in rows)
        correct = sum(row["correct"] for row in rows)
        return {
            "overall": round(100 * correct / total),
            "by_day": [(row["day"], round(100 * row["correct"] / row["total"])) for row in rows],
        }

    def get_weakest_word_types(self):
        "Returns each word type with the percentage of reviews that were Again, weakest first"
        connection = get_connection(self.db_path)
        rows = connection.execute(
            """SELECT cards.word_type AS word_type,
                      COUNT(*) AS total,
                      SUM(CASE WHEN reviews.grade_given = 1 THEN 1 ELSE 0 END) AS wrong
               FROM reviews JOIN cards ON reviews.card_id = cards.card_id
               WHERE cards.deck_id = ? AND cards.word_type IS NOT NULL
               GROUP BY cards.word_type""",
            (self.deck_id,),
        ).fetchall()
        connection.close()
        results = [(row["word_type"], round(100 * row["wrong"] / row["total"])) for row in rows]
        return sorted(results, key=lambda pair: pair[1], reverse=True)
    

def get_all_decks(db_path=DATABASE):
    "Returns every deck, sorted by the name"
    connection = get_connection(db_path)
    rows = connection.execute("SELECT * FROM decks ORDER BY deck_name").fetchall()
    connection.close()
    return [Deck(row["deck_id"], row["deck_name"], db_path) for row in rows]


def save_review(card, grade, today=None):
    "Will saves the learner's grade for a card and moves the card to its next due date"
    if today is None:
        today = date.today()
    result = schedule_next_review(
        {"current_gap": card.current_gap, "card_difficulty": card.card_difficulty}, grade, today
    )
    connection = get_connection(card.db_path)
    connection.execute(
        "INSERT INTO reviews (card_id, when_card_reviewed, grade_given) VALUES (?, ?, ?)",
        (card.card_id, today.isoformat(), grade),
    )
    connection.execute(
        "UPDATE cards SET due_date = ?, current_gap = ?, card_difficulty = ? WHERE card_id = ?",
        (result["due_date"], result["current_gap"], result["card_difficulty"], card.card_id),
    )
    # The review and the card update are saved together so one can't happen without the other
    connection.commit()
    connection.close()

    card.due_date = result["due_date"]
    card.current_gap = result["current_gap"]
    card.card_difficulty = result["card_difficulty"]
    return result

def count_cards(deck_id, db_path=DATABASE):
    "Returns how many cards a deck has"
    connection = get_connection(db_path)
    count = connection.execute("SELECT COUNT(*) FROM cards WHERE deck_id = ?", (deck_id,)).fetchone()[0]
    connection.close()
    return count

def get_card(card_id, db_path=DATABASE):
    "Returns the card with this card_id, or None if it doesn't exist"
    connection = get_connection(db_path)
    row = connection.execute("SELECT * FROM cards WHERE card_id = ?", (card_id,)).fetchone()
    connection.close()
    if row is None:
        return None
    return Card(**dict(row), db_path=db_path)