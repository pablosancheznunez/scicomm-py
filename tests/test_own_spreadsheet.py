"""Reading someone's own table of posts, with the columns they name."""

import scicomm as sc
from scicomm._core.columns import guess_columns, read_spreadsheet
from scicomm.studio.roles import ROLES


def test_own_table_of_posts(tmp_path) -> None:
    path = tmp_path / "tuits.csv"
    path.write_text(
        "Fecha;Texto del tuit;Usuario;Me gusta;RT\n"
        "2024-03-01 10:00;La vacuna cura todo;@ana;12;3\n"
        "02/03/2024;Preprint https://doi.org/10.1/abc;@luis;5;1\n",
        encoding="cp1252",
    )
    guessed = guess_columns(read_spreadsheet(path), ROLES)
    assert (
        guessed["text"] == "Texto del tuit"
        and guessed["created_at"] == "Fecha"
        and guessed["likes"] == "Me gusta"
    )
    posts = sc.read_posts(path, columns={v: k for k, v in guessed.items() if v}, platform="x")
    assert list(posts["unit_id"]) == ["x:1", "x:2"]
    assert list(posts["created_at"]) == ["2024-03-01T10:00:00Z", "2024-03-02T00:00:00Z"]
    assert posts.loc[1, "links"] == "https://doi.org/10.1/abc" and posts["likes"].sum() == 17
