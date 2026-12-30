# Translations

Every language is **one file** in this folder: `de.json`, `en.json`, `fr.json` … It holds all texts of SmartLists.

You do not have to be a programmer to help. Texts are in quotation marks after the colon – only change that part:

```json
"cancel": "Cancel",
```

- Leave the name on the left (`"cancel"`) and everything in curly brackets (`{n}`, `{name}`) as it is.
- You do not have to translate everything. What is missing is shown in English.

## Without GitHub knowledge

1. Open the file of your language here on GitHub (new language: `en.json`) and download it (⭳ *Download raw file*).
2. Change it with any text editor. New language: rename the file to its two-letter code, e.g. `pt.json`, and write the
   name of the language at the very top: `"language": "Português"`.
3. [Open an issue](https://github.com/m3m0rex/ha_smartlists/issues/new) (a free GitHub account is needed) and drag the
   file into the text field. If GitHub does not accept it, rename it to `pt.txt`. The rest is done for you.

## With a pull request

Change or add the file in `src/lang/` and open the pull request; that is all. The checks tell you in plain words if a
name or a placeholder is wrong. Nothing has to be built.

## What is in the file

| Section | Shown where |
| --- | --- |
| `language` | name of the language in the settings |
| `card` | card, settings, sidebar page |
| `home_assistant` | setup and options in Home Assistant, names of sensors |
| `server` | error messages, notifications, voice answers, page for shared links, categories |

Two things are separate and optional, because they are not translations:

- **Word list** for recognising categories ("milk" → Chilled): `custom_components/smartlists/packs/<code>.json`.
  Without one, the English list is used; everyone can also upload their own in the settings.
- **Voice sentences** for Assist: `custom_components/smartlists/sentences/<code>.yaml`.

## For maintainers

`de.json` defines which texts exist. `python scripts/build_card.py` checks all files and generates
`www/lang/`, `translations/`, `strings.json` and `texts/` in `custom_components/smartlists/` – never edit those by hand.
