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

## The simple past of regular verbs (A2)

**Decided: no drills.** The form follows from the rule ('t kofschip), so drilling verb by verb would replace the rule
with rote memorisation. Instead, the sentence questions are spread over the rule's sub-cases: *-te* and *-de*, stems
from *v*/*z* infinitives (*leefde*, *reisde*), stems ending in *t* or *d* (*praatte*, *antwoordde*), and spelling
changes (*maakte*).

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
