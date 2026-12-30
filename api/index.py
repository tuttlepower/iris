import datetime
import importlib.util
import logging
from html.parser import HTMLParser
from pathlib import Path

import requests
from flask import Flask, abort, jsonify, make_response, render_template, request, send_from_directory
from flask_cors import CORS

PROJECTS = Path(__file__).resolve().parent.parent / "projects"
STATIC = Path(__file__).resolve().parent / "static"

app = Flask(__name__, static_folder=None)
CORS(app)


class Head(HTMLParser):
    """Reads a page's <title> and its description and date <meta> tags."""

    def __init__(self):
        super().__init__()
        self.found = {}
        self.in_title = False

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "title" and "title" not in self.found:
            self.in_title = True
        elif tag == "meta" and attrs.get("name") in ("description", "date"):
            self.found[attrs["name"]] = attrs.get("content") or ""

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.found["title"] = self.found.get("title", "") + data.strip()


def read_project(folder):
    head = Head()
    head.feed((folder / "index.html").read_text(encoding="utf-8"))
    try:
        date = datetime.date.fromisoformat(head.found.get("date", ""))
    except ValueError:
        date = None
    return {
        "name": folder.name,
        "title": head.found.get("title") or folder.name,
        "description": head.found.get("description", ""),
        "date": date,
        "image": (folder / "preview.png").exists(),
    }


def load_backend(folder):
    """Serve the blueprint `bp` in a project's app.py under /<project>/."""
    try:
        spec = importlib.util.spec_from_file_location(f"project_{folder.name}", folder / "app.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        app.register_blueprint(module.bp, url_prefix=f"/{folder.name}", name=folder.name)
    except Exception:  # one broken project must not take down the rest
        logging.exception("Could not load projects/%s/app.py", folder.name)


folders = {page.parent.name: page.parent for page in sorted(PROJECTS.glob("*/index.html"))}
for project in folders.values():
    if (project / "app.py").exists():
        load_backend(project)


def cached(response):
    # Vercel's CDN keeps files until the next deployment
    response = make_response(response)
    response.headers["Cache-Control"] = "public, max-age=0, s-maxage=86400"
    return response


@app.route("/")
def home():
    projects = sorted(map(read_project, folders.values()), key=lambda p: p["date"] or datetime.date.min, reverse=True)
    return cached(render_template("home.html", projects=projects))


def send(folder, file):
    response = cached(send_from_directory(folder, file, conditional=False, etag=False))
    # Vercel gives every file the same modified time, so tell versions apart by content
    response.direct_passthrough = False
    del response.headers["Last-Modified"]
    response.add_etag()
    return response.make_conditional(request, accept_ranges=True, complete_length=response.content_length)


@app.route("/<name>/")
@app.route("/<name>/<path:file>")
def project_file(name, file="index.html"):
    if name not in folders or file.endswith(".py"):
        abort(404)
    return send(folders[name], file)


@app.route("/static/<path:file>")
def static(file):
    return send(STATIC, file)


@app.route('/time')
def data():
    x = datetime.datetime.now()
    return jsonify(x)

@app.route('/rss')
def get_rss():
    try:
        x = requests.get('https://back.nber.org/rss/new.xml', timeout=5)  # Timeout in seconds
    # Process response here
    except requests.exceptions.Timeout:
        x = ('Request timeout')
    #print the response text (the content of the requested file):
    return x.text

@app.route('/user/<username>')
def show_user_profile(username):
    # show the user profile for that user
    return 'User %s' % username
