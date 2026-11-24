# LangRep

LangRep is an app that helps you learn vocabulary in any language instead of just memorizing it. Using its active recall features, it helps learners learn vocabulary and sentences and create real connections in their mind, rather than just memorizing lists upon lists of vocabulary and sentences. It uses spaced repetition, so words you know well come back less often and words you struggle with come back sooner.

## Features

- Decks for each language, with card count, cards due today and accuracy
- Cards with a word, translation, word type, example sentence and theme
- Review with a Show answer step and four grades: Again, Hard, Good, Easy
- Spaced repetition scheduler based on SM-2
- Due today list with word type and theme filters
- The learned word is highlighted in its example sentence
- Analytics: accuracy over time and weakest word types

## How to run

1. Install the requirements:
   python -m pip install -r requirements.txt
2. Start the app:
   python -m flask --app langrep.app run
3. Open http://127.0.0.1:5000 in your browser

## How to run the tests

   python -m pytest

## Project structure

- langrep/app.py: the Flask screens and routes
- langrep/models.py: the database, decks, cards and reviews
- langrep/scheduler.py: the spaced repetition scheduler
- langrep/templates/: the HTML pages
- langrep/static/style.css: the styling
- tests/: unit and integration tests

## Author

Zainul Malik, CPSC 3720