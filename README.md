# Morcatt Labs website

The website of Morcatt Labs, served by GitHub Pages at https://labs.morcatt.com.

Morcatt Labs makes apps for people who run their own NAS, home servers and websites: Cattdeck, Cattport, Perestroika and CattSEO. It is a Morcatt company: https://morcatt.com.

Plain static HTML and CSS, no tracking, no third-party fonts or scripts.

The product map on the home page is drawn from `content/projects.json` by `.github/site/build.py`, which also adds the latest release of each public repo. A GitHub Action runs it when the data changes and once a day. Edit the JSON, not the map in `index.html`.

Contact: contact@morcatt.com
