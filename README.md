# stn-newsletter

"The Messenger" — weekly parish newsletter for St. Nicholas Serbian Orthodox
Church (Elkins Park, PA), sent every **Thursday**, covering the upcoming week
(Sunday–Saturday). Three separate deliveries come out of one weekly draft:
a bilingual page on GitHub Pages (this repo), a bilingual page on the parish
website (`stnicholasphilly.org`, a separate CMS), and a short brief email via
Beehiiv that links out to the full issue. Full pipeline below — seven
phases, roughly Sunday draft through the post-send archive update.

**Fast path (2026-10-08):** once `<date>.both.html` and `<date>.email.html`
are written and board-approved (Steps 1–2), run
`python3 prepare_publish.py <date>` to do every remaining LOCAL step in
one shot — checks the `<title>` date (2026-10-15 addition, see gotcha
below), regenerate variants, run both QA gates (calendar + the
board↔email consistency check that catches a correction left stale in
the email brief), publish the GitHub Pages archive, build the CMS paste
file, tag UTM links, and commit+push at each stage. It ends by printing
exactly what's still needed next (CMS page, Newsletter Archive listing,
Beehiiv draft — browser-gated, see Steps 4–6 below for the mechanics).
Run `python3 check_publish_status.py <date>` any time to see which of
the four publish surfaces are actually live.

**Confirmed 2026-12-03: Steps 4 and 6 are fully `chrome-devtools`-MCP
automatable, not "by hand" as this used to say.** Using the
`chrome-devtools` MCP attached to the persistent automation-profile Edge
(`--browserUrl=127.0.0.1:9333`, inherits Max's real Site Manager login —
see `feedback_ows_cms_use_chrome_devtools_on_port_9333` in Claude's
memory), both the parish CMS page (Step 4: create page → `id=0` HTML
Code section → paste `.site.html`) and the Newsletter Archive listing
entry (Step 6: insert one `<li>` after `<ul class="nl-arch-list">`) were
built end-to-end by Claude with zero manual Site Manager clicks, and
verified live afterward (no `.embed-container` clipping, scrollHeight
3000px+, link resolves 200). None of the documented gotchas above
(auto-slug race, Responsive-dropdown flip) actually triggered that run,
but still check for them every time — their absence once isn't evidence
they're fixed.

**Setting a plain CMS `<textarea>`'s value via browser automation:**
`Meta+V` through chrome-devtools' `press_key` does NOT trigger a real
paste (same root cause as the Beehiiv HTML Snippet gotcha below — CDP's
synthetic key dispatch reaches JS listeners but not the browser's native
paste command). For a plain `<textarea>` (Site Manager's HTML Code
field, unlike Beehiiv's rich block editor) this doesn't matter: just set
`.value` directly via `evaluate_script` and dispatch `input`/`change`
events — reliable, and it avoids ever needing a real OS-level paste for
this specific field type. Large content (the 60KB+ `.site.html` body):
pass it via `evaluate_script`'s `sourcePath`, not inline in the
`function` string — but `sourcePath` is restricted to a configured
workspace root; `$HOME` works, `/tmp` and a session scratchpad dir do
not. Write the generated JS there, run it, then delete it.

**Step 5 (Beehiiv) still needs the real OS-level paste** (see Platform
gotchas below) when building the HTML Snippet block fresh — that part
is unchanged. But **confirmed 2026-12-03: once the block's content
already exists** (e.g. built earlier via the Beehiiv API's
`edit_post_content`/`save_post`, bypassing the browser entirely), the
remaining Compose → Audience → Email → Web → Review walk-through is
itself `chrome-devtools`-automatable via plain button `.click()` calls
— no paste needed, nothing fragile. **Gotcha found this run: the
`chrome-devtools` automation profile can be logged into Site Manager
while logged OUT of Beehiiv** — these are independent login states on
the same browser profile. Check (navigate to the post's `editor_url`,
screenshot or check for a login form) before assuming the session
carries over; if logged out, stop and have Max log in himself in that
same window — never sign in on his behalf.

**After-the-fact fixes (2026-10-22):** once an issue has already been
built/published/sent and needs a small correction (a wrong phrase, an
ambiguous date, a dead link), run
`python3 patch_live_issue.py <date> --find "old text" --replace "new text"`
instead of hand-repeating edit → build → build_site_html → archive_publish
→ commit/push → re-copy → re-paste. It applies the find/replace to
`<date>.both.html` and `<date>.email.html` (whichever actually contain the
text), re-runs the build/publish chain, commits + pushes drafts/ and
archive/, and copies the final `.site.html` to the clipboard so the only
manual step left is one paste into the parish CMS page. It never touches
the Newsletter Archive listing or Beehiiv — if the text was already sent
in a live email, that copy is locked in regardless.

## Weekly workflow

### 1. Draft

Edit **`drafts/<date>.both.html`** — the bilingual (English + Serbian
side-by-side) master. This is the ONE file the board reviews each week
(linked from `index.html` as "Current Draft"). Weekly content lives in
two-column rows, each with a `<td class="bl-col bl-en">` / `<td
class="bl-col bl-sr">` pair — edit both languages together so nothing
drifts out of sync between them. `<date>` is the Thursday send date, not
the week-start Sunday.

**Gotcha (hit for real 2026-10-15):** both `<date>.both.html` and
`<date>.email.html` start life as a copy of last week's file. Update the
`<title>` tag's date in both, not just the body content — a stale
`<title>` is invisible in the rendered page (titles aren't shown in the
body) but it's exactly what link-preview unfurlers (iMessage, Slack,
etc.) show when someone pastes the GitHub Pages URL, so a copy-paste that
only updates the visible content still ships a "wrong week" preview card.
(`.other.html` / `.serbian.html` don't need this — `build.py` regenerates
their `<title>` fresh from the date argument every run, so they can't go
stale this way.) `check_title_date.py <date>` checks this and is now
Step 0 of `prepare_publish.py` — run it (or the fast path) before
publishing so a stale template title gets caught here, not after it's
live.

Pull liturgical data from `stnicholasphilly.org/calendar.html` (its JS
`FEASTS` array) and apply Julian-calendar context (13 days behind
Gregorian) for service listings.

Before moving on, check:
- After any edit to `.both.html` (including mid-week board-review fixes,
  not just the initial draft), run `python3 build.py drafts/<date>.both.html`
  then `python3 build_site_html.py drafts/<date>.both.html` to regenerate
  `.html`/`.serbian.html`/`.other.html`/`.site.html` — never hand-edit those
  four files directly, even for a one-line fix; build.py's own docstring
  says so, but nothing enforced it until this check existed (2026-11-02
  incident: a same-day fix was applied by hand to all five files instead of
  rebuilding from the master, and the hand-edit to `.site.html` ended up
  incomplete — missing from its Serbian half — a drift class a real build
  can't produce). Run `python3 check_build_freshness.py <date>` to confirm
  all four generated variants still match a fresh build before committing;
  it's a hard gate.
- Run `python3 check_calendar.py <date>` — cross-checks the draft against
  the site's own live `calendar.html` FEASTS data and prints anything
  falling in this issue's week that the draft might have missed (a
  fundraising lunch, a Great Feast, SerbFest). It's a checklist, not an
  auto-populator — FEASTS is too sparse to give real liturgical service
  times (it doesn't even cover every weekday feast), so it won't catch
  everything, but it catches the "forgot this was happening" class of
  miss for free.
- Run `python3 check_board_resolutions.py <date>` — catches an item that
  was explicitly cancelled/removed in a past issue silently reappearing
  in this one (e.g. copying forward an older week's draft that predates
  the cancellation). Advisory, not authoritative — a flag means "go read
  that commit," not "definitely remove this."
- If the Parishioner Businesses section changed (new business, owner name
  confirmed/corrected), add/update that `<li data-slug="...">`'s owner name
  directly in the master — `business_owner_map.json` regenerates from those
  `data-slug` attributes automatically the next time `build.py` runs (see
  `extract_business_owner_map.py`), so there's nothing to hand-edit. Then
  run `python3 check_business_owner_sync.py` — diffs the regenerated map
  against the live businesses D1 table's `contact_name` field and flags
  any business whose DB record is missing, incomplete, or out of sync with
  what the newsletter actually displays. Use `--offline` for a fast pass
  against the latest `classifieds/backups/*.json` instead of a live
  `wrangler` query; `--fix` (dry run) / `--fix --apply` (backs up, then
  writes) closes an empty-or-mismatched `contact_name` automatically.
- Prayer-request names and Serbian phrasing confirmed with Max
- SerbFest / school-enrollment / event dates are correct
- No `[BOARD:]` placeholder text left anywhere, in any language — an
  internal note-to-self ("hours TBD, confirm before send") is not
  acceptable copy for ~215 subscribers. If a real fact (hours, a band
  name, a price) isn't available yet, either get it from Max or replace
  the placeholder with safe generic wording that points to an existing
  link/flyer instead of inventing a number — never fabricate the missing
  detail yourself.
- The amber "NEEDS BOARD INPUT" callout box at the top of the master (if
  present) still accurately lists every open question — `archive_publish.py`
  strips this box automatically before anything goes public, so it's safe
  to leave visible in the draft for board review.

Also hand-write **`drafts/<date>.email.html`** — the short Beehiiv brief.
This is NOT the full newsletter: one highlight callout (usually whatever's
most time-sensitive that week) plus a short "This Week" paragraph linking
out to the full issue. There's no generator for this one — write it
directly, matching the callout content in `<date>.both.html`. **Link out
to `stnicholasphilly.org/newsletter-<date>`** (the live parish site, not
the GitHub Pages archive) — that page doesn't exist yet at this point in
the workflow (it's built in Step 4), but write the link now anyway so
it's correct once that page goes live; just don't rely on it resolving
before then.

Before building, generate this week's section banners (2026-09-29 addition
— small horizontal watercolor illustrations above the Church School,
Serbian Language School, and Young Adults boxes):
```
python3 generate_banners.py <date>
```
Reads `banner_prompts.json` (shared style + one prompt per section), calls
Higgsfield (`gpt_image_2_5`, 16:9) once per section, and saves each under
`assets/banners/<slug>/<date>.png` — **never overwrites a prior week's
image**, so the full weekly history stays in the repo. Idempotent: skips a
section if that date's file already exists (`--force` to regenerate). The
Higgsfield CLI's status/response layer is intermittently flaky (HTTP 503s,
dropped responses after a job actually completed server-side) — the script
retries and falls back to matching against `higgsfield generate list` before
giving up, so a transient error usually self-resolves without wasting a
credit. Then reference each week's three new files in `<date>.both.html`
(one `<img>` row spanning the top of each of the three section boxes,
before the bilingual columns — see any recent draft for the pattern) before
running the builder below.

Then run the generator to produce the other three full-issue variants:
```
python3 build.py drafts/<date>.both.html
```
This (re)writes `<date>.html` (English), `<date>.serbian.html`
(Serbian), and `<date>.other.html` (English + a "translation not
available yet" banner, for subscribers with no language preference set).

**Never hand-edit** `<date>.html` / `<date>.serbian.html` /
`<date>.other.html` directly — the next `build.py` run overwrites them.
If something in an output file looks wrong, fix the corresponding
section in `<date>.both.html` and rebuild.

Commit and push. This repo deploys straight from `main` via GitHub
Pages — an unpushed commit is invisible on the live preview even though
it's "done" locally.

### 2. Board review

The draft becomes available at
`https://photoromano.github.io/stn-newsletter/drafts/<date>.both.html`.
Send this link to the board. Resolve anything they flag (including every
item in the "NEEDS BOARD INPUT" box) directly in `<date>.both.html`, then
re-run `build.py` and re-push. Don't move to archive publish until every
placeholder and open question is actually resolved, not just noted.

### 3. Publish archive

Run after board approval:
```
python3 archive_publish.py drafts/<date>.both.html
```
Strips the DRAFT banner, the "NEEDS BOARD INPUT" box, and the
email-only language-preference bar; rebuilds `archive/index.html`.
Commit and push. Live at
`https://photoromano.github.io/stn-newsletter/archive/<date>.html` —
this feeds the parish-website CMS page (next step) and serves as a
permanent public mirror/backlink target. **It is not what the Beehiiv
brief links to** — that goes to the live parish site itself (see Step 5)
so readers land on `stnicholasphilly.org`, not an unbranded GitHub Pages
URL.

### 4. Post to the parish website (OWS Site Manager CMS)

The live site shows English and Serbian together with a client-side
EN/СР toggle, so the CMS section needs both languages wrapped together,
not either generated file as-is. Build this with:
```
python3 build_site_html.py drafts/<date>.both.html
```
This wraps the `.html`/`.serbian.html` files' `<table class="email-body">`
content in a `stn-nl-wrap`/`stn-en`/`stn-sr` shell and strips the "Read
this issue in" language-pref bar from each side (it contains `{{email}}`
Beehiiv merge tags that render as literal text on a static page —
`archive_publish.py` strips the same thing for the GitHub Pages archive).
Writes `drafts/<date>.site.html`, which is what actually gets pasted into
the CMS below.

**2026-09-24: page 129 is no longer reused/renamed weekly — every issue
now gets its own permanent CMS page.** The old "rename page 129 each
week" shortcut silently broke every past issue's archive link the moment
the *next* week's rename happened (Site Manager doesn't redirect old
slugs, it just 404s) — three weeks (09-03, 09-10, 09-17) went dark this
way before it was caught. Recreating each as its own permanent page (135,
136, 137) also surfaced a second, independent bug: their `/newsletter-<date>`
URLs briefly showed **both languages simultaneously instead of respecting
the EN/СР toggle** when they'd been pointed at the GitHub Pages archive
copy as a stopgap — that copy is intentionally a flat bilingual page (see
`archive_publish.py`'s docstring), so it never had toggle behavior. Real
past issues need a real permanent parish-site page, not a redirect to
GitHub Pages. Page 129 (currently `newsletter-2026-09-24`) is now also
permanent — it stays put and does **not** get renamed for the next issue;
follow Step 1 below to create a genuinely new page each week from now on.

Then in Site Manager (`stnicholasphilly.org/admin`, login may need a
2FA code emailed to the admin address if the session expired):
1. **Create a new page**, don't reuse/rename an old one: go to
   `/admin/page_edit.php?pageid=0&parent=0` ("Create Page"), set
   **Title** (`The Messenger — Week of [Month D, YYYY]`) and **Page
   Name/slug** (`newsletter-<date>`), uncheck **nav_shown** (these
   issue pages aren't in the nav menu), Save. Note the new pageid Site
   Manager redirects to (`pages_list.php?highlight=<pageid>`).
   **Gotcha (hit for real 2026-11-05):** the Page Name field has an
   auto-slug-from-Title JS handler that can fire *after* you've already
   filled it, silently concatenating the auto-slug onto what you typed
   instead of replacing it (e.g. `the-messenger-week-of-november-5-2026newsletter-2026-11-05`)
   — a slug that 404s. Always verify the saved Page Name on the Page
   Properties view (`page_edit.php?pageid=<id>`, not the create form)
   after saving, and if it's wrong, set it directly via the native
   `<input>` value setter + `input`/`change` events immediately before
   re-saving, not another `fill()` call (which can trigger the same
   auto-slug race again).
2. **Add the HTML Code section by navigating straight to
   `/admin/section_html_edit.php?pageid=<new pageid>&id=0`** — `id=0`
   creates a brand-new section on save, no existing section needed.
   This is the reliable path, confirmed 2026-09-30 building the Parish
   Businesses directory pages. Two other approaches were both tried and
   both failed repeatedly that session: (a) `page.php`'s own "+"
   add-section control does nothing when clicked (silently, no error,
   no stuck state this time — just inert); (b) the previously-documented
   `page_sections_transfer.php` "copy from another page" workaround
   (still valid in principle) turned out to be genuinely flaky under
   browser automation — the confirm dialog it pops ("Are you sure?")
   is a real in-page modal, not decorative, and even after clicking
   through it correctly multiple times the copy silently didn't
   happen more often than it did, for no discernible reason (same
   click sequence succeeded once out of ~5 tries). `id=0` sidesteps
   the whole mechanism — skip straight to it.
3. **Edit that section**: select all, paste in `<date>.site.html`'s
   content → Save changes. This field is a plain `<textarea>`, so
   clipboard paste (copy the file, `Cmd+V`) works cleanly every time —
   no special handling needed here, unlike Beehiiv (see gotchas below).
4. **Reset the "Responsive" dropdown, every single time — and verify
   against the LIVE page, not the admin form.** Saving the HTML Code
   section auto-runs Site Manager's embed detector — something in the
   pasted content (confirmed: a plain `youtube.com` link in an `<a
   href>`, not just a literal `<script>` tag as first documented) gets
   misread as a video embed and silently flips a `<select id="version">`
   sitting right below the textarea from **"Not Responsive"** to
   **"Responsive: 16:9 aspect ratio"**. That wraps the section in a
   fixed-aspect-ratio `overflow:hidden` box (a `<div class="embed-container">`
   around the content, invisible on desktop, clips ~95% of the newsletter
   off mobile screens). Reset via
   `sel.value = "0"; sel.dispatchEvent(new Event('change',{bubbles:true}))`
   then click **Save changes** again. **2026-09-24 gotcha: on a
   freshly-created/copied section, re-fetching `section_html_edit.php`
   afterward and reading `#version` can show a stale/wrong value even
   though the reset genuinely took — don't trust that read.** The
   authoritative check is the live public page: `document.querySelector(
   '.embed-container')` should be `null` and `document.body.scrollHeight`
   at a 390×844 mobile viewport should be 3000px+, not ~800px. Confirmed
   this discrepancy directly — one section's admin form kept reading
   `56` after multiple resets while the live page had already been
   correctly unclipped the whole time; a sibling section reset the exact
   same way was still genuinely clipped live despite an identical-looking
   admin reset. Always verify against the real rendered page.

Verify afterward: fetch the live URL
(`stnicholasphilly.org/newsletter-<date>`) and confirm it contains this
week's real content, no literal `{{email}}` text anywhere, and — check
this every week — no `overflow:hidden` clipping on a real mobile
viewport (`document.body.scrollHeight` should be 3000px+, not ~800px).

### 5. Load the Beehiiv draft

First, tag the brief's outbound links so Beehiiv's click data can
actually attribute traffic to the newsletter instead of lumping it in
with direct/social visits:
```
python3 add_utm_tags.py drafts/<date>.email.html <date>
```
Idempotent (safe to re-run) — adds `utm_source=newsletter&utm_medium=
email&utm_campaign=<date>` to any link that doesn't already carry a
`utm_source` (so it won't double-tag something like the Instagram flyer
link's own share-tracking param). Only run this on `.email.html` — the
full-issue variants and `.site.html` aren't sent as email, so
email-attribution tags don't belong on their links.

Then run the QA gate before pasting anything into Beehiiv:
```
python3 check_links.py drafts/<date>.email.html
```
Catches, automatically, the exact class of bug that slipped through
twice on 2026-09-10 (the emailed brief's "Read This Week's Issue" links
pointing at the GitHub Pages archive instead of the live parish site)
plus leftover `[BOARD:]`/`[TODO`/`[PLACEHOLDER` text and any dead link
(non-200). Exits non-zero on failure, so don't proceed to Beehiiv until
it passes. Add `--no-fetch` for a fast offline pass (skips the live
link-fetch step) — useful mid-edit, but always run the full version
(with fetch) at least once before loading the Beehiiv draft. Also worth
running against `<date>.both.html`, `<date>.site.html`, and
`archive/<date>.html` at their respective steps — the placeholder and
`{{email}}`-leak checks apply there too.

Beehiiv's "New Post" only offers **Blank draft post** or **Template
post** — there is no separate "Custom HTML post type" to pick at
creation time (older instructions describing that are stale).
1. Posts → **Start writing → Blank draft post**
2. Set **Title** and **Subtitle** (subtitle doubles as preview text) in
   the header fields directly
3. In the body, on an empty block, type `/html` and choose **HTML
   Snippet** (listed under "Premium" in the slash menu) — this is the
   block type that actually renders full HTML (banner image, colored
   callout boxes, etc.); the standard block editor cannot reproduce the
   real design and will look plain/broken if used instead
4. Copy `<date>.email.html`'s exact contents to the clipboard and paste
   once into that block (see gotchas below for why clipboard beats
   typing here)
5. Use the block's own **Preview** toggle to confirm it renders
   correctly — banner image loads, both language sections present,
   buttons styled — before moving on
6. **Audience** tab → confirm "All free subscribers"
7. Leave as **Draft** — do not send

### 6. Add it to the live parish Newsletter Archive page

**2026-10-08: moved to run BEFORE send, as part of "prepare for publish"
— not after.** Previously this was Step 7, gated on "only sent issues
belong on this list," which meant it got silently skipped on sessions
that staged everything else (archive + CMS page + Beehiiv draft) but
stopped short of Max's own send click per the two-gate rule — the step
just never had a trigger. Doing it here instead means every surface is
ready the moment Max clicks send in Beehiiv, with nothing left over to
remember afterward.

**This is a separate, easy-to-forget page from the GitHub Pages archive
in Step 3** — it's `stnicholasphilly.org/newsletter-archive`, a real page
on the parish CMS (Site Manager) that visitors browsing the site can find,
not just board members with the unlisted GitHub link. It went 2+ weeks
stale before (missed Sept 10 and Sept 17 entirely) because nothing in
this workflow pointed at it.

1. In Site Manager: **Pages** → **Newsletter Archive** (page id **127**,
   its one **HTML Code** section is id **321** — both stable, this page
   never gets renamed).
2. Edit the section's HTML Code. The content is a plain, hand-maintained
   list — find `<ul class="nl-arch-list">` and insert a new `<li>` for
   the issue **immediately after the opening `<ul>` tag** (newest first,
   matching the existing entries), following this exact pattern:
   ```html
   <li>
     <a href="/newsletter-<date>">The Messenger &mdash; <Month D, YYYY></a>
     <span class="meta">Sent Thursday, <Month D, YYYY></span>
   </li>
   ```
3. Save, then verify at `stnicholasphilly.org/newsletter-archive` that
   the new entry appears at the top and its link resolves (not a 404).

Since each issue now gets its own permanent page (Step 4), this link
never needs to be re-pointed later — it stays live at `/newsletter-<date>`
indefinitely. (That wasn't true before 2026-09-24, when page 129 got
renamed to a new slug every week and silently broke every older archive
link — see Step 4's note.)

### 7. Thursday: send

Max reviews the Beehiiv draft (Preview, then the full Review step) and
sends it himself. This is a deliberate two-gate process — board approves
the content, Max approves the actual send — and the final click is
always his. By this point every other surface (GitHub Pages archive,
parish CMS page, Newsletter Archive listing) is already live — send is
the only thing left.

This section's field is a genuine plain `<textarea>` (same as page 129's
HTML Code section in Step 4) — setting `.value` directly via JS and
dispatching `input`/`change` events works cleanly, same as documented for
Step 4. No clipboard/paste needed here, and none of the Beehiiv gotchas
below apply to this page.

**A duplicate "Newsletter Archive" page exists in the CMS (page id 68,
a leftover from an old page-cleanup pass)** — page **127** is the one
that actually resolves at the live `/newsletter-archive` URL; don't
confuse the two.

## Platform gotchas (learned the hard way — check here before re-learning them)

- **Beehiiv's block editor: `Cmd+A` isn't reliably scoped to the block
  you're focused in.** It usually only selects that block's own text,
  but at least once it silently replaced the entire post body instead.
  To clear a block, use its drag-handle (⋮⋮ icon, appears on hover at
  the block's left edge) → **Delete** from the context menu — that
  method has never failed. Keyboard-based multi-block selection (click,
  Home, shift+click elsewhere, shift+End, Backspace) works sometimes but
  not consistently.
- **Beehiiv: don't paste over a block that already has other content.**
  Once, pasting into a partially-typed HTML Snippet block silently
  converted it into a plain-text paragraph (which then displayed the
  literal HTML source instead of rendering it). Delete the block
  entirely and insert a fresh, empty one, then paste into that.
- **Beehiiv: even a genuinely fresh, empty HTML Snippet block isn't
  automatically safe — any delay or extra click between creating the
  block and pasting can let it silently fall back to a plain-text
  paragraph too** (confirmed 2026-09-17 automating this step: the exact
  same corruption happened on a block that had never been typed into,
  just because a couple of clicks happened in between). The reliable
  sequence is: create the block → click into it once → paste
  immediately, with nothing else in between. If it corrupts anyway,
  don't try to hand-select and delete the resulting wall of stray
  paragraphs — hit **Undo** (repeatedly if needed) to cleanly unwind the
  paste as one step, then retry.
- **Beehiiv: paste large HTML via the clipboard, not by typing it.**
  Simulated keystrokes for anything over a couple hundred characters are
  unreliable — key-dispatch can time out partway through and silently
  drop the last few characters, and the whole browser tab can stall on
  script-injection calls for a minute or more while it processes a huge
  paste. `pbcopy` the file, then `Cmd+V` once into an empty block.
- **If a human and an automated session share the same machine, the OS
  clipboard is a shared, racy resource.** Automating a copy-then-paste
  (e.g. `pbcopy`/`navigator.clipboard.writeText` immediately before
  `Cmd+V`) can silently paste something else entirely if anyone else on
  the machine copies something in the gap between the two steps — seen
  for real 2026-09-17 (unrelated clipboard text landed in the HTML
  Snippet block instead of the newsletter HTML). Always re-write the
  clipboard right before the paste, as close together as the tooling
  allows, and verify the pasted content afterward rather than trusting
  that the copy step "should still be good."
- **Beehiiv's full-post Preview modal can hang the browser tab for 30+
  seconds** (and occasionally longer) rendering a full standalone HTML
  document inside the HTML Snippet block — this is a rendering/perf
  issue in the modal, not data loss. If a tab seems stuck after opening
  Preview, don't assume the draft is corrupted: open the post's
  read-only Overview page in a fresh tab (`/posts/<id>`, no `/edit`) to
  confirm the saved content directly rather than fighting the stuck tab.
- **GitHub Pages serves a CDN-cached copy for up to 10 minutes
  (`cache-control: max-age=600`) after a push** — a script fetching a
  just-pushed file (e.g. to load it into Beehiiv or the CMS) can silently
  get the pre-push version even with `{cache: 'no-store'}` in the
  request, since that only bypasses the browser's own cache, not the
  CDN's. Append a cache-busting query param (`?cb=<timestamp>`) when
  automating a fetch immediately after pushing.
- **Verify with each platform's own Preview before saving/sending** —
  Beehiiv's Preview toggle on the HTML Snippet block, the CMS's Live
  Preview panel above the HTML Code field. A source view that "looks
  right" doesn't guarantee it rendered right.
- **Editing `<date>.email.html` after Step 5 is already done does NOT
  update the live Beehiiv draft.** Beehiiv only has whatever was pasted
  in at load time — fixing the source file (a bad link, a typo) and
  committing it is necessary but not sufficient. You have to go back
  into the draft and redo the paste: delete the HTML Snippet block
  entirely, insert a fresh one, `pbcopy` the corrected file, `Cmd+V`
  once, then re-check Preview. This bit us for real once — a bad link
  target got fixed in the repo but the already-loaded draft kept
  serving the old version until it was manually re-synced. If you touch
  `<date>.email.html` post-Step-5 for any reason, treat the Beehiiv
  re-sync as part of that same fix, not optional follow-up.
- **Beehiiv's "New Post" flow no longer offers a "Blank draft post" vs
  "Template post" choice (confirmed 2026-11-05) — "Start writing" now
  always routes straight to the full template-library gallery, with no
  blank/skip option.** The reliable path instead: from the Posts list,
  open the row-actions menu (⋯) on last week's issue → **Duplicate
  post** → open the duplicate → **Edit post**. Title/subtitle carry over
  from the source post and need overwriting (see next gotcha); the body
  needs its HTML Snippet block deleted and replaced (see gotcha after
  that).
- **The Title/Subtitle fields on a duplicated post are real
  `<textarea>` elements (`.editor-title-textarea` /
  `.editor-subtitle-textarea`), not the rich-text body editor** — set
  their value via the native `HTMLTextAreaElement` value setter +
  `input`/`change` events (same pattern as plain CMS textareas), not
  `execCommand`/clipboard paste. A naive automation `fill()` call can
  silently *append* to the old text instead of replacing it if the
  field already has stale content from the duplicate.
- **A duplicated post's existing HTML Snippet block has a "HTML
  code"/"Preview" toggle toolbar that's real but extremely fragile to
  reach via browser automation.** It only appears after clicking actual
  rendered text *inside* the block first (not the block's outer
  wrapper), then clicking the small "HTML Snippet" label badge that
  floats above it — and that badge is frequently positioned off-screen
  (negative `y`) until you `scrollIntoView` it, which a dedicated
  click-tool's own actionability check won't do for you. Synthetic JS
  `.click()` / dispatched `MouseEvent`s on these elements are silently
  ignored (no toolbar appears) — only a real trusted click works. Given
  this fragility, don't fight it: **delete the block (trash icon in
  that same toolbar) and add a fresh one instead** (`+ Add block` →
  "HTML snippet", listed directly, no `/html` typing needed) — a brand
  new block opens already focused in raw-paste mode, which is both the
  officially-intended path and the one that actually works reliably.
- **A real OS-level paste (not a CDP-dispatched synthetic key event) is
  required to get clipboard content into a fresh HTML Snippet block.**
  Sending `Meta+v` via the browser-automation layer's own key-press tool
  reaches the page's JS event handlers but does not trigger Chrome/Edge's
  native paste command — nothing lands. What works: `pbcopy` the file
  to the real OS clipboard, bring the actual browser app forward, then
  send a genuine OS-level keystroke via `osascript`
  (`tell application "System Events" to keystroke "v" using command down`)
  — indistinguishable from a real user pressing Cmd+V. Requires
  Accessibility permission for whatever process runs `osascript` and
  (if running under Claude Code's sandbox) `dangerouslyDisableSandbox`.

## Why one master file

Before this generator existed, all four variants were hand-maintained
independently. That drifted: real content (a caption, a full sentence, a
whole paragraph) ended up present in some variants and silently missing
in others, and a broken image path only got fixed in one of the four
files. `build.py` derives en/sr/other mechanically from the one master,
so there's exactly one place to edit and one thing for the board to
review.

## What the generator does and doesn't touch

- **Extracted from the master** (changes every week): everything between
  "This Week at the Altar" and "Need a Priest" — the two-column
  `bl-en`/`bl-sr` content rows. The "Giving" section is a documented
  exception — its heading and buttons are shared bilingual-merged strings
  by design (`" &nbsp;/&nbsp; "` as the split point), not a bug, so the
  bilingual layout doesn't double up its call-to-action buttons.
- **Fixed per-language boilerplate** (rarely changes): masthead, quick
  links, language-preference bar, footer, and the "Share This Issue"
  block. These live directly in `build.py`'s `SHELL` dict, one entry per
  language — edit there if the boilerplate wording itself needs to
  change, not in a draft file.

## Files

- `index.html` — unlisted landing page linking the current draft, shared
  only with board members.
- `drafts/` — one dated set of files per issue:
  - `<date>.both.html` — bilingual master, hand-edited (see Step 1)
  - `<date>.html` / `<date>.serbian.html` / `<date>.other.html` —
    generated by `build.py`, never hand-edit
  - `<date>.email.html` — Beehiiv brief, hand-edited, no generator
  - `<date>.site.html` — parish-website CMS content (EN+SR wrapped),
    assembled per Step 4, kept for the record
- `archive/` — published, public issues plus `index.html`; generated by
  `archive_publish.py` from the approved master.
- `build.py` — generates the four `drafts/<date>.*` variants from the
  master. Requires `beautifulsoup4`.
- `archive_publish.py` — publishes an approved master to `archive/`,
  stripping the draft-only banner, board-input callout, and
  Beehiiv-only language-pref bar.
- `build_site_html.py` — assembles `drafts/<date>.site.html` (the
  parish-website CMS content) from the already-generated `.html` /
  `.serbian.html` files. Run after `build.py`. Requires `beautifulsoup4`.
- `run_qa.sh <date>` — runs every `check_*.py` report script below in one
  shot (title/date, calendar, email-consistency, board-resolutions,
  links against every drafted variant, build-freshness, business-owner-
  sync, publish-status). Several of those hit external hosts not on a
  sandboxed Claude Code session's network allowlist and will false-fail
  with `Tunnel connection failed: 403 Forbidden` there — re-run with the
  sandbox override if you see that specific error. `check_minor_safety.py`
  is intentionally excluded (it's an importable guard module, not a
  per-issue report).
- `check_build_freshness.py` — rebuilds `.html`/`.serbian.html`/
  `.other.html`/`.site.html` from the current `.both.html` and byte-diffs
  each against what's committed, catching a hand-edit to a generated file
  (or a `.both.html` edit that was never rebuilt). Hard exit-1 gate when
  run standalone (README Step 1); also runs automatically, WARN-ONLY,
  from `hooks/pre-commit` for every staged `.both.html`. Does not mutate
  `.site.html` even though `build_site_html.py` itself always overwrites
  it in place — restores the original bytes after comparing, via
  `check_utils.preserve_file`. Requires `beautifulsoup4`.
- `check_email_consistency.py` — catches `<date>.email.html` drifting
  from the board-approved `<date>.both.html` (a correction made to the
  master that never propagated to the hand-written brief — the
  2026-10-08 incident, see the script's own docstring). Hard gate for
  date-number drift, soft advisory for general stale-word drift (pass
  `--strict` to make both hard); run standalone before the Beehiiv load
  (README Step 5) or via `prepare_publish.py`'s fast path. Also runs
  automatically, WARN-ONLY, from `hooks/pre-commit` (added 2026-11-02)
  whenever either `.both.html` or `.email.html` is staged, so a mid-week
  master correction gets flagged at commit time instead of only at final
  publish. Requires `beautifulsoup4`.
- `check_utils.py` — shared helpers for `check_*.py` scripts:
  `CheckError` (a common exception for a fatal precondition failure,
  distinct from a drift finding), `require_files()` (bail with one clear
  message if any input file is missing), and `preserve_file()` (a context
  manager that snapshots a file's bytes and restores them no matter what
  happens in between — for the `check_build_freshness.py` pattern above,
  and any future checker that needs to run something that mutates a real
  file in place just to see what it would produce). Not a check itself —
  imported by `check_build_freshness.py` and `check_email_consistency.py`.
- `check_calendar.py` — cross-checks a draft's week against the site's
  live `calendar.html` FEASTS data; prints anything the draft might have
  missed. Checklist only, not an auto-populator (see Step 1).
- `check_board_resolutions.py` — scans this repo's git history for past
  commits that cancelled/removed something (quoted phrases in the commit
  message, plus proper-noun phrases in removed diff lines that weren't
  re-added elsewhere in the same commit), then flags any that reappear in
  the CURRENT draft. Advisory only, not authoritative — built after the
  2026-10-29 issue briefly resurrected a cancelled Nov 7 dinner event by
  copying forward from an older draft without checking *why* it had
  disappeared. Also runs automatically, WARN-ONLY, from `hooks/pre-commit`
  (added 2026-11-02) for every staged `.both.html` — pure git-history +
  local-file scan, no network call, fast enough for a commit-time check.
  Requires `beautifulsoup4`.
- `add_utm_tags.py` — tags `<date>.email.html`'s outbound links for
  click attribution before loading into Beehiiv (see Step 5).
- `check_links.py` — pre-send QA gate: wrong-link-target detection
  (GitHub archive vs. live site), leftover placeholder text, unresolved
  `{{email}}` leaks, and dead links. Run before loading the Beehiiv
  draft (see Step 5); exits non-zero on failure.
- `extract_business_owner_map.py` / `business_owner_map.json` — regenerates
  `business_owner_map.json` from the master's Parishioner Businesses
  `<li data-slug="...">` attributes every time `build.py` runs. Don't
  hand-edit the JSON file; edit the `<li>` in `drafts/<date>.both.html`.
- `check_business_owner_sync.py` — diffs `business_owner_map.json`
  (regenerated straight from the newsletter, see above) against the live
  businesses D1 table's `contact_name` field, catching a DB record that's
  missing or out of sync with what the newsletter actually says (see
  Step 1). `--fix`/`--fix --apply` can write the correction straight to
  D1 (backs up first).
- `hooks/pre-commit` / `install_precommit_hook.sh` — a repo-local git hook
  (run `./install_precommit_hook.sh` once after cloning; git hooks
  themselves aren't version-controlled) that warns, at commit time, if
  `business_owner_map.json` doesn't match the Parishioner Businesses
  section of a `drafts/<date>.both.html` being committed -- i.e. `build.py`
  wasn't re-run after editing the listing. WARN-ONLY, never blocks a
  commit. Deliberately doesn't also check the live D1 table here (that
  needs `--offline`'s local backup inside a hook, which can be stale
  enough to cry wolf) -- that stays a manual Step 1 action.
- `*.html`, `*-sr.html` at the repo root — standalone sign-up/subscribe
  pages linked from newsletter CTAs (Church School, Serbian School,
  Teens/Young Adults, general mailing list).
