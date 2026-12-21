# scicomm studio: the web interface

scicomm studio runs the package from the browser, for people who do not
program. It gathers posts, reads them, measures them, prepares coding sheets
and exports everything, and it writes down each step as Python code. A study
made with the mouse can therefore be saved, shared and run again as a script.

```bash
pip install "scicomm[app]"
scicomm app
```

Or, with [uv](https://docs.astral.sh/uv/), in one line and without installing
anything permanently:

```bash
uvx --from "scicomm[app]" scicomm app
```

Without a terminal: download the installer for
[Windows](https://github.com/pablosancheznunez/scicomm-py/releases/latest/download/install-scicomm-windows.bat) or
[macOS](https://github.com/pablosancheznunez/scicomm-py/releases/latest/download/install-scicomm-mac.command) and double-click it. It installs what
is needed and opens the studio; run it again to open the studio another day.

The studio opens in the browser, in English (Spanish is in the sidebar). The conversation is its look: every page opens with a speech
bubble, posts appear as the messages they were, each platform keeps one
colour in every chart, and claims worth checking are underlined with a wavy
line.

## 1. Gather

* **Example to practise**: 360 invented posts about five real studies, on
  YouTube, Bluesky, Mastodon, TikTok and the news
  ([`example_posts()`](reference.md)). No account wrote them; use them to
  learn, not as data.
* **Mastodon**: a hashtag on any server, without an account.
* **Bluesky**: a search, one account, or a thread and all its replies (paste
  the bsky.app link). Searching asks for an *app password*, never the account
  password; *How to get a Bluesky app password* walks you through it. The password stays in the session and is not written into the
  code, which reads `BLUESKY_HANDLE` and `BLUESKY_APP_PASSWORD` instead.
* **YouTube**: the videos of a search, or the comments on videos (paste their
  links), with a free YouTube Data API key (not written into the code either;
  the script reads `YOUTUBE_API_KEY`). *How to get a free YouTube API key*
  gives the five steps in Google Cloud Console and the daily quota.
* **News**: Google News (about 100 recent headlines) or GDELT (world news of
  the last three months).
* **Exported file**: exports of TikTok's Research API, Meta's Content Library,
  X, Reddit or Media Cloud, or a table saved by scicomm.
* **My own spreadsheet**: any table of posts (Excel or CSV, any separator or
  encoding). Download the template or upload your own; the studio guesses
  which column is the text, date, account, link…, you check it, and dates are
  read in day-first or ISO form (`read_posts(path, columns=…)`).
* **Open a project** saved in step 5.

Tick *Add to the posts I have* to put several platforms together in one table.

## 2. Read

Posts per week, month or quarter and platform; the posts that travelled
furthest within their platform, as they were written; and filters by platform
and words, which can replace the data with the posts that pass.

## 3. Measure

### Answer a question

At the top of the page, three ready questions run every measure that answers
them in one click:

| Question | What it runs |
|---|---|
| Is the science exaggerated? | Claim strength (Sumner et al., 2014), engagement by claim strength, checkable claims, reproducibility mentions, health news criteria |
| Who speaks? | Direct quotes, voices per piece, gender balance of sources, institutions named |
| Reach and conversation | Posts per month and platform, engagement and its differences between platforms, links to research, text features, account profiles |

**Download the answer** gives one zip with a report (HTML), every table
(Excel), the Python code that repeats it and a draft of the methods section
with its references. In Python the engine is `scicomm.studio.recipes`.

### The tabs

| Tab | What it shows | Functions |
|---|---|---|
| Reach | Interactions per platform (one dot per post, median), accounts | `engagement()` |
| Language | Style per platform, strength of claims, whether stronger claims travel further, claims worth checking | `text_features()`, `claim_strength()`, `compare()`, `claims()` |
| Research | Posts that link to research, most linked studies (and all their DOIs, as `dois.txt` for metascience studio); on request, the studies in OpenAlex and Crossref, with retractions and corrections | `science_links()`, `cited_research()`, `diffusion()` |
| Voices | Who is quoted, women among sources, institutions named | `quotes()`, `speaker_gender()`, `gender_balance()`, `named_institutions()` |

## 4. Code

Choose a ready-made codebook (news frames, science frames, worth checking,
claims, communicator, purpose, tone, health news quality, institutional
communication, reproducibility, stance on a topic) or **build your own** in a
table (a name, a question and categories per variable; download it as CSV, or
upload one). Then draw a sample and code it:

* **Here, post by post**: write your name, read each post and answer the
  questions; the studio keeps your place. Several people can take turns, or
  code on their own computers and download their codes.
* **In a spreadsheet**: download the coding sheet with its codebook.

Upload the codes or filled sheets, one per person, to get Krippendorff's alpha
for each variable; with two people coding here, it appears at once.

Then a language model can code a sample with the same codebook: Claude (with an
Anthropic API key), a local model through Ollama (no key, nothing leaves the
computer) or any OpenAI-compatible server. The studio shows the expected
number of calls and tokens first. If people coded too, the model is compared
with them (`evaluate()`), so you know whether to trust it before coding the
whole corpus. The key is used in the session only and never written into the
code.

## 5. Export

* **Paper draft (Word)**: methods with their references, a sentence, an APA
  table and a figure for each result, limitations and the data availability
  statement; figures as PNG (300 dpi) and SVG. Under every result, *What it
  means and how to report it* explains the measure and its limitations.
* **Pseudonymise the accounts before sharing**: handles, names and account ids
  (and @mentions) become stable pseudonyms made with a secret key, and links
  to posts are removed (`pseudonymise()`). Platform terms usually ask you to
  share post identifiers rather than texts.

* **Excel** with the posts and every table computed, **CSV** of the posts.
* **HTML report**, the same as [`report()`](report.md).
* **Methods text**: a draft of the methods section of your paper, written from
  what you did, with the version, the date and the references
  (`scicomm.studio.methods.methods_text`).
* **Python code** of everything done, to run again or put in a paper's
  materials.
* **Project file** (zip with the posts and the code), to carry on another day.

## Online

The repository has what [Streamlit Community Cloud](https://streamlit.io/cloud)
needs to host the studio (`streamlit_app.py`, `requirements.txt` and
`.streamlit/config.toml`); it always installs the version released on PyPI.
A hosted studio suits teaching and the example; for posts you collected, run it
on your computer.

## Through an AI assistant

`scicomm mcp` (with `pip install "scicomm[mcp]"`) serves the same ready
questions to Claude and other assistants through the Model Context Protocol;
see [AI assistants](mcp.md).
