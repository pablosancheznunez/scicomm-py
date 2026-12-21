"""The columns scicomm studio asks for when someone brings their own spreadsheet of posts."""

from __future__ import annotations

from .._core.columns import Role

__all__ = ["ROLES"]

ROLES: list[Role] = [
    Role("text", ("texto", "mensaje", "contenido", "tuit", "tweet", "body", "content", "caption", "descripción", "message"), "text", True,
         ("El texto de la publicación.", "The text of the post.")),
    Role("created_at", ("fecha", "date", "time", "timestamp", "publicado", "published", "created", "hora"), "date", False,
         ("Fecha y hora de publicación.", "Date and time of publication.")),
    Role("author_handle", ("autor", "autora", "cuenta", "usuario", "user", "username", "handle", "author", "account", "medio", "outlet"), "text", False,
         ("La cuenta o el medio que publica.", "The account or outlet that posts.")),
    Role("url", ("enlace", "link", "permalink", "dirección", "address"), "url", False,
         ("Dirección de la publicación.", "Address of the post.")),
    Role("post_id", ("id", "identificador", "post id", "tweet id", "status id"), "text", False,
         ("Identificador de la publicación en su plataforma.", "Identifier of the post on its platform.")),
    Role("title", ("título", "titulo", "titular", "headline"), "text", False,
         ("Título (vídeos, noticias).", "Title (videos, news).")),
    Role("likes", ("me gusta", "likes", "favoritos", "favourites", "favorites", "reactions", "reacciones"), "number", False,
         ("Me gusta.", "Likes.")),
    Role("shares", ("compartidos", "shares", "retweets", "reposts", "difusiones", "rt"), "number", False,
         ("Compartidos o republicados.", "Shares or reposts.")),
    Role("replies", ("respuestas", "comentarios", "replies", "comments"), "number", False,
         ("Respuestas o comentarios.", "Replies or comments.")),
    Role("views", ("visualizaciones", "vistas", "reproducciones", "views", "plays", "impressions", "impresiones"), "number", False,
         ("Visualizaciones o reproducciones.", "Views or plays.")),
    Role("author_followers", ("seguidores", "followers", "suscriptores", "subscribers"), "number", False,
         ("Seguidores de la cuenta.", "Followers of the account.")),
    Role("lang", ("idioma", "lengua", "language", "lang"), "text", False,
         ("Idioma.", "Language.")),
]  # fmt: skip
