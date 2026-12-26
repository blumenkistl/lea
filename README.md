# Lea

One continuing brain, composed from the unchanged Cadence library, that hears German sentences and
answers questions with one word. A research prototype on
[Cadence](https://github.com/muellerberndt/cadence). An automatic teacher trains her; a person reads
to her, asks, corrects and rewards her in the browser.

## Install and run

    git clone --recurse-submodules https://github.com/blumenkistl/lea.git && cd lea
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python server.py        # then open http://localhost:8765

Train her first (the button on the page), then try `example.txt`. A `*` marks the word Lea keeps
from a sentence. Her life is saved in `life/` (not tracked by git). Stop the server and
move that directory away to start with a newborn Lea.

| File | Holds |
| --- | --- |
| `lea.py` | the brain, hearing, answering, reward, correction, saving |
| `curriculum.py` | generated training sentences and questions, with words held out for exams |
| `trainer.py` | the automatic teacher and its exams |
| `server.py` | the local web server (this machine only) |
| `page.html` | the page, in the look of cadence.floatingpragma.ai; its texts are German |
| `wikidata.py`, `knowledge.py` | general knowledge: the download, and its sentences and questions |
| `knowledge/` | the facts; `knowledge.txt` can be uploaded on the page |
| `vendor/cadence` | a fork of Cadence, so far unchanged (git submodule) |
| `research/` | the experiments that led here (German notes in `CLAUDE.md`) |
| `test_lea.py` | checks (needs `pytest`) |

What is supplied from outside: the split into words, the marked word, each word's arbitrary codes
(form and an 8-part spelling), and the reader's habit of repeating the marked word after the
sentence. The teacher corrects only after Lea has answered; exams give no feedback.

**Asking back.** Lea answers about strangers as surely as about people she knows, so her certainty
cannot tell the two apart. `Lea.doubt` therefore checks beside the brain whether the sentence she
found holds every word of the question, helper words aside. It changes neither her read nor her
answer. Helper words start from a short grammar list and grow with each confirmed answer. The page
words the question; this is not yet something the brain has learned to say.

Limits: 50,000 words, 20,000 sentences, one-word answers, one marked word per sentence, the full
name in every sentence and question. No synonyms, no pronouns, no two-sentence reasoning. A scold
hardly changes an answer, and praise made no measurable difference. The brain cannot grow in place
(`Brain.grow` refuses a brain with a held message).

## Licence

GPL-3.0, as Cadence. The facts in `knowledge/` come from [Wikidata](https://www.wikidata.org) (CC0).
