"""The explanation next to the score."""
import pytest

from app.services.reasons import quality_reasons
from tests.conftest import fixture_file


@pytest.mark.parametrize("quality, sharpness, brightness, expected", [
    ("good", 1.0, 0.5, ["sharp", "well_lit"]),
    ("bad", 0.0, 0.5, ["blurry"]),
    ("medium", 0.45, 0.5, ["slightly_blurry"]),
    ("bad", 0.0, 0.06, ["too_dark"]),  # not "blurry": sharpness says nothing in the dark
    ("medium", 0.9, 0.9, ["too_bright"]),
    ("medium", 0.8, 0.5, ["average_overall"]),
])
def test_reasons(quality, sharpness, brightness, expected):
    assert quality_reasons(quality, sharpness, brightness) == expected


def test_reasons_in_api(client, visitor, event):
    url = f"/api/events/{event['id']}/photos"
    files = [fixture_file(n) for n in ("sharp.jpg", "blurred.jpg", "dark.jpg")]
    uploaded = client.post(url, files=files).json()["uploaded"]
    assert all(p["quality_reasons"] == [] for p in uploaded)  # still processing
    assert {p["filename"]: p["quality_reasons"] for p in visitor.get(url).json()} == {
        "sharp.jpg": ["sharp", "well_lit"],
        "blurred.jpg": ["blurry"],
        "dark.jpg": ["too_dark"],
    }
