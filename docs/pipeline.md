# Pipeline

How each step of the pipeline builds the deck. The steps and the files they read and write are listed in the
[README](../README.md#pipeline).

All data lives in `data/` and is committed, audio included, so building the deck only packages it. The built deck in `build/` is not
committed.

The rules marked `"audio": "careful"` in `deck_rules.json` (sounds and spelling) are spoken more slowly and at higher
quality. Their listening words ship only once approved by ear: `review` writes a page of the words not yet heard, and
`review --approve [--first N] --reject "<word>" …` approves those heard and records the rejected ones.

`written_examples.json` holds example sentences written for the Forms drills whose word Tatoeba has no sentence for
(at the end of A2: participles, simple pasts, irregular plurals and separable verbs), with their English and the part
to highlight. A drill uses one only when Tatoeba gives it none, and the card says "Example written for this deck"
instead of linking to Tatoeba. The drills step fails when a written example doesn't contain the drilled form, or, for a
separable verb, doesn't split the verb from its particle. Wiktionary's usage examples were tried first, but they
covered too few (18 of 187) and were often archaic. Each `drills` run lists the drills still without an example.

`form_overrides.json` corrects Wiktionary by hand: it removes forms the deck shouldn't accept (*u is*, next to *u
bent*), adds past and participle forms Wiktionary lacks (*jaagde*, *gehoefd*), sets the perfect auxiliary of verbs
where it is missing or one-sided, rewrites misleading glosses, and leaves adjectives out of the grids.
`sentence_overrides.json` skips Tatoeba sentences whose translation is wrong. The
build fails when an override no longer applies: a removed form Wiktionary dropped, or an added one it now lists.

`deck_rules.json` is written by hand. It names the Dutch Fluency rules each note covers, the kinds of question it is
practised with, each with the instruction shown on its card, and the drills it has. The build fails when it names a rule Dutch Fluency no longer lists, or one whose license is
no longer CC BY-SA 4.0.

## Rules

Reads Dutch Fluency's Markdown index and each rule's Markdown file, and records its title, CEFR level, chapter, date,
license, opening paragraph, and its sections *The pattern*, *Examples*, *Why it works this way* and *Watch out*. The
exercises (*Quick check*, *Use it today*) and the FAQ are left out. The deck converts the Markdown to HTML and drops
the links.

## Questions

Takes the Tatoeba sentences written by authors who list Dutch as their native language, have an English translation,
and aren't tagged as Belgian Dutch, flagged for review, or written with a Belgian word (*ge, gij, zijt, gijlie,
geraken, wenen, mislopen*), with invisible characters such as zero-width spaces removed.
Each rule turns them into questions:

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
  carefully, and every listening word is approved by ear before it ships. At A2: *huisen* and *Ik reiz* from
  Wiktionary's forms, pairs with and without an *r* (*kaars*/*kaas*), the stressed syllable from Wiktionary's IPA and
  hyphenation (*beGIN*; these clips are approved by ear too), dropped tremas and hyphens, and misplaced apostrophes.
- **Nouns at A2:** the irregular plurals the A1 plural rules can't explain, diminutives from Wiktionary, *de/het* for
  nouns that fit a rule's clue (Wiktionary's compound etymologies for compounds), uncountable nouns Wiktionary gives no
  plural, and name possessives by the name's ending. A question type can cap how many questions one group gets
  (`max_per_group` in `deck_rules.json`), used where one name or word would otherwise fill the card.
- **False friends:** a sentence with one of Dutch Fluency's false friends or its true counterpart, in the form the
  sentence needs, with the English translation on the front, since only the meaning tells them apart.
- **The future with *gaan*:** like modal verbs, with *gaan* plus an infinitive, and Dutch Fluency's two mistakes
  (*gaat te regenen*, *ga kopen een fiets*).
- **Finding the mistake in the irregular past:** takes the same kind of sentence and shows it either as it is or with
  its verb made regular by 't kofschip (*liep* becomes *loopte*), alternating by sentence. A made-up form that happens
  to be a real word is skipped.
- **Subordinate clauses:** finds a clause after *dat, omdat, als, toen, terwijl, hoewel* or *of* that starts with its
  subject and ends with its verbs, and shuffles its words. When the clause ends in *hebben* or *zijn* plus a past
  participle, both orders are accepted.
- **The B1 rules for the A2 exam** work the same way: relative *die/dat* by the noun's article, *toen* clauses put in
  the perfect, *zou* in polite requests, *zullen* in offers and promises, *te* and *om te* groups, *worden* against *zijn*
  by the English, fixed prepositions whose wrong options never follow the verb or adjective in Tatoeba, inversion after
  a leading clause or *daarom/toch/dan/daarna*, *als/toen/wanneer* by tense and translation, *er* with numbers and
  prepositions, adverb position, *meer/meest* and *ander/andere/anders*. Each rule's conditions are in
  [rules.md](rules.md#pronouns-b1). The *zullen* and *om te* order cards take only sentences with one movable part
  before the verb, so each has one right order.

Every question must turn back into its sentence; the step and the deck build both check it. Among the questions that
pass, the step prefers words NT2Lex places at or below the rule's level, then sentences of at least four words made
of Duolingo Dutch's vocabulary, and spreads them over the rule's cases and as many different verbs, nouns or
conjunctions as possible. A question also records the hint its front shows (`given`, such as the infinitive) and the
word played on the front of the sound rules (`heard`), as set per question type in `deck_rules.json`; a right
sentence records the mistake it could have had.

## Drills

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

## Audio

Speaks every sentence and every drilled word, as Duolingo Dutch does: voice F1 or M1, chosen from a hash of the text,
and synthesis seeded from the same hash, so the same text always gives the same MP3. Clips are named after a hash of
their voice and text, so an update only adds the clips whose text changed, and clips no longer used are deleted. The
deck names the sentence clips with a leading underscore, which keeps Anki's Check Media from deleting them although
they are only referenced from the questions' data.

## Translate

Translates each rule's explanation (the opening paragraph and the sections behind More) with Claude Sonnet 5.5, into
any language given by its code and English name; `fa`, `ar`, `he` and `ur` are laid out right to left. The key is read
from `ANTHROPIC_API_KEY`, or from a gitignored `.env` file. A translation is accepted only when every Dutch fragment
(the text between underscores) comes back unchanged and the paragraphs, bullets and tables match the English; otherwise
the step retries once with the problem named, then reports the rule and leaves it out. It runs at medium effort, which
costs about $0.03 a rule, and prints the tokens it used.

`translations/<code>.glossary.md`, written by hand per language, is added to the instructions: the grammar terms to
use, meanings that are easy to get wrong, how to spell names, and the headings and labels, so that all rules read as
one course. The Persian glossary came from a review of the first translation.

Each translation records two hashes: one of the English it was made from, and one of the model, the instructions and
the glossary. When the English changes, the deck shows the English until the rule is translated again; when only the
instructions or glossary change, the step translates the rule again but the deck keeps the old translation meanwhile.

Like Points, `--export DIR` writes the instructions and one task per untranslated rule instead of calling the API, and
`--import DIR` reads `<slug>.result.json` translations back through the same checks, so a rule can be translated in a
Claude Code session.

## Points

Writes question cards from the items of each rule's pattern section (its quote, bullets and paragraphs; tables are
left out), each answered by one item with its answering part marked, and links each question case to the item it
applies, with Claude Sonnet 5.5. It gets the rule's items and three sample questions per case. A result is accepted
only when every question ends in a question mark, every answer copies its item exactly apart from the `{{a::…}}`
markers, and every case is named; otherwise the step retries once with the problem named. Like Translate,
it records a hash of what it was made from (the items and the case names) and of the model and instructions, and only
redoes what changed. With `--language fa`, it carries the cards over to the Persian translation: the question in
Persian with its Dutch words unchanged, answered by the same item of the translated rule with the same part marked.

`--export DIR` writes the instructions and one task per rule instead of calling the API, and `--import DIR` reads
`<rule>.result.json` answers back through the same checks, so the cards can be made in a Claude Code session.

## Deck

A note's identity, and with it your progress, comes from its rule ID (`simple-past-regular`), or for a drill, the rule
and the word (`simple-past-irregular/verb/gaan`, `subordinate-clauses/conjunction/omdat`).
The step records the notes it built in `note_keys.json` (`current`, and the `retired` keys of notes removed earlier) and lists the notes that disappeared since the last build. To rename a rule ID without
losing progress, map the old key to the new one in `guid_aliases.json`.
