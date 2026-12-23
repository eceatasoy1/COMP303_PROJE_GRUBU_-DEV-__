"""Copies of photos for guests, without private metadata such as the GPS location."""
import io
import logging
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageOps

log = logging.getLogger(__name__)
_ORIENTATION = 0x0112
_WORKERS = 4


def clean_copy(path: Path) -> bytes:
    """The photo at full size; only orientation and colour profile are kept from the metadata."""
    out = io.BytesIO()
    with Image.open(path) as img:
        icc = img.info.get("icc_profile")
        if img.format == "JPEG":
            exif = Image.Exif()
            if orientation := img.getexif().get(_ORIENTATION):
                exif[_ORIENTATION] = orientation
            # "keep" reuses the original compression settings, so quality and size stay the same.
            img.save(out, "JPEG", quality="keep", exif=exif, icc_profile=icc, comment=b"")
            return out.getvalue()

        fmt = "JPEG" if img.format == "MPO" else img.format  # MPO: JPEG with extra pictures inside
        upright = ImageOps.exif_transpose(img)
        if upright.mode == "P":
            upright = upright.convert("RGBA")
        clean = Image.new(upright.mode, upright.size)  # a new image carries no metadata
        clean.paste(upright)
        options = {"quality": 95} if fmt in ("JPEG", "WEBP") else {}
        clean.save(out, fmt, icc_profile=icc, **options)
    return out.getvalue()


def _clean_or_none(path: Path) -> bytes | None:
    try:
        return clean_copy(path)
    except Exception:  # one bad file must not stop the whole download
        log.exception("Photo left out of the ZIP: %s", path)
        return None


def build_zip(paths: list[Path]) -> tuple[Path, int]:
    """Write a temporary ZIP. Returns its path and the number of photos; the caller deletes it."""
    count = 0
    with tempfile.NamedTemporaryFile(prefix="qever_", suffix=".zip", delete=False) as file:
        # Photos are already compressed, so ZIP_STORED saves time.
        with zipfile.ZipFile(file, "w", zipfile.ZIP_STORED) as archive, ThreadPoolExecutor(_WORKERS) as pool:
            for start in range(0, len(paths), _WORKERS):  # small groups keep memory use low
                group = paths[start:start + _WORKERS]
                for path, data in zip(group, pool.map(_clean_or_none, group)):
                    if data:
                        archive.writestr(path.name, data)
                        count += 1
    return Path(file.name), count
