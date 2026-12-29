"""scicomm studio: the package with a web interface, for people who do not program.

Start it with ``scicomm app`` (needs ``pip install "scicomm[app]"``). The
studio follows five steps, Gather, Read, Measure, Code and Export, and records
every step as Python code, so a study made with the mouse can be saved,
shared and run again as a script.
"""

from __future__ import annotations

import secrets
import tempfile
from collections.abc import Callable
from html import escape
from pathlib import Path
from typing import Any, NoReturn

import altair as alt
import pandas as pd
import streamlit as st

import scicomm as sc
from scicomm import codebooks
from scicomm.schema import pseudonymise_results
from scicomm.studio import charts
from scicomm.studio.exports import (
    coding_pack,
    flat,
    load_project,
    posts_html,
    save_project,
    script,
    to_excel,
)
from scicomm.studio.methods import methods_text
from scicomm.studio.recipes import RECIPES, results_pack, run_recipe
from scicomm.studio.theme import CSS, PLATFORM_COLOURS, altair_theme

st.set_page_config(page_title="scicomm studio", page_icon=":material/forum:", layout="wide")
st.markdown(CSS, unsafe_allow_html=True)
alt.theme.register("scicomm", enable=True)(altair_theme)  # type: ignore[arg-type]

STATE: dict[str, Any] = {"lang": "en", "posts": None, "code": [], "results": {}, "label": "", "cache": {}}
for key, value in STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value if not isinstance(value, list | dict) else type(value)()
S = st.session_state


def T(es: str, en: str) -> str:  # noqa: N802
    """Text in the language chosen in the sidebar."""
    return es if S.lang == "es" else en


def record(line: str) -> None:
    """Add a line to the Python code of the session (once)."""
    if line not in S.code:
        S.code.append(line)


def load(posts: pd.DataFrame, label: str, code: list[str], *, add: bool = False) -> None:
    """Make ``posts`` the data of the session, or add them to the posts already there."""
    if add and S.posts is not None:
        posts = sc.combine(S.posts, posts)
        code = [
            *S.code,
            *[c.replace("posts = ", "new = ", 1) for c in code],
            "posts = sc.combine(posts, new)",
        ]
        label = f"{S.label} + {label}"
    S.posts, S.label, S.results, S.cache = posts, label, {}, {}
    S.code = list(code)


def compute(name: str, code: str, fn: Callable[[], Any]) -> Any:
    """Run an analysis once per data and settings, keep its tables for export and record its code."""
    if code not in S.cache:
        S.cache[code] = fn()
    result = S.cache[code]
    if isinstance(result, pd.DataFrame | pd.Series):
        S.results[name] = result
    record(code)
    about(code, result)
    return result


def about(code: str, result: Any = None) -> None:
    """Explain a result: what it measures, a sentence to report it, its limits and what to watch in these data."""
    from scicomm._core.paper import warnings as data_warnings
    from scicomm.studio.explain import EXPLAIN, MEASURE, function_of, summarise

    fn = function_of(code)
    e = EXPLAIN.get(fn or "")
    notes: list[str] = []
    if isinstance(result, pd.DataFrame | pd.Series) and len(result):
        try:
            notes = data_warnings(summarise(fn, result), S.lang, measure=MEASURE.get(fn or ""))
        except Exception:  # a warning must never break the page
            notes = []
    if e is None and not notes:
        return
    with st.popover(
        T("Qué significa y cómo contarlo", "What it means and how to report it"), icon=":material/help:"
    ):
        if e is not None:
            st.markdown(f"**{e.get('title', S.lang)}.** {e.get('what', S.lang)}")
            st.markdown(f"**{T('En el artículo', 'In the paper')}:** {e.get('report', S.lang)}")
            st.markdown(f"**{T('Limitaciones', 'Limitations')}:** {e.get('limits', S.lang)}")
        for note in notes:
            st.warning(note, icon=":material/warning:")


def table(df: pd.DataFrame | pd.Series, height: int | None = None) -> None:
    """Show a table with lists as text and decimals rounded."""
    df = flat(df)
    floats = df.select_dtypes("float").columns
    df[floats] = df[floats].round(3)
    if height and len(df) > 8:
        st.dataframe(df, hide_index=True, height=height)
    else:
        st.dataframe(df, hide_index=True)


def pick_columns(frame: pd.DataFrame, roles: list[Any]) -> dict[str, str | None] | None:
    """Ask which column of someone's spreadsheet is which; return the choice, or None while a required one is missing."""
    from scicomm._core.columns import apply_columns, guess_columns

    guesses = guess_columns(frame, roles)
    st.markdown(T("**¿Qué columna es cada cosa?** Lo he adivinado por los nombres y los valores; corrígelo si hace falta.",
                  "**Which column is which?** Guessed from the names and values; correct it if needed."))  # fmt: skip
    none = T("(ninguna)", "(none)")
    options = [none, *map(str, frame.columns)]
    mapping: dict[str, str | None] = {}
    cells = st.columns(3)
    for k, role in enumerate(roles):
        guess = guesses.get(role.name)
        label = T(*role.description).split(". ")[0].rstrip(".") + (" *" if role.required else "")
        choice = cells[k % 3].selectbox(label, options, index=options.index(guess) if guess in options else 0,
                                        key=f"column:{role.name}", help=T(*role.description))  # fmt: skip
        mapping[role.name] = None if choice == none else choice
    chosen = [r.name for r in roles if mapping[r.name]]
    if chosen:
        st.caption(T("Así se leerán las primeras filas:", "This is how the first rows will be read:"))
        st.dataframe(apply_columns(frame.head(5), mapping)[chosen], hide_index=True)
    missing = [
        T(*r.description).split(". ")[0].rstrip(".") for r in roles if r.required and not mapping[r.name]
    ]
    if missing:
        st.warning(T("Falta indicar: ", "Still needed: ") + ", ".join(missing))
        return None
    return mapping


def fail(where: str, error: Exception, *, source: bool = False) -> NoReturn:
    """Say what went wrong and stop this page; with ``source``, that a site did not answer."""
    if source:
        source_failed(where, error)
    else:
        st.error(f"{where}: {error}")
    st.stop()
    raise AssertionError  # st.stop() does not return


def reference_section() -> None:
    """Show which reference tables are in use and let the person update them, without a new release."""
    with st.expander(T("Datos de referencia", "Reference data")):
        info = sc.catalog_info()
        dates = info.loc[info["source"] == "updated", "retrieved"].dropna()
        newest = str(dates.max())[:10]
        st.caption(
            T(
                "Las tablas que usa scicomm: los canales de noticias, las instituciones y los modelos de lenguaje.",
                "The tables scicomm uses: news feeds, institutions and language models.",
            )
            + " "
            + (
                T(f"Actualizadas el {newest}.", f"Updated on {newest}.")
                if len(dates)
                else T(
                    "Son las que vinieron con el programa.", "They are the ones that came with the program."
                )
            )
        )
        if st.button(T("Actualizar", "Update"), key="reference_update"):
            with st.spinner(T("Descargando las tablas…", "Downloading the tables…")):
                S.reference = sc.update_catalogs()["status"].tolist()
            if "updated" in S.reference:
                S.cache = {}
            st.rerun()
        if len(dates) and st.button(
            T("Volver a las originales", "Go back to the originals"), key="reference_reset"
        ):
            sc.reset_catalogs()
            S.cache, S.reference = {}, None
            st.rerun()
        status = S.get("reference")
        if not status:
            return
        if any("differ" in s for s in status):
            st.warning(
                T(
                    "Las tablas nuevas necesitan una versión más reciente de scicomm: abre otra vez el instalador.",
                    "The new tables need a newer version of scicomm: run the installer again.",
                )
            )
        elif any(s.startswith("not updated") for s in status):
            st.warning(
                T(
                    "No se han podido descargar todas las tablas. Las que tenías siguen en uso; prueba más tarde.",
                    "Not every table could be downloaded. The ones you had are still in use; try again later.",
                )
            )
        elif "updated" in status:
            st.success(T("Tablas actualizadas.", "Tables updated."))
        else:
            st.success(T("Ya tenías las últimas.", "You already had the latest."))


def reference_note() -> str:
    """Return the paragraph of the methods that says which updated tables were used (empty if none)."""
    info = sc.catalog_info()
    info = info[info["source"] == "updated"]
    if info.empty:
        return ""
    rows = info[["catalog", "retrieved", "sha256"]].astype(str).to_numpy().tolist()
    names = "; ".join(f"{name} ({day[:10]}, SHA-256 {digest[:12]})" for name, day, digest in rows)
    title = T("Datos de referencia", "Reference data")
    text = T("Tablas de referencia de scicomm actualizadas: ", "Updated reference tables of scicomm: ")
    return f"\n\n## {title}\n\n{text}{names}.\n"


def source_failed(where: str, error: Exception) -> None:
    """Say that a source did not answer and that the rest still works."""
    st.error(f"{where}: {error}")
    st.info(T(
        "Lo que ya tenías sigue aquí. Puede ser un fallo pasajero de esta fuente: prueba dentro de un rato o usa otra.",
        "What you already had is still here. This source may be down for a while: try again later or use another one.",
    ))  # fmt: skip


# -- sidebar ---------------------------------------------------------------------------------------

with st.sidebar:
    st.title("scicomm studio")
    S.lang = {"Español": "es", "English": "en"}[
        st.selectbox("Language · Idioma", ["English", "Español"], index=0 if S.lang == "en" else 1)
        or "English"
    ]
    steps = [
        T("1. Reunir", "1. Gather"),
        T("2. Leer", "2. Read"),
        T("3. Medir", "3. Measure"),
        T("4. Codificar", "4. Code"),
        T("5. Exportar", "5. Export"),
    ]
    step = steps.index(st.radio(T("Paso", "Step"), steps, label_visibility="collapsed") or steps[0])
    if S.posts is not None:
        st.success(T(f"{len(S.posts):,} publicaciones", f"{len(S.posts):,} posts"))
        st.caption(S.label)
    else:
        st.info(T("Empieza reuniendo publicaciones.", "Start by gathering posts."))
    st.divider()
    reference_section()
    st.caption(
        T(
            "scicomm estudia cómo se comunica la ciencia en redes sociales y medios. Cada paso queda "
            "escrito como código Python.",
            "scicomm studies how science is communicated on social media and in the news. Every step "
            "is written down as Python code.",
        )
    )


# -- 1. gather -------------------------------------------------------------------------------------


def own_spreadsheet(add: bool) -> None:
    """Read someone's own table of posts, with the columns they name."""
    from scicomm._core.columns import read_spreadsheet, template
    from scicomm.studio.roles import ROLES

    st.caption(
        T(
            "Una tabla tuya en Excel, CSV, JSON o Parquet, una fila por publicación: por ejemplo, la que exporta otra "
            "herramienta o la que has copiado a mano.",
            "A table of yours in Excel, CSV, JSON or Parquet, one row per post: for example, one exported by another "
            "tool or one you copied by hand.",
        )
    )
    st.download_button(
        T("Plantilla vacía (Excel)", "Empty template (Excel)"),
        template(ROLES, S.lang),
        "scicomm_template.xlsx",
    )
    upload = st.file_uploader(
        T("Tu hoja de cálculo", "Your spreadsheet"),
        type=["xlsx", "xls", "csv", "tsv", "txt", "json", "jsonl", "parquet"],
    )
    if upload is None:
        return
    try:
        frame = read_spreadsheet(upload.getvalue(), upload.name)
    except Exception as e:
        fail(T("Lectura", "Reading"), e)
    mapping = pick_columns(frame, ROLES)
    if mapping is None:
        return
    platforms = [
        "other",
        "x",
        "bluesky",
        "mastodon",
        "youtube",
        "tiktok",
        "instagram",
        "facebook",
        "reddit",
        "news",
        "web",
    ]
    platform = st.selectbox(
        T("Plataforma", "Platform"),
        platforms,
        help=T("De dónde son las publicaciones.", "Where the posts come from."),
    )
    if not st.button(T("Leer", "Read"), type="primary"):
        return
    columns = {column: role for role, column in mapping.items() if column}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / upload.name
        path.write_bytes(upload.getvalue())
        try:
            posts = sc.read_posts(path, columns=columns, platform=platform)
        except Exception as e:
            fail(T("Lectura", "Reading"), e)
    code = [f"posts = sc.read_posts({upload.name!r}, columns={columns!r}, platform={platform!r})"]
    load(posts, upload.name, code, add=add)
    st.rerun()


KEY_STEPS = {
    "bluesky": (
        (
            "Cómo conseguir una contraseña de aplicación de Bluesky (2 minutos)",
            "How to get a Bluesky app password (2 minutes)",
        ),
        (
            "1. Entra en https://bsky.app con tu cuenta (crea una si no la tienes: es gratis).\n"
            "2. Abre **Ajustes → Privacidad y seguridad → Contraseñas de aplicación**.\n"
            "3. Pulsa **Añadir contraseña de aplicación**, llámala *scicomm* y cópiala (tiene la forma "
            "`xxxx-xxxx-xxxx-xxxx`).\n"
            "4. Pégala abajo junto a tu usuario (por ejemplo `nombre.bsky.social`).\n\n"
            "Nunca uses la contraseña de tu cuenta. La contraseña de aplicación solo vive en esta sesión, no se "
            "escribe en el código y puedes borrarla en el mismo sitio cuando acabes. Para el código descargado, "
            "guárdala en las variables de entorno `BLUESKY_HANDLE` y `BLUESKY_APP_PASSWORD`.",
            "1. Sign in at https://bsky.app (create an account if you have none: it is free).\n"
            "2. Open **Settings → Privacy and security → App passwords**.\n"
            "3. Click **Add App Password**, name it *scicomm* and copy it (it looks like "
            "`xxxx-xxxx-xxxx-xxxx`).\n"
            "4. Paste it below with your handle (for example `name.bsky.social`).\n\n"
            "Never use your account password. The app password only lives in this session, is not written into "
            "the code, and you can delete it in the same place when you are done. For the downloaded code, keep it "
            "in the environment variables `BLUESKY_HANDLE` and `BLUESKY_APP_PASSWORD`.",
        ),
    ),
    "youtube": (
        (
            "Cómo conseguir una clave gratuita de la API de YouTube (5 minutos)",
            "How to get a free YouTube API key (5 minutes)",
        ),
        (
            "1. Entra en https://console.cloud.google.com con una cuenta de Google.\n"
            "2. Arriba, en el selector de proyectos, pulsa **Proyecto nuevo**, llámalo *scicomm* y créalo.\n"
            "3. En **APIs y servicios → Biblioteca**, busca **YouTube Data API v3** y pulsa **Habilitar**.\n"
            "4. En **APIs y servicios → Credenciales**, pulsa **Crear credenciales → Clave de API** y cópiala.\n"
            "5. (Recomendado) Edita la clave y restríngela a *YouTube Data API v3*.\n\n"
            "No hace falta tarjeta. La cuota gratuita es de 10.000 unidades al día: una búsqueda cuesta 100 y "
            "cada página de 100 comentarios, 1. La clave no se escribe en el código: para el código descargado, "
            "guárdala en la variable de entorno `YOUTUBE_API_KEY`.",
            "1. Go to https://console.cloud.google.com with a Google account.\n"
            "2. In the project picker at the top, click **New project**, name it *scicomm* and create it.\n"
            "3. In **APIs & Services → Library**, find **YouTube Data API v3** and click **Enable**.\n"
            "4. In **APIs & Services → Credentials**, click **Create credentials → API key** and copy it.\n"
            "5. (Recommended) Edit the key and restrict it to *YouTube Data API v3*.\n\n"
            "No card is needed. The free quota is 10,000 units a day: a search costs 100 and each page of 100 "
            "comments, 1. The key is not written into the code: for the downloaded code, keep it in the "
            "environment variable `YOUTUBE_API_KEY`.",
        ),
    ),
}


def key_help(platform: str) -> None:
    """Step-by-step instructions to get the key or password a platform asks for."""
    title, steps = KEY_STEPS[platform]
    with st.expander(T(*title)):
        st.markdown(T(*steps))


def page_gather() -> None:
    """Load posts from the example, a platform, the news, a file or a project."""
    st.header(T("Reunir publicaciones", "Gather posts"))
    st.write(
        T(
            "Elige de dónde vienen las publicaciones. Puedes juntar varias plataformas: marca "
            "«Añadir a las que ya tengo».",
            "Choose where the posts come from. You can put several platforms together: tick "
            "“Add to the posts I have”.",
        )
    )
    options = [
        T("Ejemplo para practicar", "Example to practise"),
        "Mastodon",
        "Bluesky",
        "YouTube",
        T("Noticias", "News"),
        T("Archivo exportado", "Exported file"),
        T("Abrir un proyecto", "Open a project"),
    ]
    source = options.index(st.radio(T("Origen", "Source"), options, horizontal=True) or options[0])
    add = False
    if S.posts is not None and source not in (0, 6):
        add = st.checkbox(T("Añadir a las que ya tengo", "Add to the posts I have"))

    if source == 0:
        st.write(
            T(
                "360 publicaciones **inventadas** sobre cinco estudios reales (AlphaFold, la vacuna de "
                "Pfizer, la replicación en psicología, los bulos en Twitter y el artículo retractado de "
                "Wakefield), en YouTube, Bluesky, Mastodon, TikTok y prensa. Sirven para aprender, no "
                "como datos.",
                "360 **invented** posts about five real studies (AlphaFold, the Pfizer vaccine, "
                "replication in psychology, false news on Twitter and the retracted Wakefield paper), "
                "on YouTube, Bluesky, Mastodon, TikTok and the news. Use them to learn, not as data.",
            )
        )
        if st.button(T("Cargar el ejemplo", "Load the example"), type="primary"):
            load(
                sc.example_posts(), T("Ejemplo inventado", "Invented example"), ["posts = sc.example_posts()"]
            )
            st.rerun()

    elif source == 1:
        with st.form("mastodon"):
            tag = st.text_input(T("Etiqueta", "Hashtag"), placeholder="vacunas")
            c1, c2 = st.columns(2)
            instance = c1.text_input(T("Servidor", "Server"), "mastodon.social")
            limit = c2.number_input(T("Máximo", "Maximum"), 20, 5000, 400, step=100)
            go = st.form_submit_button(T("Reunir", "Gather"), type="primary")
        if go:
            if not tag.strip():
                st.error(T("Escribe una etiqueta.", "Give a hashtag."))
                return
            call = f"sc.mastodon_hashtag({tag.strip()!r}, instance={instance!r}, max_results={int(limit)})"
            with st.spinner("Mastodon…"):
                try:
                    posts = sc.mastodon_hashtag(tag.strip(), instance=instance, max_results=int(limit))
                except Exception as e:
                    fail("Mastodon", e, source=True)
            load(posts, f"Mastodon #{tag.strip().lstrip('#')}", [f"posts = {call}"], add=add)
            st.rerun()

    elif source == 2:
        key_help("bluesky")
        modes = {
            T("Búsqueda", "Search"): "search",
            T("Una cuenta", "One account"): "author",
            T("Un hilo y sus respuestas", "A thread and its replies"): "thread",
        }
        mode = modes[
            st.radio(T("Qué reunir", "What to gather"), list(modes), horizontal=True) or next(iter(modes))
        ]
        with st.form("bluesky"):
            hint = {"search": "vaccine OR vacuna", "author": "name.bsky.social",
                    "thread": "https://bsky.app/profile/…/post/…"}[mode]  # fmt: skip
            label = {"search": T("Búsqueda", "Search"), "author": T("Cuenta", "Account"),
                     "thread": T("Enlace de la publicación", "Link to the post")}[mode]  # fmt: skip
            query = st.text_input(label, placeholder=hint)
            c1, c2, c3 = st.columns(3)
            handle = c1.text_input(T("Usuario", "Handle"), placeholder="name.bsky.social")
            password = c2.text_input(T("Contraseña de aplicación", "App password"), type="password")
            limit = c3.number_input(T("Máximo", "Maximum"), 25, 10000, 500, step=100)
            go = st.form_submit_button(T("Reunir", "Gather"), type="primary")
        if go:
            q = query.strip()
            if not q:
                st.error(
                    T("Escribe una búsqueda, una cuenta o un enlace.", "Give a search, an account or a link.")
                )
                return
            if mode == "search":
                call = f"sc.bluesky_search({q!r}, max_results={int(limit)})"
            elif mode == "author":
                call = f"sc.bluesky_author({q.lstrip('@')!r}, max_results={int(limit)})"
            else:
                call = f"sc.bluesky_thread({q!r})"
            with st.spinner("Bluesky…"):
                try:
                    if handle or password or mode == "search":
                        sc.bluesky_login(handle or None, password or None)
                    if mode == "search":
                        posts = sc.bluesky_search(q, max_results=int(limit))
                    elif mode == "author":
                        posts = sc.bluesky_author(q.lstrip("@"), max_results=int(limit))
                    else:
                        posts = sc.bluesky_thread(q)
                except Exception as e:
                    fail("Bluesky", e, source=True)
            code = [f"posts = {call}"]
            if handle or password or mode == "search":
                code.insert(0, "sc.bluesky_login()  # reads BLUESKY_HANDLE and BLUESKY_APP_PASSWORD")
            load(posts, f"Bluesky: {q}", code, add=add)
            st.rerun()

    elif source == 3:
        key_help("youtube")
        comments = st.radio(
            T("Qué reunir", "What to gather"),
            [
                T("Vídeos de una búsqueda", "Videos from a search"),
                T("Comentarios de vídeos", "Comments on videos"),
            ],
            horizontal=True,
        ) == T("Comentarios de vídeos", "Comments on videos")
        if comments:
            with st.form("youtube_comments"):
                links = st.text_area(
                    T(
                        "Enlaces o identificadores de vídeos, uno por línea",
                        "Video links or ids, one per line",
                    ),
                    placeholder="https://www.youtube.com/watch?v=…",
                )
                c1, c2 = st.columns(2)
                key = c1.text_input(T("Clave de la API de YouTube", "YouTube API key"), type="password")
                per = c2.number_input(T("Máximo por vídeo", "Maximum per video"), 20, 5000, 500, step=100)
                go = st.form_submit_button(T("Reunir", "Gather"), type="primary")
            if go:
                ids = [sc.youtube_id(v) for v in links.splitlines() if v.strip()]
                if not ids:
                    st.error(T("Pega al menos un enlace.", "Paste at least one link."))
                    return
                with st.spinner("YouTube…"):
                    try:
                        posts = sc.youtube_comments(ids, max_per_video=int(per), api_key=key or None)
                    except Exception as e:
                        fail("YouTube", e, source=True)
                code = [f"posts = sc.youtube_comments({ids!r}, max_per_video={int(per)})  # YOUTUBE_API_KEY"]
                load(
                    posts,
                    T(f"Comentarios de {len(ids)} vídeos", f"Comments on {len(ids)} videos"),
                    code,
                    add=add,
                )
                st.rerun()
            return
        with st.form("youtube"):
            query = st.text_input(T("Búsqueda", "Search"), placeholder="vacunas ARNm")
            c1, c2 = st.columns(2)
            key = c1.text_input(
                T("Clave de la API de YouTube", "YouTube API key"),
                type="password",
                help=T(
                    "Gratis en Google Cloud Console. No se escribe en el código.",
                    "Free from Google Cloud Console. It is not written into the code.",
                ),
            )
            limit = c2.number_input(T("Máximo de vídeos", "Maximum videos"), 10, 2000, 200, step=50)
            go = st.form_submit_button(T("Reunir", "Gather"), type="primary")
        if go:
            if not query.strip():
                st.error(T("Escribe una búsqueda.", "Give a search."))
                return
            with st.spinner("YouTube…"):
                try:
                    posts = sc.youtube_search(query.strip(), max_results=int(limit), api_key=key or None)
                except Exception as e:
                    fail("YouTube", e, source=True)
            code = [
                f"posts = sc.youtube_search({query.strip()!r}, max_results={int(limit)})  # YOUTUBE_API_KEY"
            ]
            load(posts, f"YouTube: {query.strip()}", code, add=add)
            st.rerun()

    elif source == 4:
        with st.form("news"):
            query = st.text_input(T("Búsqueda", "Search"), placeholder="vacuna")
            engine = st.radio(
                T("Buscador", "Search engine"),
                [
                    T(
                        "Google Noticias (unos 100 titulares recientes)",
                        "Google News (about 100 recent headlines)",
                    ),
                    T("GDELT (prensa mundial, últimos tres meses)", "GDELT (world news, last three months)"),
                ],
            )
            c1, c2 = st.columns(2)
            lang = c1.text_input(T("Idioma", "Language"), "en", max_chars=2)
            country = c2.text_input(T("País", "Country"), "US", max_chars=2)
            go = st.form_submit_button(T("Reunir", "Gather"), type="primary")
        if go:
            if not query.strip():
                st.error(T("Escribe una búsqueda.", "Give a search."))
                return
            q = query.strip()
            if str(engine).startswith("Google"):
                call = f"sc.google_news({q!r}, lang={lang!r}, country={country.upper()!r})"

                def run() -> pd.DataFrame:
                    return sc.google_news(q, lang=lang, country=country.upper())

            else:
                call = f"sc.gdelt_news({q!r}, timespan='3m')"

                def run() -> pd.DataFrame:
                    return sc.gdelt_news(q, timespan="3m")

            with st.spinner(T("Buscando noticias…", "Searching the news…")):
                try:
                    posts = run()
                except Exception as e:
                    fail(T("Noticias", "News"), e, source=True)
            load(posts, T("Noticias: ", "News: ") + q, [f"posts = {call}"], add=add)
            st.rerun()

    elif source == 5:
        kinds = [
            T("Exportación de una plataforma", "Export from a platform"),
            T("Mi propia hoja de cálculo", "My own spreadsheet"),
        ]
        if (
            kinds.index(st.radio(T("Tipo de archivo", "Kind of file"), kinds, horizontal=True) or kinds[0])
            == 1
        ):
            own_spreadsheet(add)
            return
        presets = ["scicomm", *sorted(sc.PRESETS)]
        preset = st.selectbox(
            T("Formato", "Format"),
            presets,
            help=T(
                "tiktok: Research API; meta_*: Content Library; x: API v2; reddit; mediacloud. "
                "«scicomm» es una tabla guardada por scicomm.",
                "tiktok: Research API; meta_*: Content Library; x: API v2; reddit; mediacloud. "
                "“scicomm” is a table saved by scicomm.",
            ),
        )
        files = st.file_uploader(
            T("Archivos (CSV, JSON, Excel, Parquet)", "Files (CSV, JSON, Excel, Parquet)"),
            accept_multiple_files=True,
        )
        if files and st.button(T("Leer los archivos", "Read the files"), type="primary"):
            with tempfile.TemporaryDirectory() as tmp:
                paths = []
                for f in files:
                    p = Path(tmp) / f.name
                    p.write_bytes(f.getvalue())
                    paths.append(p)
                try:
                    posts = sc.read_posts(paths, preset=None if preset == "scicomm" else preset)
                except Exception as e:
                    fail(T("Lectura", "Reading"), e)
            names = [f.name for f in files]
            arg = "" if preset == "scicomm" else f", preset={preset!r}"
            load(posts, ", ".join(names), [f"posts = sc.read_posts({names!r}{arg})"], add=add)
            st.rerun()

    else:
        project = st.file_uploader(T("Proyecto (.zip)", "Project (.zip)"), type="zip")
        if project is not None and st.button(T("Abrir", "Open"), type="primary"):
            try:
                posts, code, meta = load_project(project.getvalue())
            except Exception as e:
                fail(T("Proyecto", "Project"), e)
            load(posts, project.name, code)
            S.lang = meta.get("settings", {}).get("lang", S.lang)
            st.rerun()


# -- 2. read ---------------------------------------------------------------------------------------


def engagement_of(posts: pd.DataFrame) -> pd.DataFrame:
    """Engagement of every post, merged with the post table."""
    eng = compute("engagement", "eng = sc.engagement(posts)", lambda: sc.engagement(posts))
    return posts.merge(eng.drop(columns=["platform"]), on="unit_id", how="left")


def page_read() -> None:
    """Show what was said, where and when, and let the user narrow it down."""
    posts = S.posts
    st.header(T("Leer la conversación", "Read the conversation"))
    when = pd.to_datetime(posts["created_at"], errors="coerce", utc=True)
    c = st.columns(4)
    c[0].metric(T("Publicaciones", "Posts"), f"{len(posts):,}")
    c[1].metric(T("Plataformas", "Platforms"), posts["platform"].nunique())
    c[2].metric(T("Cuentas", "Accounts"), posts["author_handle"].nunique())
    if when.notna().any():
        months = (when.max().year - when.min().year) * 12 + when.max().month - when.min().month + 1
        c[3].metric(T("Meses", "Months"), months, help=f"{when.min():%Y-%m-%d} / {when.max():%Y-%m-%d}")

    periods = {T("semana", "week"): "W", T("mes", "month"): "MS", T("trimestre", "quarter"): "QS"}
    period = st.segmented_control(T("Agrupar por", "Group by"), list(periods), default=T("mes", "month"))
    freq = periods.get(period or "", "MS")
    per = compute(
        "over_time",
        f"per_period = sc.over_time(posts, freq={freq!r}, by='platform')",
        lambda: sc.over_time(posts, freq=freq, by="platform"),
    )
    if len(per):
        st.altair_chart(
            charts.over_time(per, y_title=T("publicaciones", "posts"), freq=freq), width="stretch"
        )

    st.subheader(T("Lo que más se compartió", "What travelled furthest"))
    st.caption(
        T(
            "Las publicaciones con más interacciones dentro de su plataforma (percentil), con su texto.",
            "The posts with most interactions within their platform (percentile), with their text.",
        )
    )
    merged = engagement_of(posts).sort_values(["percentile", "interactions"], ascending=False)
    labels = {
        "views": T("vistas", "views"),
        "likes": T("me gusta", "likes"),
        "shares": T("compartidos", "shares"),
        "replies": T("respuestas", "replies"),
    }
    st.markdown(posts_html(merged, PLATFORM_COLOURS, limit=6, labels=labels), unsafe_allow_html=True)

    st.subheader(T("Filtrar", "Filter"))
    f1, f2 = st.columns(2)
    platforms = sorted(posts["platform"].dropna().unique())
    chosen = f1.multiselect(T("Plataformas", "Platforms"), platforms, default=platforms)
    words = f2.text_input(T("Palabras en el texto", "Words in the text"))
    view = posts[posts["platform"].isin(chosen)]
    if words.strip():
        text = view["text"].fillna("") + " " + view["title"].fillna("")
        view = view[text.str.contains(words.strip(), case=False, regex=False)]
    st.caption(T(f"{len(view):,} de {len(posts):,} publicaciones", f"{len(view):,} of {len(posts):,} posts"))
    cols = ["platform", "author_handle", "created_at", "title", "text", "likes", "shares", "views", "url"]
    table(view[[c for c in cols if c in view]], height=320)
    if len(view) < len(posts) and st.button(T("Quedarme solo con estas", "Keep only these")):
        code = [f"posts = posts[posts['platform'].isin({chosen!r})]"]
        if words.strip():
            code.append(
                "posts = posts[(posts['text'].fillna('') + ' ' + posts['title'].fillna(''))"
                f".str.contains({words.strip()!r}, case=False, regex=False)]"
            )
        load(view.reset_index(drop=True), S.label + T(" (filtrado)", " (filtered)"), [*S.code, *code])
        st.rerun()


# -- 3. measure ------------------------------------------------------------------------------------


def tab_reach(posts: pd.DataFrame) -> None:
    """Engagement per platform and the accounts that reach furthest."""
    merged = engagement_of(posts)
    st.subheader(T("Interacciones por plataforma", "Interactions per platform"))
    st.caption(
        T(
            "Cada punto es una publicación; la raya, la mediana. Las plataformas cuentan distinto: "
            "compara percentiles, no cifras brutas, entre plataformas.",
            "Each dot is a post; the bar is the median. Platforms count differently: compare "
            "percentiles, not raw numbers, across platforms.",
        )
    )
    st.altair_chart(
        charts.engagement(merged, y_title=T("interacciones (escala log)", "interactions (log scale)")),
        width="stretch",
    )
    st.subheader(T("Cuentas", "Accounts"))
    accounts = compute(
        "accounts",
        "accounts = posts.merge(eng.drop(columns='platform'), on='unit_id').groupby(['platform', 'author_handle'])"
        ".agg(posts=('unit_id', 'size'), median_percentile=('percentile', 'median'))"
        ".reset_index().sort_values('posts', ascending=False)",
        lambda: (
            merged.groupby(["platform", "author_handle"])
            .agg(posts=("unit_id", "size"), median_percentile=("percentile", "median"))
            .reset_index()
            .sort_values("posts", ascending=False)
        ),
    )
    table(accounts, height=300)


def tab_language(posts: pd.DataFrame) -> None:
    """Style, certainty and the strength of claims, and the claims worth checking."""
    feats = compute("text_features", "features = sc.text_features(posts)", lambda: sc.text_features(posts))
    by_platform = posts[["unit_id", "platform"]].merge(feats, on="unit_id")
    cols = ["readability", "certainty", "hedges", "boosters", "questions", "exclamations", "numbers", "emoji"]
    summary = (
        by_platform.groupby("platform")[[c for c in cols if c in by_platform]].mean().round(2).reset_index()
    )
    S.results["style_by_platform"] = summary
    st.subheader(T("Estilo por plataforma", "Style per platform"))
    st.caption(
        T(
            "Medias por publicación. «certainty» resta las cautelas (hedges) a las rotundidades (boosters).",
            "Means per post. “certainty” is boosters minus hedges.",
        )
    )
    table(summary)

    st.subheader(T("Fuerza de las afirmaciones", "Strength of claims"))
    strength = compute(
        "claim_strength", "strength = sc.claim_strength(posts)", lambda: sc.claim_strength(posts)
    )
    levels = posts[["unit_id", "platform"]].merge(strength[["unit_id", "claim_level"]], on="unit_id")
    st.altair_chart(charts.shares(levels, "claim_level", x_title=T("proporción", "share")), width="stretch")
    eng = engagement_of(posts)[["unit_id", "percentile"]]
    versus = compute(
        "engagement_by_claim",
        "by_claim = sc.compare(strength.merge(eng, on='unit_id'), 'percentile', 'claim_level')",
        lambda: sc.compare(strength.merge(eng, on="unit_id"), "percentile", "claim_level"),
    )
    st.caption(
        T(
            "¿Llegan más lejos las afirmaciones más rotundas? Percentil de interacciones por nivel, con la "
            "delta de Cliff frente al grupo mayor.",
            "Do stronger claims travel further? Engagement percentile per level, with Cliff's delta "
            "against the largest group.",
        )
    )
    table(versus)

    st.subheader(T("Afirmaciones que conviene comprobar", "Claims worth checking"))
    found = compute("claims", "claims = sc.claims(posts)", lambda: sc.claims(posts))
    if found.empty:
        st.write(T("No hay frases con forma de afirmación.", "No sentences look like claims."))
        return
    found = found.assign(
        _plain=found["sentence"].str.replace(r"#\w+|https?://\S+", "", regex=True).str.strip(" .").str.lower()
    )
    top = found.sort_values("score", ascending=False).drop_duplicates("_plain").head(12)
    items = "".join(
        f'<li><span class="sc-check">{escape(str(r.sentence))}</span> '
        f'<small style="color:#6B6280">{escape(str(r.cues))}</small></li>'
        for r in top.itertuples()
    )
    st.markdown(f"<ul>{items}</ul>", unsafe_allow_html=True)


def tab_research(posts: pd.DataFrame) -> None:
    """The research posts point to: links found offline, then the studies in OpenAlex and Crossref."""
    links = compute("science_links", "links = sc.science_links(posts)", lambda: sc.science_links(posts))
    d = posts[["unit_id", "platform"]].merge(links[["unit_id", "cites_research", "dois"]], on="unit_id")
    share = (d.groupby("platform")["cites_research"].mean() * 100).round(1).rename("pct").reset_index()
    st.subheader(T("Publicaciones que enlazan investigación", "Posts that link to research"))
    st.altair_chart(charts.bars(share, "pct", "platform", x_title="%"), width="stretch")
    dois = d.explode("dois").dropna(subset=["dois"])
    if len(dois):
        top = dois.groupby("dois").size().rename("posts").sort_values(ascending=False).head(15).reset_index()
        S.results["top_dois"] = top
        st.subheader(T("Estudios más enlazados", "Most linked studies"))
        st.altair_chart(
            charts.bars(top, "posts", "dois", x_title=T("publicaciones", "posts")), width="stretch"
        )
        every = dois.groupby("dois").size().sort_values(ascending=False).index
        st.download_button(
            T(f"Los {len(every)} DOI, para metascience", f"The {len(every)} DOIs, for metascience"),
            "\n".join(every) + "\n",
            "dois.txt",
            "text/plain",
            help=T(
                "Ábrelos en metascience studio (Importar > Lista de DOI) para estudiar esa investigación: "
                "impacto, acceso abierto, colaboración, integridad.",
                "Open them in metascience studio (Import > List of DOIs) to study that research: impact, "
                "open access, collaboration, integrity.",
            ),
        )

    st.subheader(T("Los estudios, en OpenAlex y Crossref", "The studies, in OpenAlex and Crossref"))
    st.caption(
        T(
            "Busca cada estudio citado: revista, año, citas, acceso abierto y si se ha retractado o "
            "corregido. Necesita conexión.",
            "Looks up each cited study: journal, year, citations, open access, and whether it was "
            "retracted or corrected. Needs a connection.",
        )
    )
    key = "cited = sc.cited_research(posts)"
    if key in S.cache or st.button(T("Buscar los estudios", "Look up the studies")):
        with st.spinner("OpenAlex, Crossref…"):
            try:
                cited = compute("cited_research", key, lambda: sc.cited_research(posts))
                life = compute("diffusion", "life = sc.diffusion(cited)", lambda: sc.diffusion(cited))
            except Exception as e:
                st.error(f"OpenAlex: {e}")
                return
        table(life, height=320)


def tab_voices(posts: pd.DataFrame) -> None:
    """Who is quoted, which kinds of voices are heard, women among sources, institutions named."""
    found = compute("quotes", "found = sc.quotes(posts)", lambda: sc.quotes(posts))
    if found.empty:
        st.write(
            T(
                "No hay citas directas. Suelen estar en noticias y notas de prensa, no en publicaciones cortas.",
                "There are no direct quotations. They are usually in news and press releases, not short posts.",
            )
        )
        return
    kinds = found.groupby("voice").size().rename("quotes").reset_index()
    st.subheader(T("Quién habla", "Who speaks"))
    st.altair_chart(charts.bars(kinds, "quotes", "voice", x_title=T("citas", "quotations")), width="stretch")
    gender = compute(
        "gender_balance",
        "gender = sc.gender_balance(sc.speaker_gender(found))",
        lambda: sc.gender_balance(sc.speaker_gender(found)),
    )
    st.caption(
        T(
            "Mujeres entre las fuentes citadas, por el nombre o el tratamiento; muchas fuentes quedan sin "
            "género conocido.",
            "Women among the sources quoted, from names and forms of address; many sources stay unknown.",
        )
    )
    table(gender)
    table(found[["unit_id", "speaker", "role", "voice", "quote"]], height=260)
    inst = compute(
        "institutions", "institutions = sc.named_institutions(posts)", lambda: sc.named_institutions(posts)
    )
    if len(inst):
        st.subheader(T("Instituciones nombradas", "Institutions named"))
        top = inst.groupby(["institution", "kind"]).size().rename("pieces").sort_values(ascending=False)
        table(top.reset_index().head(20))


def ready_question(posts: pd.DataFrame) -> None:
    """One click runs every analysis that answers a research question."""
    st.subheader(T("Responder una pregunta", "Answer a question"))
    recipes = {T(*r.title): r for r in RECIPES.values()}
    recipe = recipes[
        st.selectbox(T("Pregunta", "Question"), list(recipes), key="recipe") or next(iter(recipes))
    ]
    st.caption(T(*recipe.question))
    key = f"recipe:{recipe.id}"
    if st.button(T("Responder", "Answer"), type="primary"):
        with st.spinner(T("Calculando…", "Computing…")):
            S.cache[key] = run_recipe(recipe, posts)
    if key not in S.cache:
        return
    results, skipped = S.cache[key]
    for step in recipe.steps:
        if step.name in results:
            record(step.code)
            if isinstance(results[step.name], pd.DataFrame | pd.Series):
                S.results[step.name] = results[step.name]
    st.success(T(
        f"Hecho: {len(results)} análisis. Míralos aquí o descárgalos juntos.",
        f"Done: {len(results)} analyses. See them here or download them together.",
    ))  # fmt: skip
    if skipped:
        st.caption(T("Sin datos para: ", "No data for: ") + ", ".join(T(*s.heading) for s in skipped))
    for step in recipe.steps:
        if step.name in results:
            with st.expander(T(*step.heading)):
                value = results[step.name]
                about(step.code, value)
                if len(value):
                    table(value, height=300)
                else:
                    st.caption(T("Nada que señalar con estos datos.", "Nothing to report with these data."))
    packed = f"{key}:pack:{S.lang}"
    if packed not in S.cache:
        with st.spinner(T("Escribiendo el borrador del artículo…", "Writing the paper draft…")):
            S.cache[packed] = results_pack(recipe, posts, results, S.code, lang=S.lang, skipped=skipped)
    st.download_button(T("Descargar la respuesta (informe, tablas, código, métodos y borrador en Word)",
                         "Download the answer (report, tables, code, methods and Word draft)"),
                       S.cache[packed], f"{recipe.id}.zip", key="recipe_pack")  # fmt: skip
    st.divider()


def page_measure() -> None:
    """Measure reach, language, research and voices."""
    posts = S.posts
    st.header(T("Medir", "Measure"))
    ready_question(posts)
    tabs = st.tabs(
        [
            T("Alcance", "Reach"),
            T("Lenguaje", "Language"),
            T("Investigación", "Research"),
            T("Voces", "Voices"),
        ]
    )
    with tabs[0]:
        tab_reach(posts)
    with tabs[1]:
        tab_language(posts)
    with tabs[2]:
        tab_research(posts)
    with tabs[3]:
        tab_voices(posts)


# -- 4. code ---------------------------------------------------------------------------------------

BOOKS = {
    "generic_frames": ("Encuadres genéricos de noticia", "Generic news frames"),
    "science_frames": ("Encuadres de la ciencia", "Science frames"),
    "checkworthy": ("¿Merece comprobarse?", "Worth checking?"),
    "claims": ("Afirmaciones", "Claims"),
    "communicator": ("Quién comunica", "Who communicates"),
    "purpose": ("Propósito", "Purpose"),
    "sentiment": ("Tono", "Sentiment"),
    "health_news": ("Calidad de la información de salud", "Health news quality"),
    "institutional": ("Comunicación institucional", "Institutional communication"),
    "reproducibility": ("Reproducibilidad", "Reproducibility"),
    "stance": ("Postura sobre un tema", "Stance on a topic"),
}


def record_sheet(make: str, n: int, seed: int) -> None:
    """Record the code that writes the coding sheet."""
    record(make)
    record(f"sc.coding_sheet(posts.sample(n={n}, random_state={seed}), book, 'coding_sheet.xlsx')")


LEVELS = ["nominal", "ordinal", "interval", "ratio"]


def own_codebook() -> tuple[Any, str] | None:
    """Build a codebook in a table, or read one; return it and the code that makes it."""
    st.caption(T(
        "Una fila por variable: un nombre corto (letras, números y _), la pregunta que se hace el codificador y "
        "sus categorías separadas por comas. «Ordinal» si las categorías tienen orden (bajo, medio, alto).",
        "One row per variable: a short name (letters, digits and _), the question the coder answers and its "
        "categories separated by commas. \"Ordinal\" if the categories have an order (low, medium, high).",
    ))  # fmt: skip
    upload = st.file_uploader(T("…o sube un libro de códigos (CSV o JSON)", "…or upload a codebook (CSV or JSON)"),
                              type=["csv", "json"], key="book_file")  # fmt: skip
    if upload is not None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / upload.name
            path.write_bytes(upload.getvalue())
            try:
                book = sc.codebook(path)
            except Exception as e:
                st.error(f"{upload.name}: {e}")
                return None
        return book, f"book = sc.codebook({upload.name!r})"
    title = st.text_input(T("Título", "Title"), T("Mi libro de códigos", "My codebook"), key="book_title")
    start = pd.DataFrame([
        {"variable": "topic", "question": T("¿De qué trata la publicación?", "What is the post about?"),
         "categories": T("salud, clima, tecnología, otro", "health, climate, technology, other"), "level": "nominal"},
        {"variable": "tone", "question": T("¿Qué tono tiene?", "What is its tone?"),
         "categories": T("negativo, neutro, positivo", "negative, neutral, positive"), "level": "ordinal"},
    ])  # fmt: skip
    rows = st.data_editor(
        S.cache.get("book_rows", start), num_rows="dynamic", hide_index=True, key="book_rows_editor",
        column_config={"level": st.column_config.SelectboxColumn(T("nivel", "level"), options=LEVELS),
                       "variable": T("variable", "variable"), "question": T("pregunta", "question"),
                       "categories": T("categorías", "categories")},
    )  # fmt: skip
    spec: dict[str, Any] = {}
    for r in rows.dropna(subset=["variable"]).to_dict("records"):
        name = str(r["variable"]).strip()
        if not name:
            continue
        spec[name] = {"question": str(r.get("question") or name),
                      "categories": [c.strip() for c in str(r.get("categories") or "").split(",") if c.strip()],
                      "level": r.get("level") or "nominal"}  # fmt: skip
    if not spec:
        st.info(T("Añade al menos una variable.", "Add at least one variable."))
        return None
    try:
        book = sc.codebook(spec, title=title)
    except ValueError as e:
        st.error(str(e))
        return None
    with tempfile.TemporaryDirectory() as tmp:
        st.download_button(T("Descargar el libro de códigos (CSV)", "Download the codebook (CSV)"),
                           book.save(Path(tmp) / "codebook.csv").read_bytes(), "codebook.csv")  # fmt: skip
    return book, f"book = sc.codebook({spec!r}, title={title!r})"


def hand_codes(book: Any) -> pd.DataFrame:
    """What people coded here, in the browser, with this codebook: one row per post, coder and variable."""
    store = st.session_state.setdefault("hand_codes", {})
    rows = [{"unit_id": u, "coder": c, "variable": v, "value": x}
            for (title, c, u, v), x in store.items() if title == book.title and v in book.names]  # fmt: skip
    return pd.DataFrame(rows, columns=["unit_id", "coder", "variable", "value"])


def browser_coding(sample: pd.DataFrame, book: Any, make: str, n: int, seed: int) -> None:
    """Code the sample one post at a time; several people can take turns, each with their name."""
    store: dict[tuple[str, str, str, str], str] = st.session_state.setdefault("hand_codes", {})
    st.caption(T(
        "Escribe tu nombre y codifica. Cada persona codifica la misma muestra con su nombre (aquí, por turnos, "
        "o en su ordenador, y luego descarga sus códigos y los sube en el paso 2).",
        "Write your name and code. Each person codes the same sample under their own name (here, taking turns, "
        "or on their own computer, then downloads their codes and uploads them in step 2).",
    ))  # fmt: skip
    coder = st.text_input(T("Tu nombre o iniciales", "Your name or initials"), key="hand_coder").strip()
    if not coder or sample.empty:
        return
    units = [str(u) for u in sample["unit_id"]]
    done = {u for (t, c, u, v) in store if t == book.title and c == coder}
    pos_key = f"hand_pos:{book.title}:{coder}:{n}:{seed}"
    if pos_key not in st.session_state:
        st.session_state[pos_key] = next((i for i, u in enumerate(units) if u not in done), len(units))
    i = st.session_state[pos_key]
    coded = sum(u in done for u in units)
    st.progress(
        coded / len(units), T(f"{coded} de {len(units)} codificadas", f"{coded} of {len(units)} coded")
    )
    if i >= len(units):
        st.success(T("Has codificado toda la muestra.", "You have coded the whole sample."))
    else:
        post = sample.iloc[i]
        with st.container(border=True):
            meta = " · ".join(
                str(x) for x in (post.get("platform"), post.get("created_at")) if pd.notna(x) and x
            )
            st.caption(
                T(f"Publicación {i + 1} de {len(units)}", f"Post {i + 1} of {len(units)}") + f" · {meta}"
            )
            if pd.notna(post.get("title")) and post.get("title"):
                st.markdown(f"**{post.get('title')}**")
            st.write(str(post.get("text") or ""))
            if pd.notna(post.get("url")) and post.get("url"):
                st.markdown(f"[{T('Abrir el original', 'Open the original')}]({post.get('url')})")
        answers = {}
        for v in book.variables:
            saved = store.get((book.title, coder, units[i], v.name))
            help_text = "\n\n".join(f"**{c}**: {d}" for c, d in v.definitions.items() if d) or None
            answers[v.name] = st.radio(v.question, v.categories, horizontal=True, help=help_text,
                                       index=v.categories.index(saved) if saved in v.categories else None,
                                       key=f"hand:{book.title}:{coder}:{units[i]}:{v.name}")  # fmt: skip
        b1, b2, _ = st.columns([1, 1, 3])
        if b1.button(T("Guardar y seguir", "Save and next"), type="primary", key="hand_next"):
            if any(a is None for a in answers.values()):
                st.warning(T("Responde a todas las preguntas.", "Answer every question."))
            else:
                for name, value in answers.items():
                    store[(book.title, coder, units[i], name)] = str(value)
                st.session_state[pos_key] = i + 1
                st.rerun()
        if i > 0 and b2.button(T("Anterior", "Back"), key="hand_back"):
            st.session_state[pos_key] = i - 1
            st.rerun()
    mine = hand_codes(book)
    mine = mine[mine["coder"] == coder]
    if len(mine):
        record(make)
        st.download_button(T("Descargar mis códigos (CSV)", "Download my codes (CSV)"),
                           mine.to_csv(index=False).encode("utf-8"), f"codes_{coder}.csv")  # fmt: skip


def page_code() -> None:
    """Hand coding: a codebook, a sheet for coders, and agreement between them."""
    posts = S.posts
    st.header(T("Codificar", "Code"))
    st.write(
        T(
            "Para medir lo que las reglas no ven (encuadres, tono, calidad), varias personas codifican "
            "una muestra con el mismo libro de códigos. Después se mide su acuerdo.",
            "To measure what rules cannot see (frames, tone, quality), several people code a sample with "
            "the same codebook. Then their agreement is measured.",
        )
    )
    own = T("Mi propio libro de códigos (créalo aquí)", "My own codebook (build it here)")
    books = {own: "own", **{f"{T(*names)} ({n})": n for n, names in BOOKS.items()}}
    picked = st.selectbox(T("Libro de códigos", "Codebook"), list(books), index=1) or own
    name = books[picked]
    if name == "own":
        built = own_codebook()
        if built is None:
            return
        book, make = built
    else:
        target = ""
        if name == "stance":
            target = st.text_input(T("Tema de la postura", "Topic of the stance"), "COVID-19 vaccines")
        book = getattr(codebooks, name)(target) if name == "stance" else getattr(codebooks, name)()
        make = (
            f"book = sc.codebooks.{name}({target!r})" if name == "stance" else f"book = sc.codebooks.{name}()"
        )
    summary = pd.DataFrame(
        [
            {"variable": v.name, "question": v.question, "categories": ", ".join(v.categories)}
            for v in book.variables
        ]
    )
    table(summary, height=240)

    st.subheader(T("1. Codificar una muestra", "1. Code a sample"))
    c1, c2 = st.columns(2)
    n = c1.number_input(
        T("Tamaño de la muestra", "Sample size"),
        min(10, len(posts)),
        max(10, len(posts)),
        min(100, len(posts)),
    )
    seed = c2.number_input(
        T("Semilla", "Seed"),
        1,
        10_000,
        1,
        help=T("La misma semilla da la misma muestra.", "The same seed gives the same sample."),
    )
    here, sheet_tab = st.tabs([T("Aquí, publicación a publicación", "Here, post by post"),
                           T("En una hoja de cálculo", "In a spreadsheet")])  # fmt: skip
    with here:
        browser_coding(
            posts.sample(n=min(int(n), len(posts)), random_state=int(seed)), book, make, int(n), int(seed)
        )
    sheet_tab.download_button(
        T("Descargar la hoja y el libro de códigos", "Download the sheet and the codebook"),
        coding_pack(posts, book, n=int(n), seed=int(seed)),
        file_name=f"coding_{name}.zip",
        mime="application/zip",
        type="primary",
        on_click=lambda: record_sheet(make, int(n), int(seed)),
    )

    st.subheader(T("2. Acuerdo entre codificadores", "2. Agreement between coders"))
    filled = st.file_uploader(
        T("Hojas rellenas, una por persona", "Filled sheets, one per person"),
        type=["xlsx", "csv"],
        accept_multiple_files=True,
    )
    here_codes = hand_codes(book)
    if len(here_codes):
        st.caption(T(f"Más lo codificado aquí por {here_codes['coder'].nunique()} persona(s).",
                     f"Plus what {here_codes['coder'].nunique()} person(s) coded here."))  # fmt: skip
    if filled or here_codes["coder"].nunique() >= 2:
        sheets = [here_codes] if len(here_codes) else []
        for f in filled or []:
            sheet = pd.read_excel(f) if f.name.endswith(".xlsx") else pd.read_csv(f)
            if not sheet.get("coder", pd.Series(dtype=str)).astype(str).str.strip().any():
                sheet["coder"] = Path(f.name).stem
            sheets.append(sheet)
        try:
            codes = sc.read_codes(sheets, book=book)
            agree = sc.reliability(codes, book=book)
        except Exception as e:
            fail(T("Hojas", "Sheets"), e)
        names = [f.name for f in filled or []] + (["codes_here.csv"] if len(here_codes) else [])
        record(make)
        record(f"codes = sc.read_codes({names!r}, book=book)")
        record("agreement = sc.reliability(codes, book=book)")
        S.results["codes"], S.results["agreement"] = codes, agree
        st.caption(
            T(
                "Alfa de Krippendorff por variable: desde 0,80 es fiable; entre 0,67 y 0,80, provisional.",
                "Krippendorff's alpha per variable: 0.80 or more is reliable; 0.67 to 0.80, tentative.",
            )
        )
        table(agree)

    st.subheader(T("3. Codificar con un modelo de lenguaje", "3. Code with a language model"))
    model_coding(posts, book, make, S.results.get("codes"))


SUGGESTED = sc.suggested_models()
PROVIDERS = {
    "Claude (Anthropic)": ("anthropic", sc.default_model()),
    "Ollama (local)": ("ollama", SUGGESTED.get("ollama", "")),
    T("Otro servidor compatible con OpenAI", "Other OpenAI-compatible server"): (
        "openai",
        SUGGESTED.get("openai", ""),
    ),
}


def model_coding(posts: pd.DataFrame, book: Any, make: str, human: pd.DataFrame | None) -> None:
    """Code a sample with a language model and, if people coded it too, compare them."""
    st.write(
        T(
            "Un modelo codifica las publicaciones con el mismo libro. Si ya has subido hojas de personas, "
            "se compara con ellas: así sabes si puedes fiarte del modelo antes de codificar todo el corpus.",
            "A model codes the posts with the same book. If you uploaded people's sheets, it is compared "
            "with them: so you know whether to trust the model before coding the whole corpus.",
        )
    )
    c1, c2, c3 = st.columns(3)
    provider_label = c1.selectbox(T("Modelo de", "Model from"), list(PROVIDERS)) or next(iter(PROVIDERS))
    provider, default = PROVIDERS[provider_label]
    model = c2.text_input(T("Modelo", "Model"), default)
    n = int(
        c3.number_input(
            T("Publicaciones", "Posts"), min(5, len(posts)), max(5, len(posts)), min(50, len(posts))
        )
    )
    base_url = ""
    if provider == "openai":
        base_url = st.text_input(T("Dirección del servidor", "Server address"), "https://api.openai.com/v1")
    key = ""
    if provider != "ollama":
        key = st.text_input(
            T("Clave de la API", "API key"),
            type="password",
            help=T("Solo se usa en esta sesión; no se guarda ni se escribe en el código.",
                   "Only used in this session; never saved or written into the code."),
        )  # fmt: skip
    sample = posts.sample(n=min(n, len(posts)), random_state=1)
    cost = sc.estimate(sample, book)
    st.caption(
        T(
            f"{cost['calls']} llamadas, unos {cost['input_tokens']:,} tokens de entrada y {cost['output_tokens']:,} de salida.",
            f"{cost['calls']} calls, about {cost['input_tokens']:,} input and {cost['output_tokens']:,} output tokens.",
        )
    )
    if not st.button(T("Codificar con el modelo", "Code with the model")):
        if "model_codes" in S.results:
            table(S.results["model_codes"], height=300)
        return
    try:
        if provider == "anthropic":
            import anthropic

            ask = sc.claude_asker(model, client=anthropic.Anthropic(api_key=key or None))
            spec = f"model={model!r}"
        elif provider == "ollama":
            ask = sc.openai_asker(model, base_url="http://localhost:11434/v1")
            spec = f"ask=sc.openai_asker({model!r}, base_url='http://localhost:11434/v1')"
        else:
            ask = sc.openai_asker(model, base_url=base_url, api_key=key or None)
            spec = f"ask=sc.openai_asker({model!r}, base_url={base_url!r})  # OPENAI_API_KEY"
        with st.spinner(T("El modelo está codificando…", "The model is coding…")):
            codes = sc.code_texts(sample, book, ask=ask, coder=f"model:{model}")
    except Exception as e:
        fail(T("Modelo", "Model"), e)
    record(make)
    record(f"model_codes = sc.code_texts(posts.sample(n={len(sample)}, random_state=1), book, {spec})")
    S.results["model_codes"] = codes
    table(codes, height=300)
    if human is not None and len(human):
        both = pd.concat([human, codes], ignore_index=True)
        people = sorted(set(human["coder"]))
        try:
            S.results["model_vs_people"] = sc.evaluate(both, people, candidates=[f"model:{model}"])
        except Exception as e:
            fail(T("Comparación", "Comparison"), e)
        record("model_vs_people = sc.evaluate(pd.concat([codes, model_codes]), sorted(set(codes['coder'])))")
        st.caption(T("Acuerdo del modelo con las personas", "Agreement of the model with the people"))
        table(S.results["model_vs_people"])


# -- 5. export -------------------------------------------------------------------------------------


def paper_section(n: int, results: dict[str, Any], hidden: str = "") -> None:
    """The Word draft of the paper and its figures, written on request (it takes a few seconds)."""
    st.subheader(T("Borrador del artículo", "Paper draft"))
    st.caption(
        T(
            "Un documento de Word con el método y sus referencias, una frase, una tabla APA y una figura para cada "
            "resultado, las limitaciones y la disponibilidad de datos. Ábrelo, corrígelo y escribe lo que falta.",
            "A Word document with the method and its references, a sentence, an APA table and a figure for each "
            "result, the limitations and the data availability statement. Open it, correct it and write what is "
            "missing.",
        )
    )
    if not any(isinstance(v, pd.DataFrame | pd.Series) for v in results.values()):
        st.caption(T("Mide algo en los pasos anteriores para tener resultados que contar.",
                     "Measure something in the earlier steps to have results to report."))  # fmt: skip
        return
    title = st.text_input(T("Título provisional", "Working title"), S.label or "", key="paper_title")
    key = f"paper:{S.lang}:{title}:{len(S.code)}:{','.join(results)}:{hidden}"
    if key not in S.cache and st.button(T("Escribir el borrador", "Write the draft"), type="primary"):
        from scicomm.studio.draft import figures_zip, paper_draft

        with st.spinner(
            T("Escribiendo el borrador, las tablas y las figuras…", "Writing the draft, tables and figures…")
        ):
            S.cache[key] = (
                paper_draft(results, S.code, n=n, lang=S.lang, title=title or None),
                figures_zip(results, S.code, lang=S.lang),
            )
    if key in S.cache:
        doc, figs = S.cache[key]
        name = (S.label or "scicomm").replace(" ", "_")[:40]
        d1, d2 = st.columns(2)
        d1.download_button(T("Borrador (Word)", "Draft (Word)"), doc, f"{name}_paper.docx", type="primary")
        d2.download_button(T("Figuras (PNG y SVG)", "Figures (PNG and SVG)"), figs, f"{name}_figures.zip")


def page_export() -> None:
    """Download the posts, every table, a report, the code and the project."""
    posts = S.posts
    st.header(T("Exportar", "Export"))
    with st.expander(
        T("Seudonimizar las cuentas antes de compartir", "Pseudonymise the accounts before sharing")
    ):
        st.caption(T(
            "Sustituye usuarios, nombres e identificadores de cuenta (y las @menciones del texto) por un seudónimo "
            "estable, y quita los enlaces a las publicaciones. Los análisis por cuenta siguen funcionando. Las "
            "condiciones de las plataformas suelen pedir que se compartan los identificadores de las publicaciones "
            "y no los textos: para un repositorio público, comparte la columna unit_id y guarda el resto.",
            "Replaces account handles, names and ids (and @mentions in the text) with a stable pseudonym, and "
            "removes the links to the posts. Analyses by account still work. Platform terms usually ask you to "
            "share post identifiers rather than texts: for a public repository, share the unit_id column and keep "
            "the rest.",
        ))  # fmt: skip
        hide = st.checkbox(T("Seudonimizar las descargas de esta página", "Pseudonymise the downloads on this page"),
                           key="pseudo_on")  # fmt: skip
        salt = st.text_input(T("Clave secreta (guárdala: con ella se recalculan los seudónimos)",
                               "Secret key (keep it: with it the pseudonyms can be recomputed)"),
                             value=st.session_state.setdefault("pseudo_salt", secrets.token_hex(8)),
                             type="password", key="pseudo_salt_input")  # fmt: skip
        keep = st.text_input(T("Cuentas públicas que se dejan como están (separadas por comas)",
                               "Public accounts to leave as they are (comma separated)"),
                             placeholder="who.int, nasa", key="pseudo_keep")  # fmt: skip
    results = dict(S.results)
    hidden = f"{salt}:{keep}" if hide and salt else ""
    if hidden:
        kept = [k.strip() for k in keep.split(",") if k.strip()]
        results = pseudonymise_results(results, posts, salt=salt, keep=kept)
        posts = sc.pseudonymise(posts, salt=salt, keep=kept)
        record(f"posts = sc.pseudonymise(posts, salt=input('Secret key: '), keep={kept!r})")
    tables = {"posts": posts, **results}
    st.write(
        T(
            f"Las publicaciones y las {len(S.results)} tablas calculadas en los pasos anteriores.",
            f"The posts and the {len(S.results)} tables computed in the earlier steps.",
        )
    )
    c1, c2, c3 = st.columns(3)
    c1.download_button("Excel", to_excel(tables), "scicomm.xlsx", type="primary")
    c2.download_button("CSV", flat(posts).to_csv(index=False).encode("utf-8"), "posts.csv")
    if c3.button(T("Informe HTML", "HTML report")):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.html"
            sections = {k: v for k, v in results.items() if isinstance(v, pd.DataFrame) and k != "voices"}
            voices = S.cache.get("found = sc.quotes(posts)")
            sc.report(
                posts,
                path,
                title=S.label or "scicomm",
                by="author_handle",
                voices=sc.voices(posts, voices) if voices is not None and len(voices) else None,
                sections=sections,
            )
            S.report = (hidden, path.read_bytes())
        record("sc.report(posts, 'report.html', by='author_handle')")
    if S.get("report") and S.report[0] == hidden:  # not one made before hiding the accounts
        c3.download_button(
            T("Descargar el informe", "Download the report"), S.report[1], "report.html", "text/html"
        )

    paper_section(len(posts), results, hidden)

    st.subheader(T("Texto de métodos", "Methods text"))
    st.caption(
        T(
            "Un borrador de la sección de métodos de tu artículo, escrito a partir de lo que has hecho, "
            "con sus referencias. Revísalo y añade lo que solo tú sabes.",
            "A draft of your paper's methods section, written from what you did, with its references. "
            "Check it and add what only you know.",
        )
    )
    methods = methods_text(S.code, n=len(posts), lang=S.lang) + reference_note()
    with st.container(border=True, height=420):
        st.markdown(methods.replace("## ", "##### "))
    st.download_button(T("Métodos (Markdown)", "Methods (Markdown)"), methods, "methods.md", "text/markdown")

    st.subheader(T("Código", "Code"))
    st.caption(
        T(
            "Todo lo que has hecho, como un programa de Python que da los mismos resultados.",
            "Everything you did, as a Python program that gives the same results.",
        )
    )
    code = script(S.code)
    st.code(code, language="python")
    st.download_button(T("Descargar el código", "Download the code"), code, "analysis.py", "text/x-python")

    st.subheader(T("Proyecto", "Project"))
    st.caption(
        T(
            "Guarda las publicaciones y el código para seguir otro día (Reunir > Abrir un proyecto).",
            "Save the posts and the code to carry on another day (Gather > Open a project).",
        )
    )
    st.download_button(
        T("Guardar el proyecto", "Save the project"),
        save_project(posts, S.code, settings={"lang": S.lang}),
        "scicomm_project.zip",
        "application/zip",
    )


if step == 0 or S.posts is None:
    if step != 0:
        st.info(T("Primero reúne publicaciones.", "Gather posts first."))
    page_gather()
elif S.posts.empty:
    st.info(T("No hay ninguna publicación: cambia la búsqueda o elige otros datos en el paso 1.",
              "There are no posts: change the search or choose other data in step 1."))  # fmt: skip
else:
    [page_gather, page_read, page_measure, page_code, page_export][step]()
