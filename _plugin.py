"""Christmas_ePiframe: festive frames round the photos in the Christmas season on
ePiframe (2.7+), drawn in code in the colors of the display: a fir garland with
baubles, a string of lights, snowflakes, a candy cane stripe or holly in the
corners, with a greeting and a countdown to Christmas and to the New Year.

The picture is made in ``preprocess_photo``, of the size of the photo in the
converted picture (``PhotoFile.area``): the frame goes round the photo area,
not under the strips of tiles, and the conversion only scales and dithers it.
The photo is fitted in as ePiframe would (``background_color``). Out of the
season the plugin leaves the photos as they are, so it can stay installed all
year; the preview (no photo of the library) shows the decor on any day.
"""

import hashlib
import random
from datetime import date, datetime
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from epiframe.config.property import ConfigProperty, PropertyType
from epiframe.display.options import DisplayType
from epiframe.plugins.base import PhotoFile, Settings
from epiframe.plugins.base import Plugin as PluginBase

from . import decor, season

RANDOM = "random"
STYLES = (*decor.STYLES, RANDOM)
EDGES, INSIDE = "edges", "inside"
FRAMES = (EDGES, INSIDE)
CROP, PHOTO, AUTO = "crop", "photo", "auto"
AUTO_CUT = 10  # percent of the photo the automatic background may cut (ePiframe)
BACKGROUNDS: dict[str, decor.Color] = {"black": decor.BLACK, "white": decor.WHITE}
BLUR_SCALE, BLUR_RADIUS, BLUR_DARKER = 16, 2, 0.85
READ_LARGER = 2  # a JPEG is decoded at most this many times the picture (fast)
JPEG_FORMATS = ("JPEG", "MPO")
QUALITY = 95
Size = decor.Size


class Plugin(PluginBase):
    name = "Christmas"
    author = "MikeGawi"
    description = "Festive frames round the photos in the Christmas season"
    site = "https://github.com/MikeGawi/christmas_ePiframe"
    info = "Offline; the font: Caveat (SIL Open Font License 1.1); LGPL-2.1"
    requires = "2.7"  # PhotoFile.area and .config

    def settings(self) -> list[ConfigProperty]:
        return [
            ConfigProperty("is_enabled", PropertyType.BOOLEAN),
            ConfigProperty("style", possible=STYLES),
            ConfigProperty("frame", possible=FRAMES),
            ConfigProperty("width", PropertyType.INTEGER, min_value=3, max_value=15),
            ConfigProperty("greeting", PropertyType.BOOLEAN),
            ConfigProperty(
                "countdown", not_empty=False, delimiter=",", check=check_countdowns
            ),
            ConfigProperty(
                "christmas_day",
                PropertyType.INTEGER,
                possible=[str(day) for day in season.CHRISTMAS_DAYS],
            ),
            ConfigProperty("season_start", check=season.parse_day),
            ConfigProperty("season_end", check=season.parse_day),
        ]

    def now(self) -> datetime:
        return datetime.now()

    def preprocess_photo(self, photo: PhotoFile) -> None:
        now = self.now()
        if photo.photo is not None and not self.in_season(now.date()):
            return
        settings = getattr(photo, "config", None) or self.global_config
        size = area_of(photo)
        made = self.make(read_photo(photo, size), size, settings, now, _key(photo))
        save_picture(made, photo)

    def in_season(self, today: date) -> bool:
        start, end = self.config.get("season_start"), self.config.get("season_end")
        return season.in_season(today, start, end)

    def make(
        self,
        image: Image.Image,
        size: Size,
        settings: Settings,
        now: datetime,
        key: str,
    ) -> Image.Image:
        """The picture of ``size``: the photo in the frame with the greeting;
        ``key``: the photo's seed of the random look (``""``: a new one)."""
        rng = random.Random(key or None)
        chosen = self.config.get("style")
        style = rng.choice(sorted(decor.STYLES)) if chosen == RANDOM else chosen
        inks = inks_of(settings)
        width = max(4, round(min(size) * self.config.getint("width") / 100))
        frame = decor.Frame(width, inks, rng)
        background = settings.get("background_color")
        if self.config.get("frame") == INSIDE:
            made = Image.new("RGB", size, decor.ground(style, inks))
            inner = (size[0] - 2 * width, size[1] - 2 * width)
            made.paste(fitted(image, inner, background), (width, width))
        else:
            made = fitted(image, size, background)
        decor.STYLES[style](made, frame)
        decor.card(made, self.lines(now, settings.get("language")), frame)
        return made

    def lines(self, now: datetime, language: str) -> list[str]:
        """The greeting and the countdown, as set."""
        wanted = {part.strip() for part in self.config.get("countdown").split(",")}
        day = self.config.getint("christmas_day")
        texts = [
            season.greeting(now.date(), language)
            if self.config.getint("greeting")
            else "",
            season.countdown(now, language, wanted, day),
        ]
        return [text for text in texts if text]


def inks_of(settings: Settings) -> decor.Inks:
    """The colors of the display (all of them on HDMI and 7 colors)."""
    if DisplayType.is_hdmi(settings.get("display_type")):
        return decor.FULL
    return decor.INKS.get(settings.get("epaper_color").lower(), decor.FULL)


def check_countdowns(value: str) -> None:
    """Raise ``ValueError`` on a countdown that isn't one."""
    wrong = [part for part in value.split(",") if part.strip() not in season.COUNTDOWNS]
    if wrong:
        raise ValueError(
            f"not a countdown: {', '.join(wrong)}; use {', '.join(season.COUNTDOWNS)}"
        )


def fitted(image: Image.Image, size: Size, background: str) -> Image.Image:
    """``image`` in ``size`` as ePiframe fits a photo: cut to fill it (crop; auto
    when little is cut), else whole on the blurred photo (photo, auto) or a color."""
    if background == AUTO:
        background = CROP if cut(image.size, size) <= AUTO_CUT else PHOTO
    if background == CROP:
        return ImageOps.fit(image, size, Image.Resampling.LANCZOS)
    if background == PHOTO:
        made = blurred(image, size)
    else:
        made = Image.new("RGB", size, BACKGROUNDS.get(background, decor.WHITE))
    whole = ImageOps.contain(image, size, Image.Resampling.LANCZOS)
    made.paste(whole, ((size[0] - whole.width) // 2, (size[1] - whole.height) // 2))
    return made


def cut(original: Size, size: Size) -> int:
    """The percent of ``original`` cut off when it fills ``size``."""
    ratio = (original[0] * size[1]) / (original[1] * size[0])
    return 100 - round(100 * min(ratio, 1 / ratio))


def blurred(image: Image.Image, size: Size) -> Image.Image:
    small = (max(1, size[0] // BLUR_SCALE), max(1, size[1] // BLUR_SCALE))
    blur = ImageOps.fit(image, small).filter(ImageFilter.GaussianBlur(BLUR_RADIUS))
    darker = ImageEnhance.Brightness(blur).enhance(BLUR_DARKER)
    return darker.resize(size, Image.Resampling.BILINEAR)


def _key(photo: PhotoFile) -> str:
    """The photo's own seed of the random look (``""``: not a photo of the
    library, e.g. a preview)."""
    if photo.photo is None:
        return ""
    name = f"{photo.photo.source}\n{photo.photo.id}"
    return hashlib.sha256(name.encode()).hexdigest()[:16]


def area_of(photo: PhotoFile) -> Size:
    """The size of the upright photo in the converted picture (before 2.7:
    the display)."""
    area: Size | None = getattr(photo, "area", None)
    if area:
        return area
    return (
        (photo.width, photo.height) if photo.horizontal else (photo.height, photo.width)
    )


def read_photo(photo: PhotoFile, size: Size) -> Image.Image:
    """The photo as RGB (a JPEG decoded smaller: fast on a Pi Zero); a file
    Pillow can't read (HEIC, RAW) through ImageMagick."""
    try:
        return _read(photo.path, size)
    except OSError:
        copy = photo.path.with_name(photo.path.stem + "_pillow.png")
        larger = f"{size[0] * READ_LARGER}x{size[1] * READ_LARGER}>"
        try:
            photo.image_magick.run([f"{photo.path}[0]", "-resize", larger, str(copy)])
            return _read(copy, size)
        finally:
            copy.unlink(missing_ok=True)


def _read(path: Path, size: Size) -> Image.Image:
    with Image.open(path) as image:
        image.draft("RGB", (size[0] * READ_LARGER, size[1] * READ_LARGER))
        return image.convert("RGB")


def save_picture(made: Image.Image, photo: PhotoFile) -> None:
    """``made`` in place of the photo: a JPEG as a JPEG, else a PNG (ImageMagick
    reads a file by its content, not by its name)."""
    found = Image.registered_extensions().get(photo.path.suffix.lower())
    if found in JPEG_FORMATS:
        made.save(photo.path, "JPEG", quality=QUALITY)
    else:
        made.save(photo.path, "PNG")
