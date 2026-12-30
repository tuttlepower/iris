# iris

A place for small projects: <https://iris-ashen.vercel.app/>

## Add a project

    uv run new.py bond-calculator

That makes `projects/bond-calculator/index.html`. Edit it, push to `main`, and
it's live at `/bond-calculator/` and listed on the front page. Any other files in
the folder are served too, so use relative links (`style.css`, not `/style.css`).

The front page takes each project's name, description and date from its `<title>`,
`<meta name="description">` and `<meta name="date">`. Add a 1200×630 screenshot as
`preview.png` to show it there too.

### Style

New projects start with two shared files:

- `/static/iris.css` styles plain headings, links, buttons, inputs and tables,
  plus `.card`, `.label`, `.muted` and `.rows` (lists that
  become columns in Tactical). Use its variables (`var(--accent)`) for
  colors so your page works in every style.
- `/static/iris.js` adds the settings cog to `<header class="bar">` and
  remembers choices in the browser. To add a setting, add an entry to `SETTINGS`.

For a completely different look, remove both.

### With a Python backend

Add an `app.py` next to `index.html`, with a Flask blueprint called `bp`:

```python
from flask import Blueprint, jsonify

bp = Blueprint("bond-calculator", __name__)

@bp.route("/price")          # served at /bond-calculator/price
def price():
    return jsonify(100)
```

Call it from the page with `fetch('price')`. Add packages with `uv add`. All
projects share them. If an `app.py` fails to load, only that project's backend
is lost, and the error is in the Vercel logs.

## Projects

- `feed`: an RSS reader. Edit `FEEDS` in `projects/feed/app.py` to change the sources.
- `options`: an option chain as a heatmap of implied vol, from Yahoo through `yfinance`.
  `/options/?s=SPY` opens a ticker, and `?s=DEMO` a simulated chain that works offline. To use
  another source, have `fetch_chain` in `projects/options/app.py` return the same fields as `demo_chain`.

## Run locally

Uses [uv](https://docs.astral.sh/uv/).

    uv run flask --app api.index run --debug
