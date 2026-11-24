from flask import Flask, render_template, request, redirect, url_for, abort

from langrep.models import create_tables, create_deck, remove_deck, get_all_decks, count_cards

app = Flask(__name__)
create_tables()


def find_deck(deck_id):
    "Returns the deck with this deck_id, or shows a 'not found' page if it doesn't exist"
    for deck in get_all_decks():
        if deck.deck_id == deck_id:
            return deck
    abort(404)


@app.route("/")
def decks():
    "Decks page: every deck with its stats, and a form to make a new one"
    deck_stats = []
    for deck in get_all_decks():
        accuracy = deck.get_accuracy()
        deck_stats.append({
            "deck": deck,
            "card_count": count_cards(deck.deck_id),
            "due_count": len(deck.get_due_cards()),
            "accuracy": accuracy["overall"] if accuracy else None,
        })
    return render_template("decks.html", deck_stats=deck_stats)


@app.route("/decks/create", methods=["POST"])
def create_deck_page():
    try:
        create_deck(request.form.get("deck_name", ""))
    except ValueError:
        pass
    return redirect(url_for("decks"))


@app.route("/decks/<int:deck_id>/remove", methods=["POST"])
def remove_deck_page(deck_id):
    remove_deck(deck_id)
    return redirect(url_for("decks"))


@app.route("/decks/<int:deck_id>")
def due_today(deck_id):
    "Due today page: the cards to review today, with word type and theme filters"
    deck = find_deck(deck_id)
    all_due = deck.get_due_cards()
    word_type = request.args.get("word_type", "")
    theme = request.args.get("theme", "")

    cards = all_due
    if word_type:
        cards = deck.get_cards_by_word_type(word_type)
    if theme:
        cards = [card for card in cards if card.theme == theme]

    # The dropdowns only offer word types and themes that today's cards actually have
    word_types = sorted({card.word_type for card in all_due if card.word_type})
    themes = sorted({card.theme for card in all_due if card.theme})
    return render_template("due_today.html", deck=deck, cards=cards, word_types=word_types,
                           themes=themes, chosen_word_type=word_type, chosen_theme=theme)


@app.route("/decks/<int:deck_id>/cards/<int:card_id>/remove", methods=["POST"])
def remove_card_page(deck_id, card_id):
    "Removes a card once the learner confirms, then goes back to the Due today page"
    find_deck(deck_id).remove_card(card_id)
    return redirect(url_for("due_today", deck_id=deck_id))


@app.route("/decks/<int:deck_id>/cards/new")
def add_card_page(deck_id):
    deck = find_deck(deck_id)
    return f"Add card for {deck.deck_name}, coming soon"


@app.route("/decks/<int:deck_id>/cards/<int:card_id>/edit")
def edit_card_page(deck_id, card_id):
    return "Edit card, coming soon"


@app.route("/decks/<int:deck_id>/review")
def review(deck_id):
    deck = find_deck(deck_id)
    return f"Review for {deck.deck_name}, coming soon"


@app.route("/decks/<int:deck_id>/analytics")
def analytics(deck_id):
    deck = find_deck(deck_id)
    return f"Analytics for {deck.deck_name}, coming soon"