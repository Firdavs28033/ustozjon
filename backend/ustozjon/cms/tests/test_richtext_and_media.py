"""Body document validation (XSS corpus, AC2-5) and image upload validation (AC2-6). Synthetic data."""

import io
import json

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from PIL import Image
from rest_framework.test import APIClient

from conftest import doc, login_staff, png_bytes
from ustozjon.cms import richtext
from ustozjon.cms.models import MediaAsset
from ustozjon.identity.models import RoleCode

API = "/api/v1/studio/cms"


def _p(*inline):  # type: ignore[no-untyped-def]
    return {"type": "doc", "content": [{"type": "paragraph", "content": list(inline)}]}


VALID = {
    "type": "doc",
    "content": [
        {"type": "heading", "attrs": {"level": 2}, "content": [{"type": "text", "text": "Kasrlar"}]},
        {
            "type": "paragraph",
            "content": [
                {"type": "text", "text": "Qalin", "marks": [{"type": "bold"}, {"type": "italic"}]},
                {"type": "mathInline", "attrs": {"latex": "\\frac{1}{2}"}},
                {"type": "hardBreak"},
            ],
        },
        {"type": "bulletList", "content": [{"type": "listItem", "content": [{"type": "paragraph"}]}]},
        {
            "type": "orderedList",
            "attrs": {"start": 1, "type": None},
            "content": [{"type": "listItem", "content": [{"type": "paragraph"}]}],
        },
        {
            "type": "callout",
            "attrs": {"variant": "tip"},
            "content": [{"type": "paragraph", "content": [{"type": "text", "text": "Maslahat"}]}],
        },
        {"type": "mathBlock", "attrs": {"latex": "a^2+b^2=c^2"}},
        {"type": "horizontalRule"},
        {"type": "image", "attrs": {"asset": "01936b3e-0000-7000-8000-000000000000", "alt": "rasm"}},
        {"type": "blockquote", "content": [{"type": "paragraph"}]},
    ],
}

XSS_CORPUS = [
    # unknown / dangerous node types
    {"type": "doc", "content": [{"type": "html", "text": "<script>alert(1)</script>"}]},
    {"type": "doc", "content": [{"type": "iframe", "attrs": {"src": "https://evil.example"}}]},
    {"type": "doc", "content": [{"type": "script", "content": []}]},
    {"type": "doc", "content": [{"type": "codeBlock", "content": []}]},
    # links are not part of the schema at all
    _p({"type": "text", "text": "x", "marks": [{"type": "link", "attrs": {"href": "javascript:alert(1)"}}]}),
    # event-handler / style attributes
    {"type": "doc", "content": [{"type": "paragraph", "attrs": {"onclick": "alert(1)"}}]},
    {"type": "doc", "content": [{"type": "paragraph", "attrs": {"style": "background:url(javascript:alert(1))"}}]},
    {"type": "doc", "content": [{"type": "heading", "attrs": {"level": 1, "class": "x"}}]},
    {"type": "doc", "content": [{"type": "heading", "attrs": {"level": "<img src=x onerror=alert(1)>"}}]},
    # images by URL instead of a vetted asset id
    {"type": "doc", "content": [{"type": "image", "attrs": {"src": "javascript:alert(1)"}}]},
    {"type": "doc", "content": [{"type": "image", "attrs": {"asset": "javascript:alert(1)"}}]},
    {
        "type": "doc",
        "content": [{"type": "image", "attrs": {"asset": "01936b3e-0000-7000-8000-000000000000", "alt": "x" * 301}}],
    },
    # marks with attributes, unknown marks
    _p({"type": "text", "text": "x", "marks": [{"type": "bold", "attrs": {"onmouseover": "alert(1)"}}]}),
    _p({"type": "text", "text": "x", "marks": [{"type": "textStyle", "attrs": {"color": "red"}}]}),
    # KaTeX commands that could create links/HTML or macro bombs
    _p({"type": "mathInline", "attrs": {"latex": "\\href{javascript:alert(1)}{x}"}}),
    _p({"type": "mathInline", "attrs": {"latex": "\\url{javascript:alert(1)}"}}),
    _p({"type": "mathInline", "attrs": {"latex": "\\htmlClass{x}{y}"}}),
    _p({"type": "mathInline", "attrs": {"latex": "\\includegraphics{https://evil.example/a.png}"}}),
    _p({"type": "mathInline", "attrs": {"latex": "\\def\\a{\\a\\a}\\a"}}),
    _p({"type": "mathInline", "attrs": {"latex": "\\newcommand{\\x}{y}"}}),
    _p({"type": "mathInline", "attrs": {"latex": "x" * 1001}}),
    # structural abuse
    {"type": "doc", "content": [{"type": "text", "text": "text directly in doc"}]},
    {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "paragraph"}]}]},
    {"type": "doc", "content": [{"type": "paragraph", "extra": 1}]},
    {"type": "doc", "content": [{"type": "bulletList", "content": []}]},
    _p({"type": "text", "text": ""}),
    _p({"type": "text", "text": "x", "content": [{"type": "text", "text": "y"}]}),
    {"type": "paragraph"},
    "<p>html string</p>",
    None,
]


@pytest.mark.parametrize("bad", XSS_CORPUS, ids=range(len(XSS_CORPUS)))
def test_xss_corpus_is_rejected(bad) -> None:  # type: ignore[no-untyped-def]
    with pytest.raises(richtext.DocumentError):
        richtext.validate_document(bad)


def test_valid_document_is_accepted_and_reports_images() -> None:
    assert richtext.validate_document(VALID) == {"01936b3e-0000-7000-8000-000000000000"}


def test_text_with_markup_is_kept_as_plain_text() -> None:
    """Text nodes may contain '<script>' as literal characters; renderers escape them (never parsed as HTML)."""
    body = doc("<script>alert(1)</script> & <img src=x onerror=alert(1)>")
    assert richtext.validate_document(body) == set()
    assert "<script>" in richtext.plain_text(body)


def test_size_depth_and_node_limits() -> None:
    with pytest.raises(richtext.DocumentError):
        richtext.validate_document(
            {
                "type": "doc",
                "content": [
                    {
                        "type": "bulletList",
                        "content": [
                            {
                                "type": "listItem",
                                "content": [
                                    {
                                        "type": "bulletList",
                                        "content": [{"type": "listItem", "content": [{"type": "paragraph"}]}],
                                    }
                                ]
                                * 3000,
                            }
                        ],
                    }
                ],
            }
        )
    with pytest.raises(richtext.DocumentError):
        richtext.validate_document(doc("x" * 10_001))
    with pytest.raises(richtext.DocumentError):
        richtext.validate_document(
            {"type": "doc", "content": [{"type": "paragraph", "content": [{"type": "text", "text": "y" * 9000}]}] * 30}
        )
    nested: dict = {"type": "paragraph"}
    for _ in range(richtext.MAX_DEPTH + 2):
        nested = (
            {"type": "listItem", "content": [{"type": "bulletList", "content": [nested]}]}
            if nested["type"] == "listItem"
            else {"type": "listItem", "content": [nested]}
        )
    with pytest.raises(richtext.DocumentError):
        richtext.validate_document({"type": "doc", "content": [{"type": "bulletList", "content": [nested]}]})


@pytest.mark.django_db
def test_api_rejects_invalid_document_with_path(make_staff, cms_content) -> None:  # type: ignore[no-untyped-def]
    client = APIClient()
    login_staff(client, cms_content["head"])
    ru = cms_content["ru"]
    bad = {"type": "doc", "content": [{"type": "paragraph", "attrs": {"onclick": "x"}}]}
    r = client.patch(
        f"{API}/translations/{ru.public_id}/", {"title": "t", "body": bad, "revision": ru.edit_revision}, format="json"
    )
    assert r.status_code == 400
    assert r.json()["code"] == "invalid_document"
    assert r.json()["path"] == "$.content[0].attrs.onclick"
    unknown_image = {
        "type": "doc",
        "content": [{"type": "image", "attrs": {"asset": "01936b3e-0000-7000-8000-000000000000"}}],
    }
    r = client.patch(
        f"{API}/translations/{ru.public_id}/",
        {"title": "t", "body": unknown_image, "revision": ru.edit_revision},
        format="json",
    )
    assert r.status_code == 400
    assert r.json()["reason"] == "unknown_image"


# ---------------------------------------------------------------- media


def _upload(client: APIClient, data: bytes, name: str = "x.png", content_type: str = "image/png"):  # type: ignore[no-untyped-def]
    return client.post(
        f"{API}/media/", {"file": SimpleUploadedFile(name, data, content_type=content_type)}, format="multipart"
    )


@pytest.fixture
def teacher(make_staff) -> APIClient:  # type: ignore[no-untyped-def]
    client = APIClient()
    login_staff(client, make_staff(RoleCode.TEACHER))
    return client


@pytest.mark.django_db
def test_png_is_reencoded_and_metadata_dropped(teacher) -> None:  # type: ignore[no-untyped-def]
    image = Image.new("RGB", (40, 30), (1, 2, 3))
    exif = Image.Exif()
    exif[0x8825] = {2: (41.0, 18.0, 0.0)}  # GPS info: must not survive
    exif[0x010E] = "secret description"
    out = io.BytesIO()
    image.save(out, format="JPEG", exif=exif.tobytes())
    out.write(b"<script>alert(1)</script>")  # trailing polyglot payload
    r = _upload(teacher, out.getvalue(), "photo.jpg", "image/jpeg")
    assert r.status_code == 201, r.content
    body = r.json()
    assert body["mime"] == "image/webp"
    assert (body["width"], body["height"]) == (40, 30)
    served = teacher.get(f"{API}/media/{body['id']}/")
    assert served.status_code == 200
    assert served["Content-Type"] == "image/webp"
    data = served.content
    assert b"secret description" not in data
    assert b"<script>" not in data
    with Image.open(io.BytesIO(data)) as reread:
        assert not reread.getexif()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("payload", "name", "ctype"),
    [
        (b"<svg xmlns='http://www.w3.org/2000/svg' onload='alert(1)'/>", "a.svg", "image/svg+xml"),
        (b"<html><script>alert(1)</script></html>", "a.png", "image/png"),  # lies about its type
        (b"GIF89a" + b"\x00" * 50, "a.gif", "image/gif"),
        (b"%PDF-1.4 fake", "a.pdf", "application/pdf"),
        (b"", "empty.png", "image/png"),
    ],
)
def test_non_images_and_unsupported_formats_are_rejected(teacher, payload, name, ctype) -> None:  # type: ignore[no-untyped-def]
    r = _upload(teacher, payload, name, ctype)
    assert r.status_code == 400
    assert r.json()["code"] == "image_invalid"
    assert MediaAsset.objects.count() == 0


@pytest.mark.django_db
def test_oversized_file_and_decompression_bomb_are_rejected(teacher) -> None:  # type: ignore[no-untyped-def]
    with override_settings(MEDIA_IMAGE_MAX_BYTES=1000):
        r = _upload(teacher, png_bytes(200, 200) + b"\x00" * 2000)
        assert r.status_code == 413
    with override_settings(MEDIA_IMAGE_MAX_PIXELS=100):
        r = _upload(teacher, png_bytes(20, 20))
        assert r.status_code in (400, 413)
    assert MediaAsset.objects.count() == 0


@pytest.mark.django_db
def test_media_upload_respects_flag_and_permissions(make_staff, teacher) -> None:  # type: ignore[no-untyped-def]
    from ustozjon.platform.services import set_flag

    admin = APIClient()
    login_staff(admin, make_staff(RoleCode.SUPER_ADMIN))
    assert _upload(admin, png_bytes()).status_code == 403
    set_flag("media_library", enabled=False)
    assert _upload(teacher, png_bytes()).status_code == 404


def test_valid_document_json_roundtrip() -> None:
    assert json.loads(json.dumps(VALID)) == VALID
