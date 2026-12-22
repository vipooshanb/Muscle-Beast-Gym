"""The Postman collection must know every address of the API, and the files in docs/ must be up to date."""

import re

from app import postman
from app.main import app


def test_every_address_is_in_the_collection():
    clean = lambda path: re.sub(r"\{+\w+\}+", "{}", path.partition("?")[0])  # noqa: E731
    ours = {(c.method, clean(c.path)) for _, _, calls in postman.FOLDERS for c in calls}
    api = {(m.upper(), clean(p)) for p, methods in app.openapi()["paths"].items() for m in methods}
    assert ours == api


def test_the_files_are_up_to_date():
    for name, content in postman.files().items():
        assert (postman.DOCS / name).read_text() == content, f"{name}: run python -m app.cli postman"
