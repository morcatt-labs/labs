# Design of labs.morcatt.com

The page says one thing: look what we made. It shows the apps, what each one does and where to get it. It sells no services; those are on morcatt.com. The only request is to write to us with a question or a bug.

## The idea

A black cat holds a flask. Out of the flask come drops of liquid, and each drop is an app. Press one and the page goes to that app. There, the apps change in place: the screens close into a stack, the stack turns on its edge and away, and the next app's screens open out in depth. Nobody scrolls from one app to the next.

## Colors

| Name | Value | Used for |
| --- | --- | --- |
| `--bg` | `#14161a` | page |
| `--surface` | `#1d2026` | the address in the install steps |
| `--text` | `#eef0f3` | text, 15.9:1 on the page |
| `--text-2` | `#a9b1ba` | secondary text, 8.4:1 on the page |
| `--accent` | `#3fd08a` | buttons, underlines, focus, 9.1:1 on the page |
| `--accent-hover` | `#5fdc9f` | button under the pointer |
| `--accent-press` | `#39b97c` | button pressed |
| `--on-accent` | `#14161a` | text on a button |
| `--line` | `rgb(238 240 243 / .2)` | edge of a screenshot |

Each app also has a `glow` color in `content/apps.json`. It lights the space behind its screens at 26% and colors the sides of its icon. It never carries text.

No blue as a site color, no grid background, no dotted labels.

## Type

The system font, one family. `ui-monospace` only for an address to type in.

| Use | Size | Line | Spacing |
| --- | --- | --- | --- |
| First title | `clamp(2.75rem, 6.2vw, 5.375rem)`, Russian `clamp(2.375rem, 5.2vw, 4.5rem)` | 1 | -.045em |
| App name | `clamp(2.5rem, 4.8vw, 4rem)` | 1.02 | -.04em |
| Section title | `clamp(2rem, 4.4vw, 3.25rem)` | 1.06 | -.03em |
| What an app does | 1.375rem, phone 1.25rem | 1.38 | -.01em |
| Text | 1.0625rem | 1.55 | 0 |
| Smallest text | .9375rem | 1.4 | 0 |

Lines of text stay under 75 characters.

## Space and shape

- Width 1264px, with 32px at the sides, 24px on a phone. The phone layout starts at 860px.
- Buttons: 52px high, radius 26px. The second choice, "Details", has the same shape next to the first, with an outline instead of the fill. App buttons: 60px high, radius 30px. Everything that can be pressed is at least 44px high.
- Screenshots: radius 16px, or 1.6% of the scene's width in the 3D scene. A phone is a body with a metal edge, buttons and a camera. The screenshot is a whole phone screen, 9:19.5, with its own status bar; CSS only adds the camera. Under the pointer the edge of the body itself turns green, not a separate outline.
- App icons: radius 24%. An icon that is a stamp has `"square": true` and stays square.

## The logo and the cat

- The logo is the ribbon: `viewBox="16 22 68 56"`, arrow `#eef0f3`, its lower half at 56%, cursor `#3fd08a`. It is in the header, the favicon and the phone icon.
- The cat is a character, not a logo. It is drawn in `.github/site/cat.svg` and appears twice: whole, with the flask, on the first screen, and looking over the edge above the email address.

### The cat's moods

Its eyes, head and ears follow the pointer. The mood depends on what the pointer does.

| Mood | When | Face |
| --- | --- | --- |
| calm | by default | narrow pupils |
| curious | the pointer is on a link or a button | wide pupils, ears forward, head tilted |
| surprised | the pointer moves very fast, for .7 s | round eyes, open mouth |
| happy | the pointer is on its face | eyes closed in an arc, bigger smile, faster tail |
| sleepy | nothing moves for 8 s | half-closed eyes |
| asleep | nothing moves for 16 s | closed eyes, head down |

It blinks every 2.4 to 6 seconds and winks when an app is chosen. On a phone it looks around by itself and at the last place touched. With the keyboard, it looks at the control in focus.

## Effects

| Effect | How | Limits |
| --- | --- | --- |
| Drops and liquid | one WebGL shader on `#sea`; the drops run from the pointer and stick together | up to 16 drops; pixel ratio at most 1.35, on a phone 1 and every other frame; stops when out of view |
| Changing apps | CSS 3D transitions, .4 s each, at most .1 s apart | works with buttons, arrow keys, swipe and `#cattport` addresses |
| Leaning screens | the scene turns up to 13° towards the pointer; on a phone it sways 5° | only the open app moves |
| Cards off the glass | the cards of a phone screen rise in .7s and leave a hole behind; soft shapes float around the phones | the cards are slices of the same screenshot, not other pictures |
| New version | in the "New in" card a small object, a NAS, a sheet or a shield (`art`), turns to face the reader, an old value gives way to the new one (`tile`) and the dot goes from red to green, tied to scrolling | only while `fresh.version` in the data is the newest release; the card hides itself after that. Without scroll timelines the dot is simply green |
| Arriving through a link with `#` | when the page has stopped moving, a drop falls at the end of that part's title, sends rings over the part and becomes the cursor from the logo, which blinks and goes away | under 2.6 s, once per arrival; never on back and forward, on the language sections or on "skip to content"; takes no clicks and doesn't move the page |
| Light and dark theme | a second shader pours the dark screenshot over the light one, and under the pointer | only on the page of an app that has a `pair` |

Rules for all of them:

- The normal cursor stays.
- The page is complete without them. Without JavaScript all the apps are shown one under the other. Without WebGL the drops are drawn with CSS.
- With "reduce motion" nothing moves by itself and apps change at once. The footer has a "Pause motion" button for everyone else, and the choice is remembered. It is a glass ball with liquid: pressed, the liquid turns to ice, the page stops and the cat falls asleep; pressed again, it thaws and the cat wakes up.
- The tilt and the turn are on separate elements (`.lean` and `.world`). Put together, the tilt restarts the turn at every frame.
- `.world`, `.lean` and `.slabs` don't take the pointer. If they did, the screens behind them couldn't be pressed.

## Texts

Short and plain, "we" for the lab, no jokes, no exclamation marks, no long dashes. No numbers that aren't on the app's own page. No fixed number of apps anywhere. English, Romanian and Russian say the same thing. In Russian, "вы" has a small letter. No person, city, country or continent.

Screenshots are real, with made-up data from the apps themselves. A CattSEO screen that shows the Pro edition says so.

## Official downloads and terms

A quiet row at the end of "How to install it", from `fine` in the data. The source of the downloads and what is allowed stay in sight; the certificate and the rest of the terms open on a press. The English text is the reference. Check the certificate against the published APK before changing it.

## Covers for shared links

Every page about an app has that app's cover, `assets/og-<app>-<language>.jpg`, 1200 by 630: the lab's mark, the icon, the name, the "what" sentence and one to three screens, on a glow in the app's color. The other pages have `assets/og.png`. When the "what" sentence or the screens change, the covers change too. A new app needs three. A CattSEO cover shows no Pro screen, because it has no place to say so.

## Pages to read

Privacy, support and documentation are plain pages with the same header and footer, text at most 760px wide and no effects except the cat.

- `cattdeck/privacy/` and `cattdeck/support/` have all three languages at one address, because the stores and the app open a single link. `#en`, `#ro` and `#ru` choose the language. Without JavaScript all three are shown.
- `cattseo/docs/` is only in English.
- Their text is in their own `index.html`, between the two `text` comments. Edit it there, then run the script.
- The names on the receipt come from `morcatt.com/cattdeck/support/`, where the donation server writes them. That page must keep its `supporters` block.
- Prices and the free and Pro table are in `content/apps.json`, under `editions`.

## Guides

A guide answers one question that people search for, such as Docker on a Synology NAS or an alternative to DS finder. It has its own address under the app, `cattdeck/<guide>/`, in all three languages.

- The text is in `content/apps.json`, under `guides`, and only says what the app really does. Each guide also says what the app doesn't do.
- Two pages never answer the same question. The page of the app itself answers "Synology app for Android".
- A comparison with another app follows that app's own documentation, and names the version and the day it was read.
- `seo` holds the title and the description of the app's page for search engines: a title of at most 60 characters, a description of at most 158.

## Adding an app

1. Put the icon in `img/<id>.webp` (256×256).
2. Put the screenshots in `img/shots/`: `<file>-800.webp` and `<file>-1400.webp`, or for a phone app `<file>-420.webp` and `<file>-720.webp`, 9:19.5, with `"phone": true` in the data, and `"dark": true` for a dark screen. With `"langs": true` there is one set for each language: `<file>-<language>-420.webp` and `<file>-<language>-720.webp`.
3. Add the app to `content/apps.json`, in all three languages.
4. Run `python3 -I .github/site/build.py`. It stops and says what is missing.

Two to four screens for a scene. The first one is in front. On a phone screen `"lift"` names the cards that rise off the glass, each as left, top, width, height, corner and depth, in pixels of the 720 px picture. They have the same place in every language.
