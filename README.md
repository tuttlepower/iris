# iris

A simple RSS feed: <https://iris-ashen.vercel.app/>

- `index.html` is the page. It has no build step and no npm packages.
- `api/` is a small Flask app on Vercel. `/full` fetches every feed at once and
  reports the ones that failed. Results are cached for 15 minutes.

To add or remove a feed, edit `FEEDS` in `api/index.py`.

## Run locally

Uses [uv](https://docs.astral.sh/uv/). The API needs some value for `SUPABASE_KEY` to start.

    uv sync
    SUPABASE_KEY=... uv run flask --app api.index run
