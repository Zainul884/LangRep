from flask import Flask, render_template, request, redirect, url_for, abort

from langrep.models import create_tables, create_deck, remove_deck, get_all_decks, count_cards, get_card

app = Flask(__name__)
create_tables()

WORD_TYPES = ["noun", "verb", "adjective", "adverb", "phrase", "other"]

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


@app.route("/decks/<int:deck_id>/cards/new", methods=["GET", "POST"])
def add_card_page(deck_id):
    "Add card form: shows an empty form, then saves the new card"
    deck = find_deck(deck_id)
    error = None
    if request.method == "POST":
        try:
            deck.add_card(request.form.get("word", ""), request.form.get("translation", ""),
                          request.form.get("word_type"), request.form.get("example_sentence"),
                          request.form.get("theme"))
            return redirect(url_for("due_today", deck_id=deck_id))
        except ValueError as problem:
            error = str(problem)
    return render_template("card_form.html", deck=deck, card=None, form=request.form,
                           error=error, word_types=WORD_TYPES)


@app.route("/decks/<int:deck_id>/cards/<int:card_id>/edit", methods=["GET", "POST"])
def edit_card_page(deck_id, card_id):
    "Edit card form: shows the form filled in with the card's details, then saves the changes"
    deck = find_deck(deck_id)
    card = get_card(card_id)
    # Stops a card from being edited through the wrong deck's address
    if card is None or card.deck_id != deck_id:
        abort(404)
    error = None
    if request.method == "POST":
        try:
            card.edit(request.form.get("word", ""), request.form.get("translation", ""),
                      request.form.get("word_type"), request.form.get("example_sentence"),
                      request.form.get("theme"))
            return redirect(url_for("due_today", deck_id=deck_id))
        except ValueError as problem:
            error = str(problem)
    return render_template("card_form.html", deck=deck, card=card, form=request.form,
                           error=error, word_types=WORD_TYPES)


@app.route("/decks/<int:deck_id>/review")
def review(deck_id):
    deck = find_deck(deck_id)
    return f"Review for {deck.deck_name}, coming soon"


@app.route("/decks/<int:deck_id>/analytics")
def analytics(deck_id):
    deck = find_deck(deck_id)
    return f"Analytics for {deck.deck_name}, coming soon"