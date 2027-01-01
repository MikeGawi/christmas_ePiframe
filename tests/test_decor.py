import random

import pytest
from PIL import Image

from christmas_ePiframe import decor

GRAY = (128, 128, 128)


def colors(image: Image.Image) -> set[object]:
    return {color for _, color in image.getcolors(1 << 20) or []}


def frame(inks: decor.Inks = decor.FULL, width: int = 24) -> decor.Frame:
    return decor.Frame(width, inks, random.Random(3))


@pytest.mark.parametrize("style", sorted(decor.STYLES))
@pytest.mark.parametrize("inks", [decor.FULL, *decor.INKS.values()])
def test_every_style_draws_on_the_edges(style: str, inks: decor.Inks) -> None:
    image = Image.new("RGB", (320, 200), GRAY)

    decor.STYLES[style](image, frame(inks))

    middle = image.crop((80, 60, 240, 140))
    assert colors(middle) == {GRAY}  # the photo stays in the middle
    assert len(colors(image)) > 1


@pytest.mark.parametrize("style", sorted(decor.STYLES))
def test_only_the_colors_of_a_black_and_white_display(style: str) -> None:
    image = Image.new("RGB", (320, 200), GRAY)
    decor.STYLES[style](image, frame(decor.INKS["bw"]))
    assert colors(image) <= {GRAY, decor.BLACK, decor.WHITE}


def test_the_ground_of_the_band() -> None:
    inks = decor.FULL
    assert decor.ground("lights", inks) == inks.dark
    assert decor.ground("snowflakes", inks) == inks.night
    assert decor.ground("holly", inks) == inks.snow


def test_the_card_at_the_bottom() -> None:
    image = Image.new("RGB", (400, 240), GRAY)

    decor.card(image, ["Merry Christmas", "7 days to Christmas Eve"], frame())

    assert image.getpixel((200, 200)) != GRAY
    assert image.getpixel((200, 20)) == GRAY
    assert image.getpixel((5, 200)) == GRAY


def test_no_card_without_lines() -> None:
    image = Image.new("RGB", (40, 24), GRAY)
    decor.card(image, [], frame())
    assert colors(image) == {GRAY}
