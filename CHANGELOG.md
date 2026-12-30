# Changelog

All notable changes to SmartLists are documented here.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), versioning follows [Semantic Versioning](https://semver.org/).


## [4.5.0] – 2026-12-30

### Added
- **Choose an offer while typing.** If there are matching offers for what you type (e.g. "Toast"), the suggestions show
  the item without an offer first and below it the three cheapest offers with store, price, price per unit and validity.
  An offer is only added when you tap it; Enter and ＋ always add the plain item. Needs the SmartDiscounts card.
- **Error messages in your language.** About 100 messages existed only in German; they are now available in all seven
  languages. The same goes for notifications about shared watch lists and offers.
- **Every language is one file** (`src/lang/<code>.json`) – a new language needs nothing else, and missing texts are shown in
  English. How to help without knowing GitHub: see [Translations](src/lang/README.md).

- **"Finish your last shopping?"** If the "in cart" total is from an earlier day and there are new items on the list, the
  card asks once a day whether to finish that shopping. *Later* hides the question for today.

### Changed
- **The offer hint on an item no longer names a store or price.** It showed the cheapest offer of all stores and looked
  as if that offer had been chosen. It now only says how many offers there are ("Offers: 3") – tap it to choose one.
- The default store of a list no longer limits which offers are suggested. A store written in the item (`@Store`) does.

### Fixed
- An item with a chosen offer no longer shows the default store of the list next to the store of the offer.
- Offers from next week's leaflet show "valid from" when choosing and on the item.
- **Import brings back everything the export contains** – also expenses, price history, meal plan, list settings, due
  dates and favourites. What belongs to a list is imported for lists that exist here; an expense is never doubled.
  Watch lists are personal and not part of the file.
- **The expenses sensor uses your currency** (it always said €); so do the text of an offer in Home Assistant's to-do view
  and watch list notifications. Their wording is no longer German for everyone.
- **Combined lists**: a price typed for a single item is now shown in the original list as well, finishing the shopping in
  the original list also resets the total in the combined one, and with "check off here only" purchases count for
  "Bought often".
- **Calendar**: the event of an item that is deleted outside of SmartLists is removed too.
- **Offers on the SmartLists page** appear right away. Until now they only showed up after a dashboard had been opened.
- Lists are recognised correctly at the start of Home Assistant. An error in the log ("calls async_dispatcher_send from a
  thread") stopped this after the first list.
- Prepared for coming versions of Home Assistant: outdated calls around devices and connected apps replaced; no more error in the log when
  lists are added or deleted.

## [4.4.1] – 2026-12-30

### Added
- **"Everything checked off – finish shopping?"** When nothing is open any more but the "in cart" total is still
  running, the list asks – also outside of shopping mode and until someone answers. *Finish* sets the total back to 0,
  *Later* hides the question until the next shopping. (Off if the "Shopping done" button is set to *never*.)

### Fixed
- **"Bought often" shows what you really buy often.** Items still standing under "Done" were left out, and items "due by
  your rhythm" always came first, even if nobody had bought them for months. The order is now by purchases; ⏰ is only a
  mark. What you have just bought is not suggested again right away.
- **Items are no longer lost when a list is added, shared or renamed.** SmartLists reloads after such a change; an item
  added to an own list in the second before was gone afterwards.
- **Home Assistant's built-in voice commands work with own lists** ("Add milk to my shopping list", "Check off milk").
  They were rejected with "not allowed". Home Assistant does not say who is speaking, so they count like an automation:
  adding and checking off is possible regardless of the shares of the list. Only lists exposed to Assist can be reached.
- **"Due" counts correctly.** Items checked off or deleted outside of SmartLists (Home Assistant's to-do view, voice, the
  list provider's app) and items of deleted lists no longer count as due.
- **"Remind me tomorrow"** on an overdue item now really means tomorrow, not the day after the old date.
- **Recurring items** are opened again later if their list is unavailable at that moment.
- **Approving an item from a share link**: if adding fails, the item keeps waiting instead of disappearing.
- **"Delete learned data"** now also deletes the price history, prices of single items, the item history and the price
  history of offers.
- **A new list with the name of a deleted one starts fresh** – no settings, prices or "bought often" from the old list.
  Changing the entity ID of a list in Home Assistant now keeps its settings.

## [4.4.0] – 2026-12-29

### Added
- **Dutch (Nederlands)**: card, settings, sidebar page, setup dialogs, share page, notifications, reminders and
  Assist sentences are now available in Dutch. With the UI language on *Automatic* Dutch Home Assistant
  installations switch to it by themselves; a language chosen explicitly stays as it is.
- **Dutch starter keyword pack** (~640 terms, ~260 products) for category detection. It is switched on by default only
  for new installations in Dutch; existing pack selections and custom packs (including your own Dutch ones) are kept
  unchanged – enable the built-in pack under ⚙ → *Global* → *Categories* if you want it.

## [4.3.2] – 2026-12-25

### Fixed
- **Menu on long press no longer reaches into the dashboard title** (#11). When there is room neither below nor
  above an item, the menu now opens on the side with more room, below Home Assistant's top bar, and scrolls – the
  item itself stays visible.

## [4.3.1] – 2026-12-25

### Fixed
- **Menu on long press stays on screen** (#11). For an item at the end of the list it no longer reaches over the
  next card or under the phone's navigation bar (e.g. Samsung): it opens above the item when there is no room below,
  and a long menu gets its own scroll bar.
- **Items no longer stay greyed out after the menu** (#12). On phones a long press also started the browser's drag,
  and the item stayed faded until the page was reloaded.

## [4.3.0] – 2026-12-15

### Added
- **Shared watch lists** (feature request #3). A watch list can be shared with everyone in the household or with
  chosen people (in the SmartDiscounts card 1.5: 👥 next to the watch list). They see it under their watch lists, can
  add and remove products and are notified about offers – each at their own notification targets.
  - The first time, they choose **Keep** or **Hide**; until they keep it, it sends them nothing.
  - Notifications can be switched off per shared list; hidden lists can be brought back at any time.
  - A shared list you kept can be your standard list (★), so new products go there.
  - Only the person who created the list (or an admin) can rename, share or delete it; they see who hid it.
  - New members get a message "Anna shared “Party” with you" at their own notification targets (only if they
    have watch list notifications switched on).

## [4.2.0] – 2026-12-15

### Added
- **Menu on long press, your way – also in shopping mode.** *For me → Controls → Menu entries* now has two tabs,
  *Normal* and *Shopping mode*. For every entry you choose *at the top*, *under "More"* or *off*, and move it with
  ↑ ↓. In shopping mode, a long press opens its own menu (by default: change amount, category, watch list, delete),
  deletes at once with undo, or does nothing – this replaces the switch "Long press deletes". Your previous choices
  are kept.
- **Change the amount right in the menu** (− / ＋), new menu entry *Change amount*.
- **Restore a backup in another Home Assistant.** Users there have new IDs, so restored lists belonged to nobody and
  watch lists were lost. Setting up SmartLists with such a backup now asks "Who is who?" (same names are
  preselected) and moves lists, shares, watch lists, notes and settings to the chosen users. If two people are
  assigned to the same user, their data is merged, nothing is lost.

### Changed
- **The card loads about a third less.** Only your language is loaded (from `smartlists-files/lang/`), not all six.
  English stays built in as a fallback.

### Fixed
- **"The offers card must be reinstalled" although it works.** The hint now also knows a card that was added by hand
  as a dashboard resource (only if its file exists), and still appears for YAML dashboards that use the card
  without it being installed.
- **Offers dated 29.02. without a year** no longer cause an error in the watch list check in years that are not
  leap years.

## [4.1.14] – 2026-12-14

### Fixed

- **Watch list check reads more stores correctly** (same rules as the SmartDiscounts card 1.3.47):
  - ALDI, NORMA and EDEKA: empty placeholders and offers at 0.00 € are left out, "valid until" given once for the
    whole sensor (also without a year) applies to every offer, ALDI Nord's `…_offers_next` counts as next week,
  - store names "Nahkauf", "ALDI Süd" and "ALDI Nord",
  - Grocery Deals sensors are left out, as they only copy offers from the store sensors.
- **No more "calls hass.async_create_task from a thread" error.** Updating the notes on the integration page ran
  outside Home Assistant's event loop; it now runs inside it.

### Changed

- **The list is much faster.** Only rows that changed are redrawn when you tick an entry, change an amount or the
  list reloads. On a mid-range phone this is about eight times faster with 180 entries.
- **Faster sorting by name.**

## [4.1.13] – 2026-12-12

### Fixed

- **Shopping mode counts only this trip:** "x/y in cart" counted every completed item of the list, so a list with
  200 old completed items showed "213/218 in cart" with only a few items open. It now counts the items checked since
  shopping mode was switched on (or since the last "Finish shopping", whichever is later) against those plus the open
  ones – e.g. "2/12 in cart". The progress bar and the "in cart" total follow the same rule. Per list and device:
  switching shopping mode off and on again (or reloading the page) within 30 minutes continues the same trip, a
  longer break – say on the way to the next store – starts a new one, and so does "Finish shopping".

## [4.1.12] – 2026-12-05

### Changed

- **Watch list terms: exact wording and hidden products.** The notification "is on offer" understands the same
  terms as the SmartDiscounts card: `"5,0 Original"` in quotes matches only this exact wording, `/-word` or
  `/-"two words"` leaves out offers containing it (`Pizza /-Fleischkäse`). A term may now be 240 characters long.
- **"Frequently bought" counts purchases.** The chips under the input used to count how often an item was
  *added*. Now an item counts when it is checked off, and it appears after two purchases on different days – per
  list, as before. Items that were only added and never checked off no longer show up there, so the row can be
  shorter after the update. Resetting "frequently bought" of a list resets this count as well.
- **Shorter item menu.** The menu of an entry starts with the five most used actions: rename, change category,
  favourite, watch list and due date. Move, copy, copy as text and history sit behind
  "More actions …"; delete stays visible as the last entry. "Select" left the item menu – selecting several
  entries is under *⋯ → Select several*. Which actions are offered at all is still set under *Settings → Operation*.

### Added

- **Home screen icon from the Home Assistant app (Android).** "Settings of this list" shows a section
  "Save as app on the home screen" inside the Companion app: it copies the address of the current page and opens
  the app settings, where "Manage shortcuts" creates the icon. The app offers no direct jump to the shortcuts, so
  the last two taps are described in the section.

## [4.1.11] – 2026-11-28

### Fixed

- **The card's accent colour no longer changes the settings.** With `accent_color` set (for example a dark colour),
  selected chips and links in the settings, the list settings and the setup wizard took that colour and became hard
  to read. The settings now always use the theme colour; the list keeps the card's accent colour.

## [4.1.10] – 2026-11-28

### Added

- **Card option `filter_store_untagged: true`:** with `filter_store`, items without any store are shown too. The
  SmartDiscounts card uses it when its shopping list is limited to its stores (`stores_list`).

## [4.1.9] – 2026-11-27

### Fixed

- **The count in the card header follows the card's filters.** With `filter_store`, another fixed filter or a chip in
  the filter bar, "19 open" counted every item of the list; it now counts only the items the card shows. The same
  goes for "x/y in cart" and the progress bar in shopping mode.

## [4.1.8] – 2026-11-27

### Fixed

- **Preview offers without a start date no longer start on Sunday** (watch list, offers in the card): they start on
  the first Monday after the store's current offers end, as in the SmartDiscounts card.

## [4.1.7] – 2026-11-27

### Added

- **Stores without `@` – for items added by voice** (Google Assistant, Gemini, Google Keep sync), where nobody can
  say "@". Both only apply when SmartLists reads the list; the item text is never changed, so nothing is written back
  to Google Keep or other synced lists.
  - **Store word in the item:** a store of the household (setup / "Stores & zones") written as a plain word counts
    as the item's store: "Milch Rewe" shows as "Milch" with the REWE badge, "Reis Go Asia" as "Reis" at Go-Asia.
    Known chains the household did not choose are not matched.
  - **Default store per list** ("Settings of this list"): items without a store count as items of this store – for
    filters, cards with `filter_store` and shopping mode. A combined list uses its own default store, otherwise the
    one of the item's source list.

## [4.1.6] – 2026-11-27

### Fixed

- **A card filtered to one store sorts by that store's aisle order.** The order set under "Stores & zones" was only
  used in shopping mode; a card with `filter_store: REWE` showed the categories in the default order. Shopping mode
  works as before.

## [4.1.5] – 2026-11-27

### Fixed

- **`@` suggestions start with the household's stores.** Stores chosen in the setup or added under "Stores & zones"
  come first, even before any item uses them; a newly added store was missing until it had been typed once. Known
  chains nobody chose only follow after them.
- **Store names with a space.** A store tag ends at the first space, so "Go Asia" could be added but not used in an
  item. Spaces now become a hyphen ("Go-Asia", used as `@Go-Asia`), the card says so when the store is added, and
  stores saved with a space before are converted once.

## [4.1.4] – 2026-11-27

### Changed

- **The input field of the card has a visible border when it is not focused.** On dark themes its background barely
  stood out from the card. Focused it keeps the accent colour.

## [4.1.3] – 2026-11-27

### Fixed

- **"Finish shopping" in a combined list also finishes it in the source lists.** Until now only the combined list
  started again at 0; each source list still showed the items as "in cart" (for example the list of the person
  you shopped for).

## [4.1.2] – 2026-11-26

### Added

- **Remove expired offers from completed items:** a button in the "Completed" row takes store, price and "expired
  since" off the completed items – the items stay. It only shows when there is something to remove.
- **Card option `clear_expired_done: true`** (visual editor) does the same by itself whenever the card loads the
  list. Open items keep their "expired" note.

### Changed

- **Visual editor regrouped by purpose:** "What the card shows", "Header", "Input and controls", "Completed",
  "Filters and several lists" and "Look" – each with the number of its settings. The switch "Show advanced options"
  is gone; every option is still there and existing cards do not change.

## [4.1.1] – 2026-11-26

### Changed

- **Repair hint for a missing SmartDiscounts card:** the card is in the HACS default store now – the hint says to
  search for it in HACS instead of adding a custom repository.

## [4.1.0] – 2026-11-25

### Security

- **SmartLists no longer starts programs or a server of its own for shared links.** The built-in Cloudflare
  tunnel (Quick Tunnel and tunnel with a fixed address) is gone: SmartLists no longer looks for a `cloudflared`
  file in `/config`, no longer makes it executable and no longer runs it. The separate share server on port 8126
  is gone as well – it ran outside Home Assistant's HTTP stack, so IP bans and TLS settings did not apply to it.
  Shared links are now always served by Home Assistant itself (`/smartlists-share/…`, `/api/smartlists/share/…`).

### Changed

- **Public address for links:** *Home Assistant address* or *Own proxy*. With your own proxy, a reverse proxy or
  tunnel in front of Home Assistant (e.g. the Cloudflared add-on, Caddy, nginx) forwards only the two share paths;
  the address you enter is used for new links. The wiki has examples, including `trusted_proxies`.
- **After the update:** if you used the Quick Tunnel, the tunnel with a fixed address or your own proxy, a notice
  under *Repairs* asks you to point the tunnel or proxy at Home Assistant and save the setting once. The address of
  a tunnel with a fixed address is kept; the Quick Tunnel had none, so no new links are created until you enter an
  address (never with your Home Assistant address instead). A stored tunnel token is deleted.

## [4.0.4] – 2026-11-21

### Fixed

- **An offer price counts per pack.** "2× Burger Buns" at 2,49 € now add up to 4,98 € (shown as "4,98 € · 2,49 €");
  before, the offer price was taken as the price for everything on the line. A size such as "2,5 kg" is not a count.
  The total below the list, the sensor "Estimated total" and the booked expenses follow.

## [4.0.3] – 2026-11-21

### Added

- **Offers from next week's preview** are marked on the item: "⏳ valid from 23.11." instead of "until …". The mark
  goes away on the day the offer starts. Needs SmartDiscounts 1.3.26 or newer, which writes the start date.
- **Preview sensors** (with "preview", "vorschau" or "next_week" in their name) count as next week's offers in the
  background too: without a start date they start the day after the store's current offers end, otherwise next
  Monday.

### Changed

- **Watch list:** an offer from the preview is only reported once it is valid.

### Fixed

- **Total below the list** left out an item whose offer price was only in its note.

## [4.0.2] – 2026-11-21

### Added

- **Card option `show_clear_done: false`** (visual editor: "Remove completed" button) hides the button that removes
  all completed items – e.g. on a shared tablet.

### Fixed

- **Ticking an item shows at once.** The check mark appears immediately; saving and reloading happen afterwards.
- **Long lists load faster.** The category of an item is remembered instead of being looked up in the word lists on
  every load – with 200 items that lookup took most of the time and held up Home Assistant meanwhile.

## [4.0.1] – 2026-11-18

### Fixed

- **Bonus offers in the list** (e.g. REWE Bonus) show "🎁 0,20 € Bonus" instead of "🏷️ Offer": you pay the normal
  price and get the credit in the store's app. Needs SmartDiscounts 1.3.11 or newer; offers added before have to be
  added again.

## [4.0.0] – 2026-11-18

> **⚠️ To be safe, create a Home Assistant backup before updating** (*Settings → System → Backups*).

The big update after 3.9. Lists, settings, learned categories and share links are kept. Overview with pictures:
[Wiki → New in 4.0](https://github.com/m3m0rex/ha_smartlists/wiki/New-in-4.0).

### ⚠️ Breaking changes

- **Files moved to `.storage/smartlists/`** (they used to be `smartlists.*` directly in `.storage`). This happens once
  on the first start.
- **Removing the integration deletes its files.** Only `.storage/smartlists/backups/` stays, and setting SmartLists up
  again offers to restore from it.
- **The online barcode lookup is off by default** and no lookup service is preselected. Switch it on under
  *Settings → Global → "Look up barcodes online"* if you used it.
- **A list that is part of a combined list cannot be deleted** – remove it from the combined list first.
- **Integration page:** own lists, combined lists, notes and connected apps are now one group each. Existing entries
  move there on start; entity IDs, names, icons and areas stay.

### Added

- **New list design:** count ("2×") before and size ("1 l") after the name, always highlighted; sizes without a space
  (`Milk 1l`, `4x 150g`) and "2x" anywhere are recognised. Categories are tinted bars that can be collapsed; store,
  tag, person, price and note sit as badges below the name (order and style configurable).
- **Offers:** the dashboard card [`custom:smartdiscounts-card`](https://github.com/m3m0rex/ha_smartdiscounts-card)
  (own repository, HACS type *Dashboard*) shows supermarket offers matched with your list. In the list a 🏷️ hint
  shows items on offer with store, price and end date; expired offers can be removed with one tap. Prices of offers
  are remembered in Home Assistant (▲ / ▼ in the card).
- **Watch list per user:** products you are waiting to see on offer; Home Assistant checks in the background and
  notifies the chosen phones, even with no dashboard open.
- **Prices:** household currency or an own symbol, price history per item (with a small chart), automatic fill-in
  of the last price can be switched off.
- **Favourites, due dates and reminders:** favourites stand at the top; items can be due (with time and repeat
  daily, weekly or monthly), are shown in a "Due" section, can go into a calendar and remind via the companion app
  with "Done" and "Remind me tomorrow".
- **Backups:** back up by hand with a report, automatic backup when the integration is removed, restore when setting
  up again; files of deleted lists are kept in `backups/deleted/`.
- **Copy as a normal to-do list** (*Settings → Backup*, with progress) – the way back if you remove SmartLists.
- **App SmartLists Go:** pairing, a device per phone with sensors, app backups per user, notes lists, offers with
  unit prices, bonus and product images, and watch lists.
- **Sensors** per list ("Open", "Last changed", "Next due", "Offers", "Estimated total"), for the household
  ("Expenses this month", "Due", "Last backup", "Problems") and per app device. Event `smartlists_item` for automations.
- **Error codes** (`SL-STORE-01` …) under *Settings → Info → Problems*; "Report a problem" is pre-filled and sends
  no personal data.
- **More:** "Copy as text", templates from "bought often" and checked items, lists of other services are marked,
  list name can be hidden, "Shopping done" only in shopping mode by default, editable share links (rights, duration,
  password).

### Changed

- **Settings** restructured into areas with an "Info" area at the end, better on the smartphone, six languages.
- **Shared page** (link / QR code) in the new design; the share window no longer cuts off on phones.
- **Categories** look at the end of a compound word ("Cocktail-Strauchtomaten" are tomatoes) and ignore hyphens.
- **Barcode lookup** identifies itself with the real version, backs off when asked, and SECURITY.md lists every
  outbound service with what it receives.

### Fixed

- Offline changes from the app or the PWA are no longer lost or doubled when they are sent later.
- Changing the owner of an own list keeps the entity's name, icon and area.
- Calendar events are removed when the item is ticked; "Remind me tomorrow" moves the event too.
- Deleting a list leaves no device or sensors behind on the integration page.

### For developers

- New WebSocket commands for the app (`smartlists/offers`, `smartlists/watch`, `smartlists/watch_set`,
  `smartlists/set_item_marks`, `smartlists/info` with counts and zones …); `smartlists/create_list` returns the
  `entity_id`. See `docs/app-api.md`.
- Card translations are one file per language in `src/lang/`.

## [3.9.24] – 2026-11-15

### Changed

- **Shared page: softly checked items get their own section** "✓ Marked" between the open items and "Done", so the
  open list only shows what still needs to be bought.

## [3.9.23] – 2026-11-15

### Fixed

- **Barcode lookup settings were not saved:** choosing other services (Open Beauty Facts, Open Pet Food Facts,
  Open Products Facts, UPCitemdb, own service), their order and the on/off switch reset after reloading – only the
  default Open Food Facts seemed to work. They are now stored and kept when other automation settings change.

## [3.9.22] – 2026-11-15

### Changed

- **Stores & zones shows only your stores** (from the setup assistant, used in items or linked to a zone).
  *＋ Store* adds another one later (e.g. EDEKA); unused ones can be removed with ✕.
- **Badges & colours → individual badges** shows only the household's stores (chosen in the setup assistant, used
  or customised) and people in use – no more unused known chains. Colouring a new store there (e.g. @EDEKA) also adds
  it under *Stores & zones*.

## [3.9.21] – 2026-11-15

### Added

- **Language of SmartLists independent of Home Assistant** (*For me → Language*): German, English, French,
  Spanish, Italian or Polish – or "Like Home Assistant". Saved per user and remembered on the device.
- **Notification targets as tiles:** devices and notify services are shown as tappable tiles with icon; several
  can be selected at once and added together. Targets already added are hidden from the picker.
- **"Frequently bought" per list:** ✎ next to the chips lets you remove single items (✕) or reset the whole row for
  this list ("Reset all", admins and the list owner). Other lists, categories and statistics are not affected; items
  come back once they are added again a few times. Lists set to "suggestions from all lists" reset everywhere.

### Changed

- **Long press in shopping mode asks before deleting** (same confirmation as the delete button).
- **Badges & colours → individual badges:** compact rows (badge + count); ✎ opens the settings of that badge,
  ● marks badges that were customised.
- **Tags are styled once for all** (*Per kind*); individual settings are only for stores and people. The list of
  individual badges shows only stores/people that are in use or customised.
- **Stores & zones:** one card per store with its zones listed below, ✕ to unlink, aisle order as a link and a
  full-width "＋ Zone" picker.
- **Cloudflare Tunnel:** the step-by-step help is collapsed until you tap "Show instructions".

### Fixed

- **Badges & colours:** the *Per kind* preview showed an individually customised badge instead of the kind's
  colours (e.g. tag preview stayed grey after choosing *filled* with red/yellow).
- **Naming convention:** each kind (store, person, tag) can only have one character – duplicate kinds can no
  longer be selected in the UI and are rejected by the server.

## [3.9.20] – 2026-11-15

### Added

- **"Additions need approval"** (optional per link, when *May add items* is on): items added via the link wait in
  a box "⏳ Waiting for approval" at the top of your list with ✓ accept / ✕ discard; only accepted items land in the
  list (marked "🔗 added by Max"). Visitors see their own suggestions as "waiting for approval" on the shared page.

### Security

- **Share link passwords: lockout after 10 wrong attempts** within 15 minutes – the link answers "too many" for
  15 minutes (on top of the existing slowdown). Guessing a password by brute force is no longer practical.
- **Password check no longer blocks Home Assistant:** the PBKDF2 check runs in a background thread, and a correct
  password is remembered for 10 minutes so the page's refresh every 20 s does not recompute it each time.
- **Password needed only once per device:** after the right password the device keeps an access key (not the
  password) until the link expires or is revoked – no more asking again in every new tab or after a restart.
- **Stricter Content-Security-Policy on the shared page:** only the page's own script may run (sha256 hash instead of
  `'unsafe-inline'`), so even injected markup could not execute code.

### Docs

- New pictures: animated **setup assistant** (`setup.gif` / `setup-de.gif`) in the README and wiki, the new **share
  window** and the **shared page** – generated by `scripts/make_doc_images.py`.

## [3.9.19] – 2026-11-15

### Changed

- **"Who may do what?"** replaces the long list of people in the share window: only people with access are listed,
  each with *View · Check off · Edit* and ✕ to remove access; *＋ Add person* picks from everyone else. Whoever is not
  added has no rights; owner and admins are shown with "all rights".
- Shared page: **footer shows how long the list is still shared** ("Shared until 26.11.2026, 14:33 (10 days left)"
  or "until the link is revoked") and a **sort** choice next to the search: category (store order), store, A–Z or as
  added – remembered on that device.
- Share window: the row is now called **"May check off: No · Yes · Soft"**.
- **Tidier toolbar on the SmartLists page** (fits on phones): ☰ SmartLists ＋ ◫ 📊 ⚙. **◫ View** opens a small menu
  with switches *Several lists side by side* and *Wide layout* and *Change order of the lists*. **📲 Save as app**
  moved into the settings of a list (gear of the list → *Install / instructions*), since the icon always opens that list.
- Shared page greets by name ("Hello Anna · change") instead of "you are Anna".
- Shared page: sorting is a round button with a small menu (✓ at the current choice) instead of a select box.
- Share link password has to be **entered twice**; "✓ Passwords match" / "✗ do not match" is shown and the link can
  only be created when both are the same.

## [3.9.18] – 2026-11-15

### Fixed

- Share window in the list settings: in the narrow column the password field squeezed its label into one letter
  per line. The settings now move below the QR code when there is not enough room, and long labels wrap normally.
- Share help text no longer says "without notes" – notes can be allowed per link since 3.9.17.

## [3.9.17] – 2026-11-15

### Added

- **New share window:** QR code on the left, on the right *May check off* (No · Yes · Soft), *May add items*,
  **Show notes**, an optional **password**, *Valid for*, then the link with *Copy*, *Share* and *Revoke*; below the
  active links and – for own lists – the **people in Home Assistant** with their role, all in one place.
- **Password for share links:** whoever opens the link has to enter it (stored only as a PBKDF2 hash; wrong attempts
  are slowed down). **Notes** can be shown on the shared page per link (offers are always shown).
- **Shared page:** 🔍 search (expands at the top), the add field is now at the top, and items added via a link
  show "🔗 added by Max" there too.
- **Shopping mode: long press deletes** (optional, *For me → Shopping and scanning*), with an undo bar.
- **Shopping dashboard with one sub-page per list** (*Create dashboard*): every list gets its own view with its
  own address (`/smartlists-shopping/einkauf`, …), combined lists first, plus meal plan and statistics if switched
  on; more than 12 lists share a view "More". Creating it again updates it.
- **Statistics and expenses:** select several entries and remove them, or reset completely – *Reset statistics*
  (purchases and rhythm; suggestions stay) and *Delete all bookings* (admins: all, others: their own).

### Fixed

- Card with several lists in tabs (`layout: tabs`, e.g. the old shopping dashboard): choosing another tab did not
  change the list shown.

## [3.9.16] – 2026-11-14

### Fixed

- **Shared list page: offers were missing.** Items with an offer (from the app or an offers card) now show it like the
  card – store, 🏷️ Offer, price, old price, discount and "until 14.11." – and a price in the item text
  ("… - 0,99 €") is shown, too. Only the offer is taken from the note, never the note text itself.
- **Typing was sometimes interrupted by a refresh.** The card and the sidebar page no longer redraw in the
  background while an input field has the focus (also when it is still empty) or the input contains text; the
  update follows once you are done. The shared page no longer reloads every 20 seconds while someone is typing.

## [3.9.15] – 2026-11-14

### Changed

- *Public address → Cloudflare Tunnel (fixed address)*: the setting now shows a numbered step-by-step guide (where
  to click in the Cloudflare dashboard – incl. the new "Add route → Published application" – which values to enter,
  how to test) instead of a single paragraph, and says that Cloudflare creates the subdomain automatically.

## [3.9.14] – 2026-11-14

### Added

- Links to the new website [ha-smartlists.com](https://ha-smartlists.com/): in the README (both languages), on the wiki home page and in the
  settings of the card/sidebar page (next to "Wiki").

## [3.9.13] – 2026-11-14

### Added

- **Offline shopping:** no signal in the store? The card and the sidebar page keep the list on the device and go on
  working – check off, reopen, add, edit and delete are collected locally (header shows "📴 offline · 3") and sent in
  order as soon as Home Assistant is reachable again. Items added offline and then checked off are handled, items
  deleted by someone else meanwhile are skipped with a hint. Works while the page stays open; collected changes
  survive a reload and are sent the next time the list is opened with a connection.
- **Nicer home-screen widget on Android:** every SmartLists list (combined and own) has the attribute `widget` with
  ready-formatted text – grouped by category, store/person/tag in colour, quantities – for the *Template* widget of
  the Home Assistant app: `{{ state_attr('todo.weekly_shop', 'widget') }}`. Not stored in the recorder.

## [3.9.12] – 2026-11-14

### Added

- **Cloudflare Tunnel with a fixed address** (*Sharing and permissions → Public address → Cloudflare Tunnel (fixed
  address)*): create a tunnel once in the Cloudflare dashboard (public hostname e.g. `list.yourdomain.com` →
  `http://localhost:8126`), paste its token here – SmartLists runs the existing cloudflared with it. Unlike the Quick
  Tunnel the address stays the same after restarts, so links keep working. The token is passed as an environment
  variable, stays in Home Assistant and is never sent back to the browser. Needs a free Cloudflare account and a
  domain on Cloudflare.

## [3.9.11] – 2026-11-14

### Added

- **Statistics and expenses are an optional extra** (*Settings → Global → Extras*), off by default in the setup
  assistant like notes and the meal plan. Off hides 📊 on the sidebar page, the *Insights* area, the dashboard view
  and disables the sensor "Expenses this month"; counting and booking continue in the background, so nothing is
  lost when you switch it on later. Existing installations keep it on.
- **Names on shared links:** a link is often sent to several friends. Before the list opens, the shared page now
  asks for a first name (**required** to check off or add; remembered long-term on that device – browser storage plus a cookie for the
  share pages, about 400 days – and changeable). It appears in the list as
  "✓ marked by Max (link)" / "🔗 added by Max via link", on the shared page and in the item history. Links that
  only allow viewing do not ask.
- **Share links: "soft" check and add.** The levels are now *view only* · *"soft" check* · *"soft" check and add* ·
  *check off and add* – one choice when creating a link, and the same four as the admin's limit (*A link may at
  most*). Items added via a link are marked **🔗 added via link** in the list.

### Fixed

- **Editing an item: typing `@R` now offers `@REWE`** (and persons/tags) like the input field – arrow keys, Tab or
  Enter take a suggestion, Esc closes only the suggestions.
- **Statistics "bought most often" counted items that were only added**, never checked off. Bought now means
  checked off (from the card, the app, Home Assistant or a shared link); a mistap that is reopened within
  10 minutes does not count. Earlier check-offs are taken over once from the item history.
- **Category detection → edit keywords: the search sometimes kept showing old results.** Results now filter
  immediately while typing, late answers of an older search are ignored, and the search also reacts to the clear
  button and to keyboards that do not send every input event.

## [3.9.10] – 2026-11-14

### Added

- **"🌐 shared on the web" in the list header** as long as a share link of that list is valid (with the number of
  links if there are several). Tap it to open the list settings with the links (view, revoke). A list that is only
  yours no longer says "🔒 private" while a link is active.

## [3.9.9] – 2026-11-14

### Changed

- **Shared lists look like in Home Assistant:** the page behind a share link shows the item name with **store,
  person and tag badges** in the household's colours and styles, the **quantity** on the right and the items
  **grouped by category** in store order (as in the card) – instead of the raw text `… @REWE #bio *max`. Lists
  sorted otherwise, plain lists and lists without categories are shown without groups. Still no notes, prices,
  entities or users on that page.

## [3.9.8] – 2026-11-14

### Fixed

- **Quick Tunnel: "cloudflared could not be started: Exec format error"** now explains what is wrong. SmartLists
  looks into the file itself (not only its name) and says whether it is built for another processor (e.g. amd64
  instead of arm64), is the Windows or macOS version, an archive (.tgz/.zip/.deb) or a saved web page – and which
  file this system needs. Such a file is no longer started at all.

## [3.9.7] – 2026-11-14

### Fixed

- **"The card is outdated – reload the page" was shown permanently** since 3.9.0: the card's own version number had
  not been raised together with the integration's. A new test now fails if the two ever differ again.
- **Quick Tunnel: cloudflared was not found** although it was there. SmartLists now also finds the file under its
  original name (`cloudflared-linux-arm64` / `-amd64`, no renaming needed) and inside a folder `cloudflared`
  (also nested, e.g. `/config/cloudflared/config/bin/cloudflared`). A file for another processor type is reported
  as such instead of "missing". The hint names the right file for your system and lists the folders clearly.
- After putting cloudflared in place the tunnel starts by itself when the setting is opened – no need to press
  *Save* again.

## [3.9.6] – 2026-11-14

### Added

- Tap **👥 shared** in the list header to see who the list is shared with and with which rights (read only;
  changing stays in the gear of the list).
- README: animated demo at the top (typing `Milk 2 l 1,19€ @REWE *Anna #organic` → store, person and tag badges,
  price and category), a highlights table and the 3.9 changes; all existing sections and images stay. The GIF is generated by `scripts/make_demo_gif.py` (English and German).

### Fixed

- *Origin badges → colour per source list* in the list window: the colour pickers were squeezed into thin lines.
- Sidebar page: list chips no longer repeat the group name – "Liste Max" under *Lists* is shown as "Max" (also
  "HA Smartlists …" and "Notes …" prefixes). Lists taken over from the app with a German/Polish/Spanish/Italian
  "Liste/Lista …" name get the plain name, too.
- Wiki: references to the old *Configure* menu point to the general settings now.
- README and wiki state that the HA SmartLists Android app is not published yet (everything works without it).

## [3.9.5] – 2026-11-14

### Added

- **Plain list** (*⋯ → Settings of this list → Plain list*), e.g. for the hardware store: no categories, no
  suggestions or "bought often", no remembered words, units or prices. SmartLists remembers **nothing** from such
  a list – "wood" typed there never shows up in any other list, not even in lists set to *from all lists*. A price
  typed into the text stays in the text. Badges and quantities still work. Also works for a combined list.

## [3.9.4] – 2026-11-14

### Added

- **Categories off per list** (*⋯ → Settings of this list → Categories automatically*): no category groups,
  symbols or category sort for that list – and none while typing (no category chip, no picker).
- **"Bought often" and suggestions per list** (*… → Bought often & suggestions*): by default only what was
  added to **this** list; a **combined list** shows what was bought in its **source lists**; or switch a list to
  *from all lists*. SmartLists now counts per list where an item was added. History from before 3.9.4 has no
  list and keeps appearing everywhere, so nothing disappears. Due items (and *add due items automatically*)
  follow the same scope.

### Changed

- *Settings → Devices & services → SmartLists → Configure* only shows **Run setup again / start from scratch** and
  **Open settings**, which jumps to the settings on the SmartLists page (`/smartlists?settings=global`) – everything
  is there, complete and searchable.

### Fixed

- Items added to an own list from the card were counted twice in the history.

## [3.9.3] – 2026-11-14

### Added

- **Sidebar page as an app on the home screen (PWA):** 📲 in the toolbar → pick a list and "open straight in
  shopping mode" → *Install* (Chrome/Edge) or the steps shown for Android and iPhone. The icon opens
  `/smartlists?app=1&list=…&shopping=1` full screen, no extra app needed. On the page SmartLists swaps the
  web-app manifest for its own (name, icon, start list) and restores Home Assistant's when you leave. Hidden in the
  companion app and when already running as an app.
- **Stores & zones: warning for a duplicate zone name.** Creating a zone whose name already exists (e.g. a second
  "REWE") asks: keep the name or rename the new zone. Zones with the same name are shown with their entity ID.

### Fixed

- **Sidebar page sometimes showed a different list than the one chosen.** While Home Assistant or the
  integration was (re)loading, the chosen list was briefly missing; the page then picked the first list and
  remembered that. Now the choice is kept and only the display falls back until the list is back.
- New zone with a name that already existed: the store was linked to the old zone instead of the new one.

## [3.9.2] – 2026-11-14

### Added

- **Repairs: app lists not yet taken over.** A list of the HA SmartLists app (`todo.ha_smartlists_*`, e.g. in
  Local To-do) that is not yet a SmartLists list now shows up under *Settings → Repairs*. **Fix** → choose the
  owner (suggested: the user who paired the app) → the list is taken over as an own SmartLists list with all
  items, notes and checkmarks. The old list stays unchanged, as with *Take over lists*. Note lists are not
  reported (they stay in Local To-do on purpose); lists already taken over – also before this version, matched by
  name – are not reported either. Ignoring the hint in Repairs works as usual.

## [3.9.1] – 2026-11-14

### Changed

- **Shopping mode: tap the whole row to check off** – editing is locked there, so a slip can no longer rename
  an item (no item menu via long press/double click, no edit, no quantity stepper, no dragging; an open edit is
  closed when shopping starts). Leave the shopping mode to edit.
- **Undo bar for 3 seconds** at the bottom after every check-off in shopping mode (also when checked items stay
  visible) – catches mistaps.
- *Large rows* in shopping mode stays switchable (*For me → Shopping and scanning*); the help text now says that
  off keeps the normal size.
- Public address for links: the port is optional – default 8126, *change* shows the field.

## [3.9.0] – 2026-11-14

### Added

- **Share links without revealing your Home Assistant address**: *Settings → Global → Sharing and permissions →
  Public address for links* – choose *Home Assistant address* (as before), **Cloudflare Quick Tunnel** or **own
  proxy / tunnel**. For the last two SmartLists runs a small server of its own (default port 8126) that serves
  only the share page and the share API – never Home Assistant itself. The tunnel uses an existing `cloudflared`
  (PATH, `/config/cloudflared`, `/config/bin/cloudflared`); SmartLists does **not** download it, the setting
  shows where to get it instead. If the chosen way is not ready, no link is created (no silent fallback to the
  HA address). Links whose tunnel address has changed since are marked in the card.
- **Extras** (*Settings → Global → Extras*): switch **notes** and the **meal plan** on or off. Meal plan off
  hides the sidebar tab, the ⋯ entry, the dashboard view and disables the calendar; planned dishes are kept.
- Docs: SmartLists lists work directly with the **home-screen to-do widgets** of the official Home Assistant
  apps (Android and iOS).

### Changed

- Setup assistant, step *Extras*: notes and meal plan are **off by default** for a tidy start (running the
  assistant again shows the current state). Existing installations keep their settings.
- The share page loads its data relative to its own address, so a proxy under a sub-path works.

## [3.8.3] – 2026-11-13

### Added

- **Each origin badge has its own colour**: every source list of a combined list gets a different colour
  automatically; change it per source list in the card (list window → *Origin badges*).
- **Items from other cards are recognised**: text such as `2x Butcher's Burger Buns (REWE) - 0,99 €` (written by
  e.g. the offers card `custom:discounts-card`) now shows quantity (`2x`), a store badge (`(REWE)`, known stores
  only) and the price (`- 0,99 €`, per piece) instead of plain text. The stored item text is not changed;
  editing shows the cleaned-up text.
- A price with a leading dash (`Cola - 1,5 €`) is recognised when typing, too.

### Changed

- *Origin badges* in the card's list window: changes are collected and saved with **Save** (before, every click
  saved and reloaded the list at once, so several source lists could not be picked in a row).
- The origin badge no longer shows a symbol (it looked like a "-") and leading/trailing separators in list names
  are dropped.

## [3.8.2] – 2026-11-13

### Added

- **Origin badges of combined lists** (the chip such as "Admin Angebote"): choose what it shows – the list name,
  the **owner** of the source list, or **"Owner List"** – and from **which source lists** there is a badge at all.
  Set when adding/configuring the combined list or in the card (list window → *Origin badges*; admins and the
  owner). The same text is used in Home Assistant's own to-do view. Default: unchanged (list name, all lists).

## [3.8.1] – 2026-11-13

### Fixed

- Validation (hassfest) failed on a translation key (`__all__`) of the owner selector added in 3.8.0; the key is
  now `everyone`. A new test checks all translation keys against the hassfest rules.

## [3.8.0] – 2026-11-13

### Added

- **Owner and sharing for combined lists**: choose an owner and who may edit, check off or only view – when
  adding/configuring a combined list, or in the card (gear → *Owner*, *Sharing*). Without an owner ("— everyone")
  a combined list stays visible and editable for everyone, as before. Enforced in card, sidebar page, app and for
  HA services. Combined lists taken over from the app now belong to the account the app is paired with.
- Card: admins and owners can change the owner of own lists in the list window (the list moves to the new owner's entry).

## [3.7.0] – 2026-11-13

### Changed

- **Own lists are grouped per owner** on the integration page: one entry "Own lists · Julia" with one device
  holding all her lists, instead of one entry per list. ⚙ on the entry → pick a list → rename, sharing, new
  owner (the list moves to that owner's entry) or delete. *Add own list*, the sidebar ＋, the setup assistant
  and *Take over lists* put new lists into the owner's entry automatically.
- Existing own lists are **moved automatically** on update – entity IDs, items, sharing, automations and
  dashboards stay the same. (If the Home Assistant version cannot move entities between entries, the lists
  stay as they are and keep working.)

## [3.6.1] – 2026-11-13

### Fixed

- **Own lists (incl. lists taken over): checking off, adding, renaming and deleting did nothing** on newer
  Home Assistant versions. HA now stores the time of the current request as a number instead of a date;
  the permission check failed on that. Both formats work now.

## [3.6.0] – 2026-11-13

### Added

- *Take over lists*: **note lists** (e.g. notes of the app in Local To-do) can be taken over too – *as notes*
  (new SmartLists note list owned by you, titles, texts and checkmarks; encrypted notes are copied as they are)
  or as a normal list. Other users' notes are not offered.

### Fixed

- Adding an **own SmartLists list** (e.g. one taken over from Local To-do) as a source of a combined list failed
  with "Combined lists cannot be nested". Only combined lists are blocked now – they are also no longer
  offered in the list picker.

## [3.5.2] – 2026-11-13

### Fixed

- **Taking over several lists at once**: only the first new list got its entity – the integration was reloaded
  once per new list and the reloads overlapped. Several changes in quick succession now cause a single reload.
  Lists already affected get their entities after reloading the integration (⋮ → *Reload*) or restarting HA.
- New lists taken over from the app get readable names ("HA Smartlists Angebote" → "Angebote",
  "ha_smartlists_list_barcodes" → "Barcodes").

## [3.5.1] – 2026-11-13

### Added

- Every SmartLists list now appears as a **device below its entry** on the integration page – combined lists
  with their source lists ("Combined from: …"), own lists as "Own list". *Visit* on the device opens the list
  directly on `/smartlists` (`/smartlists?list=todo.…`). Combined lists from the app stay linked to the app's device.

### Fixed

- Lists that were just created or taken over did not appear on `/smartlists` until the page was reloaded
  (the list overview was fetched while the integration was reloading and not refreshed afterwards).

### Changed

- Input field example is generic and per language ("e.g. 2 kg apples @Store", "z. B. 2 kg Äpfel @Markt" …)
  and uses the store character of your naming convention instead of a store brand.
- *Take over lists*: each list shows where it comes from (Local To-do, Shopping list, Google Tasks, …).
- *Take over lists* never changes the old lists any more: they are always kept (options *empty* and
  *delete completely* removed). Afterwards a message lists them and asks you to delete them yourself once
  the new list is fine (and to add the new list to combined lists first).

## [3.5.0] – 2026-11-13

### Added

- **Take over existing lists** (*Global → Voice, backup, defaults*, admins): turn one or more to-do lists
  (HA shopping list, Local To-do, other integrations) into own SmartLists lists with items, notes and
  checkmarks – one list each or all into one (origin optionally as `*Person`/`#tag`). The old list can be
  kept, emptied or – for Local To-do – deleted; a warning appears if it is a source of a combined list.

## [3.4.0] – 2026-11-13

### Added

- **Notification targets**: send to **one or more** targets instead of a single companion app device –
  any `notify.*` service (companion app, Telegram, e-mail, Signal, groups …), `notify.*` entities
  (`notify.send_message`) and, for admins, **custom services** with JSON data (e.g.
  `telegram_bot.send_message` with `{"target": …}` or a script; `{title}`/`{message}` placeholders).
  A failing target does not stop the others; the test message reports per target. Existing settings are
  taken over automatically.

### Changed

- Badges and colours: the first colour field is now labelled *Background colour* (next to *Text colour*).

## [3.3.1] – 2026-11-13

### Fixed

- **Notifications about other people's changes never arrived** (only the test message did): the delayed,
  batched send ran outside Home Assistant's event loop and was dropped. It now runs in the event loop.
- Notifications limited to a **combined list** now also fire for changes in its source lists.
- The hourly check for *Repairs* hints ran the same way and now runs in the event loop as well.

## [3.3.0] – 2026-11-13

### Added

- **Select several items**: *Select* in the item menu or *⋯ → Select several*, then move, copy, check off
  or delete all marked items at once (with undo).
- **Meal plan on the sidebar page**: tabs *Lists* | *Meal plan* on `/smartlists`; the week plan is shown
  right on the page with a choice of the list for the ingredients. Also available as a card (`view: mealplan`).

### Fixed

- A price in the item text (`Milch 2 l 1,19€ @REWE`) was not taken over when something followed it (e.g. a
  store); it is now recognised anywhere in the text, shown in the preview and also when editing an item.
- Combined lists taken over from the app are attached to the app's device with full device details, so
  the list is created reliably and shows up on the device page and on `/smartlists`.

## [3.2.0] – 2026-11-13

### Added

- **Setup assistant from the integration**: the success message after adding SmartLists and
  *Configure → Setup assistant* link straight to it (`/smartlists?setup=1`). After *start from scratch*
  in Configure, a link opens it as well, and it appears the next time an admin opens SmartLists.
- **Badge colours**: besides the colour (background), an optional **text colour** per kind and per badge.
- **Notifications**: *Also for my own changes* and a *Send test message* button; failed messages are logged.
- **Meal plan**: changes are kept until **Save** (asks whether to add the ingredients to the list) or
  *Add ingredients to list*.
- Autocomplete: ↓ reopens the suggestions, the selected entry is clearly highlighted and scrolled into view.

### Changed

- Shopping mode for one store shows items without `@store` too – now on by default.
- Aisle order: rows can always be dragged by the handle ⠿, no extra sort mode; ▲ shows the right arrow.
- Clicking next to a window only closes it if nothing was typed or changed in it (no more lost templates).

### Fixed

- Badges in the list ignored the symbol and colour set under *Badges and colours* (e.g. `#test`, people).
- ⋯ menu opened far below the button on short lists; sort row had a duplicate icon and a misplaced arrow.
- Symbols in the icon picker were not centred; *＋ Dish* in the meal plan was cut off.
- Changes made through a combined list are attributed to the right person (notifications, history).

## [3.1.0] – 2026-11-13

### Added

- **Start from scratch** (General settings → Global → Voice, backup, defaults, and Configure in the
  integration): choose what to reset – settings (notation, badges, stores and zones, aisle orders,
  permissions, voice, list display, keyword packs), learned data (categories, history, statistics,
  prices, expenses, templates, meal plan), all share links and/or combined lists – then the setup
  assistant opens. To-do lists and their items are never deleted; personal settings stay.
- *Run setup again* now sits next to it and keeps all data.

## [3.0.0] – 2026-11-13

### Added

- Sidebar page: the list overview at the top is **collapsed by default** – one line with the selected
  lists and *All lists ▾*; expand to see all groups (remembered per browser, always open while sorting).
- **Barcode scan uses the companion app's own scanner** (Android/iOS) when available – much more reliable
  than the camera in the app's web view. Non-product codes (QR etc.) are rejected with a hint, *Type the
  number* opens manual entry. In browsers the camera/number dialog stays.
- **Scanner settings** – per user (*For me → Shopping and scanning*): target list (this card's list or any other) and
  whether scanned products go into the input field or are added directly. Global (*Voice, backup,
  defaults*): which lookup services in which order – Open Food Facts, Open Beauty Facts, Open Pet Food
  Facts, Open Products Facts, UPCitemdb, or your own service (URL with `{code}` + JSON field for the name).
- **Meal plan**: dishes (templates) per day, *Add ingredients to list* for the whole week, calendar entity
  *SmartLists Meal plan*; optional **Mealie** import (recipes of the Mealie meal plan become templates).
- **History per item** (long press → History): who added, checked off, reopened, renamed or deleted it, and
  when – including the app, automations and shared links.
- **Shopping dashboard** with one click (Global → Voice, backup, defaults): lists, meal plan, statistics.
- **Diagnostics** download (no item texts, tokens or names) and hints under **Repairs**: missing source list
  of a combined list, devices not synced for 30 days; share links of deleted lists are removed.
- **Slimmer card header**: search, undo, shopping mode and ⋯ (sort, import, templates, meal plan, settings).
- More automated tests (permissions, link limits, meal plan, Mealie ingredients, item history).
- **Setup assistant** on first opening (admins): lists (use existing, combine or create new), stores,
  notation (`@` `*` `#` with live example), language (keyword packs), people (permissions for a new own
  list) and extras (notifications, Assist, prices, barcode lookup, link sharing) – every step can be
  skipped, all in six languages. Not shown to installations already in use; *Run setup again* under
  Global. WebSocket `smartlists/setup`, `config.setup_needed`.
- **New settings layout**: the general settings are organised in areas – *For me* (controls, shopping and
  scanning, notifications), *Global* for admins (badges and colours, stores & zones, categories, devices
  and notes, sharing and permissions, voice/backup/defaults) and *Insights*. Wide screens show the areas
  on the left and the selected area in two columns; narrow screens show the areas first. With search.
  Calmer look without boxes.
- **Settings window per list** (⋯ → Settings of this list): name, default sort order and prices on/off for the list
  on all devices, sharing with people and sharing via link – two columns on wide screens, a sheet on small.
- **Sharing and permissions** (Global): admins decide who may create share links (admins · admins and
  owner · everyone who may edit · nobody), what a link may allow at most and the longest validity, see and
  revoke the active links of all lists, and switch off for non-admins: creating own lists, changing
  templates, assigning categories, entering prices.
- WebSocket: `smartlists/set_rights`, `share_links_all`, `set_list_settings`; `config` returns `rights`,
  `get_list` returns `settings`.

### Changed

- "Household" is now called **Global** in the settings; "phone" is now **device** everywhere (interface in
  all six languages, setup dialogs, documentation).
- New wiki page *Settings*; the pages on sharing, scanning, devices and the sidebar page were updated.

### Fixed

- **No more refresh while you edit**: background updates only redraw the list when something really
  changed (someone else checked, added or deleted items), and never while you are editing an item, typing,
  have a menu, dialog or the settings open or are dragging – they are applied right after you finish.

## [2.9.1] – 2026-11-12

### Fixed

- Narrow cards (phones, several columns): the header buttons wrap into a second line instead of making the
  card wider than the screen.
- Barcode scanner: the camera picture starts in the Android companion app (muted inline playback, tap the
  picture if it stays black).

## [2.9.0] – 2026-11-12

### Added

- **Live updates without reloading**: cards and the sidebar page refresh by themselves when household data
  changes (categories, packs, badges, prices, templates, aisle orders, links, notes, devices) – new
  WebSocket subscription `smartlists/subscribe`. Items were already live. Safety net for tablets/phones:
  silent reload after waking up / returning to the tab and once a minute.
- **Symbol picker** for templates and badge symbols (people, tags): grid by group, tap to preview, OK to
  apply; own symbols can still be typed.
- **Aisle order by drag & drop**: *Sort* button in the order editor, then drag the rows by ⠿ (mouse,
  finger or pen); ▲▼ stay available.
- **Remembered categories can be changed** afterwards directly in the list (Household → Remembered
  categories).
- **Shopping done** button next to the total: the "in cart" sum starts at 0 again (expenses stay booked);
  optionally reopen all checked items for lists you reuse. WebSocket `smartlists/finish_shopping`.
- **Fix wrong data afterwards**: delete single expense bookings (admins all, others their own) and remove
  items from the history/statistics (admins).
- **Create a note list** even if the app has none yet (Household → App notes, or ＋📝 on the sidebar page):
  Local To-do list `todo.ha_smartlists_notes_<name>`, owned by you.

### Fixed

- Colour pickers in *Badges & colours* no longer close on the first click – the preview changes while you
  pick, saved when the picker is closed.
- CI: Node 24 actions (checkout v5, setup-python v6), runners pinned to ubuntu-24.04; releases are now
  created automatically when the manifest version changes.

## [2.8.0] – 2026-11-12

### Added

- **Aisle order per store** (and optionally per branch/zone): shopping mode groups the list in the order of
  the store's aisles. Household → Stores & zones → 🛤️ Order.
- **Prices & expenses**: price per item (typed at the end, `Milk 2 l 1,19€`, in ✏️, or from the app's
  offers), unit price and total in the list, expenses booked when checking off, weekly/monthly/yearly
  overview per store, sensor *Expenses this month*.
- **Templates & recipes**: 📋 in the card – add with servings (quantities scaled), untick items, increase
  quantities of items already on the list; create from scratch or from the current list; Assist
  ("Put pancakes on the shopping list") and action `smartlists.add_template`.
- **Share via link / QR code** for people without an HA account: view only by default; optional "soft"
  check (marked, stays open), real check off, adding; validity 2 h – 30 days or until revoked; revoke
  any time. 256-bit keys, only hashes stored, nothing but item texts exposed.
- **Notifications** when someone else adds or checks off items – per user: phone, lists, people, quiet
  hours; bundled per minute.
- **Barcode scan** with the camera (or typing the number); names via Open Food Facts (only the number is
  sent, can be turned off) and remembered.
- **Statistics**: bought most often with rhythm, not bought for a while, shares per category and store
  (📊 on the sidebar page, tab *Statistics* in the general settings).

- **Configure → All SmartLists lists**: every `todo.ha_smartlists_…` list (from the app or the
  integration) grouped as combined lists, lists and notes, with entity ID, open items and origin.
- **Sidebar page grouped**: chips are shown in three groups – *Combined lists*, *Lists*, *Notes*. Combined
  lists reported by the app that are not connected yet appear dashed (📱) and can be connected with a tap
  (admins).

### Changed

- **Entity IDs of new lists** follow the app's scheme: own lists `todo.ha_smartlists_list_<name>`,
  combined lists `todo.ha_smartlists_list_merged_<name>` (note lists of the app: `todo.ha_smartlists_note…`).
  Existing lists keep their IDs – no automations break.
- Share links: changes via a link never alter household prices or suggestions, notifications for them
  don't include the typed text, adding is limited to 6 per minute, request bodies to 2 KB, reading to
  120 per minute; links of deleted lists (or lists that became notes) stop working immediately.
- Placeholder examples no longer contain real place names or coordinates.

## [2.7.0] – 2026-11-12

### Changed

- **Two settings menus**: in the card the slider icon opens the **general settings** (For me, Household),
  the gear the **settings of this list**. On the sidebar page ⚙ at the top right is the general menu and
  every list card only has its list gear – no duplicate menus any more.

### Added

- Works with the app's new *Send to Home Assistant* for combined lists: local source lists are moved to
  Home Assistant and the combined list is connected right away (device of the phone).

## [2.6.2] – 2026-11-12

### Fixed

- Hassfest: the example JSON in the "Paste pack as JSON" description is now passed as a placeholder
  (curly braces in translations are not allowed). New test checks all translation placeholders.

## [2.6.1] – 2026-11-12

### Fixed

- Keyword pack editor: the add row no longer squeezes the keyword field and the button – keyword on its own
  line, category and *Add* below.

## [2.6.0] – 2026-11-12

### Added

- **App notes as notes**: note lists of the app are shown like in the app – note cards with title and
  text (grid or list), *New note* with title + text, tap to edit or delete. No categories, quantities,
  tags or checkboxes; `get_list` returns no categories for them. Notes encrypted in the app are shown
  locked (🔒).
- **Keyword packs under Configure**: *Settings → Devices & services → SmartLists → Configure → Category
  detection* – choose active packs, add/remove keywords (several at once with one category), create a
  pack, paste a pack as JSON. Same data as in the card.

## [2.5.1] – 2026-11-12

### Changed

- **New zone** now asks where to create it: current location, home, pick on the map (Home Assistant's map
  editor, if loaded) or coordinates / a Google Maps, Apple Maps or OpenStreetMap link – plus the radius.
  Previously it always used the current location.

### Fixed

- Stores & zones: the store column no longer gets squeezed ("2 Zonen" one letter per line) when a store
  has several zones; zones wrap below.

## [2.5.0] – 2026-11-12

### Added

- **Badges & colours** (⚙ → Household): style per kind (filled, subtle, outline, text only), colour and
  symbol for stores, people and tags; colour per individual badge (`@REWE`, `*Anna`, `#bio`) and a display
  name for stores. Store colours/names also reach the app (known stores). Nothing is written into items –
  reset any time with ↺.
- **Several zones per store** (branches): link REWE Nord and REWE Süd to `@REWE`; shopping mode picks the
  store if you are in any of its zones.
- **Combined lists from the app**: lists created in the app (from HA lists) are reported on sync and can be
  **connected** – in the card (Household → Connected devices) or under *Configure → Lists from the app*.
  The new combined list belongs to the phone's device; the app then shows it instead of its own.
- WebSocket: `smartlists/appearance`, `set_appearance`, `app_lists`, `connect_app_list`;
  `set_store_zone` accepts `zones` / `add`; `register_device` accepts `app_lists`.

### Changed

- `store_zones` values are now lists of zones (a single zone from 2.4.0 is read as a list).

## [2.4.0] – 2026-11-12

### Added

- **Stores & zones**: link stores (`@REWE`, `@Lidl`, …) to Home Assistant zones – or create a zone right
  from SmartLists at the current location (⚙ → Household → Stores & zones). In **shopping mode** a store bar
  (All | REWE · 4 | Lidl · 2) shows only the items of one store, and the store whose zone you are in is
  selected automatically. Optional: also show items without a store.
- **Keyword pack editor**: search, add, change and delete keywords of any pack in the card; create new
  packs (e.g. for another language). Built-in packs are extended through an add-on pack "<name> +" so
  updates never overwrite your changes. Downloading a built-in pack includes your additions.
- **App notes hidden**: the note lists of the HA SmartLists app (`todo.ha_smartlists_note…`) no longer
  appear as shopping lists. Admins can show them as a separate 📝 section on the sidebar page. Notes are
  bound to an account: by default only the owner sees them (reported by the app, changeable by admins),
  optionally the whole household. They are never used by Assist, `get_items` or due items, and are not
  offered when creating combined lists.
- **Sidebar page**: any number of lists side by side (wrapping into rows, up to 4 columns in wide layout)
  and a custom **order** – ◀ ▶ or drag the chips with the mouse; remembered per browser.
- WebSocket: `smartlists/pack_create`, `pack_terms`, `pack_update`, `stores`, `set_store_zone`, `notes`,
  `set_notes`; `register_device` accepts `notes_lists`.

## [2.3.1] – 2026-11-12

### Changed

- The repository was renamed to **m3m0rex/ha_smartlists**. All links (documentation, issue tracker,
  wiki, blueprints) point to the new address. GitHub redirects the old URL, so existing HACS
  installations keep updating; you can optionally re-add the repository under the new URL.

## [2.3.0] – 2026-11-12

### Added

- **Keyword packs for category detection.** Built in: German (the app's pack, 6,500 terms, 1,049
  products) and new starter packs for **English, French, Spanish, Italian and Polish** (about 400
  terms and 200 products each). Several packs can be active at once; on equal keywords the pack
  higher up wins, otherwise the longest match. By default the pack in Home Assistant's language is
  active.
- **Custom packs:** admins upload their own packs (JSON) in the card's gear menu → *Household* →
  *Category detection* – switch packs on/off, change their order, download any pack as a template.
  The app's `category_pack_v2.json` format is accepted too. Up to 20 custom packs, 50,000 keywords each.
- **Four more UI languages: French, Spanish, Italian and Polish** – card, card editor, sidebar page,
  setup and options dialogs, services, and Assist sentences. Assist now answers in the language of
  the conversation.
- Category names follow the user's language (`language` in `smartlists/config` and `smartlists/get_list`;
  category ids are unchanged).
- WebSocket commands `smartlists/packs`, `pack_upload`, `pack_set_active`, `pack_delete`, `pack_export`.
- Units in more languages are recognised in item text (e.g. `2 bottles`, `3 szt`, `Leche 2 botellas`).

### Changed

- The card editor (dashboard dialog) is now translated as well (previously German only).
- `categories.json` was replaced by `packs/<language>.json`.

## [2.2.1] – 2026-11-12

### Added

- App backups report whether they are **encrypted** (`encrypted` in `smartlists/app_backups`). With a
  backup password set in the HA SmartLists app, backups arrive encrypted (AES-256-GCM, key derived from
  the password with PBKDF2) and cannot be read in Home Assistant – not even by admins.

## [2.2.0] – 2026-11-12

### Added

- **Persistent app backups**: the HA SmartLists app (when paired) now stores its backup in the
  integration (`.storage/smartlists.app_backups`) instead of a loose sensor that Home Assistant forgets
  on every restart. One backup per installation, up to 5 MB; everyone sees their own, admins all.
  WebSocket commands `smartlists/app_backup_save`, `app_backups`, `app_backup_get`, `app_backup_delete`.

## [2.1.0] – 2026-11-12

### Added

- **Settings on the sidebar page**: the ⚙ button opens all settings in one place – the same as in the
  card's gear menu, including voice & automations and connected devices. *Configure* at the
  integration stays available.
- Voice & automations, connected devices and "install Assist sentences" in the card's settings
  (household tab, admins).

### Changed

- **Redesigned settings menu**: tabs *For me* / *Household* / *This list*, separated sections with
  icons, switches instead of checkboxes, aligned controls, searchable remembered categories and
  buttons that no longer overflow the card. German and English throughout.
- **Own dialogs** instead of the browser's pop-ups for "new list" and all delete confirmations.

## [2.0.0] – 2026-11-12

### Added

- **Own lists with owner and sharing**: lists stored by SmartLists itself. Create them on the sidebar
  page (**+**) or with *Add own list* at the integration. Share per person as **viewer**, **checker**
  (check off only) or **editor**; the owner and admins can do everything and manage sharing (card gear
  menu → *Sharing*). Rights are enforced for every change – card, app, HA's to-do view, voice, REST.
  Lists not shared with a user are hidden in the card, the sidebar page, the app list and Assist
  answers (HA's own to-do view still lists every entity – see the wiki).
- WebSocket commands `smartlists/users`, `create_list`, `share`, `delete_list`; `get_list` reports the
  caller's role.
- **Automated tests** (`tests/`, GitHub workflow *Tests*) for item text, offers, roles, categories,
  buying rhythm and export/import.

### Changed

- `smartlists/get_list` and `smartlists/lists` take the calling user into account (own lists).

## [1.9.0] – 2026-11-12

### Added

- **"I'm at the store"**: starting the shopping mode in the card or the app fires the event
  `smartlists_shopping` (who, list, store, open items). Blueprint `shopping_notify.yaml` notifies the
  others with a reply field that adds the answer to the list.
- **Store reminder** blueprint `store_reminder.yaml`: entering a store zone sends the open items for
  that store.
- Action **`smartlists.get_items`** (with response): open items of one or all lists, filtered by
  store, person, tag or category, including a spoken summary.
- **Recurring items**: SmartLists learns how often items are bought. Due items are suggested first
  (⏰) and can be added automatically every hour (*Configure → Voice & automations*); action
  `smartlists.add_due_items`.
- **Assist**: intents `SmartListsAddItem` and `SmartListsListItems` with German and English sentences
  ("Setz 2 kg Äpfel bei REWE auf die Einkaufsliste", "Was muss ich bei REWE kaufen?"); install them via
  *Configure → Voice & automations*, with a default list for sentences without a list name.
- **Backup & transfer**: export/import of remembered categories, history, naming convention and
  controls as a file (card gear menu, admins).
- **Setup assistant**: the first setup suggests the existing to-do lists and can create the first
  combined list right away.
- The app reports its shopping mode as well (HA SmartLists app, when paired).

## [1.8.0] – 2026-11-12

### Added

- **Several lists in one card** (`entities`) as tabs, side by side or stacked.
- **Filters per card**: only a store, person or tag (`@REWE`, `*Anna`, `#bio`), only certain
  categories or only offers; new items added in a filtered card get the tag automatically.
  Optional **filter bar** with the stores, persons and tags currently on the list.
- **Views**: list, **tiles** (big tap targets, e.g. kitchen tablet) and **mini** (summary tile with
  open count, stores and the next ending offer; tap to open).
- **Appearance per card**: row height, font size, corner radius, accent colour; CSS variables
  `--smartlists-accent`, `--smartlists-radius`, `--smartlists-row-height`, `--smartlists-tile-size`
  for themes and card-mod.
- **Drag & drop** (mouse): drag an item into another SmartLists card or list to move it (Ctrl/Alt =
  copy), or within a list to reorder it (sort "added", lists that support reordering).
- **Card editor**: presets (family shopping, kitchen tablet, in the store, view only, dashboard tile)
  and a simple mode with *Show advanced options* for everything else.
- **Sidebar page**: one list or up to three side by side (with drag & drop between them) and a
  wide layout; the choice is remembered per browser.

- **Wiki** with installation, setup, all card options, naming convention, app pairing and
  troubleshooting – generated from `docs/wiki` and published automatically on every change.
- `SECURITY.md` with how to report vulnerabilities privately.

### Changed

- The clickable mockup was removed from the repository; `docs/app-api.md` is now in English.

## [1.7.3] – 2026-11-12

### Added

- Releases are created automatically when a version tag is pushed: Hassfest and HACS validation
  run first, then the GitHub release is published with the matching CHANGELOG section.

## [1.7.2] – 2026-11-12

### Fixed

- Added integration categories to `manifest.json` (Productivity & information → shopping & groceries,
  calendars & to-dos), required by the HACS validation.

## [1.7.1] – 2026-11-12

### Changed

- Licensed under the MIT license (`LICENSE`); the HA SmartLists Android app remains a separate project.
- Prepared for the default HACS / Marketplace catalog: validation workflow (Hassfest + HACS action)
  without exceptions and with a weekly run, short catalog name "SmartLists".

## [1.7.0] – 2026-11-12

### Added

- **Connected devices**: every phone with the HA SmartLists app registers when pairing and on each
  sync. *Configure → Connected devices* lists name, model, user, app and Android version and last
  seen (⚠️ after 7 days without sync) and lets you remove devices from the list.
- Each phone also appears as a **Home Assistant device** under SmartLists with the sensors
  *Last seen* (timestamp, usable in automations) and *App version*; deleting the device in HA removes
  it from the list.
- WebSocket commands `smartlists/register_device`, `smartlists/devices`, `smartlists/remove_device`.

### Fixed

- Dashboard cards showed an old version (e.g. no offer prices) while the sidebar page was up to
  date, when an older copy of the card was still loaded as a dashboard resource. A newer card file
  now replaces an already loaded older one; the browser console shows the loaded version.

## [1.6.1] – 2026-11-12

### Added

- Own integration icon and logo (`brand/`, light and dark: checklist with shopping cart, no
  Home Assistant branding), shown on the Integrations page (Home Assistant 2026.3+) and in the README.
- The card's gear menu shows the installed integration and card version, and the card warns when
  the browser still has an outdated card cached.

### Fixed

- Offer prices and "until" dates from the app were not shown in some setups: the offer line is
  now also recognised with emoji variants (⚙️), spaces or lower case, and the card parses it itself
  as a fallback.

## [1.6.0] – 2026-11-12

### Added

- Offers added in the HA SmartLists app (the `⚙OFFER:{…}` line in the item description) are now
  read instead of shown as raw text: the card and sidebar page show store badge, price, old price,
  discount and "until 14.11." (red when expired); search also finds the offer's store.
- Home Assistant's own to-do view shows a readable line for combined lists
  ("🏷️ REWE · 0,39 € · bis 14.11.") instead of the JSON.
- Card editor option "Offers from the app".

### Fixed

- Editing the note of an offer item keeps the offer line, so the app still recognises the offer.

## [1.5.2] – 2026-11-04

### Fixed

- Checking off an item in a combined list failed with "'str' object has no attribute 'value'"
  (`todo.update_item`). Newer Home Assistant versions pass the item status as plain text; both
  forms are handled now.

## [1.5.1] – 2026-11-04

### Added

- Combined lists now expose the attributes `smartlists_combined` and `foreign_lists`, so the
  HA SmartLists app recognises them and shows them as combined lists (see `docs/app-api.md`).

## [1.5.0] – 2026-11-04

### Added

- Visual card editor with collapsible sections: *Header*, *Input*, *List*, *Completed* and
  *Shopping mode*. Every element can be shown or hidden per card (header, count, search, sort
  selector, shopping cart, undo, import, gear, input field, "frequently bought", stepper, badges,
  source, notes, category headings), plus compact rows, maximum list height, "completed collapsed
  at start" and "start in shopping mode". Only values that differ from the defaults are saved.
- English README (`README.md`); the German version moved to `README.de.md`.

### Changed

- Example names in code, docs and mockup replaced with generic names.

## [1.4.0] – 2026-11-04

### Added

- **Sidebar page "SmartLists"**: all to-do lists as tabs, each shown like the card (badges,
  categories, stepper, search, shopping mode) – no dashboard needed.
- **Search** in the card: name, note, store, person, source list and category; ignores accents
  ("apfel" finds "Äpfel"); highlights matches; offers to add the term if nothing is found.
- **Quantity stepper − +** as in the app: ±1, never below 0; changes the pack count for multipacks
  ("4× 150 g"); rapid taps are saved once.
- **Source as person**: in combined lists, items from e.g. `todo.peter` get the badge 👤 Peter
  (like `*Peter`); filler words like "shopping list" are dropped. Can be turned off per list.

### Changed

- The card file is now served from `/smartlists-files/smartlists-card.js`.

## [1.3.0] – 2026-11-03

### Added

- The card works with real lists: combined SmartLists lists **and every regular to-do list**
  (Shopping List, Local To-do, Google Tasks, Bring!, …). Permissions follow the list's own
  capabilities; items from foreign sources in combined lists can only be checked off.
- WebSocket commands `smartlists/get_list`, `lists`, `add_item`, `update_item`, `remove_items`,
  `clear_completed` and `move_item`; all changes go through the regular `todo.*` services on behalf
  of the logged-in user.
- Live updates in the card via `todo/item/subscribe`.
- `smartlists/info` for pairing the HA SmartLists app, and the interface description
  `docs/app-api.md`.

## [1.2.0] – 2026-11-03

### Changed

- SmartLists is now set up once under *Integrations* instead of as a helper. Combined lists are
  sub-entries ("Add combined list", reconfigure or delete directly at the integration).
- Requires Home Assistant 2025.3 or newer.

### Added

- "Configure" menu with household settings: naming convention, controls (default for everyone),
  remembered categories & history.
- The card is loaded as soon as the integration is set up, even without any list.
- Automatic migration of existing 1.1 helpers; entity_id and local checkmarks are kept.

## [1.1.0] – 2026-11-03

### Added

- Household memory: remembered categories, history and suggestions, naming convention
  (`@store`, `*person`, `#tag`) and controls per household, user and device.
- Lovelace card `custom:smartlists-card`, loaded automatically: single input with live preview,
  suggestions, "frequently bought", category picker, fixed columns name | quantity | unit,
  sorting, long-press menu (edit, move, copy, category, delete), shopping mode, undo, import from
  an HA to-do list or as text.
- Category pack generated from the app (6,500 terms, 1,049 products with usual units).

### Fixed

- Keywords containing "ß" (e.g. "Süßkartoffel") were never matched.

## [1.0.0]

- First version: combined to-do lists as helpers, foreign lists, local mode, source display,
  sorting by list, category, status or alphabet.
