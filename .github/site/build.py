#!/usr/bin/env python3
"""Writes every page of labs.morcatt.com from content/apps.json.

One page with all the apps, one page for each app and for each of its guides, in
every language, plus the 404 page, the sitemap and the redirects from old addresses. The privacy, support
and documentation pages keep their text in their own index.html, between the two
"text" comments; this script writes only what is around it. To launch an app,
add it to content/apps.json with its icon and screenshots and run this.

For apps with a public GitHub repo it reads the latest release and keeps it in
content/releases.json, so the site still builds when GitHub can't be reached
(or with --offline).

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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "content", "apps.json")
RELEASES = os.path.join(ROOT, "content", "releases.json")
SITE = "https://labs.morcatt.com"
MAIL = "contact@morcatt.com"
NEWS = "t.me/morcattlabs"
LANGS = ("en", "ro", "ru")
NAMES = {"en": "English", "ro": "Română", "ru": "Русский"}
LOCALES = {"en": "en_US", "ro": "ro_RO", "ru": "ru_RU"}
MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "ro": "ianuarie februarie martie aprilie mai iunie iulie august septembrie octombrie noiembrie decembrie".split(),
    "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(),
}

REPO_RE = re.compile(r"^[A-Za-z0-9-]+/[A-Za-z0-9._-]+$")
VERSION_RE = re.compile(r"^[0-9][0-9A-Za-z.+-]{0,31}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ID_RE = re.compile(r"^[a-z][a-z0-9-]*$")
COLOR_RE = re.compile(r"^#[0-9a-f]{6}$")


def fail(message):
    sys.exit(f"build.py: {message}")


def e(text):
    return html.escape(str(text), quote=True)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def load_data():
    data = json.loads(read(DATA))
    seen = set()
    for app in data["apps"]:
        name = app.get("id", "?")
        if not ID_RE.match(name) or name in LANGS or name in seen:
            fail(f"app {name}: bad or repeated id")
        seen.add(name)
        if not COLOR_RE.match(app["glow"]):
            fail(f"app {name}: glow must be a color like #3f8cff")
        if "repo" in app and not REPO_RE.match(app["repo"]):
            fail(f"app {name}: bad repo")
        if not os.path.isfile(os.path.join(ROOT, "img", name + ".webp")):
            fail(f"app {name}: img/{name}.webp not found")
        for link in [app["get"], *app["links"]]:
            if not link["href"].startswith(("https://", "/", "#")):
                fail(f"app {name}: links must start with https://, / or #")
        for text in [app["kind"], app["what"], app["who"], app["state"], app["get"], *app["links"],
                     *app["shots"], *app["does"], *app["facts"], app["more"]["title"]]:
            for lang in LANGS:
                if not text.get(lang):
                    fail(f"app {name}: a text is missing in {lang}")
        for text in [app["fresh"]["text"], *app["fresh"]["items"]] if "fresh" in app else []:
            if not all(text.get(lang) for lang in LANGS):
                fail(f"app {name}: a text about the new version is missing")
        if "fine" in app:
            if not re.fullmatch(r"([0-9A-F]{2}:){31}[0-9A-F]{2}", app["fine"]["sha256"]):
                fail(f"app {name}: bad certificate")
            if len({json.dumps([[k, len(v)] for k, v in app["fine"][lang].items() if k != "page"]) for lang in LANGS}) > 1:
                fail(f"app {name}: the terms don't have the same parts in every language")
        for guide in app.get("guides", []):
            if not ID_RE.match(guide["id"]) or guide["id"] in ("privacy", "support", "docs"):
                fail(f"app {name}: bad guide id {guide['id']}")
            shapes = {json.dumps([[sorted(s), len(s.get("dl", [])), len(s.get("rows", [])), len(s.get("steps", []))] for s in guide[lang]["sections"]] + [len(guide[lang]["ask"])]) for lang in LANGS}
            if len(shapes) > 1:
                fail(f"guide {guide['id']}: the languages don't have the same parts")
    return data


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


def releases(apps, offline):
    try:
        saved = json.loads(read(RELEASES))
    except FileNotFoundError:
        saved = {}
    out = {}
    for app in apps:
        repo = app.get("repo")
        if not repo:
            continue
        found = saved.get(repo)
        if not offline:
            try:
                found = latest_release(repo) or found
            except (urllib.error.URLError, TimeoutError, ValueError) as err:
                print(f"{repo}: kept the saved release ({err})", file=sys.stderr)
        if found:
            out[repo] = found
            app["version"], app["date"] = found["version"], found["date"]
        elif not app.get("version"):
            fail(f"app {app['id']}: no version known")
    write("content/releases.json", json.dumps(out, indent=2, sort_keys=True) + "\n")


def kept(path):
    """The text of a page written by hand, from between its two comments."""
    m = re.search(r"<!-- text -->\n(.*)\n<!-- /text -->", read(os.path.join(ROOT, path, "index.html")), re.S)
    if not m:
        fail(f"{path}index.html: the text comments are missing")
    return m.group(1)


def write(path, text):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    if os.path.isfile(full) and read(full) == text:
        return
    with open(full, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", path)


def day(date, lang):
    y, m, d = date.split("-")
    month = MONTHS[lang][int(m) - 1]
    return f"{month} {int(d)}, {y}" if lang == "en" else f"{int(d)} {month} {y}"


def base(lang):
    return "/" if lang == "en" else f"/{lang}/"


LANG_JS = """<script>
/* Language: a first visit goes to the visitor's own language, when the site has it. English is
   the default. A language picked by hand is remembered and wins. */
(function () {
  var d = document.documentElement, have = ['ro', 'ru'], lost = d.hasAttribute('data-lost'), want = '', list, i, code;
  d.classList.add('js');
  if (lost) want = (location.pathname.match(/^\\/([a-z]{2})\\//) || [])[1] || '';
  if (have.indexOf(want) < 0) {
    want = '';
    try { want = localStorage.getItem('lang') || ''; } catch (e) {}
  }
  if (!want) {
    list = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ''];
    for (i = 0; i < list.length && !want; i++) {
      code = String(list[i]).slice(0, 2).toLowerCase();
      if (code === 'mo') code = 'ro';
      if (code === 'en' || have.indexOf(code) > -1) want = code;
    }
  }
  if (have.indexOf(want) > -1) location.replace('/' + want + (lost ? '/404/' : location.pathname + location.search + location.hash));
})();
</script>
"""
# For a page that holds all the languages at one address: #ro, then the remembered language, then the browser's.
PICK_JS = """<script>
(function () {
  var d = document.documentElement, have = ['en', 'ro', 'ru'];
  function show(want) {
    d.lang = want; d.setAttribute('data-l', want);
    document.querySelectorAll('.langs a').forEach(function (a) { a.toggleAttribute('aria-current', false); if (a.dataset.lang === want) a.setAttribute('aria-current', 'true'); });
  }
  function pick() {
    var want = location.hash.slice(1), list, i, code;
    if (have.indexOf(want) < 0) { want = ''; try { want = localStorage.getItem('lang') || ''; } catch (e) {} }
    list = navigator.languages && navigator.languages.length ? navigator.languages : [navigator.language || ''];
    for (i = 0; i < list.length && have.indexOf(want) < 0; i++) { code = String(list[i]).slice(0, 2).toLowerCase(); want = code === 'mo' ? 'ro' : code; }
    show(have.indexOf(want) < 0 ? 'en' : want);
  }
  d.classList.add('js'); pick();
  document.addEventListener('DOMContentLoaded', pick);
  addEventListener('hashchange', function () { if (have.indexOf(location.hash.slice(1)) > -1) pick(); });
})();
</script>
"""
JS_ON = "<script>document.documentElement.classList.add('js')</script>\n"

MARK = ('<svg width="28" height="23" viewBox="16 22 68 56" aria-hidden="true"><path fill="#eef0f3" d="M16 22h19l28 27H44z"/>'
        '<path fill="#eef0f3" opacity=".56" d="M44 51h19L35 78H16z"/><path fill="#3fd08a" d="M57 67h27v11H57z"/></svg>')

FLASK_BACK = """<defs><radialGradient id="halo"><stop stop-color="#3fd08a" stop-opacity=".62"/><stop offset=".5" stop-color="#3fd08a" stop-opacity=".2"/><stop offset="1" stop-color="#3fd08a" stop-opacity="0"/></radialGradient>
<linearGradient id="liq" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#6ff0b2"/><stop offset=".55" stop-color="#2fbf7b"/><stop offset="1" stop-color="#12633f"/></linearGradient>
<clipPath id="in"><path d="M414 462h90v62l88 156q20 52-32 52H358q-52 0-32-52l88-156z"/></clipPath></defs>
<ellipse cx="455" cy="470" rx="320" ry="330" fill="url(#halo)"/>
<path data-p="tail" d="M330 640C170 650 140 470 246 438" fill="none" stroke="url(#cfur)" stroke-width="66" stroke-linecap="round"/>"""
FLASK_FRONT = """<path d="M398 452h122v66l94 164q34 78-46 78H350q-80 0-46-78l94-164z" fill="#0b1512" fill-opacity=".72"/>
<g clip-path="url(#in)"><path data-p="fluid" d="M280 760L300 560L620 560L640 760Z" fill="url(#liq)"/><g data-p="bubbles" fill="#eafff5" fill-opacity=".85"><circle cx="420" cy="690" r="11"/><circle cx="482" cy="640" r="8"/><circle cx="452" cy="600" r="6"/><circle cx="510" cy="670" r="9"/></g></g>
<path d="M396 632l42 34-42 34M462 700h56" fill="none" stroke="#f2fff8" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M398 452h122v66l94 164q34 78-46 78H350q-80 0-46-78l94-164z" fill="none" stroke="#dffbee" stroke-width="9" stroke-linejoin="round"/>
<path d="M424 540l-78 138" stroke="#fff" stroke-opacity=".6" stroke-width="9" stroke-linecap="round"/>
<rect x="384" y="438" width="150" height="24" rx="12" fill="#dffbee"/>
<g fill="url(#cfur)" stroke="#8df0c1" stroke-opacity=".5" stroke-width="3"><path d="M352 470c-20-44 24-78 58-62 32 16 26 58-4 62-18 3-30-4-34 2-4 8-14 8-20-2z"/><path d="M566 470c20-44-24-78-58-62-32 16-26 58 4 62 18 3 30-4 34 2 4 8 14 8 20-2z"/></g>"""
PEEK_FRONT = '<g fill="url(#pfur)" stroke="#8df0c1" stroke-opacity=".5" stroke-width="3"><path d="M296 462c-8-46 74-46 70 0z"/><path d="M566 462c-4-46 78-46 70 0z"/></g>'
CAT = read(os.path.join(HERE, "cat.svg"))


# The button that stops the motion: a glass ball with liquid, which freezes. Styled under .stop.
BALL = '<span class="ball" aria-hidden="true"><svg viewBox="0 0 64 64"><g class="liq"><path class="w1" d="M-64 20q16 -7 32 0t32 0t32 0t32 0t32 0t32 0V110H-64Z"/><path class="w2" d="M-64 24q16 -7 32 0t32 0t32 0t32 0t32 0t32 0V110H-64Z"/><circle class="b1" cx="22" cy="58" r="2.6"/><circle class="b2" cx="42" cy="60" r="1.9"/></g><g class="ice"><path fill="#b9ecd2" d="M0 22L13 17L27 24L41 16L64 23V64H0Z"/><path fill="#e2f9ee" d="M13 17L27 24L18 40L0 34V22Z"/><path fill="#8fdcb8" d="M41 16L64 23V44L46 38Z"/><path fill="#d2f4e3" d="M27 24L41 16L46 38L32 50L18 40Z"/><path fill="#7fcfa9" d="M18 40L32 50L28 64H0V34Z"/><path fill="#a5e4c6" d="M32 50L46 38L64 44V64H28Z"/></g><path class="stopsign" d="M26 27v14M38 27v14"/><path class="gosign" d="M27 26L41 34L27 42Z"/><path class="shine" d="M12 24A24 24 0 0 1 26 10"/></svg></span>'


def cat(peek=False):
    parts = {"cls": " peek", "box": "250 160 432 300", "k": "p", "back": "", "front": PEEK_FRONT} if peek else \
            {"cls": "", "box": "130 90 630 700", "k": "c", "back": FLASK_BACK, "front": FLASK_FRONT}
    out = CAT
    for key, value in parts.items():
        out = out.replace("{" + key + "}", value)
    return out


class Page:
    def __init__(self, data, lang):
        self.data, self.lang, self.root = data, lang, base(lang)

    def t(self, key, **values):
        text = self.data["ui"][key][self.lang]
        for k, v in values.items():
            text = text.replace("{" + k + "}", str(v))
        return e(text)

    def head(self, title, desc, path, extra="", lost=False, index=True, only=""):
        """only: "all" for one address with every language on it, "en" for a page in English alone."""
        lang = self.lang
        url = SITE + self.root + path
        out = f'<!doctype html>\n<html lang="{lang}"{" data-lost" if lost else ""}>\n<head>\n<meta charset="utf-8">\n'
        out += '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        out += f"<title>{title}</title>\n"
        if index:
            out += f'<meta name="description" content="{desc}">\n<link rel="canonical" href="{url}">\n'
            for code in () if only else LANGS:
                out += f'<link rel="alternate" hreflang="{code}" href="{SITE}{base(code)}{path}">\n'
            if not only:
                out += f'<link rel="alternate" hreflang="x-default" href="{SITE}/{path}">\n'
        else:
            out += '<meta name="robots" content="noindex">\n'
        out += PICK_JS if only == "all" else LANG_JS if lang == "en" and not only else JS_ON
        out += '<meta name="color-scheme" content="dark">\n<meta name="theme-color" content="#14161a">\n'
        if index:
            out += f'<meta property="og:type" content="website">\n<meta property="og:site_name" content="Morcatt Labs">\n<meta property="og:locale" content="{LOCALES[lang]}">\n'
            out += f'<meta property="og:title" content="{title}">\n<meta property="og:description" content="{desc}">\n<meta property="og:url" content="{url}">\n'
            # The picture a shared link shows: the app's own on every page about an app, the lab's elsewhere.
            app = next((a for a in self.data["apps"] if path.startswith(a["id"] + "/")), None)
            cover = f'assets/og-{app["id"]}-{lang}.jpg' if app else "assets/og.png"
            if not os.path.isfile(os.path.join(ROOT, cover)):
                fail(f"{cover} not found")
            alt = f'{app["name"]}: {app["what"][lang]}' if app else self.t("title")
            out += f'<meta property="og:image" content="{SITE}/{cover}">\n<meta property="og:image:alt" content="{e(alt) if app else alt}">\n<meta property="og:image:width" content="1200">\n<meta property="og:image:height" content="630">\n<meta name="twitter:card" content="summary_large_image">\n'
        out += '<link rel="icon" href="/favicon.png" type="image/png">\n<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n'
        out += '<link rel="stylesheet" href="/assets/site.css">\n<script src="/assets/site.js" defer></script>\n' + extra
        links = "".join(
            f'<a href="{"#" + c if only else base(c) + path}" hreflang="{c}" lang="{c}" data-lang="{c}"{" aria-current=" + chr(34) + "true" + chr(34) if c == lang else ""}>'
            f'<span aria-hidden="true">{c.upper()}</span><span class="sr">{NAMES[c]}</span></a>' for c in LANGS)
        langs = "" if only == "en" else f'<nav class="langs" aria-label="{self.t("langs")}">{links}</nav>'
        out += f'</head>\n<body>\n<a class="skip" href="#main">{self.t("skip")}</a>\n'
        out += f'<header class="top"><div class="wrap"><a class="mark" href="{self.root}">{MARK}Morcatt Labs</a>{langs}</div></header>\n'
        return out

    def foot(self):
        return (f'<section class="end"><div class="wrap">{cat(peek=True)}<h2>{self.t("ask")}</h2><a class="mail" href="mailto:{MAIL}">{MAIL}</a><p class="news">{self.t("news")} <a href="https://{NEWS}" rel="noopener">{NEWS}</a></p></div></section>\n</main>\n'
                f'<footer class="foot"><div class="wrap"><p>© {self.year} Morcatt Labs</p><p><button class="stop" type="button" hidden>{BALL}<span class="says"><span class="flows">{self.t("still")}</span><span class="frozen">{self.t("resume")}</span></span></button><a href="https://morcatt.com/">{self.t("parent")}</a><a href="https://github.com/morcatt-labs">GitHub</a></p></div></footer>\n</body>\n</html>\n')

    @property
    def year(self):
        return max(a["date"] for a in self.data["apps"])[:4]

    def img(self, shot, sizes, lazy=True, alt=True):
        phone = shot.get("phone")
        stem = f'/img/shots/{shot["file"]}{"-" + self.lang if shot.get("langs") else ""}'
        small, big = (420, 720) if phone else (800, 1400)
        w, h = (720, 1560) if phone else (shot["w"], shot["h"])
        for size in (small, big):
            if not os.path.isfile(ROOT + f"{stem}-{size}.webp"):
                fail(f"{stem}-{size}.webp not found")
        return (f'<img src="{stem}-{small}.webp" srcset="{stem}-{small}.webp {small}w, {stem}-{big}.webp {big}w" sizes="{sizes}" width="{w}" height="{h}" '
                f'alt="{e(shot[self.lang]) if alt else ""}"{" loading=" + chr(34) + "lazy" + chr(34) if lazy else ""} decoding="async">')

    def icon(self, app, size):
        return f'<img class="icon{" square" if app.get("square") else ""}" src="/img/{app["id"]}.webp" alt="" width="{size}" height="{size}">'

    def body(self, shot, sizes, lazy=True, lift=False):
        """The screenshot in its body: a phone with an edge, buttons and a camera, or a window with a back."""
        if not shot.get("phone"):
            return f'<span class="body win"><span class="plate"></span>{self.img(shot, sizes, lazy)}</span>'
        # The cards that rise off the glass: a slice of the same picture, over the hole it leaves.
        # Each is [left, top, width, height, corner, depth], in pixels of the 720 px picture.
        holes = cards = ""
        for x, y, w, h, corner, z in shot.get("lift", []) if lift else []:
            box = ";".join(f"--{k}:{round(v * 93.2 / 720, 2):g}" for k, v in zip("xywhc", (x, y, w, h, corner)))
            holes += f'<i class="hole" style="{box}"></i>'
            cards += f'<span class="up" style="{box};--z:{z}" aria-hidden="true"><i></i><i></i><b>{self.img(shot, sizes, lazy, alt=False)}</b></span>'
        return (f'<span class="body phone{" dark" if shot.get("dark") else ""}"><span class="edge">{"<i></i>" * 8}<b></b></span>'
                f'<span class="glass">{self.img(shot, sizes, lazy)}{holes}</span>{cards}</span>')

    def scene(self, app, lazy=True):
        phone = app["screen"] == "phone"
        sizes = "(max-width: 860px) 46vw, 270px" if phone else "(max-width: 860px) 88vw, 620px"
        slabs = "".join(
            f'<li class="slab" data-slot="{i}">{self.body(s, sizes, lazy, lift=True)}</li>'
            for i, s in enumerate(app["shots"]))
        toys = f'<div class="toys" aria-hidden="true">{"<i></i>" * 5}</div>' if phone else ""
        return (f'<div class="scene {app["screen"]}s" data-front="{self.t("front")}"><div class="world"><div class="lean"><ul class="slabs">{slabs}</ul>{toys}'
                f'<div class="tile{" square" if app.get("square") else ""}" aria-hidden="true"><i></i><i></i><i></i><img src="/img/{app["id"]}.webp" alt="" width="128" height="128"></div></div></div>'
                f'<p class="cap" aria-hidden="true">{e(app["shots"][0][self.lang])}</p></div>')

    def state(self, app):
        return f'<p class="state">{e(app["state"][self.lang])} <span>{self.t("version", v=app["version"], d=day(app["date"], self.lang))}</span></p>'

    def get(self, app, here=False):
        href = app["get"]["href"]
        if href.startswith("#") and not here:
            href = f'{self.root}{app["id"]}/{href}'
        return f'<a class="btn" href="{e(href)}">{e(app["get"][self.lang])}</a>'

    def home(self):
        apps = self.data["apps"]
        rows = -(-len(apps) // 2)
        out = self.head(self.t("title"), self.t("description"), "")
        drops = "".join(f'<li class="drop"><a href="#{a["id"]}"><i>{self.icon(a, 64)}</i><b>{e(a["name"])}</b><span>{e(a["kind"][self.lang])}</span></a></li>' for a in apps)
        out += (f'<canvas id="sea" aria-hidden="true"></canvas>\n<main id="main">\n<section class="hero"><div class="wrap"><div class="say"><h1>{self.t("h1")}</h1><p>{self.t("lead")}</p></div></div>\n'
                f'<div class="stage" style="--rows:{rows}">{cat()}<ul class="drops" aria-label="{self.t("drops")}">{drops}</ul></div></section>\n')
        tabs = "".join(f'<a class="tab" id="tab-{a["id"]}" href="#{a["id"]}">{self.icon(a, 40)}{e(a["name"])}</a>' for a in apps)
        out += (f'<section class="shelf" id="apps"><div class="wrap"><h2>{self.t("shelf")}</h2>\n'
                f'<div class="tabs" aria-label="{self.t("drops")}" data-prev="{self.t("prev")}" data-next="{self.t("next")}">{tabs}</div>\n<div class="panels">\n')
        for a in apps:
            out += (f'<section class="panel" id="{a["id"]}" style="--glow:{a["glow"]}">{self.scene(a)}<div class="txt"><p class="kind">{e(a["kind"][self.lang])}</p><h3>{e(a["name"])}</h3>'
                    f'<p class="what">{e(a["what"][self.lang])}</p><p class="who">{e(a["who"][self.lang])}</p>'
                    f'<p class="go">{self.get(a)}{self.details(a)}</p>{self.state(a)}</div></section>\n')
        return out + "</div></div></section>\n" + self.foot()

    def app(self, a):
        lang, name = self.lang, a["name"]
        ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": name, "description": a["what"][lang],
              "applicationCategory": a["category"], "operatingSystem": a["os"], "softwareVersion": a["version"], "url": f'{SITE}{self.root}{a["id"]}/',
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}, "author": {"@type": "Organization", "name": "Morcatt Labs", "url": SITE + "/"}}
        if a["get"]["href"].startswith("https://play.google.com/"):
            ld["installUrl"] = a["get"]["href"]
        seo = a.get("seo", {}).get(lang) or [f'{name}: {a["what"][lang].rstrip(".")}', f'{a["what"][lang]} {a["state"][lang]}']
        out = self.head(e(seo[0]), e(seo[1]), a["id"] + "/", self.ld(ld))
        links = "".join(f'<a href="{e(l["href"].replace("{lang}", lang))}">{e(l[lang])}</a>' for l in a["links"])
        out += (f'<main id="main" class="one" style="--glow:{a["glow"]}">\n<section class="intro"><div class="wrap"><div class="panel solo">{self.scene(a, lazy=False)}<div class="txt"><p class="kind">{e(a["kind"][lang])}</p><h1>{e(name)}</h1>'
                f'<p class="what">{e(a["what"][lang])}</p><p class="who">{e(a["who"][lang])}</p><p class="go">{self.get(a, here=True)}</p>{self.state(a)}<p class="more">{links}</p></div></div></div></section>\n')
        more = a["more"]
        does = "".join(f"<div><dt>{e(d[lang][0])}</dt><dd>{e(d[lang][1])}</dd></div>" for d in a["does"])
        if "pair" in more:
            one, two = more["pair"]
            shot = {"file": one, "w": more["w"], "h": more["h"], lang: more["caption"][lang]}
            pic = (f'<figure class="pour" data-a="/img/shots/{one}-1400.webp" data-b="/img/shots/{two}-1400.webp">{self.img(shot, "(max-width: 860px) 100vw, 760px")}'
                   f'<figcaption>{e(more["caption"][lang])}</figcaption></figure>')
        else:
            pic = "".join(f'<figure class="shot{" tall" if s.get("phone") else ""}">{self.body(s, "340px") if s.get("phone") else self.img(s, "(max-width: 860px) 100vw, 760px")}<figcaption>{e(s[lang])}</figcaption></figure>' for s in more["row"])
        out += f'<section class="does"><div class="wrap"><h2>{e(more["title"][lang])}</h2><div class="split{" slim" if a["screen"] == "phone" else ""}"><div class="pics">{pic}</div><dl>{does}</dl></div></div></section>\n'
        out += self.fresh(a)
        if "editions" in a:
            out += self.editions(a["editions"])
        steps = a["steps"] if isinstance(a["steps"], list) else self.data["shared_steps"][a["steps"]]
        items = "".join("<li><p>" + e(s[lang].replace("{name}", name)) + (f' <code>{e(s["code"])}</code>' if "code" in s else "") + "</p></li>" for s in steps)
        facts = "".join(f"<div><dt>{e(f[lang][0])}</dt><dd>{e(f[lang][1])}</dd></div>" for f in a["facts"])
        out += (f'<section class="how"><div class="wrap"><div id="install"><h2>{self.t("install")}</h2><ol class="steps">{items}</ol></div><div><h2>{self.t("facts")}</h2><dl class="facts">{facts}</dl></div>'
                f'{self.fine(a)}<p class="legal">{e(self.data["legal"][a["legal"]][lang].replace("{name}", name))}</p></div></section>\n')
        if "ask" in a:
            out += self.asked([q[lang] for q in a["ask"]])
        out += self.guides(a)
        others = "".join(f'<li><a href="{self.root}{o["id"]}/">{self.icon(o, 56)}<span><b>{e(o["name"])}</b>{e(o["kind"][lang])}</span></a></li>' for o in self.data["apps"] if o is not a)
        if others:
            out += f'<nav class="others" aria-labelledby="others"><div class="wrap"><h2 id="others">{self.t("others")}</h2><ul>{others}</ul></div></nav>\n'
        return out + self.foot()

    def ld(self, data):
        return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False).replace("<", "\\u003c") + "</script>\n"

    def asked(self, items):
        rows = "".join(f"<div><dt>{e(q)}</dt><dd>{e(answer)}</dd></div>" for q, answer in items)
        return f'<section class="asked"><div class="wrap"><h2>{self.t("asked")}</h2><dl>{rows}</dl></div></section>\n'

    def guides(self, app, now=None):
        items = "".join(f'<li><a href="{self.root}{app["id"]}/{g["id"]}/"><b>{e(g[self.lang]["name"])}</b><span>{e(g[self.lang]["about"])}</span></a></li>'
                        for g in app.get("guides", []) if g is not now)
        return f'<nav class="guides" aria-labelledby="guides"><div class="wrap"><h2 id="guides">{self.t("guides", name=app["name"])}</h2><ul>{items}</ul></div></nav>\n' if items else ""

    def guide(self, a, g):
        """One question people search for, answered with what the app really does."""
        lang, g_ = self.lang, g[self.lang]
        home, path = f'{self.root}{a["id"]}/', f'{a["id"]}/{g["id"]}/'
        crumbs = [("Morcatt Labs", self.root), (a["name"], home), (g_["name"], self.root + path)]
        ld = {"@context": "https://schema.org", "@type": "BreadcrumbList",
              "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "item": SITE + u} for i, (n, u) in enumerate(crumbs)]}
        out = self.head(e(g_["title"]), e(g_["desc"]), path, self.ld(ld))
        shot = {**g["shot"], lang: g_["shot"]}
        out += (f'<main id="main" class="one guide" style="--glow:{a["glow"]}">\n<section class="intro"><div class="wrap">\n<p class="back"><a href="{home}">{self.icon(a, 40)}{e(a["name"])}</a></p>\n'
                f'<div class="open"><div class="txt"><h1>{e(g_["h1"])}</h1><p class="what">{e(g_["lead"])}</p><p class="go">{self.get(a)}{self.details(a)}</p></div>'
                f'<figure class="shot tall">{self.body(shot, "300px", lazy=False)}<figcaption>{e(g_["shot"])}</figcaption></figure></div></div></section>\n')
        for s in g_["sections"]:
            out += f'<section class="part"><div class="wrap"><h2>{e(s["h"])}</h2>' + "".join(f"<p>{e(p)}</p>" for p in s.get("p", []))
            if "dl" in s:
                out += "<dl>" + "".join(f"<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>" for k, v in s["dl"]) + "</dl>"
            if "steps" in s:
                out += '<ol class="steps">' + "".join(f"<li><p>{e(x)}</p></li>" for x in s["steps"]) + "</ol>"
            if "rows" in s:
                head = "".join(f'<th scope="col">{e(h)}</th>' for h in s["head"])
                rows = "".join(f'<tr><th scope="row">{e(r[0])}</th>' + "".join(f"<td>{e(c)}</td>" for c in r[1:]) + "</tr>" for r in s["rows"])
                out += f"<table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table>"
            if "note" in s:
                out += f'<p class="small">{e(s["note"])}</p>'
            out += "</div></section>\n"
        legal = f'<section class="fine"><div class="wrap"><p class="legal">{e(self.data["legal"][a["legal"]][lang].replace("{name}", a["name"]))}</p></div></section>\n'
        return out + self.asked(g_["ask"]) + self.guides(a, g) + legal + self.foot()

    def details(self, a):
        """The second button. On the screen one word, for screen readers and search the whole link."""
        return f'<a class="btn soft" href="{self.root}{a["id"]}/">{self.t("details")}<span class="sr"> {self.t("about", name=a["name"])}</span></a>'

    def fine(self, a):
        """Where the app really comes from, and the terms of use."""
        if "fine" not in a:
            return ""
        f, t = a["fine"], a["fine"][self.lang]
        said = e(t["from"][1]).format(play=f'<a href="{e(f["play"])}">Google Play</a>', github=f'<a href="{e(f["github"])}">{e(t["page"])}</a>')
        return (f'<div class="fine" id="terms"><div><h3>{e(t["from"][0])}</h3><p>{said}</p><details><summary>{e(t["check"][0])}</summary><p>{e(t["check"][1])}</p><code>{e(f["sha256"])}</code></details></div>'
                f'<div><h3>{e(t["terms"][0])}</h3><p>{e(t["terms"][1])}</p><details><summary>{e(t["rest"][0])}</summary>{"".join(f"<p>{e(x)}</p>" for x in t["rest"][1:])}</details></div></div>')

    def fresh(self, a):
        """What the newest version brings. It goes away by itself when a newer one is out."""
        new = a.get("fresh")
        if not new or new["version"] != a["version"]:
            return ""
        items = "".join(f"<div><dt>{e(i[self.lang][0])}</dt><dd>{e(i[self.lang][1])}</dd></div>" for i in new["items"])
        return (f'<section class="fresh"><div class="wrap"><div class="card"><div class="lede"><h2>{self.t("fresh", v=new["version"])}</h2><p>{e(new["text"][self.lang])}</p>'
                f'<div class="chip {new.get("art", "nas")}" aria-hidden="true"><i></i><b><s>{e(new["tile"][0])}</s><span>{e(new["tile"][1])}</span></b><u></u></div></div><dl>{items}</dl></div></div></section>\n')

    def editions(self, ed):
        # On phones the rows are laid out with flex, so the roles say it is still a table.
        lang = self.lang
        mark = lambda yes: f'<td role="cell" class="{"yes" if yes else "no"}">{e(ed["yes" if yes else "no"][lang])}</td>'
        head = "".join(f'<th role="columnheader" scope="col">{e(h)}</th>' for h in ed["head"][lang])
        rows = "".join(f'<tr role="row"><th role="rowheader" scope="row">{e(r[lang])}</th>{mark(r["free"])}{mark(True)}</tr>' for r in ed["rows"])
        plans = "".join(f'<li><h3>{e(p[lang][0])}</h3><p><b>{e(p[lang][1])}</b>{e(p[lang][2])}</p><a class="btn" href="{e(p["href"])}">{e(p[lang][3])}</a></li>' for p in ed["plans"])
        ask = "".join(f"<div><dt>{e(q[lang][0])}</dt><dd>{e(q[lang][1])}</dd></div>" for q in ed["ask"])
        return (f'<section class="editions" id="pricing"><div class="wrap"><h2>{e(ed["title"][lang])}</h2><p class="sub">{e(ed["intro"][lang])}</p>'
                f'<table role="table"><thead role="rowgroup"><tr role="row">{head}</tr></thead><tbody role="rowgroup">{rows}</tbody></table><ul class="plans">{plans}</ul>'
                f'<p class="sub">{e(ed["terms"][lang])}</p><p class="sub">{e(ed["pay"][lang])} <a href="{e(ed["eula"]["href"])}">{e(ed["eula"][lang])}</a></p><dl>{ask}</dl></div></section>\n')

    def back(self, app):
        return f'<p class="back"><a href="/{app["id"]}/">{self.icon(app, 40)}{e(app["name"])}</a></p>\n'

    def letter(self, app, slug, title, desc, script=""):
        """Privacy and support: one address for the stores and for the app, all the languages on it."""
        path = f'{app["id"]}/{slug}/'
        out = self.head(e(title), e(desc), path, script, only="all")
        out += f'<main id="main" class="letter {slug}">\n<div class="wrap">\n{self.back(app)}<div class="multi">\n<!-- text -->\n{kept(path)}\n<!-- /text -->\n</div>\n</div>\n' + self.foot()
        for key in ("skip", "ask", "news", "still", "resume", "parent"):
            words = "".join(f'<span lang="{c}">{e(self.data["ui"][key][c])}</span>' for c in LANGS)
            out = out.replace(self.t(key), f'<span class="multi">{words}</span>')
        write(path + "index.html", out)
        return path

    def docs(self, app, title, desc):
        path = f'{app["id"]}/docs/'
        out = self.head(e(title), e(desc), path, only="en")
        out += f'<main id="main" class="manual">\n<div class="wrap">\n{self.back(app)}<div class="cols">\n<!-- text -->\n{kept(path)}\n<!-- /text -->\n</div>\n</div>\n' + self.foot()
        write(path + "index.html", out)
        return path

    def lost(self):
        out = self.head(f'{self.t("lost")} Morcatt Labs', "", "404/" if self.lang != "en" else "", lost=self.lang == "en", index=False)
        out += f'<main id="main" class="lost"><section class="wrap"><h1>{self.t("lost")}</h1><p>{self.t("lost_text")}</p><p class="go"><a class="btn" href="{self.root}#apps">{self.t("home")}</a></p></section>\n'
        return out + self.foot()


def main():
    data = load_data()
    releases(data["apps"], "--offline" in sys.argv[1:])
    paths = [""] + [p for a in data["apps"] for p in [a["id"] + "/"] + [f'{a["id"]}/{g["id"]}/' for g in a.get("guides", [])]]
    for lang in LANGS:
        page, folder = Page(data, lang), "" if lang == "en" else lang + "/"
        write(folder + "index.html", page.home())
        for a in data["apps"]:
            write(f'{folder}{a["id"]}/index.html', page.app(a))
            for g in a.get("guides", []):
                write(f'{folder}{a["id"]}/{g["id"]}/index.html', page.guide(a, g))
        write("404.html" if lang == "en" else folder + "404/index.html", page.lost())
    page, apps = Page(data, "en"), {a["id"]: a for a in data["apps"]}
    alone = [
        page.letter(apps["cattdeck"], "privacy", "Cattdeck: Privacy Policy", "Privacy policy of Cattdeck, an app by Morcatt Labs for managing your own Synology NAS."),
        page.letter(apps["cattdeck"], "support", "Cattdeck: Be part of the story", "Cattdeck is free. If it helps you, you can support it with a donation.", '<script src="/assets/support.js" defer></script>\n'),
        page.docs(apps["cattseo"], "CattSEO documentation", "How to install and use CattSEO: languages, translating, addresses, SEO per language, sitemaps and WooCommerce."),
    ]
    write("services/index.html", '<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<title>Morcatt</title>\n<link rel="canonical" href="https://morcatt.com/">\n<meta name="robots" content="noindex">\n<meta http-equiv="refresh" content="0; url=https://morcatt.com/">\n</head>\n<body><p><a href="https://morcatt.com/">morcatt.com</a></p></body>\n</html>\n')
    urls = "".join(
        f"<url><loc>{SITE}{base(lang)}{p}</loc>" + "".join(f'<xhtml:link rel="alternate" hreflang="{c}" href="{SITE}{base(c)}{p}"/>' for c in LANGS) + "</url>\n"
        for p in paths for lang in LANGS) + "".join(f"<url><loc>{SITE}/{p}</loc></url>\n" for p in alone)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + urls + "</urlset>\n")
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n")


if __name__ == "__main__":
    main()
