# Dutch Grammar

An Anki deck for practising Dutch grammar by applying each rule to real sentences, and the pipeline that builds it.
A companion to the vocabulary deck [Duolingo Dutch](https://github.com/AminFadaee/Duolingo-Dutch).

**Get the deck:** download `dutch_grammar.apkg` from the
[latest release](https://github.com/AminFadaee/Dutch-Grammar/releases/latest).

**Status: in progress.** A1 is complete: all 47 rules on nouns, verbs now, verbs in time, word order, adjectives and
adverbs, small words, pronouns, and sounds and spelling (Dutch Fluency's three study-advice pages are left out), plus
three A2 rules, the simple past (two) and subordinate clauses, with drills for conjugation, the simple past, past participles,
conjunctions, numbers, the calendar, the clock, pronouns and the alphabet.

## The deck

Cards never ask you to recite a rule. Each one gives you a real sentence to change, complete or put in order, and
shows the rule on the back.

There is one note per grammar rule, with one card for each kind of question the rule is practised with, so a rule is
checked from several angles. Each card holds up to 100 questions, drawn from different sentences than the rule's other
cards. Every review shows a different one: the card picks it from the date, the rule and the card, so the front and
back always agree and you see every question before any repeats. Reviewing a card twice on the same day shows the same
question.

| Question type | Front | Back |
|---|---|---|
| Change the form | a sentence with one word underlined and a box to type its new form | your answer marked right or wrong and the real sentence with the word highlighted |
| Put in order | a sentence with a gap and its missing words shuffled; tap them in order | the same; an order known to be correct is marked ✓, any other order of the right words ≈ with the original to compare |
| Choose | a sentence with a gap and buttons for the options (*de*/*het*, *werk*/*werkt*) | the same |
| Find the mistake | a sentence with one word underlined; answer Right or Wrong, and type the correct form if wrong | the real sentence and, if the word was wrong, the correction |
| Listen | a play button and two words that differ in one sound (*man*/*maan*); press play and choose | your choice marked, and the word with its meaning |

<p>
  <img src="docs/samples/choose.webp" width="49%" alt="Choose card: de or het in Pas op de hond!">
  <img src="docs/samples/change-form.webp" width="49%" alt="Change the form card: roept becomes riep">
  <img src="docs/samples/order.webp" width="49%" alt="Put in order card: Ik mag niet roken">
  <img src="docs/samples/find-mistake.webp" width="49%" alt="Find the mistake card: een oud auto corrected to oude">
  <img src="docs/samples/listen.webp" width="49%" alt="Listen card: man or maan">
</p>

Every back plays the real sentence at the press of a button (audio never plays on its own), and shows the English
translation, the rule as Dutch Fluency explains it in a few sentences, with a More
button for its pattern, examples, background and common mistakes, and links to the sentence on Tatoeba and the
rule on Dutch Fluency.

The answers are real sentences written by native speakers on [Tatoeba](https://tatoeba.org/). Only the question is
generated, mechanically, and code checks that each one turns back into its sentence and shows the rule. The exceptions
are labelled on the card: the clock drill, made from Dutch Fluency's rule for telling the time, and the listening
cards, which play single words from Wiktionary.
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
- **Numbers and the calendar** (`Forms::Numbers`, `Forms::Calendar`): grids of numbers in groups (1–10, 11–19, each
  decade, and the same for ordinals) and of the days and months.
- **Pronouns** (`Forms::Pronouns`): grids of the object and possessive pronoun for each person (from Wiktionary's
  pronoun table), *deze/die/dit/dat* and the question words (from Dutch Fluency's own lists).
- **Alphabet** (`Forms::Alphabet`): grids of the letter names, and two cards that rotate daily: spell a name, and spell
  the letters of a postcode. The letter names are recordings of people, from Wikimedia Commons.
- **Clock:** one note that rotates through each shape of clock time (*:00* to *:55*), with both readings accepted where
  Dutch has two.
- **Subordinating conjunctions:** one note per conjunction of the subordinate-clause rule (*dat, omdat, als, toen,
  terwijl, hoewel, of*). Each shows a real sentence and asks you to choose between the real word order and the same
  words with the verb moved to second place.

Every drill is tagged with a CEFR level. A verb's level is the first level at which
[NT2Lex](https://cental.uclouvain.be/cefrlex/nt2lex/), a word list built from Dutch textbooks for learners, finds it in
more than one textbook, and never lower than its rule's level: the simple past drills start at A2, where the simple
past is taught. Someone aiming for A2 studies `tag:DG::Level::A1 or tag:DG::Level::A2`.

The deck doesn't drill the article of every noun: the vocabulary deck
[Duolingo Dutch](https://github.com/AminFadaee/Duolingo-Dutch) does, with every noun.

The deck teaches the Dutch of the Netherlands: sentences Tatoeba tags as Belgian Dutch are left out.

Notes are tagged with their CEFR level (`DG::Level::A2`), their chapter (`DG::Chapter::Verbs_in_time`) and their rule
(`DG::Rule::simple-past-irregular`), which a rule shares with its drills.

To learn the rules in order, use the lessons: `DG::Lesson::001_alphabet` to `DG::Lesson::047_days-months-dates` cover A1,
one rule each, in Dutch Fluency's order. Suspend everything, then unsuspend a lesson at a time (`tag:DG::Lesson::022*`).
A lesson holds its rule and the drills that practise exactly that rule at that level: lesson 022 (the present tense)
has the conjugation of 81 regular verbs, lesson 024 (*zijn* and *hebben*) those two verbs. A drill that belongs to
several rules goes to the most specific one, and drills above the lesson's level wait for their own level's lessons.
Lessons for A2 and up come with those levels.

## Pipeline

| Step | Command | Reads | Writes | Source |
|---|---|---|---|---|
| Rules | `rules` | | `rules.json` | [Dutch Fluency Grammar](https://www.dutchfluency.com/grammar): rule list, levels and chapters |
| Questions | `questions` | `deck_rules.json`, `rules.json` | `questions.json` | Tatoeba, English Wiktionary via [kaikki.org](https://kaikki.org/dictionary/Dutch/), Duolingo Dutch's word list |
| Drills | `drills` | `deck_rules.json`, `rules.json`, `questions.json` | `drills.json` | the same, and [NT2Lex](https://cental.uclouvain.be/cefrlex/nt2lex/) |
| Audio | `audio` | `questions.json`, `drills.json`, `deck_rules.json` | `audio.json`, `audio/` | [Supertonic 3](https://huggingface.co/Supertone/supertonic-3) |
| Letters | `letters` | `drills.json`, `letter_recordings.json` | `letters.json`, `audio/letters/` | [Wikimedia Commons](https://commons.wikimedia.org/): Wiktionary's recordings of the letter names |
| Review | `review` | `questions.json`, `audio.json` | `build/review.html`; with `--approve`, `audio_reviews.json` | your ears, for the listening words |
| Deck | `deck` | all of the above | `build/dutch_grammar.apkg` | |

All data lives in `data/` and is committed, audio included, so building the deck only packages it. The built deck in `build/` is not
committed.

The rules marked `"audio": "careful"` in `deck_rules.json` (sounds and spelling) are spoken more slowly and at higher
quality. Their listening words ship only once approved by ear: `review` writes a page of the words not yet heard, and
`review --approve [--first N] --reject "<word>" …` approves those heard and records the rejected ones.

`form_overrides.json` removes forms Wiktionary lists that the deck shouldn't accept (*u is*, next to *u bent*). The
build fails when Wiktionary no longer lists a form it removes.

`deck_rules.json` is written by hand. It names the Dutch Fluency rules each note covers, the kinds of question it is
practised with, each with the instruction shown on its card, and the drills it has. The build fails when it names a rule Dutch Fluency no longer lists, or one whose license is
no longer CC BY-SA 4.0.

### Rules

Reads Dutch Fluency's Markdown index and each rule's Markdown file, and records its title, CEFR level, chapter, date,
license, opening paragraph, and its sections *The pattern*, *Examples*, *Why it works this way* and *Watch out*. The
exercises (*Quick check*, *Use it today*) and the FAQ are left out. The deck converts the Markdown to HTML and drops
the links.

### Questions

Takes the Tatoeba sentences written by authors who list Dutch as their native language, have an English translation,
and aren't tagged as Belgian Dutch or flagged for review. Each rule turns them into questions:

- ***De* or *het*:** blanks the article before a singular noun whose article Wiktionary gives, when the sentence
  agrees with Wiktionary. Sentences where they disagree are listed.
- **Simple past:** finds a sentence with exactly one simple-past verb and a clear subject, and puts that verb in the
  present for the same person, using Wiktionary's forms. A verb counts as regular when its past is its stem plus *-te*
  or *-de*, following 't kofschip. Participles, nouns that look like past forms (*uitgaven*), and past forms that can
  also be read as a present (*was*, from *wassen*) are skipped.
- ***een*:** shows half the sentences as they are, and half with one of two mistakes: *een* inserted before a bare
  plural (*Ik koop een appels*), or dropped before a countable singular after a verb (*Ik heb fiets*), never where
  Dutch can drop it (after *zijn*, *als*, *zonder* and the like).
- **Plurals with *-en* and *-s*:** take a plural noun after a word that forces the plural (*twee*, *veel*, *alle*…),
  sorted into the rule by comparing it with its singular from Wiktionary. One card puts the singular in its place; the
  other shows the sentence as it is or with a mistake Dutch Fluency lists (*boomen*, *boeks*, *kameren*, *autos*). A
  made-up mistake is never a real word in Wiktionary nor written by a native speaker in Tatoeba. The questions rotate
  through the rule's spelling sub-cases (doubled consonant, long vowel, *z* and *v*, *'s*).
- **The present tense** (stem, endings, *zijn* and *hebben*, the irregular verbs): find a present-tense verb whose
  subject the sentence shows, and either put the infinitive in its place or make one of the mistakes Dutch Fluency
  lists (*Ik lop*, *Hij vind*, *Hij wilt*, *Bent jij*). Each rule takes only its own verbs: the stem rule the *ik*
  form, the present tense the regular verbs, the others their own lists.
- ***Werk jij?***: a verb right before its subject, with buttons for the form with and without *t*, mixing *jij*, other
  subjects, and *je* meaning "your" (*Werkt je broer?*).
- **Modal and separable verbs:** short main clauses (subject, verb, one or two words, infinitive or particle) whose
  words after the subject are shuffled, or shown with a mistake Dutch Fluency lists (*wil te fietsen*, *Ik opbel je*,
  *op bellen* after a modal).
- **The imperative:** a sentence that starts with a bare stem, polite *u* form or *wees*, with no subject after it and
  no question mark, asked from the infinitive or shown with a mistake (*Komt binnen*, *Kom u binnen*, *Ben stil*).
- **The perfect tense and participles:** a sentence counts only when a present-tense form of the auxiliary the
  participle's verb takes in Wiktionary comes before it (*ben gegaan*, *heb gewerkt*), which keeps out adjectives,
  the passive and the past perfect. Short perfect sentences are shuffled or shown with Dutch Fluency's mistakes (the
  participle before the object, the auxiliary missing or in the wrong person); regular participles are asked from the
  infinitive or shown with a mistake (*gemakt*, *gewachtt*); 't kofschip offers a regular participle or simple past
  next to the same form with the other ending (*gewoond*/*gewoont*, *werkte*/*werkde*).
- **Word order** (verb second, inversion, questions, the verb bracket): real sentences whose words after a fixed start
  are shuffled, or shown with one of Dutch Fluency's mistakes (*Ik vaak fiets*, *Morgen ik ga*, *Doe je hier werken?*,
  *Wanneer de les begint?*). An ordering card accepts the original order, orders a rule guarantees, and orders a
  native speaker wrote elsewhere on Tatoeba with the same words and the same translation; it marks any other order
  with ≈.
- ***Geen* or *niet*:** the real word blanked, with both as options, rotated through the rule's cases; sentences with
  *maar* are left out.
- **Adjectives:** an adjective (base and inflected form from Wiktionary) right between a determiner and a noun, sorted
  into Dutch Fluency's cases by the noun's article and the word before it, and used only when the sentence's form is
  what the rule predicts; or an adjective after *zijn*, *worden*, *blijven* or *lijken*. Both forms are offered, or the
  other one shown as a mistake.
- ***Graag* and frequency words:** short sentences with *graag*, *liever* or one of *altijd, meestal, vaak, soms, zelden,
  nooit* after the verb, shuffled or shown with Dutch Fluency's mistakes (*Ik graag zwem*, *Ik vergeet altijd het*,
  *nooit niet*).
- **Small words:** prepositions of place only where the noun and preposition are a fixed pair in the data (90% of
  native uses); *om*/*op*/*in* sorted by the clock time, date, day, month, season or year that follows; clock times and
  written numbers shown as digits to put back into Dutch; and Dutch Fluency's mistakes with days, months and dates.
- **Pronouns:** Dutch Fluency's mistakes, made in real sentences: a dropped subject, *Ik* or *U* with a capital, *me*
  for *mijn*, *jij* as an object, *je* where the stress needs *jou*, *Zijn u* and *Heb u*, *u* for *uw*, *dit fiets*,
  *Wat tijd* and *Wie heet*; and choices between a form and its look-alike (*hem*/*hij*, *jouw*/*jou*, *deze*/*dit*).
- **Sounds and spelling:** listening cards (hear a word, choose it from a pair such as *man*/*maan* or *tuin*/*toen*),
  and the spelling mistakes Dutch Fluency warns about, made in real sentences: *boomen*, *ziten*, *mein*, *zecht*,
  *hont*, *aardug*, *nederlands*. A misspelling is never another real word. This chapter's audio is spoken more
  carefully, and every listening word is approved by ear before it ships.
- **The future with *gaan*:** like modal verbs, with *gaan* plus an infinitive, and Dutch Fluency's two mistakes
  (*gaat te regenen*, *ga kopen een fiets*).
- **Finding the mistake in the irregular past:** takes the same kind of sentence and shows it either as it is or with
  its verb made regular by 't kofschip (*liep* becomes *loopte*), alternating by sentence. A made-up form that happens
  to be a real word is skipped.
- **Subordinate clauses:** finds a clause after *dat, omdat, als, toen, terwijl, hoewel* or *of* that starts with its
  subject and ends with its verbs, and shuffles its words. When the clause ends in *hebben* or *zijn* plus a past
  participle, both orders are accepted.

Every question must turn back into its sentence; the step and the deck build both check it. Among the questions that
pass, the step prefers sentences of at least four words made of Duolingo Dutch's vocabulary, and spreads them over as
many different verbs, nouns or conjunctions as possible.

### Drills

- **Simple past and past participles:** every A1 verb, and above A1 the verbs that don't follow the rules: a simple
  past that isn't the stem plus *-te* or *-de* (with an *e* in between for verbs such as *skiën*), or a participle that
  isn't *ge-* plus the stem plus *t* or *d* (with or without *ge-*), up to B2 in NT2Lex. Separable verbs are left out. *zullen* is left out, because
  *zou* is taught as "would", and so are words NT2Lex lists as verbs that are really another verb's participle
  (*gevallen*). Meanings are Wiktionary's first sense. The example sentence is the best simple-past question sentence
  for that verb, or failing that any sentence where the past form can only belong to that verb; a past form belongs to
  a separable verb when its particle follows in the sentence (*Hij gaf het op* is *opgeven*). Verbs are ordered by
  level, then by how often NT2Lex finds them. The step lists the verbs without an example sentence.
- **Conjunctions:** the clauses the word-order rule uses, for one conjunction at a time, with the finite verb moved
  to second place as the wrong option. Sentences already used by the rule's own cards are avoided where there are
  enough others.

### Audio

Speaks every sentence and every drilled word, as Duolingo Dutch does: voice F1 or M1, chosen from a hash of the text,
and synthesis seeded from the same hash, so the same text always gives the same MP3. Clips are named after a hash of
their voice and text, so an update only adds the clips whose text changed, and clips no longer used are deleted. The
deck names the sentence clips with a leading underscore, which keeps Anki's Check Media from deleting them although
they are only referenced from the questions' data.

### Deck

A note's identity, and with it your progress, comes from its rule ID (`simple-past-regular`), or for a drill, the rule
and the word (`simple-past-irregular/verb/gaan`, `subordinate-clauses/conjunction/omdat`).
The step records the notes it built in `note_keys.json` and lists any that disappeared. To rename a rule ID without
losing progress, map the old key to the new one in `guid_aliases.json`.

## Usage

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv run dutch-grammar rules
uv run dutch-grammar questions
uv run dutch-grammar drills
uv run dutch-grammar audio
uv run dutch-grammar letters
uv run dutch-grammar review
uv run dutch-grammar deck
```

`uv run dutch-grammar samples` renders the sample cards in this README from the built deck (it needs Chrome).

Each step reads the previous step's file, so any step can be rerun on its own. Every command takes `--help`.
Downloads are cached in `.cache/` (about 300 MB). The questions step takes under a minute.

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
