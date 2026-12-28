# iris

A place for small projects: <https://iris-ashen.vercel.app/>

## Add a project

    uv run new.py bond-calculator

That makes `projects/bond-calculator/index.html`. Edit it, push to `main`, and
it's live at `/bond-calculator/` and listed on the front page. Any other files in
the folder are served too, so use relative links (`style.css`, not `/style.css`).

The front page takes each project's name, description and date from its `<title>`,
`<meta name="description">` and `<meta name="date">`.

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
- `fortune-500`: a map of Fortune 500 headquarters since 1996, from [Fortune](https://fortune.com/ranking/fortune500/).
  `years/` has each year's companies (revenue in $ millions) and who left. `history.json` has the count per state.
  Renamed companies were matched by hand, so a few joins and exits may be renames. State shapes are from [us-atlas](https://github.com/topojson/us-atlas).

## Run locally

Uses [uv](https://docs.astral.sh/uv/).

    uv run flask --app api.index run --debug
