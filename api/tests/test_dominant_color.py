import pytest
from PIL import Image

from app.tasks import _dominant_color


def test_dominant_color_grayscale_writes_balanced_gray():
    img = Image.new("L", (4, 4), 128)
    assert _dominant_color(img) == "#808080"


def test_dominant_color_palette_uses_palette_rgb():
    img = Image.new("P", (4, 4), 1)
    img.putpalette([0, 0, 0, 10, 180, 90] + [0] * (254 * 3))
    assert _dominant_color(img) == "#0ab45a"


@pytest.mark.parametrize(
    ("mode", "fill"),
    [
        ("LA", (128, 255)),
        ("PA", (0, 255)),
        ("F", 128.0),
        ("I;16", 32768),
        ("RGB", (12, 34, 56)),
        ("RGBA", (12, 34, 56, 200)),
        ("CMYK", (0, 0, 0, 128)),
    ],
)
def test_dominant_color_handles_all_image_modes_without_error(mode, fill):
    img = Image.new(mode, (4, 4), fill)
    result = _dominant_color(img)
    assert result.startswith("#")
    assert len(result) == 7
