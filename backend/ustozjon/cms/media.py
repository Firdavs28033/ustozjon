"""Studio image uploads (F-17, AC2-6, SECURITY T8).

- Accepted: PNG, JPEG, WebP, detected from the file content (never from the name or the client's Content-Type).
- Limits: MEDIA_IMAGE_MAX_BYTES and MEDIA_IMAGE_MAX_PIXELS (decompression-bomb guard) before decoding.
- Every image is decoded and **re-encoded** (PNG stays PNG for sharp diagrams, everything else becomes WebP),
  which drops EXIF/GPS metadata, embedded profiles, trailing data and polyglot payloads. Animated images keep only
  the first frame.
- Stored under a random key in the private `media` storage (OD-29: local filesystem now, S3 later); there is no
  public URL. Files are served by the API after an authorization check, with nosniff and a sandbox CSP.
"""

import hashlib
import io
import uuid
from typing import Any

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.db import transaction
from PIL import Image, ImageOps, UnidentifiedImageError

from ustozjon.core import services as core
from ustozjon.core.errors import ProblemError

from .models import MediaAsset
from .services import require

ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}


def _storage() -> Any:
    return storages["media"]


def upload_image(actor: Any, uploaded: Any, *, request: Any = None) -> MediaAsset:
    require(actor, "cms.media.upload")
    if uploaded is None or uploaded.size == 0:
        raise ProblemError("image_invalid")
    if uploaded.size > settings.MEDIA_IMAGE_MAX_BYTES:
        raise ProblemError("image_too_large", status_code=413)
    data = uploaded.read(settings.MEDIA_IMAGE_MAX_BYTES + 1)
    if len(data) > settings.MEDIA_IMAGE_MAX_BYTES:
        raise ProblemError("image_too_large", status_code=413)
    previous_limit = Image.MAX_IMAGE_PIXELS
    try:
        Image.MAX_IMAGE_PIXELS = settings.MEDIA_IMAGE_MAX_PIXELS
        with Image.open(io.BytesIO(data)) as probe:
            source_format = probe.format
            if source_format not in ALLOWED_FORMATS:
                raise ProblemError("image_invalid")
            width, height = probe.size
            if width * height > settings.MEDIA_IMAGE_MAX_PIXELS or width < 1 or height < 1:
                raise ProblemError("image_too_large", status_code=413)
            probe.verify()
        with Image.open(io.BytesIO(data)) as decoded:
            decoded.seek(0)
            oriented = ImageOps.exif_transpose(decoded)  # apply orientation; metadata is dropped on save
            clean = oriented.convert("RGBA") if oriented.mode in ("RGBA", "LA", "P", "PA") else oriented.convert("RGB")
            out = io.BytesIO()
            if source_format == "PNG":
                clean.save(out, format="PNG", optimize=True)  # lossless for diagrams
                mime, ext = "image/png", "png"
            else:
                clean.save(out, format="WEBP", quality=85, method=4)
                mime, ext = "image/webp", "webp"
            width, height = clean.size
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError, SyntaxError, ValueError):
        raise ProblemError("image_invalid") from None
    finally:
        Image.MAX_IMAGE_PIXELS = previous_limit
    encoded = out.getvalue()
    key = f"cms/images/{uuid.uuid4().hex}.{ext}"
    with transaction.atomic():
        stored_key = _storage().save(key, ContentFile(encoded))
        asset = MediaAsset.objects.create(
            storage_key=stored_key,
            mime=mime,
            size=len(encoded),
            width=width,
            height=height,
            sha256=hashlib.sha256(encoded).hexdigest(),
            uploaded_by=actor,
        )
        core.audit("cms.media.uploaded", actor=actor, obj=asset, request=request, diff={"mime": mime})
    return asset


def open_asset(asset: MediaAsset) -> bytes:
    with _storage().open(asset.storage_key, "rb") as handle:
        data: bytes = handle.read()
    return data
