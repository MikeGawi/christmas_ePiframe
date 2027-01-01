"""The Christmas frames, drawn in code at the size of the picture: a fir garland
with baubles, a string of lights, snowflakes with a snow drift, a candy cane
stripe, holly in the corners; and the greeting on a card at the bottom.

The colors are those the display can show (:data:`INKS`: red and green on color
panels, grays or black and white on the others), each shape outlined in the
dark ink, so a white bauble or snowflake shows on a bright photo too. The
picture is dithered afterwards with the photo (the plugin draws before the
conversion).
"""

import math
import random
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from epiframe import fonts

Color = tuple[int, int, int]
Size = tuple[int, int]
Point = tuple[float, float]
Box = tuple[float, float, float, float]
Place = Callable[[float, float], Point]  # along an edge, into the picture

WHITE: Color = (255, 255, 255)
BLACK: Color = (0, 0, 0)
DARK_GRAY: Color = (85, 85, 85)  # the grays of a 4-gray e-Paper
LIGHT_GRAY: Color = (170, 170, 170)
FONT = Path(__file__).resolve().parent / "fonts" / "Caveat.ttf"


@dataclass(frozen=True)
class Inks:
    fir: Color
    fir_dark: Color
    red: Color
    gold: Color
    snow: Color
    dark: Color  # outlines, the wire of the lights
    night: Color  # round the snowflakes inside the frame
    lights: tuple[Color, ...]
    baubles: tuple[Color, ...]


FULL = Inks(
    fir=(46, 125, 60),
    fir_dark=(20, 80, 40),
    red=(200, 30, 40),
    gold=(235, 180, 40),
    snow=WHITE,
    dark=(30, 30, 30),
    night=(25, 45, 95),
    lights=((220, 40, 40), (245, 190, 40), (40, 110, 220), (60, 170, 80)),
    baubles=((200, 30, 40), (235, 180, 40), (40, 90, 200), WHITE),
)
INKS = {
    # black, white, red, yellow: no green, the fir is black
    "4 colors": Inks(
        BLACK, BLACK, (255, 0, 0), (255, 255, 0), WHITE, BLACK, BLACK,
        ((255, 0, 0), (255, 255, 0), WHITE), ((255, 0, 0), (255, 255, 0)),
    ),
    "bw+red": Inks(
        BLACK, BLACK, (255, 0, 0), WHITE, WHITE, BLACK, BLACK,
        ((255, 0, 0), WHITE), ((255, 0, 0), WHITE),
    ),
    "bw+yellow": Inks(
        BLACK, BLACK, BLACK, (255, 255, 0), WHITE, BLACK, BLACK,
        ((255, 255, 0), WHITE), ((255, 255, 0), WHITE),
    ),
    "4 grays": Inks(
        DARK_GRAY, BLACK, BLACK, LIGHT_GRAY, WHITE, BLACK, DARK_GRAY,
        (WHITE, LIGHT_GRAY), (LIGHT_GRAY, WHITE, BLACK),
    ),
    "bw": Inks(
        BLACK, BLACK, BLACK, WHITE, WHITE, BLACK, BLACK, (WHITE,), (WHITE, BLACK),
    ),
}  # fmt: skip


@dataclass(frozen=True)
class Frame:
    width: int  # of the band round the picture, in pixels
    inks: Inks
    rng: random.Random

    @property
    def line(self) -> int:
        return max(1, round(self.width / 14))


# ------------------------------------------------------------------ geometry


def edges(size: Size) -> Iterator[tuple[float, Place]]:
    """The four edges: their length and where a point ``along`` the edge and
    ``depth`` into the picture from it lies."""
    width, height = size
    yield width, lambda along, depth: (along, depth)
    yield width, lambda along, depth: (along, height - 1 - depth)
    yield height, lambda along, depth: (depth, along)
    yield height, lambda along, depth: (width - 1 - depth, along)


def corners(size: Size) -> Iterator[Place]:
    """The four corners: where a point ``right`` and ``down`` of the corner
    (into the picture) lies."""
    width, height = size
    yield lambda right, down: (right, down)
    yield lambda right, down: (width - 1 - right, down)
    yield lambda right, down: (right, height - 1 - down)
    yield lambda right, down: (width - 1 - right, height - 1 - down)


def _box(place: Place, first: Point, second: Point) -> tuple[float, ...]:
    """The box of two opposite corners given along an edge and into it."""
    (left, top), (right, bottom) = place(*first), place(*second)
    return (min(left, right), min(top, bottom), max(left, right), max(top, bottom))


def _dot(
    draw: ImageDraw.ImageDraw,
    center: Point,
    radius: float,
    fill: Color,
    pen: tuple[Color, int] | None = None,
) -> None:
    """A circle; ``pen``: its outline (color, width)."""
    x, y = center
    box = (x - radius, y - radius, x + radius, y + radius)
    outline, line = pen or (None, 0)
    draw.ellipse(box, fill, outline, line)


# -------------------------------------------------------------------- styles


def garland(image: Image.Image, frame: Frame) -> None:
    """Fir needles along the edges, baubles hanging in them."""
    draw, width, rng, inks = ImageDraw.Draw(image), frame.width, frame.rng, frame.inks
    step = max(2.0, width / 6)
    for length, place in edges(image.size):
        for index in range(int(length / step) + 1):
            along = index * step
            for _ in range(5):
                angle = rng.uniform(0, math.tau)
                reach = width * rng.uniform(0.25, 0.5)
                start = place(along, width / 2)
                end = place(along + math.cos(angle) * reach,
                            width / 2 + math.sin(angle) * reach)  # fmt: skip
                color = rng.choice((inks.fir, inks.fir_dark))
                draw.line((start, end), color, frame.line + 1)
    for length, place in edges(image.size):
        _baubles(draw, length, place, frame)


def _baubles(
    draw: ImageDraw.ImageDraw, length: float, place: Place, frame: Frame
) -> None:
    width, rng, inks = frame.width, frame.rng, frame.inks
    spacing = width * 2.4
    for index in range(1, int(length / spacing)):
        along = index * spacing + rng.uniform(-0.3, 0.3) * width
        radius = width * rng.uniform(0.2, 0.28)
        center = place(along, width * 0.55)
        color = rng.choice(inks.baubles)
        _dot(draw, center, radius, color, (inks.dark, frame.line))
        x, y = center
        glint = (x - radius * 0.35, y - radius * 0.35)
        _dot(draw, glint, max(1.0, radius * 0.18), WHITE)


def lights(image: Image.Image, frame: Frame) -> None:
    """A wire sagging between hooks along the edges, a bulb at each sag."""
    draw, width, rng, inks = ImageDraw.Draw(image), frame.width, frame.rng, frame.inks
    span = width * 1.5
    start = rng.randrange(len(inks.lights))
    for length, place in edges(image.size):
        wire = [
            place(along, width * (0.25 + 0.2 * abs(math.sin(math.pi * along / span))))
            for along in range(0, int(length) + 1, max(1, round(width / 8)))
        ]
        draw.line(wire, inks.dark, frame.line + 1)
        for index in range(int(length / span)):
            along = (index + 0.5) * span
            color = inks.lights[(start + index) % len(inks.lights)]
            _bulb(draw, place, along, color, frame)


def _bulb(
    draw: ImageDraw.ImageDraw, place: Place, along: float, color: Color, frame: Frame
) -> None:
    width, inks = frame.width, frame.inks
    top = width * 0.42
    socket = _box(
        place, (along - width * 0.08, top), (along + width * 0.08, top + width * 0.12)
    )
    bulb = _box(
        place,
        (along - width * 0.18, top + width * 0.08),
        (along + width * 0.18, top + width * 0.68),
    )
    draw.ellipse(bulb, color, inks.dark, frame.line)
    draw.rectangle(socket, inks.dark)


def snowflakes(image: Image.Image, frame: Frame) -> None:
    """Snowflakes thicker at the edges, a snow drift along the bottom."""
    draw, width, rng = ImageDraw.Draw(image), frame.width, frame.rng
    for length, place in edges(image.size):
        for _ in range(int(length / width * 2.4)):
            center = place(rng.uniform(0, length), width * rng.random() ** 1.5)
            radius = width * rng.uniform(0.18, 0.42)
            _flake(draw, center, radius, rng.uniform(0, math.pi / 3), frame)
    _drift(draw, image.size, frame)


def _flake(
    draw: ImageDraw.ImageDraw, center: Point, radius: float, turn: float, frame: Frame
) -> None:
    lines = []
    x, y = center
    for arm in range(6):
        angle = turn + arm * math.pi / 3
        tip = (x + math.cos(angle) * radius, y + math.sin(angle) * radius)
        lines.append((center, tip))
        branch = (
            x + math.cos(angle) * radius * 0.55,
            y + math.sin(angle) * radius * 0.55,
        )
        for side in (-1, 1):
            turned = angle + side * math.pi / 4
            end = (branch[0] + math.cos(turned) * radius * 0.35,
                   branch[1] + math.sin(turned) * radius * 0.35)  # fmt: skip
            lines.append((branch, end))
    thin = max(1, round(radius / 7))
    for color, line in ((frame.inks.dark, thin + 2), (frame.inks.snow, thin)):
        for segment in lines:
            draw.line(segment, color, line)


def _drift(draw: ImageDraw.ImageDraw, size: Size, frame: Frame) -> None:
    width, height = size
    hills = [
        (along, height - 1 + frame.width * frame.rng.uniform(0.1, 0.5),
         frame.width * frame.rng.uniform(0.7, 1.1))
        for along in range(0, width + frame.width, max(1, frame.width))
    ]  # fmt: skip
    for x, y, radius in hills:
        _dot(draw, (x, y), radius + frame.line + 1, frame.inks.dark)
    for x, y, radius in hills:
        _dot(draw, (x, y), radius, frame.inks.snow)


def candy(image: Image.Image, frame: Frame) -> None:
    """A band of the stripes of a candy cane round the picture."""
    size, width, inks = image.size, frame.width, frame.inks
    stripes = Image.new("RGB", size, inks.snow)
    draw = ImageDraw.Draw(stripes)
    period, height = width, size[1]
    for left in range(-height, size[0] + height, period):
        half = left + period / 2
        shape = [(left, 0), (half, 0), (half - height, height), (left - height, height)]
        draw.polygon(shape, inks.red)
    band = Image.new("L", size, 255)
    inner = (width, width, size[0] - 1 - width, size[1] - 1 - width)
    ImageDraw.Draw(band).rectangle(inner, 0)
    image.paste(stripes, (0, 0), band)
    ImageDraw.Draw(image).rectangle(inner, None, inks.dark, frame.line)


def holly(image: Image.Image, frame: Frame) -> None:
    """Three holly leaves and the berries in each corner."""
    draw, width, rng, inks = ImageDraw.Draw(image), frame.width, frame.rng, frame.inks
    for place in corners(image.size):
        root = (width * 0.7, width * 0.7)
        for angle in (-0.15, math.pi / 4, math.pi / 2 + 0.15):
            turned = angle + rng.uniform(-0.15, 0.15)
            _leaf(draw, place, root, turned, frame)
        for right, down in ((0.5, 0.95), (0.95, 0.5), (0.9, 0.95)):
            center = place(width * right, width * down)
            _dot(draw, center, width * 0.2, inks.red, (inks.dark, frame.line))
            x, y = center
            _dot(draw, (x - width * 0.06, y - width * 0.06), width * 0.05, WHITE)


def _leaf(
    draw: ImageDraw.ImageDraw, place: Place, root: Point, angle: float, frame: Frame
) -> None:
    """A spiky leaf from ``root`` (from the corner) at ``angle``."""
    length = frame.width * 2.4
    along = (math.cos(angle), math.sin(angle))
    across = (-along[1], along[0])
    spikes = 5

    def point(part: float, side: float) -> Point:
        reach = math.sin(math.pi * part) * length * 0.22 * side
        forward = part * length
        x = root[0] + along[0] * forward + across[0] * reach
        return place(x, root[1] + along[1] * forward + across[1] * reach)

    edge = [point(step / (2 * spikes), 1.0 if step % 2 else 0.7)
            for step in range(2 * spikes + 1)]  # fmt: skip
    back = [point(step / (2 * spikes), -1.0 if step % 2 else -0.7)
            for step in range(2 * spikes, -1, -1)]  # fmt: skip
    draw.polygon(edge + back, frame.inks.fir, frame.inks.dark, frame.line)
    draw.line((point(0, 0), point(1, 0)), frame.inks.fir_dark, frame.line)


STYLES: dict[str, Callable[[Image.Image, Frame], None]] = {
    "garland": garland,
    "lights": lights,
    "snowflakes": snowflakes,
    "candy": candy,
    "holly": holly,
}


def ground(style: str, inks: Inks) -> Color:
    """The color of the band round a photo inside the frame."""
    return {"lights": inks.dark, "snowflakes": inks.night}.get(style, inks.snow)


# ------------------------------------------------------------------ greeting


def card(image: Image.Image, lines: Sequence[str], frame: Frame) -> None:
    """The greeting (the first line, handwritten) and the countdown on a white
    card in the middle of the bottom edge."""
    if not lines:
        return
    draw, width, inks = ImageDraw.Draw(image), frame.width, frame.inks
    big = ImageFont.truetype(FONT, max(18, round(width * 0.95)))
    small = fonts.text_font(max(13, round(width * 0.42)))
    texts = list(zip(lines, (big, small), strict=False))
    boxes = [draw.textbbox((0, 0), text, font, "la") for text, font in texts]
    gap, padding = round(width * 0.12), round(width * 0.3)
    left, top, right, bottom = _card_box(image.size, boxes, gap, padding, width)
    border = max(2, frame.line + 1)
    draw.rounded_rectangle(
        (left, top, right, bottom), padding, inks.snow, inks.red, border
    )
    y = top + padding
    colors = (inks.red, inks.dark)[: len(texts)]
    for (text, font), box, color in zip(texts, boxes, colors, strict=True):
        draw.text((image.size[0] / 2, y - box[1]), text, color, font, "ma")
        y += box[3] - box[1] + gap


def _card_box(
    size: Size, boxes: Sequence[Box], gap: int, padding: int, width: int
) -> tuple[float, float, float, float]:
    """The card of the texts of ``boxes``, a bit above the bottom edge."""
    inner = max(box[2] - box[0] for box in boxes)
    height = sum(box[3] - box[1] for box in boxes) + gap * (len(boxes) - 1)
    right, bottom = size[0] / 2 + inner / 2 + padding, size[1] - width * 0.35
    return right - inner - 2 * padding, bottom - height - 2 * padding, right, bottom
