"""Localization verification: every backend message has a Uzbek and a Russian translation."""

import re
from pathlib import Path

import pytest
from django.conf import settings
from django.utils import translation

from ustozjon.core.errors import TITLES

LOCALE_DIR = Path(settings.BASE_DIR) / "locale"


@pytest.mark.parametrize("lang", ["uz", "ru"])
@pytest.mark.parametrize("code", sorted(TITLES))
def test_every_error_title_is_translated(code: str, lang: str) -> None:
    with translation.override("en"):
        english = str(TITLES[code])
    with translation.override(lang):
        localized = str(TITLES[code])
    assert localized, code
    assert localized != english, f"{code} is not translated to {lang}"


@pytest.mark.parametrize("lang", ["uz", "ru"])
def test_po_catalogs_have_no_empty_or_fuzzy_entries(lang: str) -> None:
    po = (LOCALE_DIR / lang / "LC_MESSAGES" / "django.po").read_text(encoding="utf-8")
    assert "#, fuzzy" not in po
    entries = re.findall(r'^msgid "(.+)"\nmsgstr "(.*)"$', po, re.MULTILINE)
    assert entries
    assert [m for m, t in entries if not t] == []


def test_uzbek_catalog_uses_canonical_apostrophes() -> None:
    """o‘/g‘ use U+2018; ASCII apostrophes and U+02BB are not mixed in."""
    po = (LOCALE_DIR / "uz" / "LC_MESSAGES" / "django.po").read_text(encoding="utf-8")
    msgstrs = "\n".join(re.findall(r'^msgstr "(.*)"$', po, re.MULTILINE))
    assert not re.search(r"[OoGg]['ʻ`]", msgstrs)
