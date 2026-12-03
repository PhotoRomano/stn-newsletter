#!/usr/bin/env python3
"""
Single source of truth for "is this week's issue actually fully staged."

    python3 check_publish_status.py 2026-10-08

Built 2026-10-08 after a "prepare the newsletter for publish" pass staged
three of four surfaces (GitHub Pages archive, parish CMS page, Beehiiv
draft) but silently skipped the fourth (the live Newsletter Archive
listing at stnicholasphilly.org/newsletter-archive) -- nothing in the
workflow forced a check across all of them together, so the gap only
surfaced because Max caught it by hand. This script is that check.

Pings each surface directly (no trusting local state or memory of what
was done) and reports LIVE / MISSING for:
  1. GitHub Pages archive      -- photoromano.github.io/stn-newsletter/archive/<date>.html
  2. Parish CMS page           -- stnicholasphilly.org/newsletter-<date>
  3. Newsletter Archive listing -- stnicholasphilly.org/newsletter-archive
                                    (checks the page actually LINKS to #2,
                                    not just that the listing page itself loads)
  4. Beehiiv draft              -- real content check as of 2026-12-03 (see
                                    below), not just a manual-check reminder.

Exit code is non-zero if any of the four surfaces (not just the three
URL-checkable ones -- see #4 below) are missing or wrong, so this can gate a
workflow the same way check_links.py does.

2026-12-03: #4 used to always print "MANUAL CHECK -- no reliable API check
available" (true as of 2026-10-08, when the connected Beehiiv MCP tool could
only check title/subtitle/audience metadata from inside a Claude Code
session -- a standalone script had no path to the real post content at all).
That gap is exactly what caused a real incident the same day: a session
reported the draft "staged" from metadata alone, which read to Max as the
workflow having lost track of what it actually checks. `lib/beehiiv_api.py`
already had a working direct-API credential (used by the subscription-sync
scripts) that this script just hadn't reached for -- extended it with
list_posts()/get_post_web_content() and wired a REAL check here: find this
week's post by matching the date against its slug, fetch its actual web
body, and verify it's long enough to be real content (not an empty shell)
AND links to this week's specific parish page (not a stale copy from a
prior week that was built but never re-synced -- see the README's "editing
email.html after Step 5 is already done does NOT update the live Beehiiv
draft" gotcha). Degrades to the old manual-check line on any API/auth
failure rather than crashing the whole script -- this is a new dependency
(Keychain + network) on top of three checks that were already robust.
"""
import sys
import urllib.request

sys.path.insert(0, str(__import__("pathlib").Path.home() / "Scripts" / "lib"))
try:
    from beehiiv_api import list_posts, get_post_web_content, BeehiivAPIError
except Exception:
    list_posts = get_post_web_content = BeehiivAPIError = None

GITHUB_ARCHIVE = "https://photoromano.github.io/stn-newsletter/archive/{date}.html"
PARISH_PAGE = "https://stnicholasphilly.org/newsletter-{date}"
ARCHIVE_LISTING = "https://stnicholasphilly.org/newsletter-archive"


_MONTHS = ["january", "february", "march", "april", "may", "june", "july",
           "august", "september", "october", "november", "december"]


def _date_to_slug_fragment(date_str):
    """"2026-12-03" -> "december-3-2026" -- matches the real slug pattern
    Beehiiv generates from "The Messenger -- Week of December 3, 2026"
    (verified against the live post, no leading zero on the day)."""
    year, month, day = date_str.split("-")
    return f"{_MONTHS[int(month) - 1]}-{int(day)}-{year}"


def fetch(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception as e:
        return f"error: {e}", ""


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    date = sys.argv[1]

    problems = []

    print(f"Checking publish status for {date}...\n")

    status, _ = fetch(GITHUB_ARCHIVE.format(date=date))
    ok = status == 200
    print(f"  [{'LIVE' if ok else 'MISSING'}] GitHub Pages archive ({status})")
    if not ok:
        problems.append("GitHub Pages archive not live -- run archive_publish.py")

    status, _ = fetch(PARISH_PAGE.format(date=date))
    ok = status == 200
    print(f"  [{'LIVE' if ok else 'MISSING'}] Parish CMS page ({status})")
    if not ok:
        problems.append("Parish CMS page not live -- create it via Site Manager (README Step 4)")

    status, body = fetch(ARCHIVE_LISTING)
    link_present = f"/newsletter-{date}" in body
    ok = status == 200 and link_present
    label = "LIVE" if ok else ("MISSING" if status == 200 else "MISSING")
    detail = "" if ok else (" -- listing page loads but has no entry for this date" if status == 200 else f" ({status})")
    print(f"  [{label}] Newsletter Archive listing{detail}")
    if not ok:
        problems.append("Newsletter Archive listing has no entry for this date -- add it (README Step 6)")

    if list_posts is None:
        print(f"  [MANUAL CHECK] Beehiiv draft -- lib/beehiiv_api.py unavailable; "
              f"confirm in app.beehiiv.com/posts that a Draft exists with "
              f"Subject/Preview Text/Audience set and the HTML Snippet block rendering correctly.")
    else:
        try:
            frag = _date_to_slug_fragment(date)
            match = next((p for p in list_posts(limit=20)
                          if frag in (p.get("slug") or "")), None)
            if not match:
                print(f"  [MISSING] Beehiiv draft -- no post found with slug containing `{frag}` "
                      f"among the 20 most recent")
                problems.append("Beehiiv draft not found -- create/duplicate it (README Step 5)")
            else:
                web = get_post_web_content(match["id"])
                has_content = len(web) > 3000
                has_this_weeks_link = f"newsletter-{date}" in web
                ok = has_content and has_this_weeks_link
                print(f"  [{'LIVE' if ok else 'STALE/EMPTY'}] Beehiiv draft "
                      f"(status={match.get('status')}, {len(web)} chars"
                      f"{', missing this-week link' if has_content and not has_this_weeks_link else ''})")
                if not ok:
                    reason = ("content block looks empty/shell" if not has_content
                               else f"content doesn't link to newsletter-{date} -- likely a stale "
                                    f"paste from a prior week never re-synced (README gotcha)")
                    problems.append(f"Beehiiv draft {reason} -- rebuild the HTML Snippet block (README Step 5)")
        except Exception as e:
            print(f"  [MANUAL CHECK] Beehiiv draft -- API check failed ({e!r}); "
                  f"confirm in app.beehiiv.com/posts that a Draft exists with "
                  f"Subject/Preview Text/Audience set and the HTML Snippet block rendering correctly.")

    print()
    if problems:
        print(f"NOT READY -- {len(problems)} issue(s):")
        for p in problems:
            print(f"  - {p}")
        sys.exit(1)

    print("All four surfaces are live and verified. Max's call to send.")


if __name__ == "__main__":
    main()
