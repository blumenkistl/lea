# Lea

One continuing brain, composed from a fork of the Cadence library, that hears German sentences and
answers questions with whole sentences. A research prototype on
[Cadence](https://github.com/muellerberndt/cadence). An automatic teacher trains her; a person reads
to her, asks, corrects and rewards her in the browser.

## Install and run

    git clone --recurse-submodules https://github.com/blumenkistl/lea.git && cd lea
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python server.py        # then open http://localhost:8765

Train her first (the button on the page), then try `example.txt`. Her life is saved in `life/` (not tracked by git). Stop the server and
move that directory away to start with a newborn Lea.

| File | Holds |
| --- | --- |
| `lea.py` | the brain, hearing, answering, reward, correction, saving |
| `curriculum.py` | what the trainer teaches: categories, sizes, and the facts held out for exams |
| `examining.py` | the exams' questions, answered by several copies at once |
| `growing.py` | her regions for thinking, and how a living Lea gets another one |
| `judging.py` | the trainer's questions for yes or no: a fact turned into a question, right or wrong |
| `seeing.py` | her eyes and the play world: naming toys, living what comes of an act, answering from it |
| `trainer.py` | the automatic teacher and its exams |
| `server.py` | the local web server (this machine only) |
| `page.html` | the page, in the look of cadence.floatingpragma.ai; its texts are German |
| `wikidata.py`, `knowledge.py` | general knowledge: the download, and its sentences and questions |
| `mathematics.py` | the category mathematics, generated |
| `reckoning.py` | the category Rechnen: rules for adding and subtracting on paper, and the sheet on which she does it |
| `physics.py` | the category physics: terms, quantities with units and instruments, discoveries, values, by hand |
| `basics.py` | the category Grundwissen: what common words mean, written by hand, with open questions |
| `stories.py` | the category Kurze Geschichten: 114 stories that say "er" and "sie" after the first sentence |
| `rewordings.py` | the category Gleiches anders gesagt: sentences said with words of the same meaning |
| `rephrasing.py` | the sentences a new Lea practises to say in another order, beside the questions |
| `things.py` | the category Dinge des Alltags: what everyday things are, in the singular, written by hand |
| `herself.py` | the category Über Lea: what she is told about herself, written by hand |
| `experiments/` | separate trials and the results of measurements |
| `knowledge/*.json` | the facts by category; the trainer offers every file it finds here |
| `knowledge/*.txt` | the same sentences to read, or to upload on the page |
| `playworld/amounts.py` | a small brain of its own that learns to add by looking at dots, on the page "Spielwelt" |
| `playworld/` | the play world itself, its page and the measurements that led to one brain (`JOINT.md`) |
| `vendor/cadence` | a fork of Cadence with opt-in options for Lea (git submodule) |
| `research/` | the experiments that led here (German notes in `CLAUDE.md`) |
| `test_lea.py` | checks (needs `pytest`) |

What is supplied from outside: the split into words, each word's arbitrary codes (form and an 8-part
spelling), and the order of listening and speaking. After each sentence Lea says it after the reader,
and every word writes one record with her own last two words. To answer she hears the question again
before each word she says. The teacher corrects only after Lea has spoken; exams give no feedback.

**Asking back.** Lea answers about strangers as surely as about people she knows, so her certainty
cannot tell the two apart. `Lea.doubt` therefore checks beside the brain whether the sentence she
found holds every word of the question, helper words aside, and whether she said that sentence. It
changes neither her read nor her answer. Helper words start from a short grammar list and grow with
each confirmed answer. The page words the question; the brain has not learned to say it.

**Pieces and telling.** With every word she also hears its pieces of five letters, so other forms and
slips of the pen share part of the right sentence's records. Sentences on one subject are read once
more in a ring, the sentence before sounding as her own voice, so she can tell several in a row. Both
use the unchanged library. Four trained brains (`experiments/pieces.txt`) said the right sentence for
98 % of plain questions, 85 % with a slip of the pen and 96 % with another word form. Asked to tell
about a subject with several sentences, 87 % of the tellings were free of errors, 2.3 of 3 sentences long.

**Measured size** (`experiments/sentences.txt`, 4 seeds each, 480 questions per brain): with 128, 256 and
512 neurons in the middle region 96.0, 96.4 and 96.8 % of the answers were the right sentence word
for word. The differences lie within the spread of the seeds. Saying a sentence in another order is
different (`experiments/rephrasing.txt`, 3 seeds each): sentences never practised, of words she had
said, came out right in 27, 47 and 60 %. A new Lea has 1,024, so that she can learn both,
which is not measured yet; the results for pieces and telling
above were measured with 128 and have not been repeated.

Limits: 50,000 words, 100,000 records (one per word read, roughly 13,000 sentences, fewer with telling), the full name in
every sentence and question. She retells sentences she has heard and composes none of her own. No
synonyms, no pronouns, no two-sentence reasoning. The brain cannot grow in place
(`Brain.grow` refuses a brain with a held message). A life in an older
format cannot go on; it is kept beside the new one as `life-old-N`.

## Licence

GPL-3.0, as Cadence. The facts in `knowledge/` are written by hand or come from [Wikidata](https://www.wikidata.org) (CC0).
