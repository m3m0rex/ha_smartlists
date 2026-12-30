<p align="center"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/logo-readme.png" alt="SmartLists" height="96"></p>

# SmartLists – combined to-do lists for Home Assistant

🇩🇪 [Deutsche Version](README.de.md) · 🌐 [Website](https://ha-smartlists.com/) · 📖 [Wiki](https://github.com/m3m0rex/ha_smartlists/wiki) · 🔒 [Security](SECURITY.md) · 📝 [Changelog](CHANGELOG.md)

<p align="center"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/demo.gif" alt="Typing “Milk 2 l 1,19€ @REWE *Anna #organic”: SmartLists recognises quantity, price, store, person, tag and category and files the item under Chilled" width="640"></p>

Type `Milk 2 l 1,19€ @REWE *Anna #organic` – SmartLists recognises **quantity, price, store, person, tag and
category** while you type and files the item in the right place. (`@`, `*` and `#` are the defaults – you choose
the characters yourself.)

A standalone Home Assistant integration (HACS), independent of the app SmartLists Go.
It brings the app's key feature straight into Home Assistant: **merge several to-do lists into one
shared list** – e.g. Anna's and Max's shopping lists into one list "Weekly shop".

A combined list is a regular to-do entity (`todo.weekly_shop`). It works in the to-do view, on
dashboards, with voice assistants, in automations and in the app SmartLists Go.

> ℹ️ **The app SmartLists Go is not published yet.** Everything described here works without it – in
> Home Assistant, the card, the sidebar page and the official Home Assistant app. Parts that mention the app
> (pairing, connected devices, app notes, lists from the app) only matter once it is available.

> 📱 **Works directly with the official Home Assistant home-screen widgets!** Every SmartLists list is a
> real `todo.*` entity, so the **To-do list widget** of the Home Assistant companion app shows it on your
> Android or iOS home screen – quick access in the supermarket without opening anything (on Android you can
> even check items off right in the widget). See [Home screen widgets](#home-screen-widgets).

<p align="center"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/hero.svg" alt="SmartLists sidebar page with a combined list, categories, badges and prices"></p>

<table>
<tr>
<td width="62%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/input.svg" alt="Input with live preview and suggestions"><br><sub>One input field: quantity, unit, price, store and category are recognised while typing.</sub></td>
<td width="38%" valign="top" align="center"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/shopping-mode.svg" alt="Shopping mode on the phone" width="240"><br><sub>Shopping mode: large rows, store bar.</sub></td>
</tr>
</table>

🌍 **Help translate:** every language is one file – no programming needed. See [Translations](src/lang/README.md).

## Highlights

| | |
|---|---|
| 🧺 **Combine lists** | Anna's and Max's lists become one list "Weekly shop"; checking off acts on the original list. |
| ⌨️ **One input field** | Quantity, unit, price, store, person and tag are recognised while typing – by default `@store`, `*person`, `#tag`; the characters can be changed or switched off (naming convention). Suggestions and "bought often" per list. |
| 🗂️ **Categories** | Sorted like in the store – keyword packs in 7 languages, remembered corrections, aisle order per store; can be switched off per list. |
| 🛒 **Shopping mode** | Large rows (optional), tap the whole row to check off with a 3-second undo, store bar, store picked by zone. |
| 🔗 **Share** | With people in Home Assistant ("Who may do what?") or via **link / QR code** – optional password, notes on/off, optionally under an address of your own (reverse proxy, Cloudflared add-on) so your HA address stays private. |
| 📲 **As an app** | Save the sidebar page as an icon on the phone's home screen – opens a list straight in shopping mode. |

**New in 4.0:** new list design (count and size highlighted, tinted collapsible categories, badges below the name) ·
offers card [`custom:smartdiscounts-card`](https://github.com/m3m0rex/ha_smartdiscounts-card) (separate HACS repository) ·
offer hints in the list · watch list with notifications · currency and price history · editable share links ·
restructured settings · app **SmartLists Go** · groups on the integration page (own lists, combined lists, notes,
SmartLists Go) and sensors per list. From 3.9 nothing has to be changed – see
[Wiki → New in 4.0](https://github.com/m3m0rex/ha_smartlists/wiki/New-in-4.0).

**New in 3.9:** share links via Cloudflare Quick Tunnel or your own proxy · notes and meal plan as optional
*Extras* · shopping mode: tap the whole row, 3-second undo · app icon for the home screen · suggestions and
"bought often" per list · **plain lists** that remember nothing (e.g. hardware store) · categories off per list ·
app lists not yet taken over show up under *Repairs* · *Configure* of the integration links to the settings page ·
**offline shopping** with later sync · formatted text for the Android **Template widget** · Cloudflare Tunnel with a
**fixed address** · new **share window** with optional **password**, notes and "Who may do what?" · shared page with
search, sorting, offers and "shared until" · **long press deletes** in shopping mode (optional) · reset/bulk-delete
statistics and expenses · shopping **dashboard with one sub-page per list** · tidier toolbar with a **View** menu.

## Features

- Combine any to-do lists: Shopping List, Local To-do, Google Tasks, Bring!, CalDAV and others.
- **Check off, rename, edit description and delete** act directly on the source list.
- **New items** go to a default list of your choice.
- **"This combined list only" mode**: checkmarks stay in the combined list, source lists are left
  untouched (same as "local only" in the app).
- **Foreign lists**: items from other people's lists can only be checked off, not renamed or deleted.
- **Source as person**: items from `todo.peter` get the badge 👤 Peter in the card and the sidebar page
  (same as `*Peter`); filler words like "shopping list" are dropped. Can be turned off per list.
- **Show source**: `Milk · Anna` or `[Anna] Milk`, or off.
- **Sorting**: by list, by shopping category, open first, or alphabetical. Category detection uses
  **keyword packs**: built in are German (the app's pack, 6,500 terms, 1,049 products) plus starter
  packs for English, French, Spanish, Italian, Polish and Dutch (about 400 terms each). Several packs can be
  active at once, and admins can **upload their own packs** (JSON) in the card's gear menu →
  *Global* → *Categories*.
- Attributes for dashboards and automations: `open_items`, `completed_items`, `open_by_category`,
  `source_lists`, `unavailable_sources`.
- **Favourites, due dates and reminders**: mark an item as a favourite (it stands first), give it a due date with
  an optional time, let Home Assistant remind you, and enter it in a Home Assistant calendar. Overdue items and
  those due today are in a section of their own at the top.
- "Remove completed" (`todo.remove_completed_items`) works across all source lists.
- Updates automatically whenever a source list changes.

## Shared memory

Shared by all lists and all HA users, stored in `.storage/smartlists/learning`:

- **Remembered categories:** once an item is assigned to a category by hand, similar items follow
  ("Hafermilch" → chilled also matches "Hafermilch Barista" later). Order as in the app:
  remembered > learned > built-in pack > other.
- **History & suggestions:** frequently and recently bought items, items on the list and the
  products of the app's pack, plus the last used or usual unit. **Per list** by default (a combined list shows
  what was bought in its source lists); switchable to *from all lists* in the list's settings.
- **Plain list:** a list such as "Hardware store" can be marked as *plain list* – no categories, no suggestions,
  and SmartLists remembers nothing from it, so "wood" never shows up in another list. Categories alone can also
  be switched off per list.
- **Naming convention:** `@REWE` becomes a store badge (known stores in their brand colour), `*Anna`
  a person, `#organic` a tag. Admins choose which character means what. Tags stay in the item name,
  so other interfaces still show them as text.
- **Automations & voice:** "I'm at the store" notification, store reminder, recurring items, Assist sentences – see the [wiki](https://github.com/m3m0rex/ha_smartlists/wiki/Automations-and-voice).
- **Own lists with sharing:** lists with an owner, shared per person to view, check off or edit; existing to-do lists can be taken over with all items – see the [wiki](https://github.com/m3m0rex/ha_smartlists/wiki/Own-lists-and-sharing).
- **Connected devices:** every device with the app appears under *Settings → Global → Devices and notes* and as an HA device with *Last seen* and *App version* sensors.
- **Controls:** default for everyone (admin) → per user → optionally per device.
- **Shopping helpers:** aisle order per store/branch, prices & monthly expenses, templates/recipes with
  servings, barcode scan (Open Food Facts), statistics, notifications when others add items (to any notify service, notify entity or custom service such as Telegram), and
  **sharing a list via link or QR code** for people without an HA account – see the
  [wiki](https://github.com/m3m0rex/ha_smartlists/wiki/Shopping-helpers).
- **Select several items** to move, copy, check off or delete them at once; prices typed into the item
  text (`Milk 2 l 1,19€ @REWE`) are recognised.
- **Meal plan** (optional, *Settings → Global → Extras*; also as a tab on the sidebar page) with a calendar entity and optional **Mealie** import, **history per item**, a one-click
  **shopping dashboard** (one sub-page per list), **diagnostics** download and hints under **Repairs**.
- **Sharing:** with people in Home Assistant (view, check off, edit) or **via link / QR code** – only this list,
  limited in time, revocable. Links can use **an address of your own** – a reverse proxy or tunnel (e.g. the
  Cloudflared add-on) in front of Home Assistant that forwards only the share paths – instead of
  your Home Assistant address, so nobody you share with learns that address – see the
  [wiki](https://github.com/m3m0rex/ha_smartlists/wiki/Shopping-helpers#share-without-revealing-your-home-assistant-address).
  The share window (gear of the list) has the QR code, *May check off: No · Yes · Soft*, *May add items*, *Show notes*,
  an optional **password** (entered twice) and the validity, plus **"Who may do what?"** for people in Home Assistant
  (only people you add get access). People opening a link enter their name once, so your list shows "marked by Max
  (link)"; the shared page has search, sorting, offers and shows how long it is still shared. While a link is active
  the header shows 🌐 *shared on the web*; tap 👥 *shared* to see who it is shared with:

  <img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/share.svg" alt="Share window with QR code, permissions and expiry" width="620">

  <table><tr>
<td width="60%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/share-window.png" alt="Share window: QR code, may check off, may add, approval, notes, password, who may do what"><br><sub>Share window – rights, password and "Who may do what?".</sub></td>
<td width="40%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/shared-page.png" alt="Shared page: greeting, search, sorting, offer, pending approval, shared until"><br><sub>Shared page for people without an account.</sub></td>
</tr></table>

- **Settings in one place:** general settings with areas (*For me*, *Global* for admins, *Insights*) and a
  separate settings window per list – see the [wiki](https://github.com/m3m0rex/ha_smartlists/wiki/Settings).

  <img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/settings.svg" alt="General settings with areas and two columns">

Quantities are stored in the name, as in the app ("Milch 2 l @REWE"). "2 kg apples" is recognised
while typing, too.

**Extras – optional, off for beginners:** **notes** (note lists as their own 📝 section), the **meal plan** and
**statistics and expenses** are not needed to get started. The setup assistant leaves them off; switch them on any time under
*Settings → Global → Extras*.

## Home screen widgets

SmartLists lists – combined lists, own lists, everything you see in SmartLists – are ordinary to-do
entities. The official Home Assistant companion apps therefore show them in their **To-do list widget**,
no extra setup in SmartLists needed:

- **Android:** long-press the home screen → *Widgets* → *Home Assistant* → **To-do list**, pick e.g.
  `todo.weekly_shop`. Items can be checked off right in the widget.
- **iOS / iPadOS:** home screen → *Edit* → *Add widget* → *Home Assistant* → **To-do List**, choose the list.
- **Nicer on Android:** use the app's **Template** widget with `{{ state_attr('todo.weekly_shop', 'widget') }}` –
  SmartLists provides the list ready-formatted (categories, coloured store/person/tag badges, quantities). See the
  [wiki](https://github.com/m3m0rex/ha_smartlists/wiki/Card#home-screen-widgets).

See the companion app docs for [Android widgets](https://companion.home-assistant.io/docs/integrations/android-widgets/)
and [iOS widgets](https://companion.home-assistant.io/docs/integrations/ios-widgets/). The widget shows the
plain item text (e.g. `Milk 2 l @REWE`); badges, categories and the shopping mode are in the card, the sidebar
page and the HA SmartLists app.

## Sidebar page "SmartLists"

After setup there is a **SmartLists** entry in the HA sidebar: all to-do lists (combined lists first)
as tabs, each shown like the card (badges, categories, stepper, search, shopping mode) – no dashboard
needed. The toolbar is kept short (☰ ＋ ◫ 📊 ⚙): **◫ View** switches between **one list** and **several lists side
by side** (any number, wrapping into rows), turns on the **wide** layout and changes the order of the lists; with several lists you can **drag items** from one list to another with the
mouse (Ctrl = copy). Home Assistant's built-in to-do page shows items as plain text only
("Milch 2 l @REWE"). Hide the entry like any other via *Edit sidebar*.

📲 **As an app on the home screen, without installing anything:** in the gear of a list, *Install / instructions*
saves an icon that opens that list directly – optionally straight in shopping mode, full screen (*Install* in Chrome,
*Share → Add to Home Screen* in Safari). See the [wiki](https://github.com/m3m0rex/ha_smartlists/wiki/Sidebar-page).

<table>
<tr>
<td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/mealplan.svg" alt="Meal plan tab"><br><sub>Tab <b>Meal plan</b> (optional extra): dishes per day, ingredients to the list in one go.</sub></td>
<td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/notes.svg" alt="Notes of the app as note cards"><br><sub><b>Notes</b> of the app as note cards – only for their owner (optional extra).</sub></td>
</tr>
</table>

## Lovelace card `custom:smartlists-card`

Loaded automatically by the integration (no dashboard resource needed).

<table>
<tr><td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/card-list.svg" alt="Standard list"><br><b>Standard list</b> · default</td><td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/card-tiles.svg" alt="Tiles"><br><b>Tiles</b> · <code>view: tiles</code></td></tr>
<tr><td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/card-mini.svg" alt="Mini tile"><br><b>Mini tile</b> · <code>view: mini</code></td><td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/card-store.svg" alt="Store card"><br><b>Store card</b> · <code>filter_store</code> + <code>start_shopping</code></td></tr>
<tr><td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/card-columns.svg" alt="Several lists"><br><b>Several lists</b> · <code>entities</code> + <code>layout: columns</code></td><td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/card-mealplan.svg" alt="Meal plan"><br><b>Meal plan</b> · <code>view: mealplan</code></td></tr>
<tr><td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/card-stats.svg" alt="Statistics"><br><b>Statistics</b> · <code>settings_only</code> + <code>settings_scope: stats</code></td><td width="50%" valign="top"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/card-readonly.svg" alt="View only"><br><b>View only</b> · <code>show_add: false</code> …</td></tr>
</table>

The YAML for each example is in the [wiki → Card](https://github.com/m3m0rex/ha_smartlists/wiki/Card#examples).

```yaml
type: custom:smartlists-card
entity: todo.weekly_shop
```

The visual editor starts simple – **preset**, list, title, view, sort – and groups everything else in six
sections by purpose. Presets: family shopping, kitchen tablet, in the store, view only, compact
dashboard tile.

| Option | Values |
|---|---|
| `entity` / `entities` | one list, or several lists in one card |
| `layout` | `tabs` · `columns` · `stack` (several lists) |
| `view` | `list` · `tiles` (big tiles, e.g. kitchen tablet) · `mini` (summary tile, tap to open) |
| `sort` | `category` · `alpha` · `added` · `list` |
| `filter_store`, `filter_person`, `filter_tag` | only items with `@REWE`, `*Anna`, `#bio` (comma-separated); new items get the tag automatically |
| `filter_store_untagged` | with `filter_store`: also show items without any store (default `false`) |
| `filter_category`, `filter_offers` | only these categories / only offers from the app |
| `show_filter_chips` | filter bar with the stores, persons and tags currently on the list |
| `density`, `font_scale`, `radius`, `accent_color` | row height, text size, corner radius, accent colour |
| `drag_drop` | drag items into another list (move, Ctrl = copy) or reorder (sort "added") |
| `show_*` | every element of header, input and list can be hidden |

Themes and card-mod can use the CSS variables `--smartlists-accent`, `--smartlists-radius`,
`--smartlists-row-height` and `--smartlists-tile-size`.

Search (also by store, person, note and category; "apfel" finds "Äpfel"), quantity stepper − +,
a single input with live preview and suggestions, "frequently bought", category picker, offers from the
app (store, price, valid until), long press → menu (edit, move, copy, category, delete), shopping mode,
↶ undo, import from an HA to-do list or as text.

### Status

The card works with combined SmartLists lists **and every regular to-do list** (Shopping List, Local
To-do, Google Tasks, Bring!, …). Allowed is whatever the list itself supports; in combined lists,
items from foreign sources can only be checked off. Changes from other devices appear live.

### Interface for the app

*(The app is not published yet.)*

The HA SmartLists app can pair with the integration (`smartlists/info`) and then shows the same badges,
categories and suggestions. All commands, responses and the text format:
[docs/app-api.md](docs/app-api.md).

The category pack is generated from the app's pack: `python scripts/build_categories.py` (looks for the
app in the sibling folder `shopping_manager_app`).

## Installation

### Via HACS

SmartLists is in the HACS default store.

1. Open HACS and search for **SmartLists**
   ([open it directly](https://my.home-assistant.io/redirect/hacs_repository/?owner=m3m0rex&repository=ha_smartlists&category=integration)).
2. Download it and restart Home Assistant.
3. *Settings → Devices & services → Add integration → SmartLists*

Not listed yet in your HACS? Add `https://github.com/m3m0rex/ha_smartlists` under ⋮ → *Custom repositories*, type
**Integration**.

### Manual

Copy the folder `custom_components/smartlists` to `/config/custom_components/smartlists` and restart
Home Assistant.

## Setup

<p align="center"><img src="https://raw.githubusercontent.com/m3m0rex/ha_smartlists/main/docs/images/setup.gif" alt="Setup assistant: lists, stores, notation, language, people, extras, done" width="560"></p>

On first opening, a **setup assistant** guides admins through lists, stores, notation, language,
people and extras – see the [wiki](https://github.com/m3m0rex/ha_smartlists/wiki/Setup#setup-assistant).
It can be run again any time (also linked under *Configure* of the integration), optionally **starting from scratch** (reset settings, learned data, share
links or combined lists – to-do lists are never deleted).

*Settings → Devices & services → Integrations → Add integration → **SmartLists***

SmartLists is set up once. The Lovelace card and the sidebar page are available right away, and the
integration offers:

- **"Add combined list"** – name, lists, default list, mode, source display, sorting, foreign lists,
  source as person. Each list can be changed or deleted later via ⋮ → *Reconfigure*.
- **"Configure"** – *Run setup again / start from scratch* and **Open settings**, which jumps to the settings
  on the SmartLists page (`/smartlists?settings=global`). All global settings – naming convention, controls
  for everyone, categories and history, stores, sharing, extras … – are there.

Personal differences (per user, or on one device only) are set by everyone themselves via the gear
icon in the card; admins can change the global settings there as well – both show the same values.

**Lists of the app** (`todo.ha_smartlists_*`) that are not SmartLists lists yet show up under
*Settings → Repairs*; *Fix* takes them over as own lists (the old list stays).

**Updating from 1.1:** existing SmartLists helpers are moved automatically to lists under the single
"SmartLists" entry on first start. entity_id, dashboards, automations and local checkmarks are kept.

## Notes

- Combined lists cannot be nested (protection against loops).
- In "this combined list only" mode the local checkmarks are stored in Home Assistant
  (`.storage/smartlists/<id>`) and removed together with the integration.
- Items without a unique ID (very old integrations) are skipped.
- Requires Home Assistant 2025.3 or newer (sub-entries for the lists).
- The user interface (card, sidebar page, setup dialogs, Assist sentences) is available in German, English,
  French, Spanish, Italian, Polish and Dutch. Category names follow the Home Assistant language.

## License

MIT – see [LICENSE](LICENSE). The app SmartLists Go is a separate project with its own license.

## Legal notice

[Legal notice (Impressum)](https://ha-smartlists.com/en/legal-notice/) · [Privacy policy](https://ha-smartlists.com/en/privacy/)

## Structure

```
hacs.json
custom_components/smartlists/
  manifest.json      metadata (type: service, single instance)
  __init__.py        setup/unload, card and sidebar page, migration from 1.1
  config_flow.py     setup, combined lists (sub-entries), configure menu
  todo.py            to-do entities: combined lists and own lists
  categories.py/json category pack (generated from the app, with products + units)
  itemtext.py        parse item text: quantity, unit, tags (@REWE …)
  learning.py        memory: categories, history (per list), suggestions, tag rules, controls
  own.py             own lists: roles and permissions
  own_groups.py      own lists grouped per owner (one entry per owner), move of old entries
  automation.py      shopping event, get_items, Assist intents, due items
  lists.py           read/change lists (combined and regular to-do lists)
  shares.py, public.py   share links; public address for links
  features.py        extras (notes, meal plan)
  pwa.py             web-app manifest for the home-screen icon
  repairs.py         hints and fixes under Settings → Repairs
  websocket.py       commands for card and app (see docs/app-api.md)
  www/smartlists-card.js   Lovelace card and sidebar page
  texts/, translations/, strings.json   texts, generated from src/lang/<language>.json
  packs/                        built-in keyword packs (one JSON per language)
blueprints/automation/smartlists/   ready-made automations
tests/                          tests (pytest, no HA needed)
scripts/build_categories.py     generate categories.json from the app's pack
scripts/make_demo_gif.py        generate the demo GIF at the top of this README
```
