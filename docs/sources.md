# Sources

Candidate sources for the deck, checked on 2026-11-28. Every license below was read on the source itself, or in
its publisher's metadata where the source blocks automated access; the "Checked" column says where.

The deck will be shared on AnkiWeb under CC BY-SA 4.0, like Duolingo Dutch. Three kinds of use matter:

- **Ship**: text from the source appears on cards. Needs an open license compatible with CC BY-SA 4.0
  (CC0, CC BY, CC BY-SA).
- **Derive**: we take facts from the source (which rules exist, their CEFR level, their grouping) and publish our
  own list. Facts are not copyrightable, but a selection and arrangement can be, and site terms can forbid
  scraping, so an open license still matters here.
- **Consult**: we read the source to check our own fresh wording and copy nothing. Any source we can lawfully
  read will do.

This is my reading of the licenses, not legal advice.

## 1. Rule list and order

| Source | Covers | Quality and level | License | Checked | Access | What we may do |
|---|---|---|---|---|---|---|
| [Dutch Fluency grammar](https://www.dutchfluency.com/grammar) | 189 rules in 10 chapters (sounds and spelling, nouns and de/het, pronouns, verbs now, verbs in time, word order, adjectives and adverbs, small words, style) | Learner-oriented, one rule per page with examples, common mistakes and a check. **Each rule is tagged A1–C1**: A1 50, A2 56, B1 48, B2 28, C1 7. Pages updated 2026-10; author given only as the organisation | **CC BY-SA 4.0**, commercial use included (see [below](#dutch-fluency-license)) | every rule page, the Markdown files, the PDF edition, llms.txt | Every rule is published as Markdown with `title`, `level`, `chapter`, `updated` and `license` front matter, listed in [index.md](https://www.dutchfluency.com/grammar/index.md); robots.txt allows `/grammar` | Derive, ship and adapt with credit, a link to the license and a note of our changes |
| [dutchgrammar.com](https://www.dutchgrammar.com/en/) (Bieneke Berendsen) | About 330 pages in 6 chapters: spelling and pronunciation (31), verbs (~110), nouns and articles (29), pronouns (~70), word order (~70), adverbs and adjectives (**1 page**) | Thorough and accurate on verbs, pronouns, word order and spelling. No CEFR levels, no prepositions chapter, conjunctions only inside word order, adjectives almost missing. Last updated 2019 | © 2002–present Bieneke Berendsen, no license (from the site's `copyright.js`) | archived pages on the Wayback Machine | **Live site blocks scripts** with a Cloudflare challenge; the Wayback Machine has the sitemap and most pages | Derive rule names as facts into a hand-maintained seed, consult. Never ship text or examples |
| [Wikibooks Dutch](https://en.wikibooks.org/wiki/Dutch) | 23 lessons plus "A" lessons, and a sortable linguistic index mapping ~60 topics to lessons | Ordered beginner course, older and uneven (some lessons are unfinished stubs). No CEFR levels | CC BY-SA 4.0 (page footer) | page footer, raw wikitext | MediaWiki API | Derive, ship, adapt with credit |
| [Wikipedia: Dutch grammar](https://en.wikipedia.org/wiki/Dutch_grammar) and [Dutch conjugation](https://en.wikipedia.org/wiki/Dutch_conjugation), [Dutch orthography](https://en.wikipedia.org/wiki/Dutch_orthography), [Dutch phonology](https://en.wikipedia.org/wiki/Dutch_phonology) | Full grammar outline: word order, plurals, diminutives, articles, adjective inflection, comparison, pronouns, pronominal adverbs, verbs, modals, te-infinitives, perfect/future/passive, reflexives, numerals, modal particles | Reference structure grouped by part of speech, not teaching order; no levels. ("Dutch nouns" and "Dutch verbs" don't exist as articles; "Dutch verbs" redirects) | CC BY-SA 4.0 | [Wikipedia:Copyrights](https://en.wikipedia.org/wiki/Wikipedia:Copyrights) | MediaWiki API | Derive, ship, adapt with credit |
| Official CEFR / NT2 frameworks | See below | Describe what a learner can do, not which grammar rules belong to a level | Mixed | the documents themselves | PDFs | Not a rule-list source |

What I found on official frameworks:

- The Council of Europe publishes [Reference Level Descriptions](https://www.coe.int/en/web/common-european-framework-reference-languages/reference-level-descriptions)
  (per-level grammar inventories, like *Profile Deutsch*) for Croatian, Czech, English, German, French, Italian,
  Portuguese and Spanish. **There is none for Dutch.**
- [Taalprofielen](https://www.nt2.nl/documenten/disk/taalprofielen_nt2_raamwerk.pdf), the Dutch NT2 framework
  (© 2004 NaB-MVT, parts © Council of Europe), says outright that it doesn't describe grammar as items per level.
  It only says, for example, that grammar at B2 is "reasonably correct".
- SLO's [Doorlopende leerlijnen Nederlands als sterke vreemde taal](https://www.slo.nl/publish/pages/21273/doorlopende-leerlijnen-nederlands-als-sterke-vreemde-taal.pdf)
  (2023) allows copying and derivatives with attribution, but also describes only competences ("simple
  conjunctions such as en, maar").
- The legally fixed NT2 descriptors in the *Regeling eindtermen educatie* are the same competence scales.
- Commercial NT2 courses (Nederlands in gang, Nederlands in actie, Taalsterk…) do tie grammar to levels, but they
  are all rights reserved.

So **Dutch Fluency is the only openly licensed source I found that gives a CEFR level per rule**. Without it, any
A1–B2 levels would be our own judgement.

### Dutch Fluency license

Checked again on 2026-11-28, in six places that all agree:

- **Every rule page** shows, above the footer: "Free to share and adapt under CC BY-SA 4.0, with credit to Dutch
  Fluency", and its metadata says `"license": "https://creativecommons.org/licenses/by-sa/4.0/"` (6 of 6 sampled
  pages, across all chapters).
- **Every rule's Markdown file** has `license: CC BY-SA 4.0` in its front matter and ends "From the Dutch Fluency
  Grammar: https://www.dutchfluency.com/grammar. Shared under CC BY-SA 4.0."
- **The Markdown index** opens with the license and the credit line to use.
- **The PDF edition** (edition 2, 2026-10-09, 805 pages, at `/grammar/download`) has a license page: "Copyright
  2026 Dutch Fluency. This work is licensed under the Creative Commons Attribution-ShareAlike 4.0 International
  License … You may share and adapt it, also commercially, if you credit "Dutch Fluency Grammar,
  https://www.dutchfluency.com/grammar", link to the license, say what you changed, and share your version under
  the same license."
- **The grammar index FAQ**, in English and Dutch, says the same.
- **llms.txt** says "The texts are licensed CC BY-SA 4.0, and every rule is also published as Markdown."

The site-wide [Terms](https://www.dutchfluency.com/terms) §5 ("you can't redistribute … without permission") and
the footer's "All rights reserved" cover the site's other content (podcasts, exercises, stories, apps). The
grammar is the one part that carries its own explicit license, and a CC license is a public grant that can't be
withdrawn for copies made while it applied. The §6 ban on scraping is answered by the Markdown files being
published for reuse and by robots.txt allowing `/grammar`; the pipeline should still fetch politely (one request at
a time, conditional requests, cached).

To keep this checked rather than assumed, the pipeline records each rule's `license` and `updated` fields and fails
the build when a rule's license is anything other than CC BY-SA 4.0.

The credit the license asks for: "Dutch Fluency Grammar, https://www.dutchfluency.com/grammar", a link to CC BY-SA
4.0, and a note of what we changed. It goes in CREDITS.md and on each card's source line.

What I couldn't verify: whether the texts are original to Dutch Fluency. They are credited to the organisation
with no named author, and their style (uniform, answer-first) could mean they were written with AI help. Nothing
suggests they were copied from elsewhere, and since we use only the rule list and levels, plus our own fresh
explanations, this matters little.

### The B1 rules for the A2 exam

Checked on 2026-12-29, when the deck became the grammar for the A2 civic integration exam (how the rules were chosen
is in [rules.md](rules.md#the-b1-rules-for-the-a2-exam)). No source gives the exam's grammar as a list:

| Source | What it says about grammar | Used as |
|---|---|---|
| DUO, [Beoordelingsmodel Spreken A2](https://duo.nl/zakelijk/images/beoordelingsmodel-spreekvaardigheid.pdf) (10 August 2026) | Grammar scored 0–2 by the number of errors; coherence asks for "eenvoudige voegwoorden (zoals en, maar, want en omdat) en/of verwijswoorden (zoals hij, zij, die of dat)" | the only structures an official A2 document names |
| inburgeren.nl, [Taalexamens](https://www.inburgeren.nl/examen-doen/inhoud-taalexamens-a2-b1-b2.jsp) and the [practice writing exam](https://www.inburgeren.nl/images/oefenexamen-schrijven-1.pdf) | Writing: four tasks in 40 minutes, two short emails (with reasons and a new date), a few sentences, a form; greeting and closing printed. Speaking: answers to videos on a computer | what candidates produce |
| SLO, [Doorlopende leerlijnen](https://www.slo.nl/publish/pages/21273/doorlopende-leerlijnen-nederlands-als-sterke-vreemde-taal.pdf) (the Taalunie's Dutch CEFR descriptors) | A2: simple constructions, still basic errors with tense and agreement; cohesion with *en, maar, omdat*; A2+: "the most common linking words" | the level of accuracy expected |
| *Zichtbaar Nederlands* (Coutinho, [preview](https://www.nt2.nl/media/60/9789046906484_inkijk_zichtbaar_nederlands.pdf)) | Labels every topic A1–B2, e.g. *om … te* A2, *zou* A2, past perfect B1, *laten* B1 | evidence per topic |
| *KlasNL* books 1 and 2 (Coutinho, [1](https://www.boom.nl/media/60/9789046907368_inkijk_klasnl_cursusboek_1_a2.pdf), [2](https://www.boom.nl/media/60/9789046908020_inkijk_klasnl_cursusboek_2_a2(1).pdf)) | Written for the A2 exam: *om … te*, *als* and *omdat*, *toen ik…*, inversion | evidence per topic |
| *Nederlands in gang* ([preview](https://www.nt2.nl/media/60/9789046905609_inkijk_nederlands_in_gang.pdf)) and *Nederlands in actie* ([preview](https://www.boom.nl/media/60/9789046908426_inkijk_nederlands_in_actie.pdf)) | A course to A2 and its A2→B1 sequel: a topic first taught in the sequel is beyond A2 for that series | evidence per topic |

Only the tables of contents were read; the books are consulted, never shipped.

## 2. Fact-checking the explanations

The explanations on the cards are Dutch Fluency's own, so these sources are for checking them and for any wording we add. They are consulted, not shipped.

| Source | Covers | Quality and level | License | Checked | Use |
|---|---|---|---|---|---|
| [e-ANS](https://e-ans.ivdnt.org/) (Algemene Nederlandse Spraakkunst, revised 2015–2020, maintained by the INT) | The complete descriptive grammar of Dutch, in Dutch, with Netherlands/Belgium variation | The standard reference; the most authoritative source here | © Instituut voor de Nederlandse Taal, [terms](https://ivdnt.org/gebruiksvoorwaarden): non-commercial or private use, no reproduction without permission | page footer, INT terms | Consult: the main reference for checking our explanations |
| [Taalportaal](https://www.taalportaal.org/) | Scientific grammar of Dutch (and Frisian, Afrikaans) in English: phonology, morphology, syntax | Academic, precise, in English; good for phonology and morphology | © INT, same [terms of service](https://ivdnt.org/english/terms-of-service/): all rights reserved, non-commercial or private use | page footer, INT terms | Consult |
| Broekhuis et al., *Syntax of Dutch* (8 volumes) | Nouns, adjectives, adpositions, verbs (3 volumes), coordination and ellipsis | Exhaustive academic syntax, in English, far too technical for learners; best for word order, er, verb clusters | AUP volumes 2012–2016: **CC BY-NC-ND 4.0** (Verbs vol. 3: CC BY-NC-ND 3.0); Coordination (2019): CC BY-NC 4.0; Routledge reissues (2025): CC BY-NC 4.0 | Crossref license metadata (OAPEN blocks automated access with an Anubis proof-of-work page) | Consult. NC and ND rule out shipping any of its text |
| Wikipedia and Wikibooks (above) | Broad coverage, in English | Mostly reliable and sourced, but uneven | CC BY-SA 4.0 | | Consult, and may be quoted or adapted |
| [Woordenlijst](https://woordenlijst.org/leidraad) Leidraad (Taalunie) | Official spelling rules: d/t, hyphens, diaeresis, plurals | Authoritative for spelling | © Nederlandse Taalunie, all rights reserved | page footer | Consult for spelling rules |
| [Taaladvies.net](https://taaladvies.net/) (Taalunie) | Usage advice: hun/hen, die/dat, d/t forms… | Authoritative, short answers | No open license found | | Consult |
| Dutch Fluency, dutchgrammar.com (above) | Learner-level explanations | Good cross-check for whether a learner explanation is complete | See above | | Consult. Copying no wording, even where the license would allow it |
| English Wiktionary via kaikki.org | Forms of every word: articles, plurals, diminutives, verb forms, comparatives | Already used and validated by Duolingo Dutch | CC BY-SA 4.0 | Duolingo Dutch credits | Ship: it generates the mechanical questions |

## 3. Example sentences

| Source | Size | Quality and level | License | Checked | Use |
|---|---|---|---|---|---|
| [Tatoeba](https://tatoeba.org/) | 201,410 Dutch sentences, 148,658 with a direct English translation, more through a third language | Short everyday sentences, mostly beginner vocabulary. 90% (181,372) are written by authors who list Dutch as their native language (level 5 in Tatoeba's user languages), which gives us a quality filter. Some are Belgian Dutch (1,167 tagged "Dutch - Belgium") | CC BY 2.0 FR, some CC0 | [terms of use](https://tatoeba.org/en/terms_of_use) §6.2 | Ship. The baseline, as you planned |
| Tatoeba audio | 9,041 Dutch sentences with audio, 6,965 by one speaker | Real human speech | 7,699 CC BY-NC 4.0, 1,342 without a license | `sentences_with_audio` export | **Don't use**: NC can't go into a CC BY-SA deck. Supertonic TTS stays, as in Duolingo Dutch |
| English Wiktionary usage examples (in the kaikki.org extract already cached) | 8,660 usage examples of 3+ words with an English translation | Written by editors to show one word's use; short, often beginner-level | CC BY-SA 4.0 | | Ship the `example` type only. Skip the 2,608 `quotation` entries: they quote books and newspapers that Wiktionary itself doesn't license |
| [Wikibooks Dutch](https://en.wikibooks.org/wiki/Dutch) lessons | Not counted; small | Beginner level, written to show grammar points | CC BY-SA 4.0 | | Ship, for rules where Tatoeba is thin |
| OPUS wikimedia and GlobalVoices (used by Duolingo Dutch) | Large | News and Wikipedia register, long sentences, human translation | CC BY-SA 4.0 / CC BY 3.0 | Duolingo Dutch credits | Ship, fallback only; rarely beginner-level |
| [Common Voice](https://github.com/common-voice/common-voice) Dutch sentence collection | 61,722 sentences | Short, but no translations, and much of it reads like parliamentary text | CC0 | repository README | Fallback with a machine translation (Opus-MT, tagged as in Duolingo Dutch). Low priority |
| [UD Dutch Alpino](https://github.com/UniversalDependencies/UD_Dutch-Alpino) and [LassySmall](https://github.com/UniversalDependencies/UD_Dutch-LassySmall) | 13,603 + 17,120 sentences with hand-checked syntax trees | Newspaper and Wikipedia text, not beginner-level, no translations | CC BY-SA 4.0 | LICENSE files | **Test data**, not cards: gold-standard parses to check that our code finds subordinate clauses, verb clusters and separable particles correctly |
| Dutch Fluency examples | A few per rule | Written for learners | CC BY-SA 4.0 | | Not as answers: we can't tell whether they're human-written, and they're written to illustrate the rule rather than taken from real use |
| OpenSubtitles, TED, Europarl (OPUS) | Large | Conversational (subtitles) or parliamentary | OpenSubtitles: unclear rights; TED: CC BY-NC-ND; Europarl: no stated restrictions, but parliamentary register | | Don't use |

Supporting data for choosing beginner-level sentences:

- **Duolingo Dutch's word list and lexicon** (CC BY-SA): a sentence made only of words the companion deck teaches
  is beginner-level by construction, which ties the two decks together.
- **[wordfreq](https://github.com/rspeer/wordfreq)** (data CC BY-SA 4.0) for frequency ranks of words outside
  that list. Its data is frozen (see its SUNSET.md), which doesn't matter for frequencies.

## Decision

Chosen on 2026-11-28:

- **Rule list and order:** Dutch Fluency's rules at A1–B2 (182 of 189), grouped by its chapters and ordered by
  level, then chapter. The pipeline fetches `index.md` and each rule's Markdown and writes `rules.json`; our
  additions (question types per rule) live in a separate file that fails the build when a rule it names disappears
  upstream. The explanations on the cards are Dutch Fluency's own (opening paragraph, plus pattern, examples,
  background and common mistakes behind a More button), which their license allows with credit.
- **Fact-checking:** e-ANS first, then Taalportaal and *Syntax of Dutch* for the hard cases (word order, er, verb
  clusters), and the Woordenlijst Leidraad and Taaladvies for spelling. All consulted only.
- **Sentences:** Tatoeba, filtered to native-speaker authors and preferring Duolingo Dutch vocabulary, then
  Wiktionary usage examples (not quotations), then Wikibooks, then OPUS. UD treebanks to test the clause and verb
  detection. No Tatoeba audio.
- **Netherlands Dutch only.** Sentences tagged "Dutch - Belgium" on Tatoeba are left out, and the README will say
  so.
