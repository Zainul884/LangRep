import re

from flask import Flask, render_template, request, redirect, url_for, abort
from markupsafe import Markup, escape

from langrep.models import create_tables, create_deck, remove_deck, get_all_decks, count_cards, get_card, save_review
from langrep.scheduler import AGAIN, HARD, GOOD, EASY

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

    cards = filtered_due_cards(deck, word_type, theme)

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
    "Review page: shows the next due card, then its answer and the four grade buttons"
    deck = find_deck(deck_id)
    word_type = request.args.get("word_type", "")
    theme = request.args.get("theme", "")
    cards = filtered_due_cards(deck, word_type, theme)
    return render_template("review.html", deck=deck, card=cards[0] if cards else None,
                           cards_left=len(cards), show_answer=request.args.get("show_answer") == "1",
                           word_type=word_type, theme=theme,
                           grades=[(AGAIN, "Again"), (HARD, "Hard"), (GOOD, "Good"), (EASY, "Easy")])


@app.route("/decks/<int:deck_id>/review/<int:card_id>", methods=["POST"])
def grade_card(deck_id, card_id):
    "Saves the grade for a card, then moves on to the next card"
    card = get_card(card_id)
    if card is None or card.deck_id != deck_id:
        abort(404)
    save_review(card, int(request.form["grade"]))
    return redirect(url_for("review", deck_id=deck_id, word_type=request.form.get("word_type", ""),
                            theme=request.form.get("theme", "")))


@app.route("/decks/<int:deck_id>/analytics")
def analytics(deck_id):
    "Analytics page: accuracy over time and the weakest word types"
    deck = find_deck(deck_id)
    accuracy = deck.get_accuracy()
    chart_points = []
    if accuracy:
        days = accuracy["by_day"]
        # Will spread the days evenly across a 400 by 150 chart, with 100% at the top and 0% at the bottom
        for position, (day, percent) in enumerate(days):
            x = 200 if len(days) == 1 else 20 + position * 360 / (len(days) - 1)
            y = 140 - percent * 1.3
            chart_points.append((round(x), round(y), day, percent))
    return render_template("analytics.html", deck=deck, accuracy=accuracy,
                           chart_points=chart_points, weakest=deck.get_weakest_word_types())

def filtered_due_cards(deck, word_type, theme):
    "Returns the deck's due cards, narrowed down by the chosen word type and theme"
    cards = deck.get_due_cards()
    if word_type:
        cards = deck.get_cards_by_word_type(word_type)
    if theme:
        cards = [card for card in cards if card.theme == theme]
    return cards


@app.template_filter("highlight")
def highlight(sentence, word):
    "Puts a highlight around the learned word wherever it appears in the example sentence"
    if not sentence or not word:
        return sentence or ""
    safe_sentence = str(escape(sentence))
    safe_word = str(escape(word))
    # The match ignores capital letters, so "Comer" at the start of a sentence will still get highlighted
    highlighted = re.sub(re.escape(safe_word), lambda match: f"<mark>{match.group(0)}</mark>",
                         safe_sentence, flags=re.IGNORECASE)
    return Markup(highlighted)