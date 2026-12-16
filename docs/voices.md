# Who speaks

```python
q = sc.quotes(news)  # one row per direct quotation
v = sc.voices(news, q)  # per piece
v["independent"].mean()  # share of pieces with an independent voice
```

`quotes()` finds quotations between «», “”, "" or ‘’ and who they are
attributed to ("explica Ana Pérez", "said Jane Smith", "según Luis Gómez"),
in Spanish, English, Catalan and Portuguese. A speaker quoted again by surname
("añadió Pérez") is recognised. The description of the speaker classifies
the voice:

| Voice | Recognised by |
| --- | --- |
| `author` | author, lead author, "who led the study", investigador principal |
| `independent` | "who was not involved", "que no ha participado", independent |
| `industry` | company, chief executive, farmacéutica |
| `official` | ministry, government, WHO, EMA, agencies |
| `patient_public` | patients, trial participants, relatives |
| `expert` | researchers and professionals whose relation to the study is not stated |

Each quotation says how it was attributed (`attribution`): `explicit` (a
name with a reporting verb, also "dice en declaraciones a SMC España Olga
Ruiz, médica..."), `sentence` (the person the quote's sentence is about:
"Para Juan Negro, experto de la EBD-CSIC que no ha participado en el estudio,
...: «...»"), `surname` (someone quoted before) or `continued` (no
attribution, right after a quote of the same person). Quotes nobody is named
for keep `speaker` empty and `voice` `unknown`: in a pilot with 1,072 Spanish
articles, about a third of the quotations were attributed.

`voices()` gives, per piece, quotations, distinct speakers, which kinds are
heard, and `only_authors` (only the study's authors speak). An independent
voice is a criterion of quality in health news (Schwitzer, 2008).

Rules miss indirect speech and unusual wordings. Check them on a sample, or
ask a model: `sc.extract(news, {"voices": "People quoted, with their role."}, ask=...)`.
