# Handoff — Ashtadhyayi Explorer 1.1.0 (not committed, not pushed)

Date: 2026-12-14. The user builds the exe and installer; nothing is pushed without their OK.

## What 1.1.0 adds (all tested from source with a scripted window test)
- Home in the website's menu order, with the new sections:
  - Commentaries as books (`vyakhyana`): Siddhanta Kaumudi and Laghu Kaumudi by chapter
    (chapter introductions p1, p10… sit at the top of their chapter), others by pada.
  - Sutras by kind (`sutratype`), Words of the sutras (`wordindex`), Sutras in other orders
    (`sutrakrama`: 7 books, each in its own / Ashtadhyayi / A–Z order).
  - Vaijayanti kosha with Amara and Halayudha; Sarasvatikanthabharana renamed.
  - Noun forms show the step-by-step prakriya (shabda/shabdaprakriya.txt); Ctrl+R lists its sutras.
- Things the website adds later show up by themselves after Update texts:
  - a new sutraani/*.txt commentary appears under every sutra;
  - a new kosha/*.json dictionary joins Ctrl+K (on by default), a verse list becomes a book;
  - a new mahabhashyam/N.txt ahnika appears;
  - any other new file appears under "More texts of the website" (`newdata`), browsable.
  - Tested with fake files in a temp store (scratchpad future.py) — all four appear.
- Once a day at start (setting, on by default) a quiet check for new texts; it speaks only when
  something is new, then asks, listing "folder: N new, M changed".
- Settings: dictionaries checklist (Space on/off); the index is made again when the set changes.
- Ctrl+D on a bookmark/link toggles its target (removes a bookmark from the Bookmarks folder).
- Commands on an empty or filtered-to-nothing list now speak why nothing happened.
- Focus goes back to the list/details after Alt+Tab.

## Not yet tested live
- Alt+Tab focus return with NVDA, and the start-up update check against the real GitHub.
- First rebuild of koshaindex.db with ~31 dictionaries (bigger, slower once).

## Still to do (after the user says it is stable)
- KEYS_HELP, README text for the new sections and settings.
