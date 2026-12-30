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
<meta property="og:type" content="website">
<meta property="og:title" content="Iris / {title}">
<meta property="og:url" content="https://iris-ashen.vercel.app/{name}/">
<meta property="og:image" content="https://iris-ashen.vercel.app/static/preview.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="data:,">
<link rel="stylesheet" href="/static/iris.css">
<script src="/static/iris.js"></script>
</head>
<body>
<header class="bar"><h1><a href="/">Iris</a> / {title}</h1></header>
<main>
</main>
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
page.write_text(PAGE.format(name=name, title=name.replace("-", " ").capitalize(), date=datetime.date.today()), encoding="utf-8")
print(f"Made projects/{name}/index.html. Once it's on main, it's live at /{name}/")
