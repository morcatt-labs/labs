#!/usr/bin/env python3
"""Draws the product map on the home page from content/projects.json.

For projects with a public GitHub repo it also shows the latest published
release. Releases are kept in content/releases.json, so the page still builds
when GitHub can't be reached (or with --offline).

Run from anywhere: python3 -I .github/site/build.py [--offline]
Standard library only.
"""
import html
import json
import os
import re
import sys
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROJECTS = os.path.join(ROOT, "content", "projects.json")
RELEASES = os.path.join(ROOT, "content", "releases.json")
PAGE = os.path.join(ROOT, "index.html")
START, END = "<!-- map:start -->", "<!-- map:end -->"

REPO_RE = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")
VERSION_RE = re.compile(r"^[0-9][0-9A-Za-z.+-]{0,31}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def fail(message):
    sys.exit(f"build.py: {message}")


def e(text):
    return html.escape(str(text), quote=True)


def safe_href(href, where):
    if href.startswith("/") and not href.startswith("//"):
        return href
    if href.startswith("https://"):
        return href
    fail(f"{where}: link must start with / or https:// ({href!r})")


def load_projects():
    with open(PROJECTS, encoding="utf-8") as f:
        data = json.load(f)
    areas = {a["id"] for a in data["areas"]}
    seen = set()
    for p in data["projects"]:
        for key in ("id", "name", "area", "kind", "icon", "summary", "links"):
            if not p.get(key):
                fail(f"project {p.get('id', '?')}: missing {key}")
        if p["id"] in seen:
            fail(f"project {p['id']}: listed twice")
        seen.add(p["id"])
        if p["area"] not in areas:
            fail(f"project {p['id']}: unknown area {p['area']!r}")
        if not os.path.isfile(os.path.join(ROOT, p["icon"].lstrip("/"))):
            fail(f"project {p['id']}: icon {p['icon']} not found")
        if "repo" in p and not REPO_RE.match(p["repo"]):
            fail(f"project {p['id']}: bad repo {p['repo']!r}")
        for link in p["links"]:
            safe_href(link["href"], f"project {p['id']}")
    return data


def load_releases():
    try:
        with open(RELEASES, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def latest_release(repo):
    """The newest release that is not a draft or a pre-release, or None."""
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/releases/latest",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "morcatt-labs-site"},
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None
        raise
    version = str(data.get("tag_name", "")).removeprefix("v")
    date = str(data.get("published_at", ""))[:10]
    if not VERSION_RE.match(version) or not DATE_RE.match(date):
        return None
    return {"version": version, "date": date}


def refresh_releases(projects, cached, offline):
    releases = {}
    for p in projects:
        repo = p.get("repo")
        if not repo:
            continue
        found = cached.get(repo)
        if not offline:
            try:
                found = latest_release(repo)
            except (urllib.error.URLError, TimeoutError, ValueError) as err:
                print(f"{repo}: kept the saved release ({err})", file=sys.stderr)
        if found:
            releases[repo] = found
    return releases


def render(data, releases):
    hub = data["hub"]
    out = [
        START,
        '<div class="hub">',
        '<div class="hub-node">',
        f'<img src="{e(hub["icon"])}" alt="" width="52" height="52">',
        f'<div><strong>{e(hub["title"])}</strong><span>{e(hub["subtitle"])}</span></div>',
        "</div>",
        "</div>",
        '<div class="branches">',
    ]
    for area in data["areas"]:
        items = [p for p in data["projects"] if p["area"] == area["id"]]
        if not items:
            continue
        out += ['<div class="branch">', f'<h3>{e(area["title"])}</h3>', "<ul>"]
        for p in items:
            node = "node testing" if p.get("stage") == "testing" else "node"
            icon = "app-icon stamp" if p.get("icon_shape") == "stamp" else "app-icon"
            where = e(p["kind"])
            release = releases.get(p.get("repo", ""))
            if release:
                where += f' · <span title="Released {e(release["date"])}">{e(release["version"])}</span>'
            links = "".join(
                f'<a href="{e(safe_href(link["href"], p["id"]))}">{e(link["label"])}</a>' for link in p["links"]
            )
            if p.get("status"):
                links = f'<span class="status">{e(p["status"])}</span>' + links
            out += [
                f'<li class="{node}">',
                f'<div class="node-head"><img class="{icon}" src="{e(p["icon"])}" alt="" width="48" height="48">'
                f'<div><h4>{e(p["name"])}</h4><span class="where">{where}</span></div></div>',
                f'<p>{e(p["summary"])}</p>',
                f'<div class="links">{links}</div>',
                "</li>",
            ]
        out += ["</ul>", "</div>"]
    out += ["</div>", END]
    return "\n".join(out)


def main():
    offline = "--offline" in sys.argv[1:]
    data = load_projects()
    releases = refresh_releases(data["projects"], load_releases(), offline)

    with open(PAGE, encoding="utf-8") as f:
        page = f.read()
    if page.count(START) != 1 or page.count(END) != 1:
        fail(f"index.html needs exactly one {START} and one {END}")
    head, rest = page.split(START)
    _, tail = rest.split(END)
    new_page = head + render(data, releases) + tail

    if new_page != page:
        with open(PAGE, "w", encoding="utf-8") as f:
            f.write(new_page)
        print("index.html: map updated")
    with open(RELEASES, "w", encoding="utf-8") as f:
        json.dump(releases, f, indent=2, sort_keys=True)
        f.write("\n")


if __name__ == "__main__":
    main()
