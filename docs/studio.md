# scicomm studio: the web interface

scicomm studio runs the package from the browser, for people who do not
program. It gathers posts, reads them, measures them, prepares coding sheets
and exports everything, and it writes down each step as Python code. A study
made with the mouse can therefore be saved, shared and run again as a script.

```bash
pip install "scicomm[app]"
scicomm app
```

The studio opens in the browser, in Spanish or English (choose in the
sidebar). The conversation is its look: every page opens with a speech
bubble, posts appear as the messages they were, each platform keeps one
colour in every chart, and claims worth checking are underlined with a wavy
line.

## 1. Gather

* **Example to practise**: 360 invented posts about five real studies, on
  YouTube, Bluesky, Mastodon, TikTok and the news
  ([`example_posts()`](reference.md)). No account wrote them; use them to
  learn, not as data.
* **Mastodon**: a hashtag on any server, without an account.
* **Bluesky**: a search; it asks for an *app password*, never the account
  password. The password stays in the session and is not written into the
  code, which reads `BLUESKY_HANDLE` and `BLUESKY_APP_PASSWORD` instead.
* **YouTube**: a search, with a free YouTube Data API key (not written into the
  code either; the script reads `YOUTUBE_API_KEY`).
* **News**: Google News (about 100 recent headlines) or GDELT (world news of
  the last three months).
* **Exported file**: exports of TikTok's Research API, Meta's Content Library,
  X, Reddit or Media Cloud, or a table saved by scicomm.
* **Open a project** saved in step 5.

Tick *Add to the posts I have* to put several platforms together in one table.

## 2. Read

Posts per week, month or quarter and platform; the posts that travelled
furthest within their platform, as they were written; and filters by platform
and words, which can replace the data with the posts that pass.

## 3. Measure

| Tab | What it shows | Functions |
|---|---|---|
| Reach | Interactions per platform (one dot per post, median), accounts | `engagement()` |
| Language | Style per platform, strength of claims, whether stronger claims travel further, claims worth checking | `text_features()`, `claim_strength()`, `compare()`, `claims()` |
| Research | Posts that link to research, most linked studies; on request, the studies in OpenAlex and Crossref, with retractions and corrections | `science_links()`, `cited_research()`, `diffusion()` |
| Voices | Who is quoted, women among sources, institutions named | `quotes()`, `speaker_gender()`, `gender_balance()`, `named_institutions()` |

## 4. Code

Choose a ready-made codebook (news frames, science frames, worth checking,
claims, communicator, purpose, tone, health news quality, institutional
communication, reproducibility, stance on a topic), draw a sample and
download the coding sheet with its codebook. Upload the filled sheets, one per
person, to get Krippendorff's alpha for each variable. Coding with a language
model needs an API key and is done from Python; the studio shows the code.

## 5. Export

* **Excel** with the posts and every table computed, **CSV** of the posts.
* **HTML report**, the same as [`report()`](report.md).
* **Python code** of everything done, to run again or put in a paper's
  materials.
* **Project file** (zip with the posts and the code), to carry on another day.
