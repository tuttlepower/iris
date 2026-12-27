"""Start a project: uv run new.py bond-calculator"""
import datetime
import re
import sys
from pathlib import Path

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="">
<meta name="date" content="{date}">
<style>
  :root {{ color-scheme: light dark; }}
  body {{ margin: 0 auto; max-width: 720px; padding: 32px 16px; font: 17px/1.45 system-ui, sans-serif; }}
</style>
</head>
<body>
<h1>{title}</h1>
</body>
</html>
"""

if len(sys.argv) != 2 or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", sys.argv[1]):
    sys.exit("Usage: uv run new.py project-name (lowercase letters, numbers and hyphens)")
name = sys.argv[1]
page = Path(__file__).parent / "projects" / name / "index.html"
if page.parent.exists():
    sys.exit(f"projects/{name} already exists")
page.parent.mkdir(parents=True)
page.write_text(PAGE.format(title=name.replace("-", " ").capitalize(), date=datetime.date.today()), encoding="utf-8")
print(f"Made projects/{name}/index.html. Once it's on main, it's live at /{name}/")
