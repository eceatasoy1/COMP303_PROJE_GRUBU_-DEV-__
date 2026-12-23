"""Guests can download photos, without the location stored inside them."""
import io
import tempfile
import zipfile
from pathlib import Path

import pytest
from PIL import Image

from app.config import settings
from tests.conftest import FIXTURES, fixture_file

SECRET = b"SecretCamera"


def private_photo(fmt="JPEG") -> bytes:
    """A 40x20 photo, stored sideways, with camera name, GPS position, XMP and a comment."""
    exif = Image.Exif()
    exif[0x0110] = SECRET.decode()
    exif[0x0112] = 6
    exif.get_ifd(0x8825).update({1: "N", 2: (41.0, 0.0, 30.0)})
    buf = io.BytesIO()
    extra = {"comment": SECRET} if fmt == "JPEG" else {}
    if fmt != "PNG":
        extra["xmp"] = b"<x>" + SECRET + b"</x>"
    Image.new("RGB", (40, 20), "red").save(buf, fmt, exif=exif, **extra)
    return buf.getvalue()


def add(client, event, *files):
    r = client.post(f"/api/events/{event['id']}/photos", files=list(files)).json()
    assert r["failed"] == []
    return r["uploaded"]


@pytest.mark.parametrize("fmt, mime", [("JPEG", "image/jpeg"), ("PNG", "image/png"), ("WEBP", "image/webp")])
def test_photo_download_has_no_private_metadata(client, visitor, event, fmt, mime):
    data = private_photo(fmt)
    assert SECRET in data
    photo = add(client, event, ("files", (f"a.{fmt.lower()}", data, mime)))[0]

    r = visitor.get(f"/api/photos/{photo['id']}/download")
    assert r.status_code == 200 and r.headers["content-type"] == mime
    assert SECRET not in r.content
    with Image.open(io.BytesIO(r.content)) as img:
        assert img.format == fmt
        assert not img.getexif().get_ifd(0x8825)
        # Still shown the right way up: either rotated already, or marked for rotation.
        assert img.size == (20, 40) or img.getexif()[0x0112] == 6


def test_jpeg_keeps_full_size_and_quality(client, visitor, event):
    photo = add(client, event, fixture_file("sharp.jpg"))[0]
    r = visitor.get(f"/api/photos/{photo['id']}/download")
    original = (FIXTURES / "sharp.jpg").read_bytes()
    with Image.open(io.BytesIO(r.content)) as new, Image.open(io.BytesIO(original)) as old:
        assert new.size == old.size and new.quantization == old.quantization
    assert abs(len(r.content) - len(original)) < len(original) * 0.1


def test_zip_contains_all_photos(client, visitor, event, monkeypatch, tmp_path):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    add(client, event, fixture_file("sharp.jpg"), fixture_file("sharp.jpg"),
        ("files", ("gps.jpg", private_photo(), "image/jpeg")))
    r = visitor.get(f"/api/events/{event['id']}/download")
    assert r.status_code == 200 and r.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(r.content)) as archive:
        assert sorted(archive.namelist()) == ["gps.jpg", "sharp.jpg", "sharp_1.jpg"]
        assert archive.testzip() is None
        assert SECRET not in archive.read("gps.jpg")
    assert not list(tmp_path.glob("qever_*.zip"))  # the temporary file is deleted


def test_zip_skips_missing_file(client, visitor, event):
    add(client, event, fixture_file("sharp.jpg"), fixture_file("dark.jpg"))
    (settings.media_dir / str(event["id"]) / "dark.jpg").unlink()
    r = visitor.get(f"/api/events/{event['id']}/download")
    with zipfile.ZipFile(io.BytesIO(r.content)) as archive:
        assert archive.namelist() == ["sharp.jpg"]


def test_nothing_to_download(client, visitor, event):
    assert visitor.get(f"/api/events/{event['id']}/download").json() == {"detail": "No photos"}
    assert visitor.get("/api/events/999/download").status_code == 404
    assert visitor.get("/api/photos/999/download").status_code == 404
    photo = add(client, event, fixture_file("sharp.jpg"))[0]
    Path(settings.media_dir / str(event["id"]) / "sharp.jpg").unlink()
    assert visitor.get(f"/api/photos/{photo['id']}/download").status_code == 404
