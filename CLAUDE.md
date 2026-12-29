# Working on Dutch Grammar

An Anki deck with the grammar for the Dutch A2 civic integration exam: it practises the rules of
[Dutch Fluency's grammar](https://www.dutchfluency.com/grammar) on real Tatoeba sentences. The README explains the
deck, `docs/pipeline.md` how each step works, `docs/rules.md` every rule decision made so far (and the **Later**
list), and `docs/sources.md` why each source was chosen. Read those first.

## Status

A1 (lessons 001–047), A2 (048–100) and the 18 B1 rules chosen for the A2 exam (101–118) are built. The deck's scope
is the A2 exam's grammar, not all of B1: a further B1 rule is added only by agreement with the user, and
`docs/rules.md` says how the B1 rules were chosen.

**The deck is in use.** From the A2 release on, people study it, so their progress must survive every update:

- A note's identity is its key (`rule-id`, or `rule-id/kind/word` for drills; see `data/note_keys.json`). Never
  change a key, a GUID namespace, a deck ID or a model ID. To rename a rule, map the old key in
  `data/guid_aliases.json`.
- Adding fields to a note type is allowed (Anki's Merge note types handles it); removing or reordering fields is not.
- Lesson numbers are part of the tags people filter on: A1/A2 numbers and B1's 101–118 stay as they are. Lessons are
  numbered in Dutch Fluency's order, so adding a B1 rule in an earlier chapter would renumber later lessons; number
  any new rule after 118 instead (the `Lessons` class needs a change for that).
- The deck step lists notes that disappeared since the last build. Treat any entry there as a bug unless it was
  agreed with the user.

## How a round goes

1. **Plan** the next chapter: a table per rule with a link to its Dutch Fluency page, the cards (choose, change the
   form, put in order, find the mistake, listen) and a **Drills** column. Say plainly when a rule can't be built from
   the data and propose skipping it. The user reviews the plan before anything is built.
2. **Build** the generator (one module per level and chapter, such as `small_words_a2.py`), register it in `cli.py`,
   add the rule to `data/deck_rules.json`, run `questions` (and `drills`), and review random samples of every pattern
   for false positives before going on. Fix the rule that made a bad sample; never patch single items.
3. **Test** (`uv run pytest`), build the deck, and render every card in headless Chrome to catch template errors.
4. **Audio:** `nice -n 19 uv run dutch-grammar audio` (it is heavy, so run it in the background at low priority).
   Listening words need the user's approval by ear (`review`).
5. **Translations:** `uv run dutch-grammar translate --language fa --name "Persian (Farsi)"` translates the new rules
   (it needs `ANTHROPIC_API_KEY` in `.env`; it costs a few cents per rule).
6. **Docs:** a section per rule in `docs/rules.md`, the README status and drill list, and any user-facing text.
7. **Commit** in three commits: code and tests, docs, data and audio. No AI attribution. Push or tag only when asked.

## Conventions

- Everything comes from public sources by rule: Tatoeba, Wiktionary (via kaikki), NT2Lex, Dutch Fluency. No
  hand-written per-item data from memory. When the data can't support a card, leave it out and say so.
- Netherlands Dutch only.
- Generated mistakes must never be real Dutch in context; find-mistake cards are half right, half wrong.
- Test output goes in the gitignored `scratch/`.
- The user decides pedagogy: propose drills per rule with reasons, and flag supplements several rules share as a
  standalone group.
