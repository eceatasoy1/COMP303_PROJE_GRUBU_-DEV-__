"""Short explanations for a quality score, worked out from the stored measurements."""
from app.config import settings


def quality_reasons(quality_class: str, sharpness: float, brightness: float) -> list[str]:
    """Codes the frontend translates; see "quality_reasons" in API.md."""
    # Sharpness cannot be judged in a very dark or bright photo: it always measures low there.
    if brightness < settings.reason_dark_below:
        return ["too_dark"]
    if brightness > settings.reason_bright_above:
        return ["too_bright"]
    if sharpness < settings.reason_blurry_below:
        return ["blurry"]
    if sharpness < settings.reason_slightly_blurry_below:
        return ["slightly_blurry"]
    if quality_class == "good":
        return ["sharp", "well_lit"]
    # Sharp and well lit, so the points were lost on faces, contrast or the CLIP model's opinion.
    return ["average_overall"]
