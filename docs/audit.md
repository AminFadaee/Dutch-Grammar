# A2 audit (2026-11-30)

Four read-only audits by fresh agents at the end of A2. Two finished (drills, deck build); two stopped on the
weekly usage limit and should be rerun after it resets on 5 December: **generated questions** (questions.json, wrong
Dutch taught) and **docs against reality** (README, CLAUDE.md, CREDITS, docs/*, the deck description).

Items 1–9 and 13 were fixed on 2026-11-30 (marked **Fixed**), and the rest the same day by hand (see the end).

## Critical

1. **Fixed.** **GUID clash.** The question-words and demonstratives grids (`drills.py:419`, `:430`) use the keys
   `question-words` and `demonstratives`, which are also those rules' note keys; `deck.py:412` and `:580` both pass
   them to `note_guid`. 1089 notes, 1087 GUIDs. Measured with the `anki` library: an update with Merge note types
   merges the two note types and breaks the cards (`missing template`). Fix: give the grids their own keys
   (`pronouns/demonstratives`…) and assert unique keys in `build_deck`. Already in v2026.11.29.1.

## High: wrong teaching

2. **Fixed.** **Conjunction order cards** (`clauses.py:76`, `ClauseFinder.final_cluster`/`is_verb`): homographs counted as verbs
   (*niet, nodig, geld, druk, jong, school, boek, brief, trein*), so the wrong option moves the wrong word: ~104 of
   538 subordinating items (*of* 28, *toen* 22, *als* 18, *omdat* 15, *dat* 14, *terwijl* 6, *hoewel* 1). The
   first-token-as-subject guess does the same (*het zou experiment lukken*). "Schiet op of we komen te laat!" under
   subordinating *of* marks V2 as correct. "L.A." breaks tokenisation.
3. **Fixed.** **Examples showing another word.**
   - Separable (`split_examples`, `drills.py:594`): last token taken as the particle with no part-of-speech or
     sentence-boundary check: *overstappen* "Sla deze stap niet over", *weglopen* "langs de weg", *weglaten* "Hoe laat
     wil je weg?", *aanpassen*, *afdoen* (spans two sentences), *opluchten*, *autorijden*, *overgaan* (waarover),
     *omgaan* (gaan om), *afspringen* (van … af), *binnenkomen* (naar binnen). ~11 of 156. *uitgeven* example is
     Belgian.
   - Simple past (`owner_of_past`, `:138`, `:188`): homographs: *bidden* "bad", *hijsen* "hees", *bergen* "borg",
     *varen* "Voer het wachtwoord in". *doorlopen*/*doorvaren* highlight *liepen*/*voer* with *door* as preposition.
   - Participles (`owner_of_participle`): infinitives and adjectives: *onderhouden*, *onthouden*, *onderscheiden*
     ("te …"), *genezen*, *verdenken* "heel verdacht", *spannen* "gespannen", *dragen* (zich gedragen), *verblijven*
     (simple past). A written example exists for several but is only used when Tatoeba has none.
4. **Fixed.** **Correct answers marked wrong.** `Verb.past` keeps one form per slot (`lexicon.py:85`): *wou*, *jaagde*,
   *vrijde/gevrijd*, *krijste/gekrijst*, *gehoefd*. *vergeten* only "is vergeten". Plurals show two forms but accept
   the first (*kinders*, *snedes*); *winkelcentrums* missing. Grids don't fold accents (`grid.js:17`): *één*
   rejected; 12:35 accepts one spelling only. Question-word grid: *welk* rejected.
5. **Fixed.** **Case-only mistakes** (`card.js:21-33` lowercases): 112 find-the-mistake questions whose error is a capital
   (capital-letters 50, subject-pronouns 25, days-months-dates 21, u-or-jij 16) accept the mistake as the correction.
6. **Fixed.** **iOS typing.** Curly apostrophes not normalised (85 answers like *auto's*); no `autocorrect="off"` on inputs
   (`card.js:57-61`, `120-124`, `grid.js:61-64`). Inferred, not tested on a device.

## Medium

7. **Fixed.** ***plegen***: drilled in the archaic "be used to" sense (*placht, geplacht*); its example is "pleegde zelfmoord".
8. **Fixed.** **README claim** "every question before any repeats" (`README.md:23`) is false: `daily.js:38` picks
   `order[today % n]`.
9. **Fixed.** **Written examples:** *ontbreken* (Belgian construction), *bergen* (should be *opgeborgen*), *participium*
   (unnatural). Tatoeba translation errors: "Zijn gezicht werd rood" = "Her face", "Ik heb het verkeerd gegrepen".
10. **Source data (Wiktionary, NT2Lex): the user decides per rule or threshold.** ~30 misleading first-sense glosses
    (*inwonen* "move in", *strijken* "stroke", *uitmaken* "break up", *bevallen* "please" with a birth example…);
    ~15 non-gradable adjectives drilled with -er/-st (*nationaler, kapotter, doder, vuurroder, dichtbije*); rare
    words at A2 (*schor, guur, gaar, mal, kil, zat, straf*); *inwonen* at A1; *krijsen* strong forms.

## Low

11. Front and back can pick different questions across the 04:00 rollover (`daily.js:23-26`).
12. `origins()` (`deck.py:491-498`): alias winner depends on set order; a cycle would loop. No aliases exist yet.
13. **Fixed.** Deck description says "from A1 to B2" (`deck.py:469`).
14. "Removed since the last build" compares with every key ever recorded, so 40 never-released removals repeat on
    every build; 23 released trema participles were removed (orphans for anyone who imported v2026.11.29.1).
15. Form keys carry no rule (`deck.py:343`); two rules drilling the same verb would collide (the assert in 1 catches
    it). Card types must be appended, never inserted (`CARD_NAMES` order).
16. 116 B1/B2 drill notes have no lesson tag (intended until B1).

## Checked and fine

Numbers, ordinals, calendar, alphabet, names and postcodes, pronoun and demonstrative grids, d-stem set, irregular
comparison, conjugation cells; media (nothing missing or unused); model and deck IDs; tag spelling, lessons 001–100;
field escaping; answer spans; RTL markup in the Farsi build; dark mode selectors.

## How they were fixed

1. The grids' keys are `pronouns/question-words` and `pronouns/demonstratives`; the build fails on duplicate keys.
2. A word counts in the final verb cluster only if it has no other part of speech, or is a form of an auxiliary or
   modal (and not a determiner, like possessive *zijn*); clauses with *het* + noun as subject, abbreviations and
   doubled words are skipped.
3. Separable examples: the verb is the clause's only finite verb and follows no determiner, with no punctuation
   between it and the particle, no circumposition (*van … af*) and no *waar/daar/hier/er* opening. Past examples:
   a form that is also a noun or adjective must sit next to a subject, and one that reads as a present with *ik* or
   *je* is skipped; the question-based example must show one of the drilled forms. Participle examples: no *te*,
   *dan*, *om* or intensifier before, no verb after, no past homograph in a subordinate clause; homographs resolve
   to the drilled verb only when the other verb isn't in NT2Lex. Gaps are written examples (30 more).
4. Every past and participle form Wiktionary lists is shown; *één* and *welk* are accepted. Forms Wiktionary doesn't
   list (*jaagde, gehoefd, krijste*) stay a source issue.
5. A find-the-mistake question whose mistake is only a capital letter compares case-sensitively.
6. Curly apostrophes count as straight ones; inputs set `autocorrect="off"`.
7. A homograph verb (two Wiktionary entries with different pasts) is drilled only when its first entry is the one
   Tatoeba uses most, so the gloss matches; *plegen* left the drills.
8. The README says what the date-based pick really does.
9. Rewritten: *ontbreken*, *bergen*, *participia*.
13. The description says A1 and A2, with B1 and B2 to come.

## Fixed by hand (2026-11-30)

At the user's request, the remaining items were fixed with hand-written data in `data/form_overrides.json` and
`data/sentence_overrides.json`, each failing the build once Wiktionary catches up:

10. 57 glosses rewritten (`meanings`), 30 adjectives left out of the grids (non-gradable, or rare at A2), past and
    participle forms Wiktionary lacks added (*jaagde, krijste, vrijde, gehoefd, gekrijst, gevrijd*), and the
    auxiliary set for the 25 verbs whose auxiliary was missing, assumed or one-sided (*vallen · is gevallen,
    vergeten · is/heeft vergeten*). Two Tatoeba sentences with wrong translations are skipped.
11. The back reuses the day the front picked (`daily.js`), so they agree across the 04:00 rollover.
12. `origins()` resolves aliases in sorted order and fails on a cycle or two keys aliased to one.
14. `note_keys.json` keeps the `current` keys and the `retired` ones, so the report lists only what disappeared
    since the last build.

## Second round (2026-11-30)

A verification agent checked the fixes above. Fixed after it: the front and back now share the day (the stored state
was cleared after the pick); separable verbs are split in the wrong conjunction option (*ik kom Tom tegen*); 20 more
bad sentences are skipped in `sentence_overrides.json`; verbs of motion take both auxiliaries; *uitzien*,
*aanpakken*, *loslopen* and *bevinden* glosses; *lokaal* left out; *zegde* and *kinders* removed; *wou* accepted on
the past-tense rule cards; the case-sensitive check still tidies spaces and punctuation; every alias cycle is caught
and the duplicate check compares GUIDs. Left: Anki's own typed answer on the Forms cards compares with one form, so
alternatives shown on the back (*wou*, *snedes*) still show as a mismatch; *winkelcentrums* isn't added, because a
regular -s plural would drop the noun from the irregular-plural drill. No further agent audit was run, to save usage.
