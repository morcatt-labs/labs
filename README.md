# Morcatt Labs website

The website of Morcatt Labs, served by GitHub Pages at https://labs.morcatt.com, in English, Romanian and Russian.

It shows the apps made by Morcatt Labs. Custom work is on https://morcatt.com.

Plain static HTML, CSS and a small script, with no tracking and no third-party fonts or scripts.

All the texts are in `content/apps.json`. `.github/site/build.py` writes every page from it and adds the latest release of each public repo. A GitHub Action runs it when the data changes and once a day. Edit the JSON, not the HTML pages.

```bash
python3 -I .github/site/build.py
```

How the site looks and why, and how to add an app: [DESIGN.md](DESIGN.md).

Contact: contact@morcatt.com
