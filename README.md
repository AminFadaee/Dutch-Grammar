# Dutch Grammar

An Anki deck with the grammar for the Dutch civic integration exam at A2 (*inburgeringsexamen*), practised by
applying each rule to real sentences, and the pipeline that builds it. A companion to the vocabulary deck
[Duolingo Dutch](https://github.com/AminFadaee/Duolingo-Dutch).

**Get the deck:** download `dutch_grammar.apkg` from the
[latest release](https://github.com/AminFadaee/Dutch-Grammar/releases/latest).

**Status: complete for the A2 exam.** The deck has every A1 and A2 rule of Dutch Fluency's grammar and the 18 B1 rules
an A2 candidate needs. A1 has all 47 of its rules (Dutch Fluency's three study-advice pages are left out) and A2 has 53
of its 56: *How to learn de and het* is study advice, and *it for things* and *jawel* are left out because the sentences
available can't support them. The B1 rules were chosen for the exam (how, in [docs/rules.md](docs/rules.md#the-b1-rules-for-the-a2-exam)):
*elkaar*, relative *die* and *dat*, perfect or simple past, *zullen*, *zou* for polite wishes and requests, infinitives
with *te*, *om te*, *worden* as "become", verbs and adjectives with a fixed preposition, the subordinate clause first,
*als, wanneer* or *toen*, the jobs of *er*, *er* with numbers, where adverbs go, *daarom, toch, dan, daarna*, *meer* and
*meest*, and *ander* and *anders*. Drills cover conjugation, the simple past, past participles,
conjunctions, numbers, the calendar, the clock, pronouns, the alphabet, irregular plurals, d-stem verbs, separable
verbs and adjective forms.

## The deck

Most cards give you a real sentence to change, complete or put in order, and show the rule on the back. Each rule
also has a few questions about the rule itself, for the parts worth knowing by heart, such as *At the end of a word,
how do you pronounce d and b?*

There is one note per grammar rule, with one card for each kind of question the rule is practised with, so a rule is
checked from several angles. Each card holds up to 100 questions, drawn from different sentences than the rule's other
cards. The card picks one from the date, the rule and the card, so the front and back agree: over any 100 days in a
row each question comes up once, and reviews on different days almost always show different questions. Reviewing a
card twice on the same day shows the same question.

| Question type | Front | Back |
|---|---|---|
| Change the form | a sentence with one word underlined and a box to type its new form | your answer marked right or wrong and the real sentence with the word highlighted |
| Put in order | a sentence with a gap and its missing words shuffled; tap them in order | the same; an order known to be correct is marked ✓, any other order of the right words ≈ with the original to compare |
| Choose | a sentence with a gap and buttons for the options (*de*/*het*, *werk*/*werkt*) | the same |
| Find the mistake | a sentence with one word underlined; answer Right or Wrong, and type the correct form if wrong | the real sentence and, if the word was wrong, the correction |
| Listen | a play button and two words that differ in one sound (*man*/*maan*); press play and choose | your choice marked, and the word with its meaning |
| Answer from the rule | a question about the rule | the sentence of the rule that answers it, and the rule's explanation with that sentence in bold |

<p>
  <img src="docs/samples/choose.webp" width="49%" alt="Choose card: de or het in Pas op de hond!">
  <img src="docs/samples/change-form.webp" width="49%" alt="Change the form card: roept becomes riep">
  <img src="docs/samples/order.webp" width="49%" alt="Put in order card: Ik mag niet roken">
  <img src="docs/samples/find-mistake.webp" width="49%" alt="Find the mistake card: een oud auto corrected to oude">
  <img src="docs/samples/listen.webp" width="49%" alt="Listen card: man or maan">
</p>

A question only asks what its rule decides. Where the rule works from another form of the word, the front shows it:
the infinitive for a verb ending (*Infinitive: zitten*), the singular for a plural, the base form for an adjective
ending, the noun for an article. A spelling question shows a related form that gives the answer away by the rule (*ik
form: zit* for *Wij ziten hier*), and is left out when there is none. Find-the-mistake cards for the sound and
spelling rules have a Hear it button on the front that plays the word. Where Tatoeba has enough sentences, a card
prefers the ones whose word is at or below the rule's level in NT2Lex, so you rarely meet a word you have never seen.
A right sentence names the mistake it could have had (*No mistake here (not mann)*).

Every back plays the real sentence at the press of a button (audio never plays on its own), and shows the English
translation, the rule as Dutch Fluency explains it in a few sentences, with a More
button for its pattern, examples, background and common mistakes, and links to the sentence on Tatoeba and the
rule on Dutch Fluency. The part of the pattern the question applies is in bold, and repeated above the More button.

The answers are real sentences written by native speakers on [Tatoeba](https://tatoeba.org/). Only the question is
generated, mechanically, and code checks that each one turns back into its sentence and shows the rule. The exceptions
are labelled on the card: the clock drill, made from Dutch Fluency's rule for telling the time, the listening
cards, which play single words from Wiktionary, and the example sentences of the Forms drills whose word Tatoeba has
no sentence for, written for the deck by Claude.
For example, the simple-past questions take a real past-tense sentence and put its verb in the present using the
verb forms in Wiktionary.

### Drills

Where a rule has parts that must be learned word by word, the deck adds drills in the subdeck
`Dutch Grammar::Forms`, so they can have their own daily limit for new cards. Each rule's reasoning for having drills
or not is in [docs/rules.md](docs/rules.md).

<p>
  <img src="docs/samples/conjugation.webp" width="49%" alt="Conjugation grid for zijn">
  <img src="docs/samples/spelling.webp" width="49%" alt="Spell a name card for Lodewijk">
</p>

- **Simple past** (`Forms::Simple past`): the infinitive, and you type the past (*gaan* → *ging*); irregular verbs also
  the other way round (*ging* → *gaan*), unless two verbs share the past (*rook*, from *ruiken* and *rieken*). The back
  shows the forms, the meaning and a real sentence. Every A1 verb, and from A2 up only the irregular ones.
- **Past participles** (`Forms::Past participles`): the infinitive, and you type the participle (*eten* → *gegeten*);
  the back shows it with its auxiliary (*heeft gegeten*, *is gegaan*). Every A1 verb, and from A2 up only the
  irregular ones.
- **Conjugation:** one card per verb with a box for each person of the present tense (*ik*, *jij*, *u*,
  *hij/zij/het*, *wij/jullie/zij*), marked box by box on the back. Every A1 verb, and from A2 up only the verbs whose
  present doesn't follow the rules. In its own subdeck, `Dutch Grammar::Forms::Conjugation`, tagged with every rule
  it belongs to.
- **d-stem verbs:** one note that rotates daily through 50 regular verbs whose stem ends in *d* (*vinden, worden,
  antwoorden*), with a box for *ik*, *jij*, *jij* after the verb, *u* and *hij*.
- **Numbers and the calendar** (`Forms::Numbers`, `Forms::Calendar`): grids of numbers in groups (1–10, 11–19, each
  decade, and the same for ordinals) and of the days and months.
- **Irregular plurals** (`Forms::Plurals`): the singular, and you type the plural (*kind* → *kinderen*), and the other
  way round, for the 16 nouns up to B2 with no regular plural.
- **Pronouns** (`Forms::Pronouns`): grids of the object, possessive and reflexive pronoun for each person (from Wiktionary's
  pronoun table), *deze/die/dit/dat* and the question words (from Dutch Fluency's own lists).
- **Alphabet** (`Forms::Alphabet`): grids of the letter names, and two cards that rotate daily: spell a name, and spell
  the letters of a postcode. The letter names are recordings of people, from Wikimedia Commons.
- **Adjective forms** (`Forms::Adjectives`): a grid per adjective with its *-e* form, comparative and superlative
  (*groot → grote, groter, grootst*); regular ones only at A1, and none with a *meest* superlative (*meest logisch*),
  whose one-word forms in Wiktionary are unreliable. Plus one grid for *goed, veel, weinig, graag*.
- **Separable verbs** (`Forms::Separable verbs`): one note per separable verb up to A2, with its meaning, both shapes
  (*ik denk … na*, *omdat ik nadenk*) and a real sentence. The 27 that Duolingo Dutch also teaches as words are tagged
  `DG::In_Duolingo_Dutch`.
- **Clock:** one note that rotates through each shape of clock time (*:00* to *:55*), with both readings accepted where
  Dutch has two.
- **Conjunctions:** one note per conjunction. For the subordinating ones (*dat, omdat, als, toen, terwijl, hoewel,
  of*), choose between the real order and the verb moved to second place; for *en, maar, of, want, dus*, between the
  real order and the verb moved to the end.

The deck doesn't drill the article of every noun: the vocabulary deck
[Duolingo Dutch](https://github.com/AminFadaee/Duolingo-Dutch) does, with every noun. If you also study Duolingo
Dutch, the cards tagged `DG::In_Duolingo_Dutch` ask what it already asks: suspend them (`tag:DG::In_Duolingo_Dutch`)
and practise those words there. It teaches the Dutch of the
Netherlands: sentences Tatoeba tags as Belgian Dutch are left out, and so are sentences with Belgian words such as *ge*
and *gij*.

## How to use the deck

Every note is tagged three ways: its CEFR level (`DG::Level::A1`), its chapter (`DG::Chapter::Verbs_in_time`) and its
rule (`DG::Rule::present-tense`), which a rule shares with its drills. The B1 rules keep Dutch Fluency's level,
`DG::Level::B1`. Every rule also has a numbered lesson, one rule each, in Dutch Fluency's order:
`DG::Lesson::001_alphabet` to `DG::Lesson::047_days-months-dates` for A1, `DG::Lesson::048_false-friends` to
`DG::Lesson::100_transport-prepositions` for A2, and `DG::Lesson::101_each-other` to
`DG::Lesson::118_adjective-prepositions` for the B1 rules.

- **Everything at once:** study the deck as it comes. The rules arrive in Dutch Fluency's order; the drills come from
  their own subdeck, `Dutch Grammar::Forms`, which you can give its own daily limit for new cards.
- **Lesson by lesson:** suspend the whole deck, then unsuspend one lesson when you're ready for it: search
  `tag:DG::Lesson::001*` in the browser, select all, and unsuspend. A lesson holds its rule and the drills for exactly
  that rule at that level: lesson 022 (the present tense) has the conjugation of 81 regular verbs, lesson 024 (*zijn*
  and *hebben*) those two.
- **What you need:** suspend the whole deck and unsuspend by tag, such as one rule (`tag:DG::Rule::modal-verbs`), a
  chapter (`tag:DG::Chapter::Pronouns`), or everything up to a level (`tag:DG::Level::A1 or tag:DG::Level::A2`).
- **Just the exam:** the Forms drills also hold irregular verbs and plurals up to B2. To leave those out, suspend the
  whole deck and unsuspend `tag:DG::Level::A1 or tag:DG::Level::A2 or tag:DG::Lesson::1*` (the A1 and A2 rules, and lessons 101 to 118).

Every drill has a CEFR level too. A verb's level is the first level at which
[NT2Lex](https://cental.uclouvain.be/cefrlex/nt2lex/), a word list built from Dutch textbooks for learners, finds it in
more than one textbook, and never lower than its rule's level: the simple past drills start at A2, where the simple
past is taught.

Suspend cards rather than deleting them: deleted cards come back when you import an update.

### In Persian (Farsi)

`uv run dutch-grammar deck --language fa` builds `build/dutch_grammar_fa.apkg` locally (it isn't released): the same
deck with the rule explanations in Persian (Farsi), translated from Dutch Fluency's English by Claude, with every Dutch
example kept as written, and the rule questions in Persian. The practice sentences and their English
translations stay as they are. Both packages share their notes, so pick one per Anki profile; importing the other later swaps the
explanations and keeps your progress. A rule whose translation is missing or out of date shows the English, and so
does a rule question whose translation is.

## Pipeline

| Step | Command | Reads | Writes | Source |
|---|---|---|---|---|
| Rules | `rules` | | `rules.json` | [Dutch Fluency Grammar](https://www.dutchfluency.com/grammar): rule list, levels and chapters |
| Questions | `questions` | `deck_rules.json`, `rules.json` | `questions.json` | Tatoeba, English Wiktionary via [kaikki.org](https://kaikki.org/dictionary/Dutch/), Duolingo Dutch's word list, NT2Lex |
| Drills | `drills` | `deck_rules.json`, `rules.json`, `questions.json` | `drills.json` | the same, and [NT2Lex](https://cental.uclouvain.be/cefrlex/nt2lex/) |
| Audio | `audio` | `questions.json`, `drills.json`, `deck_rules.json` | `audio.json`, `audio/` | [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) |
| Letters | `letters` | `drills.json`, `letter_recordings.json` | `letters.json`, `audio/letters/` | [Wikimedia Commons](https://commons.wikimedia.org/): Wiktionary's recordings of the letter names |
| Review | `review` | `questions.json`, `audio.json` | `build/review.html`; with `--approve`, `audio_reviews.json` | your ears, for the listening words |
| Translate | `translate --language fa --name "Persian (Farsi)"` | `rules.json`, `deck_rules.json` | `translations/fa.json` | Claude (Sonnet 5.5), with your `ANTHROPIC_API_KEY`; or `--export`/`--import` |
| Points | `points [--language fa]` | `rules.json`, `deck_rules.json`, `questions.json` (`translations/fa.json`) | `points.json` (`translations/fa.points.json`) | Claude (Sonnet 5.5), with your `ANTHROPIC_API_KEY`; or `--export`/`--import` |
| Deck | `deck [--language fa]` | all of the above | `build/dutch_grammar.apkg` (`dutch_grammar_fa.apkg`) | |

How each step works, and the data files written by hand, are described in [docs/pipeline.md](docs/pipeline.md).

## Usage

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv run dutch-grammar rules
uv run dutch-grammar questions
uv run dutch-grammar drills
uv run dutch-grammar audio
uv run dutch-grammar letters
uv run dutch-grammar review
uv run dutch-grammar points
uv run dutch-grammar deck
uv run dutch-grammar deck --language fa
```

`uv run dutch-grammar samples` renders the sample cards in this README from the built deck (it needs Chrome).

Each step reads the previous step's file, so any step can be rerun on its own. Every command takes `--help`.
Downloads are cached in `.cache/` (about 300 MB). The questions step takes about four minutes.

## Releasing

Releases are built by GitHub Actions from the committed data. Pushing a tag `v<date>` builds `dutch_grammar.apkg` and
publishes it as a release.

## Development

```sh
uv run pytest
```

## License

The code is under the [MIT license](LICENSE). The data is under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/), as required by its sources; see
[CREDITS.md](CREDITS.md).
