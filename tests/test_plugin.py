from dataclasses import replace
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from PIL import Image

from christmas_ePiframe import _plugin, decor
from christmas_ePiframe._plugin import Plugin
from epiframe.config.manager import ConfigManager
from epiframe.plugins.testing import MakePhoto, MakePlugin, MakeTile, check_plugin

ROOT = Path(__file__).resolve().parent.parent
IN_SEASON = datetime(2026, 12, 17, 9)
SUMMER = datetime(2026, 7, 14, 9)
GRAY = (128, 128, 128)


def christmas(
    make_plugin: MakePlugin, now: datetime = IN_SEASON, **entries: str
) -> Plugin:
    made = make_plugin(**entries)
    assert isinstance(made, Plugin)
    made.now = lambda: now  # type: ignore[method-assign]
    return made


def settings(**entries: str) -> MagicMock:
    values = {"language": "en", "display_type": "SPI", "epaper_color": "BW"}
    values |= {"background_color": "white"} | entries
    return MagicMock(get=values.get)


def test_plugin_checks(make_plugin: MakePlugin, make_tile: MakeTile) -> None:
    check_plugin(make_plugin(), make_tile)


def test_config_file_is_the_default() -> None:
    default = (ROOT / "default" / "config.default").read_text()
    assert (ROOT / "config.cfg").read_text() == default


def test_metadata(make_plugin: MakePlugin) -> None:
    plugin = make_plugin()
    assert isinstance(plugin, Plugin)
    assert (plugin.name, plugin.requires) == ("Christmas", "2.7")
    assert isinstance(plugin.now(), datetime)


def test_the_picture_of_the_area(
    make_plugin: MakePlugin, make_photo: MakePhoto
) -> None:
    photo = make_photo("hdmi", area=(600, 400))

    christmas(make_plugin).preprocess_photo(photo)

    with Image.open(photo.path) as made:
        assert (made.size, made.format) == ((600, 400), "PNG")


def test_nothing_out_of_the_season(
    make_plugin: MakePlugin, make_photo: MakePhoto
) -> None:
    photo = make_photo()
    before = photo.path.read_bytes()

    christmas(make_plugin, SUMMER).preprocess_photo(photo)

    assert photo.path.read_bytes() == before


def test_the_preview_on_any_day(make_plugin: MakePlugin, make_photo: MakePhoto) -> None:
    photo = replace(make_photo(), photo=None)
    before = photo.path.read_bytes()

    christmas(make_plugin, SUMMER).preprocess_photo(photo)

    assert photo.path.read_bytes() != before


def test_the_same_photo_the_same_look(make_plugin: MakePlugin) -> None:
    plugin = christmas(make_plugin)
    image = Image.new("RGB", (160, 100), GRAY)
    made = [plugin.make(image, (160, 100), settings(), IN_SEASON, "k") for _ in "ab"]
    assert made[0].tobytes() == made[1].tobytes()


def test_the_photo_inside_the_frame(make_plugin: MakePlugin) -> None:
    plugin = christmas(make_plugin, frame="inside", style="holly", greeting="0")
    plugin.config.set("countdown", "")
    image = Image.new("RGB", (200, 100), GRAY)

    made = plugin.make(image, (200, 100), settings(), IN_SEASON, "k")

    assert made.getpixel((100, 50)) == GRAY
    assert made.getpixel((100, 3)) == decor.WHITE  # the band, snow white


def test_the_lines(make_plugin: MakePlugin) -> None:
    plugin = christmas(make_plugin)
    assert plugin.lines(IN_SEASON, "en") == [
        "Merry Christmas",
        "7 days to Christmas Eve",
    ]
    plugin = christmas(make_plugin, greeting="0", christmas_day="25")
    assert plugin.lines(IN_SEASON, "en") == ["8 days to Christmas"]


@pytest.mark.parametrize(
    ("screen", "color", "expected"),
    [
        ("HDMI", "BW", decor.FULL),
        ("SPI", "7 colors", decor.FULL),
        ("SPI", "BW", decor.INKS["bw"]),
        ("SPI", "4 grays", decor.INKS["4 grays"]),
    ],
)
def test_the_inks_of_the_display(screen: str, color: str, expected: decor.Inks) -> None:
    chosen = settings(display_type=screen, epaper_color=color)
    assert _plugin.inks_of(chosen) == expected


def test_the_settings_of_the_conversion(
    make_plugin: MakePlugin, make_photo: MakePhoto, global_config: ConfigManager
) -> None:
    """The preview of another display: its settings, not the frame's."""
    global_config.set("epaper_color", "BW")
    preview = settings(display_type="HDMI", background_color="black")
    photo = replace(make_photo("hdmi", area=(300, 100)), config=preview)
    plugin = christmas(make_plugin, style="holly", greeting="0", countdown="")

    plugin.preprocess_photo(photo)

    with Image.open(photo.path) as made:
        assert made.convert("RGB").getpixel((2, 50)) == decor.BLACK


@pytest.mark.parametrize(
    ("background", "corner"),
    [("white", decor.WHITE), ("black", decor.BLACK), ("photo", None)],
)
def test_fitted_whole(background: str, corner: decor.Color | None) -> None:
    image = Image.new("RGB", (100, 100), (200, 20, 20))

    made = _plugin.fitted(image, (300, 100), background)

    assert made.size == (300, 100)
    assert made.getpixel((150, 50)) == (200, 20, 20)
    if corner is not None:
        assert made.getpixel((0, 0)) == corner


def test_fitted_cut() -> None:
    image = Image.new("RGB", (100, 100), (200, 20, 20))
    assert _plugin.fitted(image, (300, 100), "crop").getpixel((0, 0)) == (200, 20, 20)
    # auto: little cut (a square of 100 into 105 x 100) fills, much doesn't
    assert _plugin.fitted(image, (105, 100), "auto").getpixel((0, 0)) == (200, 20, 20)
    assert _plugin.cut((100, 100), (300, 100)) == 67


def test_countdowns_checked() -> None:
    _plugin.check_countdowns("new_year, christmas")
    with pytest.raises(ValueError, match="not a countdown: easter"):
        _plugin.check_countdowns("christmas,easter")


def test_older_epiframe_the_display(make_photo: MakePhoto) -> None:
    photo = make_photo(vertical=True)
    assert _plugin.area_of(replace(photo, area=None)) == (480, 800)
    assert _plugin.area_of(replace(photo, area=None, horizontal=True)) == (800, 480)


def test_a_jpeg_stays_a_jpeg(make_photo: MakePhoto, tmp_path: Path) -> None:
    photo = make_photo()
    jpeg = replace(photo, path=tmp_path / "photo.JPG")
    _plugin.save_picture(Image.new("RGB", (8, 8)), jpeg)
    with Image.open(jpeg.path) as made:
        assert made.format == "JPEG"


def test_read_through_imagemagick(make_photo: MakePhoto) -> None:
    photo = make_photo()
    photo.path.write_bytes(b"not for Pillow (HEIC)")
    magick = MagicMock()

    def convert(arguments: list[str]) -> str:
        assert arguments[:3] == [f"{photo.path}[0]", "-resize", "1600x960>"]
        Image.new("RGB", (40, 30), "red").save(arguments[-1])
        return ""

    magick.run.side_effect = convert
    image = _plugin.read_photo(replace(photo, image_magick=magick), (800, 480))

    assert image.size == (40, 30)
    assert list(photo.path.parent.glob("*_pillow.png")) == []
