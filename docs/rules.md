# Rules

The plan for each grammar rule: the kinds of question it is practised with, whether it gets drills and why, whether it
can be generated from real sentences, and anything uncertain about the Dutch. There is no umbrella policy; each rule
has its own discussion, agreed before it is built.

Decisions that apply to the deck as a whole:

- The deck stands alone: something is not left out because Duolingo Dutch covers it. Where a drill would bloat the
  deck, the README and the deck description point to Duolingo Dutch instead.
- Each note covers one atomic rule, with one card per kind of question it is practised with, so a rule is checked from
  several angles and gets more exposure. Each card draws its questions from sentences the rule's other cards don't use.
- Supplementary cards live in the `Dutch Grammar::Forms` subdeck. Everything is tagged with nested tags:
  `DG::Level::A2`, `DG::Chapter::Verbs_in_time`, `DG::Rule::simple-past-irregular`. The rule tag joins
  a rule note with its drills.
- A drill's level is the higher of its rule's level and its word's level, so a learner aiming for A2 can study
  everything tagged A2 and below.
- Drill fronts name what they ask with a labelled slot, as the Geography and Duolingo Dutch decks do.
- Every card gets audio as in Duolingo Dutch, made with each rule as it is built: the real sentence on the back of
  every card, and the words on drill cards. Never on the front, where it would give the answer away. Rules that would
  benefit from a dedicated listening card are noted below.

## Questions the rule decides

A question must be one the rule answers; one that only a learner who already knows the word could answer is a
spelling or vocabulary card, not a grammar card. So:

- **What the rule works from is on the front.** `"given"` on a question type in `deck_rules.json` names it, and the
  front shows it as a hint: the infinitive for verb endings, participles and the simple past (*Infinitive: zitten*), the
  singular for plurals, the base form for adjective spelling, comparatives and superlatives, the noun for diminutives,
  and the article and noun for *deze/dit*, *ons/onze*, *welk/welke* and adjective endings (*Noun: het huis*).
- **Spelling questions need a related form that shows the rule.** Doubling, final devoicing and *ch* for *g* are
  asked only when Wiktionary gives a form of the same word that settles the spelling: *Wij ziten* shows *ik form: zit*
  (no, the vowel stays short, so *zitten*), *hont* shows *Plural: honden*. Function words, words that belong to more
  than one family (*van*/*vannen*), and verbs with more than one infinitive or a separable particle get no hint, and
  so no question.
- **Sound rules play the word on the front.** The find-the-mistake cards of the sound and spelling chapter
  (`"heard": true`) have a Hear it button for the marked word, so the spelling can be worked out from the sound.
- **Known words first.** Within each case of a rule, the questions whose word NT2Lex places at or below the rule's
  level come first; the rest still fill the card, so no card shrinks where Tatoeba has few sentences.
- **A right sentence names its would-be mistake** (*No mistake here (not mann)*), and a right sentence is used only
  when such a mistake exists.
- The back marks the bullet of the pattern that the question applies, in bold, and repeats it above More.

## Rule questions

The deck was first built without asking anyone to recite a rule. But the patterns hold conditions worth knowing by
heart (no apostrophe after a vowel combination: *cadeaus*), so each rule now has a few question cards, in the main deck
next to their rule and tagged like it, not in a subdeck. The front asks a question that stands on its own (*At the end
of a word, how do you pronounce d and b?*), without the rule's title, which would often give the answer away; the back answers with one bullet of the rule's pattern, copied exactly, its
answering part highlighted, and the whole explanation with that bullet in bold. A question asks what a learner needs to
use Dutch, not what a grammar term means, and doesn't give its answer away; a list of the same kind (*-el, -em, -en,
-er*) is asked whole, and separate rules in one bullet get separate questions. No question can be answered by guessing
(yes or no, "nothing changes"), two sides of one contrast are one question, and a point another rule covers is left to
that rule: the writer gets the other rules' titles. The brief was settled over two pilots, each reviewed by a fresh
Claude session against the learner's complaints about the cloze cards.

These replace the first version's cloze cards (a bullet with a part hidden), which were often vague or obvious, since
hiding words in a sentence doesn't make a question. The cloze note type (`Dutch Grammar rule`, ID 1764327617) is no
longer built; delete its notes in Anki with `"note:Dutch Grammar rule"`.

The questions are written by Claude (`points`), which also links each question case to the bullet it applies. The
step checks that every answer copies its bullet character for character and that every case is linked; a case no
bullet decides is left unlinked. The cards were made in Claude Code sessions with batched subagents (`points
--export`, then `--import`), since the API key had no credit; `points` calls the API the same way as `translate`. A
card's identity is `rule/question/<key>`, and a new run reuses the keys of the previous one for the same idea. The
Persian deck asks the question in Persian, keeping its Dutch words, and answers with the same bullet of the Persian
translation; a card whose translation is missing or out of date shows the English.

The Persian explanations and rule questions of the 18 B1 rules were made the same way (`translate --export`/`--import`
and `points --language fa --export`/`--import`), by three fresh sessions of six rules each, since the API key had no
credit. Four more sessions audited them, three for accuracy against the English and one for consistency with the A1
and A2 translations (the same rule titles and terms). They fixed six meaning errors (an offer rendered as تعارف,
_zodat_ as "until", _een andere keer_ as "once more", a dropped "already"), titles of other rules named two ways, and
stilted wording. A fifth session checked the rule questions.

After the learner found two trema questions that stated the opposite of the rule (the rule's vowels "would *otherwise*
melt"; the questions said they melt), fresh Claude sessions checked every A2 question, English and Persian, against
the whole Dutch Fluency text. The two trema questions now say "without a mark", two Persian answers mark the right
words, and 11 cards were removed: all three cards of *The Dutch r* (pronunciation advice with nothing to decide),
five whose question gives the answer away, and three that repeat another rule's card. A second, slower pass (six
sessions of about nine rules each) fixed six questions that misstated their rule's condition or scope (*bezempje*'s m
is *in* the unstressed syllable, not after it; *kaas* has a plural for kinds) and mistranslations in the Persian
explanations, which the Persian answers copy. Delete the removed cards in Anki with
`"note:Dutch Grammar rule question" (Key:the-dutch-r/* OR Key:apostrophe/question/name-plain-s OR
Key:apostrophe/question/name-ending-in-s OR Key:er-is-er-zijn/question/staan-upright OR
Key:er-is-er-zijn/question/liggen-flat OR Key:inseparable-verbs/question/stress-verb-part OR
Key:quantities/question/paar-means-pair OR Key:welk-or-welke/question/wat-voor-what-kind OR
Key:separable-in-subclauses/question/participle-ge-middle)`.

## The B1 rules for the A2 exam

From the end of A2 the deck is the grammar for the Dutch civic integration exam at A2 (*inburgeringsexamen*): every
A1 and A2 rule, plus the B1 rules an A2 candidate needs, not all of B1. No source lists the grammar of that exam:
DUO's A2 speaking model scores grammar on a general scale and names only *en, maar, want, omdat* and referring words
such as *die* and *dat*; the practice writing exam asks for two short emails, a few sentences for a neighbourhood
paper and a form, with the greeting and closing printed; the CEFR descriptors name no structures. The best evidence
per topic was NT2 coursebooks: *Zichtbaar Nederlands*, which labels every topic A1–B2, *KlasNL*, written for this exam,
and *Nederlands in gang* and its sequel *Nederlands in actie* (sources in [sources.md](sources.md#the-b1-rules-for-the-a2-exam)).

With that evidence, three fresh Claude sessions each judged all 48 B1 rules independently, and a rule is in when at
least two included it. All three chose 16: *elkaar*, *die* and *dat* in speech, relative *die* and *dat*, perfect or
simple past, *zullen*, *zou*, infinitives with *te*, *om te*, *worden*, verbs with a fixed preposition, the
subordinate clause first, *als, wanneer* or *toen*, the four jobs of *er*, adverb position, linking adverbs that invert,
and *meer* and *meest*. Two of three added *er* with numbers, *ander* and *anders*, and adjectives with a fixed
preposition: 19 rules, of which 18 could be built. Where only part of a rule is A2, the cards practise that part and the explanation stays Dutch Fluency's
whole text: *zou* is asked in polite wishes and requests (*Ik zou graag…*, *Zou je…?*), *worden* as "become" (the
passive is left out), and the fixed prepositions are the pairs Dutch Fluency lists. *Die and dat instead of hij and
het in speech* is left out because Tatoeba has almost no pairs of sentences that show the noun *die* or *dat* points
back to (6 lines), so no card could be decided.

The B1 rules keep Dutch Fluency's level tag (`DG::Level::B1`), so the levels stay comparable with the source.

## Lessons

`DG::Lesson::NNN_<rule>` numbers the rules in Dutch Fluency's order, for learners who want to go one rule at a time:
001–047 for A1, 048–100 for A2 and 101–118 for the B1 rules above. A drill note goes to a lesson by rule: of the rules
it is tagged with, the most specific (*present tense*, *perfect tense* and *hebben or zijn* are umbrellas, used only
when nothing more specific applies), and only at that rule's level. So the 81 regular A1 verbs are in the present
tense lesson, *zijn* and *hebben* in theirs, and a drill above its rule's level (a B1 irregular verb of an A2 rule) has
no lesson.

A rule can adopt a lower rule's drills at its own level (`"adopts"` in `deck_rules.json`): *D, t or dt* (069) adopts
the *present tense* drills at A2, so the A2 conjugation grids, whose rules are all A1 rules, land in the A2 lesson
about the present tense instead of in no lesson at all.

## Later

Things deliberately left for the end of the build:

- **Audits to rerun:** the generated-questions and docs audits stopped on the usage limit; rerun them from 5 December
  (docs/audit.md).
- **Size:** the package (about 160 MB at the end of A2) is checked against AnkiWeb's 100 MB limit at the end. The fallbacks are audio only on the
  Forms drills, or fewer questions per card.
- **Separable verbs at B1 and B2:** the vocabulary notes stop at A2 (NT2Lex has 115 more at B1 and 48 at B2); with
  the deck's scope now the A2 exam, they stay out unless the user wants them.
- **Er as one topic:** three *er* rules are built (*Er is and er zijn*, *The four jobs of er*, *Er with numbers*); a
  `DG::Topic::er` tag joining them isn't built yet, and a card asking which job an *er* does needs a new card type.

## The auxiliary on participle drills

A participle drill shows the auxiliary of the perfect (*vallen · is gevallen*). Wiktionary names it in its
conjugation template, except for its irregular verbs (*zijn, hebben, doen, kunnen…*) and for many regular and strong
verbs, where the parser used to assume *hebben*. Where the auxiliary was missing or assumed, Tatoeba decides: the
auxiliary found before the participle in at least 80% of at least 4 sentences. That gives *zijn · is geweest* and *doen
· heeft gedaan*. When Tatoeba contradicts an assumed *hebben*, the card shows no auxiliary rather than a guess: the
sentences can't tell a perfect (*hij is gevallen*) from a passive or a state (*de deur is gesloten*), so they're
trusted to fill a gap but not to overrule. 23 verbs show no auxiliary for now (*vallen, sluiten, vertrekken…*).

Separable verbs that Wiktionary also lists as inseparable (*onderhouden, voorkomen, doorlopen*) are left out of the
separable vocabulary: Wiktionary's glosses can't be split by sense, so the card would pair the separable forms with
the inseparable meaning.

## Overlap with Duolingo Dutch

`DG::In_Duolingo_Dutch` marks the cards that ask exactly what a Duolingo Dutch card asks, so learners using both can
suspend them here. Duolingo Dutch drills single words, Dutch to English and back, so the only exact counterparts are
the separable-verb vocabulary notes whose verb is a Duolingo Dutch entry, written without its separator and without
a leading *zich* (*op|staan*, *zich aankleden*): 27 of 156. Entries that only share the lemma are different cards and
stay untagged: nouns and adjectives (*het inkomen*, *uitgeput*) and fixed phrases (*pas op*). The grids ask a whole
table, and the Forms drills ask a form Duolingo Dutch only shows on the back, so neither is tagged.

## De or het (A1)

**Decided: no drills.** The article belongs to each noun, so a drill would be one card per noun, which would bloat the
deck. The README and the deck description point to Duolingo Dutch, which makes you type the article with every noun.
The learnable patterns (*-je* is *het*, *-heid* and *-ing* are *de*, compounds take the last part) are separate Dutch
Fluency rules and get their own notes.

## Een (A1)

**Built: one card, find the mistake. No drills.** Half the sentences are real sentences with *een* before a singular
noun, shown as right; the other half carry one of Dutch Fluency's mistakes, made from a real sentence:

- *een* before a plural: inserted before a bare plural after a verb or preposition (*Ik koop een appels*).
- *een* left out: dropped before a countable singular noun after a verb (*Ik heb fiets*). Not after *zijn*, *worden*,
  *blijven*, *heten* or *lijken*, nor after *als*, *zonder* or *per*, where Dutch can drop the article (*Hij is
  leraar*, *als kind*, *zonder jas*).

The underlined part is the article and its noun, so a correction is typed as the whole phrase (*appels*, *een fiets*).

Changed from the plan: *een* before an uncountable noun (*een geld*) is left out. Many nouns Wiktionary marks
uncountable also take *een* in a countable sense (*een koffie*), so the card would sometimes call correct Dutch wrong.

To check with audio: whether Supertonic says *een* and *één* differently enough for a listening card.

## Plurals with -en (A1)

**Built: two cards. No drills.**

1. **Change the form:** a real sentence with a plural noun after a word that forces the plural (a number, *veel*,
   *vele*, *alle*, *beide*, *enkele*, *sommige*, *meerdere*, *een paar*), shown with the singular in its place:
   *Ik heb twee* [*brood*] *gekocht* → type *broden*.
2. **Find the mistake:** half real, half with one of Dutch Fluency's mistakes: the spelling change left out (*boomen*,
   *busen*, *huisen*, *briefen*) or *-s* instead of *-en* (*boeks*, not after a final *s*, where it would look like a
   typo).

A plural belongs to this rule when it is the singular plus *-en*, with a doubled consonant (*katten*), a long vowel
losing a letter (*bomen*), or *s*/*f* becoming *z*/*v* (*huizen*, *brieven*). Anything else (*steden*) is irregular
and left to the A2 rule. Nouns with two plurals in Wiktionary, plurals in *-ën*, and nouns that are also another
word type (*gek*) are left out. A made-up mistake is never a real word in Wiktionary, nor written by a native speaker
anywhere in Tatoeba.

The questions rotate through the sub-cases: of 100, 30 plain, 30 doubled, 30 long vowel and 10 *z*/*v* (only about
that many sentences qualify).

No drills: the plural follows from the rule. The nouns that don't follow a rule are the A2 rule *Irregular plurals*,
which will get drills.

## Plurals with -s (A1)

**Built: the same two cards. No drills.**

1. **Change the form**, as above: *Ik heb drie* [*kamer*] → *kamers*. 85 *-s*, 15 *'s*.
2. **Find the mistake**, with Dutch Fluency's mistakes: *-en* instead of *-s* after an unstressed *-el*, *-em*, *-en*
   or *-er* (*kameren*), the apostrophe missing (*autos*) or wrongly added after a vowel combination (*opties* →
   *optie's*). Diminutives and loanwords have no typical mistake, so they appear only as right.

Uncertain: Wiktionary gives *roman* only the plural *romans*, but *romanen* may also be in use. The rule above keeps
*romanen* out of the cards anyway, because *roman* has no weak ending.

## Verbs now (A1): how the eight rules divide the work

These rules overlap: the stem, the present tense, *jij* after the verb, *zijn* and *hebben*, irregular verbs and modals
all produce present-tense forms. Each note tests only its own rule, using sentences where that rule decides the answer:

| Rule | Tests | Leaves to the others |
|---|---|---|
| Finding the stem | the *ik* form and its spelling repairs | other persons |
| The present tense | the ending for each subject, regular verbs | *zijn*, *hebben*, the irregular verbs |
| *Werk jij?* | the *t* dropping when *jij*/*je* follows the verb | everything else |
| *Zijn* and *hebben* | their forms | |
| Irregular present | the forms of *gaan, doen, staan, slaan, komen, willen, kunnen, zullen, mogen* | word order with modals |
| Modal verbs | the infinitive at the end, without *te* | the modals' forms |
| Separable verbs | splitting in a main clause, staying whole after a modal | |
| The imperative | the bare stem first, *u* form, *wees* | |

**Built**, with one standalone supplement group: **conjugation** (below). No other drills: each rule is either
predictable (stem, endings, word order) or covered by its sentence questions. No listening cards.

What every card in this chapter shares: a verb form only counts when the sentence shows its subject (a pronoun next to
it, a noun or name right before it, or an article right after it), never after *hebben*, *zijn* or *worden* (where it
is likely a participle), and never when Wiktionary also lists the word as an adjective or adverb.

## Conjugation (standalone group, A1 and up)

**Built: one card per verb, a typed grid of its present tense:** *ik*, *jij*, *u*, *hij/zij/het*, *wij/jullie/zij*.
The back marks each box and shows every accepted form; *jij kunt*/*kan* and *u hebt*/*heeft* both count. The front
plays the infinitive, the back the whole table. In `Dutch Grammar::Forms::Conjugation`.

- All 92 verbs NT2Lex puts at A1 (separable verbs aside), regular or not.
- From A2 up, only verbs whose present doesn't follow the rules: 18 so far (*slaan*, *verstaan*, *onthouden*,
  *snijden*, *voorzien*…). Regular verbs are formulaic by then.
- A verb follows the rules when its *ik* form is the stem by the stem rule (with or without the vowel doubled, since
  stress decides that and can't be read from the spelling), *hij* adds *t*, and the plural is the infinitive.
- Tagged with every rule it serves: `present-tense`, plus `zijn-and-hebben`, `irregular-present` or `modal-verbs`.

Known noise: *evolueren*, *gamen* and *beogen* are regular, but their spelling defeats the vowel check, so they appear
as irregular at B1 and B2.

Decided: *u is* is removed from the forms Wiktionary gives for *zijn* (only *u bent*), through `data/form_overrides.json`.
The build fails if Wiktionary stops listing it, so the override can't go stale unnoticed. Known noise (*evolueren*,
*gamen*, *beogen*) is accepted.

## Finding the stem of a verb (A1)

**Built: two cards.**

1. **Change the form:** a real sentence with *ik* and a present-tense verb, the infinitive in its place:
   *Ik* [*werken*] *in Utrecht* → type *werk*. Exactly Dutch Fluency's first mistake.
2. **Find the mistake:** the real sentence, or with Dutch Fluency's spelling mistakes: the long vowel not doubled
   (*Ik lop*), the double consonant kept (*Ik zitt*), *z*/*v* kept (*Ik reiz*).

Only verbs whose *ik* form in Wiktionary is what the rule predicts (so not *komen* → *kom*, which the rule would
spell *koom*; that one belongs to the irregular present). Rotated through the sub-cases: no repair, long vowel,
double consonant, *v*/*z*, 25 each. A made-up form is never a real word nor written by a native speaker in Tatoeba.

## The present tense (A1)

**Built: two cards.**

1. **Change the form:** a real present-tense sentence with a regular verb, the infinitive in its place:
   *Fatima* [*werken*] *vandaag thuis* → *werkt*. Plural subjects can't be asked this way (the answer would equal the
   cue), so they come in the second card; nor can *ze* and *zij*, which can be plural (*Ze vinden* is right too).
2. **Find the mistake:** with Dutch Fluency's mistakes: the infinitive after *ik* (*Ik werken*), the *t* missing
   after a singular subject (*Fatima werk*), a singular form after a plural subject (*Sanne en Daan woont*), and the
   *t* missing after a stem in *d* (*Hij vind*).

Rotated through: singular with *t*, stem already ending in *t* (*zit*), stem in *d* (*vindt*), plural. Sentences
with *ik* next to the verb are left to the stem rule's first card, and commands to the imperative. The plural mistake
only uses *wij*, *we* and *jullie*, because *ze* could also be "she" (*Ze eet* is right).

## Werk jij? Where the t disappears (A1)

**Built: one card, choose.** A real sentence with the verb right before its subject, the verb blanked, and two
buttons: the stem and the stem plus *t* (*Werk* / *Werkt*). The sentences mix the cases the rule contrasts:

- *jij* or *je* after the verb: no *t* (*Werk jij morgen?*, *Morgen werk je thuis*).
- *hij*, *zij*, *u* or a name after the verb: the *t* stays (*Werkt u?*).
- *je* meaning "your" (*Werkt je broer vandaag?*): the subject is *je broer*, so the *t* stays. Dutch Fluency's
  trickiest case; recognised when *je* is followed by a noun.

Verbs whose stem ends in *t* (*eet*) are left out, since both buttons would be the same. The verb must start the
sentence or follow something other than its subject (a time word, a question word), so the word after it really is
the subject.

## Zijn and hebben in the present (A1)

**Built: two cards.** Their full table is in the conjugation group.

1. **Change the form:** the infinitive in place of the form: *Hij* [*hebben*] *een nieuwe baan* → *heeft*. Plural
   forms equal the infinitive, so they are left to the second card. *u hebt* and *u heeft* are both accepted.
2. **Find the mistake:** with Dutch Fluency's mistakes: the wrong person (*Hij heb*, *Jullie bent*) and the *t* kept
   after inversion (*Bent jij ziek?*). Its other two mistakes (*Ik heb dertig jaar*, a missing *is*) depend on
   meaning, so they are left out.

## Gaan, doen, komen, willen, kunnen, zullen and mogen (A1)

**Built: two cards.** Their full tables are in the conjugation group. Covers the rule's verbs: *gaan, doen, staan, slaan, komen, willen, kunnen, zullen, mogen*.

1. **Change the form:** the infinitive in place of the form: *Hij* [*willen*] *koffie* → *wil*. Both *jij* forms are
   accepted (*wilt*/*wil*, *kunt*/*kan*, *zult*/*zal*), as the rule says.
2. **Find the mistake:** with Dutch Fluency's mistakes: an added *t* (*Hij wilt*, *Je magt*), the *jij* form after
   *hij* (*Hij kunt*), a long vowel (*Ik koom*), the infinitive after *ik* (*Ik gaan*).

The form in the sentence must be the form for the subject found next to it, which keeps out *sla* the noun
(lettuce), an object *je* (*Zwart staat je goed*), *jullie* meaning "your" and commands.

## Modal verbs (A1)

**Built: two cards.** The modals' forms belong to the rule above; this one is about the sentence.

1. **Put in order:** a real sentence with a modal, the words after the subject shuffled: *Ik* ___ from [*morgen*,
   *wil*, *fietsen*] → *wil morgen fietsen*. Short sentences only, where the order is fixed.
2. **Find the mistake:** with Dutch Fluency's mistakes: *te* before the infinitive (*Ik wil te fietsen*), the
   infinitive before its object (*Ik wil eten een appel*), the stem instead of the infinitive (*kan goed zwem*).

Uncertain: in a short sentence with an adverb, more than one order can be correct (*Ik wil graag morgen komen* /
*morgen graag*). I'd keep only sentences with at most one word between the modal and the infinitive.

## Separable verbs (A1)

**Built: two cards.** Separable verbs come from Wiktionary (*opbellen*, particle *op*).

1. **Put in order:** a real main clause with a split separable verb, the words after the subject shuffled:
   *Ik* ___ from [*op*, *je*, *bel*, *morgen*] → *bel je morgen op*.
2. **Find the mistake:** with Dutch Fluency's mistakes: the verb kept whole in a main clause (*Ik opbel je*), the
   particle before the object (*Neem jij mee de taart?*), the infinitive split after a modal (*Ik wil je op bellen*).

Uncertain: a phrase can follow the particle (*Ik bel je op na het eten*), so ordering questions are limited to
sentences ending in the particle.

## The imperative (A1)

**Built: two cards.**

1. **Change the form:** a real command, the infinitive in place of the verb: [*Komen*] *binnen!* → *Kom*. Also
   polite commands with *u* (*Komt u binnen*) and *wees*.
2. **Find the mistake:** with Dutch Fluency's mistakes: a *t* added (*Komt binnen, Sanne!*), the *t* dropped before
   *u* (*Kom u binnen*), *ben* for *wees* (*Ben voorzichtig!*).

A command is a sentence that starts with the bare stem, has no subject after it (except *u*), has no question mark
anywhere (which keeps out quoted questions such as *"Reist u graag?" "Ja."*), and whose second word isn't a singular verb (*Melk wordt zuur* isn't a command). Where Dutch has two stems (*snij*,
*snijd*) both are accepted. Commands on signs in the infinitive (*Niet roken*) are left out. Of 100, 94 are bare stems,
5 polite and 1 or 2 *wees*: that's how often Tatoeba has them.

## Verbs in time (A1): how the four rules divide the work

| Rule | Tests | Leaves to the others |
|---|---|---|
| The perfect tense | where the auxiliary and the participle go, and the auxiliary's form | building the participle; *hebben* or *zijn* (A2) |
| Regular past participles | *ge-* plus the stem plus an ending | choosing *t* or *d* |
| 't kofschip | choosing *t*/*d* and *te*/*de* | |
| The future with *gaan* | *gaan* plus an infinitive at the end, without *te* | |

Dutch Fluency's inversion mistakes (*Gisteren ik heb gewerkt*, *Morgen ik werk thuis*) and *Gaat jij* belong to rules
of their own, so they don't appear here. Participles without *ge-* (*betaald*), of separable verbs (*opgebeld*) and
irregular ones (*gegeten*) are A2 rules; these cards use only regular verbs that take *ge-*.

A perfect-tense sentence counts only when it has a present-tense form of the auxiliary the participle's verb takes in
Wiktionary (*ben gegaan*, *heb gewerkt*): that keeps out adjectives (*is verliefd*), the passive (*was gefascineerd*)
and the past perfect (*had gewenst*, a B1 rule).

## Word order (A1): how the six rules divide the work

These rules are about position: the *-t* dropping (*Werkt jij*) belongs to *Werk jij?*, and the infinitive,
participle or particle at the end to the modal, perfect and separable rules. What's left is position one and two,
the verb first in questions, and *geen* or *niet*. No drills: none of it is word by word. Whether a noun is
countable is lexical, but that's the A2 rule *Countable and uncountable nouns*, a possible standalone group then.

**Ordering cards and correct alternatives (all rules).** A card accepts an order as right (✓) when a rule guarantees
it (an auxiliary and participle swapped at the end) or a native-speaker sentence on Tatoeba has the same words in that
order, with the same end punctuation, the card's fixed words and the same English translation (so *liever vlees dan
vis* isn't accepted for *liever vis dan vlees*). Any other order of the right words gets a neutral ≈,
"a different order from the original sentence", with the original shown to compare; only missing words get ✗. The
code can't know whether another order is correct, so the learner judges. This lets ordering cards use longer
sentences.

## Verb second: the golden rule (A1)

**Built: one card, choose the order.** The real order or Dutch Fluency's mistake: an adverb before the verb (*Ik fiets
vaak* / *Ik vaak fiets*; *ook*, *altijd*, *soms*…, only words that are always adverbs, and not *er*-words, which have
their own rules), or inversion after *want* (*want het regent* / *want regent het*).

## Inversion: Morgen ga ik (A1)

**Built: two cards.**

1. **Put in order:** the first element fixed, the rest shuffled: *Morgen* ___ [*ik*, *ga*, *naar Utrecht*].
2. **Find the mistake:** the subject before the verb (*Morgen ik ga*), the subject left out (*Morgen ga naar de markt*).

The first element must start with an adverb or a preposition (*Morgen*, *Toen*, *Vol met woede*), never an article or
a subject, and the subject right after the verb a pronoun or a name.

## Yes or no questions: the verb comes first (A1)

**Built: two cards.**

1. **Put in order:** *___?* [*hij*, *hier*, *woont*]. The first chip is shown in lower case, so its capital doesn't
   give it away.
2. **Find the mistake:** the English "do" helper (*Doe je hier werken?* for *Werk je hier?*), with *doen* in the
   subject's form. Only simple one-verb questions qualify.

Spoken Dutch also asks questions in statement order with rising intonation (*Hij woont hier?*); the card teaches the
rule's order, and such an answer gets the neutral ≈.

## Questions with a question word (A1)

**Built: two cards.**

1. **Put in order:** the question word fixed (*Waar* ___?). *Welk*, *welke* and *hoeveel* keep their noun (*Welke bus*),
   and a preposition stays with *wie* (*Met wie*), as one block. Rotated through the question words.
2. **Find the mistake:** the verb at the end (*Wanneer de les begint?*), *wat* with a preposition (*Wat wacht je op?*
   for *Waar wacht je op?*), the preposition after *wie* (*Wie praat je met?*).

## The verb bracket (A1)

**Built: one card, put in order,** with longer sentences than the modal, perfect and separable cards (two to four
words in the middle), rotating through the three endings: infinitive, participle, particle. A particle must belong to
a verb in the vocabulary, and a preposition that belongs to *er, daar, nergens*… (*Ze is nergens bang voor*) isn't one.

## Geen or niet? (A1)

**Built: one card, choose,** rotated through *geen* for *een*, *geen* before a plural or uncountable noun, *niet* with a
verb, an adjective, or a noun with *de*/*het*/*mijn*. Sentences with *maar* are left out: contrasts (*niet leraar maar
dokter*) put *niet* before a bare noun.

## Adjectives and adverbs (A1)

No drills in this chapter. Likely standalone group at A2: **adjective forms** (spelling changes such as *groot* →
*grote*, *wit* → *witte*, *lief* → *lieve*, plus comparatives and superlatives), on the same pattern as the verb
groups. Adjective forms come from Wiktionary (the base and inflected forms); adjectives whose two forms are the same
(*oranje*, *houten*) are an A2 rule and are left out. A word counts as an adjective only when it isn't also a verb form
or a preposition (*vertrouwde*, *naar*), and the noun after it only when it's never anything but a noun (*goed* and
*thuis* are also nouns).

## Adjective endings: when to add -e (A1)

**Built: two cards.**

1. **Choose:** the real form or the other one, both spelled correctly, so only the *-e* is tested.
2. **Find the mistake:** the real sentence, or the same with the other form (*een grote huis*, *mijn klein huis*).

Rotated through Dutch Fluency's cases, 25 each: *de*-word, plural, *het*-word after *het*/*dit*/*dat*/a possessive, and
*het*-word after *een*/*geen*/*elk*… or with no article. The no-article case counts only right after a verb
(*Ik drink koud water*) and with a word that is never an adverb, so *gewoon geluk* ("just luck") isn't read as an
adjective. A sentence is used only when its real form is what the rule predicts.

## Adjectives after zijn, worden and blijven (A1)

**Built: one card, choose**, half adjectives after the verb (*De soep is warm*, no *-e*) and half Dutch Fluency's
contrast case, an adjective before a noun in the same kind of sentence (*Het is een koude dag*); otherwise the answer
would always be "no *-e*". The linking verb (*zijn*, *worden*, *blijven*, *lijken*) must be in second place, after a
pronoun, a name or an article and noun, so possessive *zijn* (*zijn nationale vlag*) isn't taken for the verb.

## Graag (A1)

**Built: two cards.** Covers *graag* and *liever*, as the rule does.

1. **Put in order:** *Ik* ___ [*graag*, *zwem*, …], and questions (*Fiets je graag?*).
2. **Find the mistake:** *graag* before the verb (*Ik graag zwem*), the verb left out (*Ik graag koffie*, only when a
   noun follows), *meer graag* for *liever*.

## Altijd, vaak, soms, nooit (A1)

**Built: two cards.** The six frequency words the rule lists: *altijd*, *meestal*, *vaak*, *soms*, *zelden*, *nooit*.

1. **Put in order:** *Ik* ___ [*het*, *altijd*, *vergeet*], rotating sentences with and without a short pronoun
   (only about 12 of 100 have one; that's what Tatoeba offers).
2. **Find the mistake:** the pronoun after the frequency word (*Ik vergeet altijd het*), *nooit* with *niet* (*Ik
   vergeet nooit niet iets*), the frequency word before the verb (*Ik altijd ben moe*).

## Small words (A1)

Fixed prepositions (*wachten op*, *trots op*) start at B1 in Dutch Fluency and get a standalone group of preposition
pairs then; the fixed place pairs found here (*op school*, *aan de muur*) can join it.

Two kinds of card in this chapter have no real sentence behind them, because there is none to be real: the clock card
(answers from Dutch Fluency's rule for telling the time) and the number grids (from Wiktionary's number words). They are
labelled "Generated from the rule" or come from Wiktionary, and rotate or group many items on one card so they don't
bloat the deck.

## In, op, aan, bij: where things are (A1)

**Built: one card, choose** from the four, only where the noun and its preposition are a fixed pair: native speakers
on Tatoeba use that preposition with that noun at least 90% of the time, in at least 5 sentences. Elsewhere several
answers could be right with different meanings (*in*/*op de tafel*). Of 100: 47 *in*, 47 *op*, 4 *aan*, 2 *bij*; few
nouns pass the bar with *aan* and *bij*.

## Om, op, in: talking about time (A1)

**Built: two cards.** Sorted by what follows: a clock time (*om*), a day or a date (*op*), a month, a season or a
year (*in*). Days and months are recognised from Wiktionary's nouns glossed with their English names.

1. **Choose:** *om*, *op* or *in*, a third each.
2. **Find the mistake:** the wrong one of the three (*op half drie*, *in 9 juli*, *op augustus*), or the article
   dropped before a season (*in zomer*). Not yet: *van … naar* for *van … tot*, and *s'avonds*.

## Telling the time: half drie means 2:30 (A1)

**Built: one card and a rotating drill.**

1. **Change the form:** a real sentence with its clock time shown as digits: *De school begint om* [*8:30*] → *half
   negen*. Only times whose Dutch the rule produces from the digits; both readings are accepted where there are two.
   Mostly whole and half hours (that's what Tatoeba has).
2. **Clock drill** (`Forms`): one note rotating through the twelve shapes of time (*:00, :05 … :55*), each once, at a
   different hour: *Het is* [*5:40*] → *tien over half zes* or *twintig voor zes*.

## Numbers: eenentwintig, not twenty-one (A1)

**Built: one card and grid drills.**

1. **Change the form:** a real sentence with a written number, shown as digits (*Hij was pas* [*49*] *jaar oud*).
2. **Grids** (`Forms::Numbers`): one card per group, a box per number: 1–10, 11–19, 20–29 … 90–99, 100 and 1000, and
   the same for ordinals (*1e*–*10e*…). Numbers from 21 up and ordinals from 20 up are built by the rule (unit + *en* +
   ten, *ën* after *twee*/*drie*, ordinal + *-ste*) and checked against Wiktionary wherever it has the word; the
   `drills` step lists any disagreement (none so far).

## Days, months and dates (A1)

**Built: one card and two grids.**

1. **Find the mistake:** a capital (*op Maandag*), the date in English order (*op mei 12*), *op* with a month or *in*
   with a date (*op juni*, *in 5 mei*).
2. **Grids** (`Forms::Calendar`): the days and the months, from their English names.

## Pronouns (A1)

The cards test the form, never the choice that depends on what the speaker means: whether to stress *jij*, whether
*zij* is one person or more, *hem* or *het* for a thing. Those can't be judged from the sentence alone. Where a mistake
is made by changing a word, its group is the word next to it, so each kind of mistake is spread over many sentences.

**Pronoun tables** (`Forms::Pronouns`): two grids, a box per person (*ik, jij, u, hij, zij* (she)*, het, wij, jullie,
zij* (they)), for the object form and for the form before a noun. Built from Wiktionary's Dutch pronoun table, keeping
the written forms (stressed and unstressed) and leaving out the spoken ones with an apostrophe (*m'n*, *'m*). Both forms
are accepted where there are two (*mij*/*me*; *hen*/*hun*/*ze*).

## Subject pronouns: ik, jij, hij, zij (A1)

**Built: one card, find the mistake:** the subject dropped (*Werkt hier.*) or *ik* with a capital mid-sentence. Not
asked: *jij* for a group, and *zij is*/*zij zijn*, where both are right depending on who is meant.

## Jij or je? Stressed and unstressed pronouns (A1)

**Built: one card, find the mistake:** *me* for *mijn* (*Dit is me fiets*), *je* where a preposition ends the sentence
and the stress falls on *jou* (*met je.*), and *jij* as the object (*Ik zie jij morgen*).

## U or jij: formal and informal you (A1)

**Built: one card, find the mistake:** the verb with *u* (*Zijn u klaar?*; *Heb u*, *U kom*: the *jij* form with its
*t*), *u* for *uw*, and a capital *U* mid-sentence.

## Object pronouns: me, je, hem, haar (A1)

**Built: one card, choose** the object form or the subject form, after a preposition or after the verb (*Ik bel* ___:
*haar*/*zij*). Not before a noun, where *haar* and *ons* are possessives.

## Possessive pronouns: mijn, jouw, zijn, haar (A1)

**Built: one card, choose** between the possessive and its look-alike: *jouw*/*jou*, *uw*/*u*, *mijn*/*me*. *Ons* or
*onze* is its own rule at A2.

## Deze, die, dit, dat (A1)

**Built: two cards and a grid.** The noun's article and number decide: *deze*/*die* for de-words and plurals,
*dit*/*dat* for het-words. Skipped where *die* or *dat* follows a noun, a verb or a comma (a relative pronoun or the
conjunction), and where the sentence doesn't follow the rule.

1. **Choose** within the same distance (*deze*/*dit*, *die*/*dat*).
2. **Find the mistake:** the other one of the pair (*dit fiets*, *dat boeken*).
3. **Grid** (`Forms::Pronouns`): Dutch Fluency's own list (*de stoel, close → deze*…).

## Question words: wie, wat, waar, wanneer, hoe, waarom (A1)

**Built: one card and a grid.**

1. **Find the mistake:** *Wat tijd* for *Hoe laat*, *Wie heet* for *Hoe heet*, *Welke* before a singular het-word.
   The word order and the *t* after *jij* are on the word order and present tense cards.
2. **Grid** (`Forms::Pronouns`): English → Dutch from Dutch Fluency's list. *Welk* and *welke* are their own rule at A2.

## Sounds and spelling (A1)

This chapter is about how Dutch sounds and how that is written, so its audio has to be right, not merely good enough:

- **Careful audio:** every sentence and word of these rules is spoken by one voice (F1) at higher quality and a little
  slower (32 steps, 0.9×), chosen by ear from samples.
- **Listening words approved by ear:** a listening card tests the sound itself, so each of its words must be approved
  before it ships (the sentences on the other cards only play on the back, so careful TTS is enough there).
  `dutch-grammar review` writes `build/review.html` with every word not yet heard; `dutch-grammar review --approve
  [--first N] --reject "<word>" …` approves those heard and records the rejected ones in `data/audio_reviews.json`.
  A word without an approved clip is left out of its card. Rejected so far: *knoop* (no *k*) and *speel* (a flat,
  Belgian-sounding *ee*).
- **Letters spoken by people:** the names of the letters are Wiktionary's recordings on Wikimedia Commons, not TTS
  (Supertonic read the *c* the English way). `dutch-grammar letters` fetches them, trims the silence, brings them to the
  loudness of the rest of the deck, and joins them for spelled names. `Nl-s.ogg` is the hissed sound, not the name *es*,
  so `data/letter_recordings.json` swaps in `Nl-es.ogg`; the step fails if a listed file disappears from Commons.

Every misspelling on these cards is checked against the data: it must not be a word in Wiktionary or anywhere in the
native-speaker Tatoeba sentences, so a "mistake" is never another real word.

## The Dutch alphabet and how to spell your name (A1)

**Built: drills only** (`Forms::Alphabet`); there is no rule to apply in a sentence.

1. **Letter grids:** *A–G*, *H–N*, *O–U*, *V–Z*, a box per letter, with the names from Dutch Fluency's alphabet line.
   For *y*, Dutch Fluency's three names are accepted: *ij*, *Griekse ij*, *ypsilon*.
2. **Spell a name:** one card that rotates daily through 14 names, a box per letter, *ij* as one (*lange ij* or *ij*).
   The names are Wiktionary's given names that native speakers use on Tatoeba (not as the first word, and not also a
   word, such as *Toon*), with at least one of the letters Dutch Fluency calls surprising (*g, j, q, v, w, x, z*), *y*
   or *ij*.
3. **Spell a postcode:** one card rotating through 30 generated postcodes, spelling the two letters. They follow the
   format on Dutch Wikipedia: four digits from 1000, two letters, never *SA*, *SD* or *SS*, and none of the letters
   that are almost never used (*F, I, O, Q, U, Y*).

The back plays the spelled answer from the people's recordings. The capital *IJ* is on the capital letters card.

## Short and long vowels (A1)

**Built: two cards.**

1. **Listen:** hear a word and choose it from a pair that differs only in a vowel's length (*man*/*maan*,
   *zon*/*zoon*, *vis*/*vies*). Pairs are found by rule among the words native speakers use at least 20 times on
   Tatoeba and Wiktionary knows; a final single *e* is the neutral *uh*, so *me*/*mee* is left out. 60 questions.
2. **Find the mistake:** *ee* for *ie* and *oo* for *oe* (the English spellings of those sounds), and *a*, *o*, *u*
   doubled or undoubled in a closed syllable (*grag*, *koom*).

## Why maan becomes manen: open and closed syllables (A1)

**Built: one card, find the mistake:** two letters in an open syllable (*boomen*, *taafel*) or one in a closed one
(*lop*, *vandag*). Only *a*, *o* and *u*: a single *e* is often the neutral *uh*.

## Doubling consonants after a short vowel (A1)

**Built: one card, find the mistake:** the consonant not doubled (*ziten*, *koffie* → *kofie*), or doubled at the end
of a one-syllable word (*will*) or before *-t* (*stoppt*). Only after a stressed vowel, so not *zeggenn*. A question
needs a related form that shows the rule (*ziten*: *ik form: zit*; *will*: *Infinitive: willen*), which drops words like
*kan*, whose spelling the rule can't decide without knowing the word; the front also plays the word.

## ui, eu, ij, ei, ou, au, oe, ie (A1)

**Built: two cards.**

1. **Listen:** a pair that differs in the vowel sound (*tuin*/*toen*, *goud*/*goed*, *bier*/*beer*, *kijk*/*keek*).
   62 questions.
2. **Find the mistake:** the other spelling of the same sound (*mein*, *blouw*, *haudt*), and *u* for *oe* (*stul*).

## The Dutch g and ch (A1)

**Built: one card, find the mistake:** *ch* for a *g* before *-t* (*zecht*), *sk* for *sch* (*skool*), *ies* for *isch*
(*typies*, *praktiese*).

## Why d sounds like t at the end of a word (A1)

**Built: one card, find the mistake:** *t* for a final *d* (*hont*, *gezegt*), *p* for a final *b* (*hep*).

## The neutral e and the endings -en, -ig and -lijk (A1)

**Built: one card, find the mistake:** *-ug* for *-ig*, *-luk* for *-lijk*, *eigelijk* for *eigenlijk*, and the *n* of
*-en* dropped (*lope*), only where *-en* is an ending (not *ben*, *ken*).

## Capital letters (A1)

**Built: one card, find the mistake:** a language or name without its capital (*nederlands*), an ordinary noun with one
(*Fiets*), and *Ij* for *IJ*. A capital that belongs to a letter (*T-shirt*) is not a name. Days and months are on the dates card, the polite *u* on the *u or jij* card.

## False friends between Dutch and English (A2)

**Built: one card, choose**, with the English translation on the front, because the mistake is one of meaning: both
words fit the grammar, and only the English shows which one is meant (*___ heb ik een baan gevonden*, "In the end I
found a job": *uiteindelijk* or *eventueel*). The pairs are Dutch Fluency's (*slim*/*slank*, *eventueel*/*uiteindelijk*,
*actueel*/*eigenlijk*, *brutaal*/*wreed* and *bruut*, *kind*/*aardig*, *door*/*deur*, *bellen*/*noemen*), asked both
ways and in the form the sentence needs (*gebeld*/*genoemd*, *uiteindelijke*/*eventuele*). About 14 questions per pair.

## v and f, z and s: huis and huizen (A2)

**Built: one card, find the mistake**, from Wiktionary's forms: a plural or an adjective with *-e* that switches back to
*s* or *f* (*huisen*, *liefe*), a stem that keeps the *z* or *v* (*Ik reiz*), and a word that never switches, switched
(*menzen*, *fotograven*).

## The Dutch r (A2)

**Built: one card, listen:** hear a word and choose it from a pair where one has an *r* the other lacks (*kaars*/*kaas*,
*broer*/*boer*, *lekker*/*lekke*), the mistake Dutch Fluency warns about. 54 questions. There is nothing to write here.

## Word stress (A2)

**Built: one card, choose** where the stress falls, written in capitals as Dutch Fluency does (*begin*: *BEgin* or
*beGIN*). The stressed syllable comes from Wiktionary's IPA, and the syllables from its hyphenation; a word is used only
when the two agree on the number of syllables. Spread over Dutch Fluency's cases: unstressed *be-/ge-/ver-/ont-/her-*,
stressed separable prefixes (verbs only), stressed endings (*-ij, -in, -es, -teit, -eren*), French loanwords
stressed on the last syllable (*caDEAU*; Wiktionary's etymology names French or Middle French as the first source it
was borrowed from), and first-syllable words. Words stressed elsewhere for a reason the rule doesn't give (*alLEEN*,
*daarOM*) are left out. The back plays the word, so its clip is approved by ear like the
listening words. Choices that differ only in capitals are checked exactly.

## The trema in ë and ï, and the hyphen (A2)

**Built: one card, find the mistake:** the dots dropped (*geinteresseerd*, *ideeen*), the hyphen of a compound dropped
(*autoongeluk*) or replaced by dots (*chocoladeïjs*). Hyphens only where both halves are Dutch words, so not *make-up*.

## When Dutch uses an apostrophe (A2)

**Built: one card, find the mistake:** the apostrophe dropped after a single vowel or an abbreviation (*autos*, *cds*),
added after a vowel pair or *é* (*cadeau's*, *café's*), a name with the English *'s* (*Tom's fiets*), and *s'avonds*.
A name plus *s* that is a word itself (*Noors*, *Vlinders*) is not taken as a possessive.

## Nouns and de or het (A2)

*How to actually learn de and het* is left out: it is study method, like the *Start here* pages, and its mistakes are
on the other cards. The three *de/het* cards below only take nouns that fit their rule's clue, so they practise the
clue, not the noun; nouns that break their clue come up too, as one "exception" pattern among the others.

## When Dutch uses no article (A2)

**Built: one card, find the mistake:** *een* dropped before an adjective and a noun after *zijn*, *worden* or
*blijven* (*Mei is goede arts*), and *op werk* for *op mijn werk*. *Ik ben een kok* isn't made a mistake, because
Dutch Fluency only says the article is usually left out there; dropping *een* before a single countable noun is on
the A1 *een* card.

## Irregular plurals (A2)

**Built: two cards and a drill.**

1. **Change the form:** a sentence with an irregular plural, shown in the singular (*Duitsland heeft twee [hoofdstad]*
   → *hoofdsteden*). Irregular means the A1 plural rules can't explain it: vowel change, *-eren*, *-heid* → *-heden*,
   Latin plurals. Any plural context counts, since the plural is what's irregular.
2. **Find the mistake:** the regular-looking plural (*stadden*, *kinden*, *koes*, *mogelijkheiden*, *kinder*), never a
   real word.
3. **Irregular plurals drill** (`Forms::Plurals`): singular → plural for the 16 nouns of NT2Lex (A2–B2) with no regular
   plural at all: *kind, stad, schip, lied, koe, lid, snee, lam, winkelcentrum, goed, politicus, participium,
   zilversmid, criticus, historicus, stimulus*. Left out: *-heid → -heden* (a rule), compounds of these (*hoofdstad*
   follows *stad*), nouns with a regular plural too (*museum*, *man*), and English *-es* plurals. Like the verb drills,
   the level is NT2Lex's and never below the rule's.

## Diminutives (A2)

**Built: two cards.** From Wiktionary's diminutives, leaving out the ones with their own meaning (*meisje*, *beetje*).

1. **Change the form:** the noun shown, the diminutive asked (*een klein [dorp]* → *dorpje*), spread over *-je, -tje,
   -pje, -etje, -kje*.
2. **Find the mistake:** another ending's form (*dorppje*, *spelje*, *bierje*), never a real word.

A diminutive's case is the ending added to its noun (*stuk*, *stukje*: *-je*), not its last letters.

## Clues that a noun is a het-word (A2)

**Built: one card, choose** *de* or *het*, for nouns with one of Dutch Fluency's clues: a diminutive, a verb used as a
noun, *-isme/-ment*, *-um*, or *ge-/be-/ver-/ont-* where the rest is itself a word or a verb stem (*ge-voel*,
*ge-sprek*, not *gember*), and not a compound (*verbanddoos* belongs to the compound rule).

## Clues that a noun is a de-word (A2)

**Built: one card, choose:** *-ing, -heid, -teit, -tie*, *-ij/-nis*, and plurals (*___ kinderen spelen*). People
aren't used as a clue: the data can't tell which nouns are people.

## Compound nouns take the article of the last part (A2)

**Built: one card, choose,** for compounds whose two parts take different articles, so only the last part can decide
(*huis + deur → de huisdeur*). The parts come from Wiktionary's etymology, and the word must end in its last part.

## Countable and uncountable nouns (A2)

**Built: one card, find the mistake:** *van* after a measure word (*een glas van water*), *een* before an uncountable
noun after an adjective (*een goed nieuws*), and a plural of one (*speelgoeden*). Uncountable means Wiktionary gives the
noun no plural. Dutch Fluency's own example *informaties* isn't used: Wiktionary lists *informaties* as the plural, so it
isn't made a mistake.

## Showing possession: van, -s and zijn/haar (A2)

**Built: one card, find the mistake:** a name's possessive with the wrong ending for that name (*Tom's* for *Toms*,
*Annas* for *Anna's*, *Thomas's* for *Thomas'*), and *z'n/d'r* swapped for a name Wiktionary gives as male or female.
Tatoeba is mostly *Tom*, so each name is capped at 15 questions: 25 questions in all. Words that only look like names
with *-s* (*Noors*, *Vlinders*) are skipped.

## Hij, het or zij for things (A2)

**Skipped.** The card would need to know which noun a pronoun refers to. Measured on Tatoeba, sentences where a
pronoun follows a single earlier noun agree with that noun's article only 64 times in 103: the pronoun often refers to a
person (*de kelner … hij*), is the empty *het* (*is het nodig*), or points to another noun. A card built on that would
teach mistakes.

## Ons or onze (A2)

**Built: two cards.** *Ons* before a singular het-word, *onze* before a de-word or a plural, decided by the noun as
for *deze/dit*; and *ons* alone, meaning "us" (rare in the data).

1. **Choose** *ons* or *onze*.
2. **Find the mistake:** the other one (*onze huis*, *ons kinderen*, *Laat onze iets proberen*).

## Reflexive pronouns: me, je, zich (A2)

**Built: one card and a grid.**

1. **Choose** the reflexive pronoun after the verb or its look-alike, by the subject: *zich* or *hem/haar/hen* (by
   *hij*, *zij* and the verb's number, or a name's gender in Wiktionary), *je* or *jou*, and for verbs that are always
   reflexive *me* or *mezelf*, *ons* or *onszelf*. Reflexive verbs come from Wiktionary's reflexive senses.
2. **Grid** (`Forms::Pronouns`): Dutch Fluency's list, *ik → me/mij*, *u → u/zich*, *hij/zij/het → zich*…

## Reflexive verbs (A2)

**Built: one card, find the mistake:** the pronoun dropped from a verb that is always reflexive (*Ik vergis*), put before
the verb (*Ik me voel moe*), or after the participle (*Ik heb vergist me*).

## Dit is, dat is, het is (A2)

**Built: one card, find the mistake:** *Deze/Die is* before a de-word (*Deze is mijn zus*) and *Dit is* before a plural
(*Dit is mijn ouders*).

## Iemand, niemand, iets, niets, alles, iedereen (A2)

**Built: one card, find the mistake:** a plural verb after one of them (*Iedereen zijn*), the *-s* dropped after *iets*,
*niets* or *wat* (*iets leuk*), and *alle* for *alles*.

## Het as an empty subject (A2)

**Built: one card, find the mistake:** the empty *het* dropped after the verb, in weather sentences (*Vandaag regent*)
and in the fixed phrases with *gaan*, *lukken* and *spijten* (*Hoe gaat met je?*), after a word that can't be the
subject; and *Het geeft* (German *es gibt*) for *Er is/zijn*. Dutch Fluency's *Ik ben sorry* and *Hoe ben je* replace
whole phrases, so they aren't used.

## Welk or welke, and wat voor (A2)

**Built: two cards.**

1. **Choose** *welk* (singular het-word) or *welke* (de-word or plural).
2. **Find the mistake:** *wat* before a noun (*Wat bus gaat naar het ziekenhuis?*), the English "what".

## D, t or dt (A2)

**Built: two cards and a rotating grid.** Verbs whose stem ends in *d* and that take *-t* by the normal rule.

1. **Change the form:** the infinitive in place of the present form, for *ik*, *hij/u* and *jij* after the verb (only
   in questions, so *je* is the subject and not "your").
2. **Find the mistake:** *Hij vind*, *Ik wordt*, *Vindt jij*, *Word u*, and a participle written with *t* after *is* or
   *heeft* (*is gebeurt*).
3. **d-stem verbs** (`Forms::Conjugation`): one note that rotates daily through the 50 regular *d*-stem verbs of NT2Lex
   up to B1, with a box each for *ik*, *jij*, *jij* after the verb, *u* and *hij*. Regular verbs above A1 aren't in the
   conjugation grids, so this is where they are drilled.

## Niet hoeven te (A2)

**Built: one card, find the mistake:** *moeten* with *te* (*Je moet niet te komen*), *te* in front of a separable verb
(*niet te terugbellen*), and *Hoeft jij*. *Ik hoef vandaag te werken* isn't made: it means removing the negation,
which changes the meaning.

## Kunnen, mogen and durven (A2)

**Built: two cards.**

1. **Choose** *kunnen* or *mogen*, with the English translation on the front, because the choice is one of meaning.
   English "can" covers both ability and permission, so only sentences whose translation settles it are used: *mogen*
   translated with "may", "allowed", "permitted" or "permission", *kunnen* with "able" or "possible".
2. **Find the mistake:** *te* after *kunnen* or *mogen* (*Ik kan te zwemmen*), *magt*, *Hij durf*.

## Inseparable verbs: be-, ver-, ont-, her-, ge-, er- (A2)

**Built: one card, find the mistake:** an extra *ge-* on the participle (*gebetaald*), the verb split like a separable
one (*Ik zoek mijn oma be*), and the participle for the present (*Hij verteld*). Inseparable verbs are Wiktionary's
verbs with one of the prefixes and a participle without its own *ge-*.

## Aan het + infinitive (A2)

**Built: three cards.** *Ik ben aan het lezen* and *Ik zit te lezen* both mean "I'm reading"; the helper verb decides
the connector.

1. **Choose** *aan het* or *te*, from sentences with *zijn* or a posture verb (*zitten, staan, liggen, lopen*). *In staat
   … te* and *om … te* aren't the posture construction and are left out.
2. **Put in order** the end of a *zijn + aan het* sentence (*Ik ben ___* → *een boek aan het lezen*).
3. **Find the mistake:** *aan koken*, *aan het te koken*, *aan het lezen een boek*, *Ik zit lezen*.

## Verbs in time (A2)

The participle forms are drilled in `Forms::Past participles`, built in the pilot: every irregular participle and every
participle without *ge-* from A2 up, with its auxiliary. A participle that differs from the regular one only by a trema
(*geëindigd*) counts as regular. This round adds sentence cards, and reworks the two simple-past rules from the pilot.

## Irregular past participles (A2)

**Built: two cards.**

1. **Change the form:** the infinitive in place of an irregular participle with *ge-* (*Ik heb jou [kiezen]* →
   *gekozen*), spread over *ge- + infinitive*, *-en* with a vowel change, *-cht*, and the one-offs. Prefixed irregular
   verbs (*begonnen*, *verkocht*) belong to the next rule but one; verbs whose participle is the infinitive (*vergeten*)
   are left out, as the question would be the sentence itself.
2. **Find the mistake:** the regular-looking participle, built the way learners do, from the stem they see
   (*geschrijft*, *geloopt*, *gekoopt*), never a real word.

## Hebben or zijn in the perfect tense (A2)

**Built: two cards**, only for verbs Wiktionary gives a single auxiliary. Verbs that take either (*trouwen*: *Ik ben
getrouwd*, *Hij heeft hen getrouwd*; *zwemmen*: with or without a destination) are left out, so Dutch Fluency's
movement-verb case isn't practised. Passives (*Het huis is gebouwd*) drop out with the same check.

1. **Choose** the auxiliary in the same person (*heeft/is*, *hebben/zijn*, *had/was*…).
2. **Find the mistake:** the other one (*De rivier heeft gestegen*, *Je bent al gegeten*).

## Participles without ge- (A2)

**Built: two cards.**

1. **Change the form:** the infinitive in place of the participle of a verb with an unstressed prefix (*bewaard*,
   *begonnen*), a separable verb (*opgelost*, *deelgenomen*), or a loan verb in *-eren* stressed on its *-e-*
   (*geprotesteerd*; the stress is checked in Wiktionary's IPA, so *geleverd* isn't counted).
2. **Find the mistake:** *gebetaald*, *geaanvallen* (*ge-* before the particle), *accepteerd* (*ge-* dropped).

## Perfectum and imperfectum (A2)

**Built: two cards.**

1. **Choose** the participle or the simple past, from real sentences of both: *Wie heeft Hamlet ___?* → *geschreven*
   (not *schreef*); *Het bedrijf ___ failliet* → *ging* (not *gegaan*). Adjectives that look like participles
   (*dronken*, *verleden*) are left out.
2. **Find the mistake:** the participle with *-e* (*Ik heb gewachte*), one *t* or *d* for two (*zete*), and a plural
   without *-n*.

## Word order (A2)

*Subordinate clauses* was built in the pilot. The rest of the chapter is below; the drill notes for *en, maar, of,
want, dus* mirror the subordinate ones.

## Time, manner, place (A2)

**Built: one card, choose** between the real order and one with two of its phrases swapped, spread evenly over time
and manner, time and place, manner and place, and all three. Phrases are recognised by their words: time words
(*morgen, nu, om acht uur, elke dag*, the days), manner (*met* + a noun phrase, *samen, snel*…) and place (*naar/in/
op/bij/uit/aan* + a noun phrase, *thuis, hier*…). Only sentences already in time–manner–place order are used. A noun
phrase must be whole: not followed by another noun (*met Toms moeder*) or *en*, and after *met* it needs a determiner,
a name or a pronoun, which keeps out fixed phrases (*met pensioen*). *Dan* and *alleen* are left out (they also mean
"than" and "only"), and so is a time word inside another phrase (*tot op de dag van vandaag*).

## Where does niet go? (A2)

**Built: one card, find the mistake:** *niet* before the verb (*Ik niet werk*), after an adjective (*duur niet*),
after a place phrase, after the separable part (*mee niet*), or before a known object (*Ik ken niet Tom*). *Ik hoop
van niet* is a fixed phrase and left alone.

## En, maar, of, want, dus (A2)

**Built: one card and drills.**

1. **Find the mistake:** inversion after *want* (*want heb ik*), the verb at the end after *want*, and no inversion
   after *en dan* (*en dan we vertrekken*).
2. **One drill note per conjunction** (`Forms`): the real clause, in normal order, or the verb moved to the end. Only
   clauses that follow a finite verb (so the conjunction joins two clauses, not two nouns) and don't end in a verb.
   *en* 72, *maar* 100, *of* 10, *want* 26, *dus* 18 sentences.

## Omdat or want (A2)

**Built: two cards.**

1. **Choose** *omdat* or *want*: the clause's word order decides. Only clauses where the order is unambiguous (the
   verb second but not last, or last but not second).
2. **Find the mistake:** the other order (*omdat ik ben ziek*, *want ik geen honger heb*).

## Dat clauses (A2)

**Built: one card, find the mistake:** *dat* dropped, the verb not at the end (*dat ze komt morgen*), and a separable
verb left split (*dat u komt gauw terug*), after a verb like *denken, weten, zeggen, hopen*. Only clauses ending in a
single verb.

## Separable verbs in subordinate clauses (A2)

**Built: one card and vocabulary notes.**

1. **Find the mistake:** the verb split at the end (*dat je staat op*), written as two words (*door ga*), the particle
   after an infinitive or a participle (*passen op*, *gestaan op*).
2. **Separable verbs** (`Forms::Separable verbs`): one note per separable verb of NT2Lex up to A2 (156, without the seven that are also inseparable verbs), plain
   vocabulary: the verb on the front, and on the back its meaning, both shapes (*ik denk … na · omdat ik nadenk*), its
   participle and a real sentence where it is split (105 have one). Nothing is typed, because English meanings aren't
   unique enough to check. An example form that also belongs to another verb is skipped (*Layla was Sami te slim af*
   isn't *afwassen*).

## Er is and er zijn (A2)

**Built: two cards.**

1. **Choose** *is* or *zijn* (or *was/waren*): the noun after it decides.
2. **Find the mistake:** the wrong number (*Er is veel studenten*), *er* before the verb after another first word
   (*In alles er zijn atomen*), and the verb not at the end in a subordinate clause. Dutch Fluency's *Het geeft* is on
   the empty-*het* card.

## Adjectives and adverbs (A2)

**Adjective forms** (`Forms::Adjectives`, a standalone group): a grid per adjective with its *-e* form, comparative
and superlative from Wiktionary (*groot → grote, groter, grootst*), for NT2Lex's A1 and A2 adjectives. As with
conjugation, regular adjectives (*mooi → mooie, mooier, mooist*) only at A1; from A2 up only those with a spelling
change. Tagged A2, the level of these rules. 111 grids, after leaving out 30 by hand: adjectives that are not gradable (*heel* "whole", *dood*, *nationaal*, *kapot*) or rare at A2 (*guur*, *schor*), listed in `form_overrides.json`.

Adjectives whose superlative Wiktionary gives with *meest* (*meest logisch*, *meest vies*) are left out of the grid
and the superlative cards, and wait for the B1 rule *Meer and meest*. The e-ANS (6.2.4.1.1) says adjectives ending in an
s-sound mostly use *meest*, and Team Taaladvies gives *logisch – logischer – meest logisch*; asking for Wiktionary's
rare *-st* form (*logischt*) would mislead. In the data every drilled adjective ending in an s-sound carries such a
form (33 of them), so the rule needs no list.

## Spelling changes when an adjective gets -e (A2)

**Built: two cards.**

1. **Change the form:** the base in place of the *-e* form before a noun (*een [groot] stad* → *grote*), spread over a
   long vowel losing a letter, a doubled consonant, *f/s → v/z* and plain *-e*.
2. **Find the mistake:** the base plus *-e* (*groote, wite, halfe*), never a real word.

## Comparatives (A2)

**Built: two cards:** the base in place of a comparative before *dan* or a noun; and *meer* + the base (*meer duur*),
or *-er* where the spelling changes or *-der* is needed (*zwaarer*).

## Superlatives (A2)

**Built: two cards:** the base in place of a superlative, before a noun (*de [rijk] stad* → *rijkste*) or after *het*
(*het [lang]* → *langst*); and the *-e* dropped before a noun (*de slechtst film*), *het* dropped, *grotste*, *viesste*.

## Goed, beter, best and other irregulars (A2)

**Built: two cards and a grid.** The four sets come from Dutch Fluency's own list (*goed, veel, weinig, graag*), since
Wiktionary doesn't treat *veel* and *graag* as adjectives.

1. **Change the form:** the base in place of the comparative or superlative (*Ik heb [graag] vlees dan vis* → *liever*).
2. **Find the mistake:** the regular form (*goeder, weiniger, graager*), and the superlative without *-e* before a noun.

*Liefste* is never taken as a form of *graag*, which only goes with a verb: *de liefste dingen* is the superlative of
*lief*.
3. **Grid** (`Forms::Adjectives`): the four words with their comparative and superlative.

## Adverbs: no -ly needed (A2)

**Built: one card, find the mistake:** an adverb given *-e* (*Hij komt zekere niet*), and an adverb after the participle
(*Hij heeft gespeeld vals*). Only words that are adjectives or adverbs and nothing else, in sentences without a linking
verb, so *naar* (to) and *Frans* (French) aren't touched. Sentences with *vinden*, *maken*, *noemen* or *houden* are
left out too, since there the adjective describes the object (*Ik vind haar vriendelijk*).

## Heel, erg, echt, best, nogal, vrij (A2)

**Built: one card, find the mistake:** *veel* for *heel* or *erg* before an adjective (*veel duur*), *heel* for *hele*
before a noun, and *heel* with a verb (*Ik mis je heel*).

## Dan, als and zo ... als (A2)

**Built: two cards:** **choose** *dan* (after a comparative or *anders*) or *als* (after *zo/even* + adjective); and
**find the mistake** *als* after a comparative, *zoals* for *als*, *anders van*.

## Veel, weinig, een paar, een beetje (A2)

**Built: two cards:** **choose** *paar* (before a plural) or *beetje* (before an uncountable noun, from the noun round's
list); and **find the mistake** *veel van* + noun, and *teveel* as one word.

## Small words (A2)

Three of these rules are about meaning (*door* or *langs*, *al* or *nog*), so their choose cards show the English
translation on the front and only use sentences whose translation settles the choice.

## Naar, uit, door, langs, over (A2)

**Built: two cards.**

1. **Choose** among the five, with the English on the front, only when the translation has the matching word (to; out
   of or from; through; along or past; across, over or about) and none of the others.
2. **Find the mistake:** *Ik kom van Brazilië*, *thuis* for *naar huis* after *gaan*, *praten van* for *praten over*.

## Al, nog, pas, nog niet, niet meer (A2)

**Built: two cards.**

1. **Choose** *al, nog* or *pas*, with the English on the front (already/yet, still, only/just/not until). *Nog een*
   (one more) is left out.
2. **Find the mistake:** *al* after the participle (*Heb je dit gelezen al?*), *niet klaar nog*, *alleen* for *pas*
   before an amount or a time, *nog niet* for *nog geen*.

## Geleden, sinds, al and over (A2)

**Built: one card, find the mistake:** *geleden* before the time (*geleden twee maanden*), and no inversion after a
leading time phrase. Dutch Fluency's tense mistakes (*Ik heb hier sinds 2022 gewoond*) would need the tense changed,
which the data can't do safely.

## Even, maar, eens (A2)

**Built: one card, find the mistake:** the particle before a short pronoun (*help even me*), after the verb or particle
at the end (*Laat me kijken even*), *maar* for *even* in *Mag ik even…*, and *Even* for *Zelfs*. *Het eens zijn* (to
agree) is left out: its *eens* is not the particle.

## Ja, nee, jawel and toch wel (A2)

**Skipped.** The card needs a negative question and its answer together, and Tatoeba has only three lines with
*jawel* or *toch wel*, none with the question.

## Met de trein, op de fiets, te voet (A2)

**Built: one card, find the mistake:** the article dropped (*met bus*), the wrong article (*met het boot*), *bij* for
*met*, and *op voet* for *te voet*. No choose card: *met de fiets* and *op de fiets* are both right.

## Simple past and past participles (standalone groups)

**Built**, on the same pattern as the conjugation group: every A1 verb, and above A1 only the verbs that don't
follow the rules. A drill's level is never below its rule's.

| Group | Card | Verbs | Level |
|---|---|---|---|
| **Simple past** (`Forms::Simple past`) | infinitive → past singular; irregular verbs also past → infinitive | 44 regular A1 verbs, 210 irregular | A2 or the verb's |
| **Past participles** (`Forms::Past participles`) | infinitive → participle; the back shows the auxiliary (*heeft gegeten*, *is gegaan*) | 38 regular A1 verbs, 5 A1 verbs without *ge-* (*betaald*), 244 irregular | regular A1; without *ge-* and irregular A2 or the verb's |

The simple past group replaces the earlier irregular-past drills. The auxiliary is shown, not asked: choosing
*hebben* or *zijn* is an A2 rule and gets its own card then. Notes are tagged with their own rule and with
`perfect-tense` and `hebben-or-zijn` (participles). Separable verbs are left out, as is any "verb" NT2Lex lists that is
really another verb's participle. 34 simple pasts and 143 participles have no example sentence; for participles a
sentence must be a real perfect (as above), which rarer verbs lack in Tatoeba.

The simple-past *rules* (A2) were built in the pilot, before the per-rule review. Their review, including the sub-case
spread decided for the regular past, comes with the A2 *Verbs in time* round.

## The perfect tense (A1)

**Built: two cards.** Its drills are the past participle group below.

1. **Put in order:** a short sentence with a form of *hebben* or *zijn* and a participle at the end, the words after
   the subject shuffled: *Ik* ___ [*pasta*, *heb*, *gekookt*] → *heb pasta gekookt*.
2. **Find the mistake:** with Dutch Fluency's mistakes: the participle before the object (*heb gekookt pasta*), the
   auxiliary missing (*Sanne gisteren gewerkt*), the wrong person (*Bas heb gewerkt*).

## Regular past participles (A1)

**Built: two cards.** Its A1 verbs are in the past participle group.

1. **Change the form:** a real perfect-tense sentence, the infinitive in place of a regular participle:
   *Ik heb vandaag* [*werken*] → *gewerkt*.
2. **Find the mistake:** with Dutch Fluency's mistakes: the stem not kept (*gemakt*), a doubled *t* (*gewachtt*).

Rotated through: plain *-t*, plain *-d*, stem already ending in *t* or *d* (*gewacht*, *geantwoord*), *v*/*z* in the
infinitive (*geleefd*, *gereisd*).

## 't kofschip: choosing t or d (A1)

**Built: one card, choose.** A real sentence with a regular participle or simple past, the form blanked, and
buttons for it and the same form with the other ending: *gewoond*/*gewoont*, *werkte*/*werkde*, *leefde*/*leefte*,
*wachtte*/*wachte*. Rotated through the same sub-cases as above, for both participles and simple pasts.

## Talking about the future with gaan (A1)

**Built: two cards. No drills.**

1. **Put in order:** *Ik* ___ [*kopen*, *ga*, *een fiets*] → *ga een fiets kopen*.
2. **Find the mistake:** with Dutch Fluency's mistakes: *te* before the infinitive (*Het gaat te regenen*), the
   infinitive before the object (*Ik ga kopen een fiets*).

The present tense with a time word (*Morgen werk ik thuis*) isn't asked: whether a sentence is about the future can't
be checked from its form.

## The simple past of regular verbs (A2)

**Built: two cards, no drills.** The form follows from the rule ('t kofschip), so drilling verb by verb would replace
the rule with memorisation; A1 verbs are in the simple past drill anyway.

1. **Change the form:** the present in place of the past, spread over the rule's sub-cases: *-te*, *-de*, stems from
   *v*/*z* infinitives (*leefde*, *reisde*), stems ending in *t* or *d* (*praatte*, *antwoordde*), and a long vowel that
   keeps two letters (*maakte*).
2. **Find the mistake** (added in the A2 *Verbs in time* round): Dutch Fluency's five: *te* for *de* (*woonte*), the
   *v/z* stem with *te* (*verhuiste*), *wachte* for *wachtte*, *makte* for *maakte* (or a double consonant dropped,
   *belde* → *bellde*), and a plural without *-n*.

## The simple past of irregular verbs (A2)

**Built: drills for every irregular verb, tagged by level.** 210 verbs: 159 at A2, 37 at B1, 14 at B2.

- Two cards per verb: infinitive → past (to produce it) and past → infinitive (to recognise it). The reverse card is
  left out when its past form belongs to more than one drilled verb.
- Only the forms this rule teaches: infinitive, past singular and past plural. The past participle belongs to the
  perfect-tense rules.
- *zullen* is left out: *zou* is taught as "would" under its own B1 rule.
- Separable verbs (*weggaan*, *opgeven*) are left out: they belong to the separable-verb rules.
- Levels: from NT2Lex, see below.
- The back shows the meaning (Wiktionary's first sense) and a real sentence; 34 rarer verbs have no sentence on Tatoeba
  that shows their simple past.

**Second card, built: find the mistake.** A real sentence is shown either as it is or with its verb
regularised (*Ik loopte naar huis*). The learner answers true or false; choosing false opens a box to type the
correct form (*liep*).

**Decided: verb levels come from NT2Lex**, as the first CEFR level at which a word appears in more than one textbook
(its dispersion is above zero), treating a level as a fact about a word, with credit. Plain first appearance put 200
verbs at A2, many from a single mention in one textbook (*bestelen*); requiring a second textbook gives 159 and drops
62 rare verbs. The authors were asked for permission on 2026-11-28.

- [NT2Lex](https://cental.uclouvain.be/cefrlex/nt2lex/download) (Tack, François, Desmet & Fairon, 2018): CEFR-graded
  word list for Dutch as a foreign language, built from NT2 textbooks. Fits best. Licensed CC BY-NC-SA 4.0 (checked on
  its download page, 2026-11-28).
- Fallback if the authors say no: word frequency from wordfreq (CC BY-SA 4.0), open but not CEFR, with thresholds of
  our own.

## Subordinate clauses (A2)

**Built: one drill note per conjunction the rule names** (*dat, omdat, als, toen, terwijl, hoewel, of*), each
asking you to choose between two orders of a real sentence's clause: the real one and one with the finite verb moved
to second place (*omdat ik ziek ben* / *omdat ik ben ziek*). You memorise which words send the verb to the end by
using them, not by reciting it. *Want*, *maar* and *dus* get the same drills under their own rules, where the real
sentence keeps normal order. Every *of* drill means "whether", because the real sentence must end in its verb; the contrast with "or" comes with
the *En, maar, of, want, dus* rule. *terwijl* (33), *of* (93) and *hoewel* (12) have fewer than 100 sentences.

## Pronouns (B1)

Built for the A2 exam (see [The B1 rules for the A2 exam](#the-b1-rules-for-the-a2-exam)). No drills: both rules are
patterns to apply, with nothing to learn word by word.

## Elkaar: each other (B1)

**Built: two cards.**

1. **Put in order:** the words from *elkaar* to the final verb (*We hebben ___*: *elkaar gisteren gezien*), only when
   *elkaar* has no preposition and the clause ends in a participle or infinitive. A participle and its auxiliary are
   accepted in either order. At most five questions per verb, because *ontmoeten* would fill a third of the card.
2. **Find the mistake:** *elkaar* moved after the final verb (*We hebben gisteren gezien elkaar*), *elkaar's* for
   *elkaars*, and *verliefd met* for *verliefd op*. Dutch Fluency's *wachten voor elkaar* never fires: Tatoeba has no
   *wachten op elkaar*.

## Relative pronouns: die and dat (B1)

**Built: two cards**, both with the noun and its article on the front (*Noun: de jurk*), since the rule works from the
article.

1. **Choose** *die* or *dat* after a noun with a known article: de-words and plurals take *die*, singular het-words
   *dat*. Only where the sentence agrees with Wiktionary, and the relative clause ends in its verb.
2. **Find the mistake:** the other pronoun, or the verb moved straight after the pronoun (*de man die staat daar*),
   except when the clause ends in a verb cluster.

What keeps out the *dat* that isn't a relative pronoun: after a het-word, *dat* must be the subject of its clause (a
subject pronoun, name or article straight after it means a conjunction or the time *dat*: *het feit dat je hier
bent*, *het jaar dat de oorlog eindigde*). This also drops object clauses after het-words (*het boek dat ik lees*),
so het-words are rarer than de-words on the cards. A noun right after a preposition is skipped, because the clause
often belongs to an earlier word (*iemand bij de poort die…*).

## Die and dat instead of hij and het in speech (B1)

**Skipped.** The choice depends on a noun in the sentence before; Tatoeba has only about six such pairs of sentences.

## Verbs in time (B1)

No drills: the forms these rules use (*zal, zou, werd*) are in the conjugation and simple-past drills already, and
the fixed prepositions are only the pairs Dutch Fluency lists (see below).

## Perfect or simple past (B1)

**Built: one card on one case: after *toen*, a past situation takes the simple past.** The rule's other points (a
story opens in the perfect; single facts and news take the perfect) depend on the context around the sentence, which
a single sentence doesn't give. **Find the mistake:** the perfect in place of the simple past (*toen ik klein ben
geweest*). A choose card was dropped: its answer was always the simple past.

The perfect uses the verb's auxiliary from Wiktionary, or from Tatoeba where Wiktionary only assumes one (as for the
participle drills); a verb whose assumed auxiliary Tatoeba doesn't confirm is skipped (*vallen*), and so is a verb
with a particle before it (*voorbij reed*).

## Zullen (B1)

**Built: two cards.**

1. **Put in order** the rest of an offer (*Zal ik ___?*), a suggestion (*Zullen we ___?*) or a promise or decision
   (*Ik zal ___.*), when it holds one movable part before the infinitive (one phrase, or a short pronoun and an
   adverb), so there is one right order.
2. **Find the mistake:** *zul* for *zal* after *ik*, a form of *worden* for *zullen* (*Ik word je bellen*), and *zal*
   not at the end of a subordinate clause. The infinitive before the rest (*Ik zal sturen het morgen*) is left to
   *Modal verbs*, which already asks it with *zullen*.

## Zou and zouden: would (B1)

**Built: one card, find the mistake, on polite wishes and requests only** (*Ik zou graag…*, and *Zou je…?*
questions with *kunnen*, *willen* or *alsjeblieft*), the part of the rule the A2 exam asks for: the other form
(*Ik zouden graag*, *Zouden je…?*), plural only with *we, wij, jullie*. Hypothetical and news uses are left out. A
choose card was dropped (*zou* was the answer 93 times in 100, since polite requests are rarely plural), and so was an
order card (5 sentences with one right order); the infinitive at the end is asked by *Modal verbs* and *The verb
bracket*.

## Infinitives with te (B1)

**Built: two cards.** The verbs come from Dutch Fluency's own lists: *te* after *proberen, beginnen, vergeten, hopen,
weigeren, besluiten*; no *te* after the modal verbs, *gaan* and *laten*. *Zitten, staan, liggen, lopen* plus *te* are
left to *Aan het + infinitive*, which already asks them.

1. **Choose** between the infinitive with and without *te* (*te slapen* / *slapen*), mixing the *te* verbs with modal
   sentences so both answers occur.
2. **Find the mistake:** *te* dropped, *te* before a separable verb (*te opbellen*), and *te* plus the infinitive
   before the object (*Ik probeer te spreken Nederlands*), not where the moved word would be the subject.

## Om te: in order to (B1)

**Built: two cards.**

1. **Put in order** the words after *om* (*om ___*: *melk te kopen*), with one movable part; a phrase with a
   preposition is also accepted after the infinitive, as Dutch Fluency allows.
2. **Find the mistake:** *voor* for *om*, the object after the infinitive (*om te kopen melk*), *te* before a
   separable verb (*om te opbellen*), and *om* dropped, only where *om* is clearly needed: at the start of the
   sentence, or when the English says "in order to".

The pattern shown on the back follows the word before *om*: a purpose after an adverb or at the start, after an
adjective, or after Dutch Fluency's nouns (*tijd, zin, geld, kans*). An *om* group after a verb, a particle or *er*
plus a preposition (*Hij besloot om…*, *Hou je ervan om…*) or after another noun is left out: it belongs to *Infinitives with te* or isn't decided by the rule. So is *bedankt om te*, which is Belgian (the Netherlands says *bedankt voor het…*).

## Worden: become, and the passive (B1)

**Built: two cards, on *worden* as "become"**; the passive is left out (a participle-like word after the verb drops
the sentence).

1. **Choose** *worden* or *zijn* in the same person, with the English on the front: "become, get, grow, turn" means
   *worden*; a state means *zijn*. *Zijn* sentences whose English says "will be" are left out.
2. **Find the mistake:** *werdt* for *werd* (not in passive sentences), *hebben* with *geworden*, and *krijgen* for
   *worden* before an adjective (*Ik krijg moe*).

## Verbs with a fixed preposition (B1)

**Built: two cards on Dutch Fluency's nine pairs** (*wachten op, denken aan, houden van*…), with the English on the
front. A sentence counts when the English has the pair's gloss (*wait for*), the preposition is within five words of
the verb and the sentence has no other listed verb. The wrong options are prepositions from the same list that never
follow the verb within two words anywhere in Tatoeba, so they are seldom a real combination (*denken over* is real,
so it never appears). *Praten over*, *beginnen met* and *kijken naar* get no questions: every other preposition is
seen after them.

1. **Choose** the preposition.
2. **Find the mistake:** one of the wrong prepositions in its place, also with the English on the front, since a
   wrong preposition can still make sense with another meaning (*Ik denk voor hem*, I think on his behalf).

## Word order (B1)

No drills: the conjunctions already have their drill notes (*En, maar, of, want, dus* and *Subordinate clauses*).

## When the subordinate clause comes first (B1)

**Built: two cards** on sentences that open with a subordinate clause (*als, omdat, toen, wanneer, terwijl, voordat,
nadat, zodra, hoewel, sinds, zodat, totdat*) followed by the inverted main clause.

1. **Choose** between the real order and the subject first (*blijf ik* / *ik blijf*).
2. **Find the mistake:** the subject first, and the *-t* kept before an inverted *je* (*bent je*).

Only when the English main clause starts with its subject, which keeps out imperatives (*laat het me weten*), and not
when a noun follows *je, ze* or *het* (*steek je hand op*).

## Als, wanneer or toen (B1)

**Built: two cards, both with the English on the front**, since only the meaning tells one moment in the past from a
habit.

1. **Choose:** *als* for a present or future clause (when the English says if or when), and *toen* for a past clause
   whose English says "when" and none of "whenever", "every time", "if", "ever", "would", "often", "usually".
2. **Find the mistake:** the other word, *Als* opening a question, *als* for *of* after *weten* or *vragen* (Dutch
   Fluency's watch-out), and the verb not at the end of the clause, except before a phrase with a preposition (which is
   acceptable) or with a separable verb.

## The four jobs of er (B1)

**Built: one card, find the mistake:** *er* plus a preposition turned into the preposition plus *het* (*Ik denk over
het*), when the English says it or them, and *ermet* for *ermee*. Fixed phrases (*erop dat*, *eruitzien*) are left
out. The number job is on its own rule's cards, and the dummy *er* on *Er is and er zijn*. The **Later** list's card
asking which job an *er* does isn't built: the card types have no way to ask it.

## Er with numbers (B1)

**Built: two small cards** (Tatoeba has few sentences where the noun is left out after a number with a clear subject
before *er*).

1. **Put in order** the words from *er* to the end (*Ik heb ___*: *er nog drie*), with both orders of a final
   participle and auxiliary accepted.
2. **Find the mistake:** *er* dropped (*Ik heb twee*), only after numbers and *geen*: without *er*, *veel*, *weinig*
   and *genoeg* can be real Dutch (*We hebben genoeg*).

## Where adverbs go (B1)

**Built: one card, find the mistake** with *al, nog, graag, vaak, ook*: the adverb before a short pronoun (*Ik heb al
het betaald*), *al, nog* or *ook* before the verb after the subject (*Ik ook wil*; *graag* and *vaak* there are the A1
rules' cards), *ook* at the end after a phrase with a preposition,
and the verb before the adverb in a subordinate clause (*omdat ik fiets graag*). Not where the adverb belongs to the
next word (*nog een*, *nog erger*, *al genoeg*).

## Daarom, toch, dan, daarna (B1)

**Built: two cards** on a clause that opens with one of the four.

1. **Choose** between the inverted order and the subject first (*gingen we* / *we gingen*).
2. **Find the mistake:** the subject first, and the verb at the end as if after *omdat* (*daarom ik thuis blijf*),
   with the verb in its normal form after *je*. *Dan* as a name (*Dan tried…* in the English) is skipped.

## Adjectives and adverbs (B1)

No drills. The adjective grids still leave out the adjectives with a *meest* superlative: their one-word superlatives
in Wiktionary are often not real (*fantastischt*), and the grid can't check *meest* plus the adjective.

## Meer and meest (B1)

**Built: one card, find the mistake:** *meer* together with *-er* (*meer groter dan*), at most 30 questions so the
participle cases stay visible, and with a participle before a noun: *-ste* on the participle (*het gelezenste boek*),
only when Wiktionary gives it no one-word superlative (*bekendste* is fine), and *meeste* for *meest* before a
singular noun. Tatoeba has about twenty participle sentences; *meer bang dan boos* has none.

## Ander, andere and anders (B1)

**Built: two cards.**

1. **Choose** among all three: *ander* before a het-word after *een* or *geen* or with no article, *andere* before a
   de-word or plural or after *de* or *het*, and *anders* after *iets, niets, iemand, niemand, ergens, nergens* and
   after *zijn* at the end of the clause or before *dan* (different).
2. **Find the mistake:** *andere* for *ander* and the other way round, *andere* for *anders*, and no inversion after
   *anders* (otherwise), with the verb in its normal form after *je*. *Een of andere* and *een één* are skipped.

## Small words (B1)

One rule from this chapter, and no drills.

## Adjectives with a fixed preposition (B1)

**Built like *Verbs with a fixed preposition***, on Dutch Fluency's ten pairs (*trots op, bang voor, blij met*…).
*Goed in* gets no questions: only one preposition is never seen after *goed*. A sentence whose English pronoun doesn't
match the Dutch one (*Hij* / *She*) is skipped.

## Netherlands Dutch

Besides Tatoeba's "Dutch - Belgium" tag, sentences with *ge, gij, zijt, gijlie, geraken, wenen* or *mislopen* are left
out. The B1
reviews found these Belgian words in sentences the tag missed; with this filter seven A1 and A2 questions moved to
another sentence.
