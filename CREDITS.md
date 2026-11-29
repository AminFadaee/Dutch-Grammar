# Credits and data license

The data in `data/`, audio included, is licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Several
sources below are share-alike, so anything built from it must be shared under the same license with attribution.

Each question in `questions.json`, and on each card, names its Tatoeba sentence and translation and their authors.

## Sources

| Source | Used for | License |
|---|---|---|
| [Dutch Fluency Grammar](https://www.dutchfluency.com/grammar) | the list of rules, their titles, CEFR levels and chapters, and the explanations on the back of the cards | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [Tatoeba](https://tatoeba.org/) | example sentences, their translations, and their authors' native languages | [CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/), some sentences [CC0](https://creativecommons.org/publicdomain/zero/1.0/) |
| Claude (Anthropic) | the example sentences of the Forms drills whose word has none on Tatoeba (`data/written_examples.json`), each labelled "Example written for this deck" on the card | shared with the deck under CC BY-SA 4.0 |
| [English Wiktionary](https://en.wiktionary.org/), extracted by [kaikki.org](https://kaikki.org/dictionary/Dutch/) | verb forms and noun articles used to make and check the questions | [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| [NT2Lex](https://cental.uclouvain.be/cefrlex/nt2lex/) (Tack, François, Desmet & Fairon, 2018) | the CEFR level of each drilled verb, and their order | [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/); see below |
| [Wikimedia Commons](https://commons.wikimedia.org/) recordings from Wiktionary's letter entries (`Nl-a.ogg` … `Nl-z.ogg`, `Nl-es.ogg`, `Nl-ij.ogg`), mostly by Marcel Coenders, with GerardM and Jcwf | the names of the letters, spoken by people | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/); `Nl-ij.ogg` [CC BY 2.5](https://creativecommons.org/licenses/by/2.5/); each file's author and page are listed in `data/letters.json` |
| [Duolingo Dutch](https://github.com/AminFadaee/Duolingo-Dutch) word list, from the [Duolingo wiki](https://duolingo.fandom.com/wiki/Dutch_(Netherlands)) | choosing sentences made of beginner vocabulary | [CC BY-SA](https://www.fandom.com/licensing) |

Changes to Dutch Fluency's material: of each rule, the cards show the opening paragraph and the sections *The
pattern*, *Examples*, *Why it works this way* and *Watch out*, converted from Markdown to HTML with the links removed.
The other sections are left out.

Changes to the Commons recordings: the silence before and after each name is trimmed, every recording is brought to
the loudness of the deck's other audio, and the result is re-encoded as MP3. For spelled names and the alphabet, the
letters are joined with a short pause. `Nl-s.ogg` is replaced by `Nl-es.ogg`, because it records the sound of the s rather
than the letter's name (see `data/letter_recordings.json`).

Of NT2Lex, the deck uses only one fact per drilled verb, the first level at which the verb appears in more than one
textbook, and its total count to order the drills; none of NT2Lex's own data is included. The authors have been asked
for permission to include these levels in a CC BY-SA deck. Please cite: A. Tack, T. François, P. Desmet and C. Fairon,
2018, *NT2Lex: A CEFR-Graded Lexical Resource for Dutch as a Foreign Language Linked to Open Dutch WordNet*, BEA 2018.

## Models

| Model | Used for | License |
|---|---|---|
| [Supertone Supertonic 3](https://huggingface.co/Supertone/supertonic-3) | Dutch speech | Model [OpenRAIL-M](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE), SDK MIT |

Supertone claims no rights in audio generated with Supertonic, but its license forbids certain uses of the output
(its Attachment A, for example disinformation or impersonation). Those restrictions apply to anyone using the audio.

## Code

| Code | Used for | License |
|---|---|---|
| [anki-persistence](https://github.com/SimonLammer/anki-persistence) v1.1.8 by Simon Lammer | carrying your answer from the front of a card to the back | [MIT](https://github.com/SimonLammer/anki-persistence/blob/584396fea9dea0921011671a47a0fdda19265e62/LICENSE) |
