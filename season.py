"""The season of the decor, the greeting and the countdowns, in the language of
the frame (``[General] language`` of ePiframe; English for another one).

The greeting is "Merry Christmas" until 26 December, then "Happy New Year". The
countdown goes to Christmas until its day (``christmas_day``: 24 December,
Christmas Eve, or 25), then to the New Year; in days, on 31 December in hours.
"""

from collections.abc import Callable, Collection
from dataclasses import dataclass
from datetime import date, datetime, timedelta

CHRISTMAS, NEW_YEAR = "christmas", "new_year"
COUNTDOWNS = (CHRISTMAS, NEW_YEAR)
CHRISTMAS_DAYS = (24, 25)
NEW_YEAR_FROM = 27  # December: the greeting of the New Year from this day
DECEMBER = 12
HOUR = timedelta(hours=1)

Forms = tuple[str, str, str]  # one, a few (2-4 in Polish and Czech), many


def _simple(count: int) -> int:
    return 0 if count == 1 else 2


def _slavic(count: int) -> int:
    """Polish: 2-4, 22-24, ... take the second form (not 12-14)."""
    if count == 1:
        return 0
    few = count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14)
    return 1 if few else 2


def _czech(count: int) -> int:
    if count == 1:
        return 0
    return 1 if count in (2, 3, 4) else 2


@dataclass(frozen=True)
class Words:
    christmas: str  # the greetings
    new_year: str
    countdown: str  # {count} (with its unit) and {target}
    eve: str  # the targets: 24 December, 25 December, the New Year
    day: str
    year: str
    days: Forms
    hours: Forms
    form: Callable[[int], int] = _simple

    def count(self, number: int, forms: Forms) -> str:
        return f"{number} {forms[self.form(number)]}"


WORDS = {
    "en": Words(
        "Merry Christmas",
        "Happy New Year",
        "{count} to {target}",
        "Christmas Eve",
        "Christmas",
        "the New Year",
        ("day", "days", "days"),
        ("hour", "hours", "hours"),
    ),
    "pl": Words(
        "Wesołych Świąt",
        "Szczęśliwego Nowego Roku",
        "Jeszcze {count} do {target}",
        "Wigilii",
        "Bożego Narodzenia",
        "Nowego Roku",
        ("dzień", "dni", "dni"),
        ("godzina", "godziny", "godzin"),
        _slavic,
    ),
    "de": Words(
        "Frohe Weihnachten",
        "Frohes neues Jahr",
        "Noch {count} bis {target}",
        "Heiligabend",
        "Weihnachten",
        "Neujahr",
        ("Tag", "Tage", "Tage"),
        ("Stunde", "Stunden", "Stunden"),
    ),
    "fr": Words(
        "Joyeux Noël",
        "Bonne année",
        "Encore {count} avant {target}",
        "le réveillon de Noël",
        "Noël",
        "le Nouvel An",
        ("jour", "jours", "jours"),
        ("heure", "heures", "heures"),
    ),
    "es": Words(
        "Feliz Navidad",
        "Feliz Año Nuevo",
        "{count} para {target}",
        "Nochebuena",
        "Navidad",
        "Año Nuevo",
        ("día", "días", "días"),
        ("hora", "horas", "horas"),
    ),
    "it": Words(
        "Buon Natale",
        "Felice Anno Nuovo",
        "Ancora {count} {target}",
        "alla Vigilia di Natale",
        "a Natale",
        "a Capodanno",
        ("giorno", "giorni", "giorni"),
        ("ora", "ore", "ore"),
    ),
    "nl": Words(
        "Prettige kerstdagen",
        "Gelukkig nieuwjaar",
        "Nog {count} tot {target}",
        "kerstavond",
        "Kerstmis",
        "Nieuwjaar",
        ("dag", "dagen", "dagen"),
        ("uur", "uur", "uur"),
    ),
    "pt": Words(
        "Feliz Natal",
        "Feliz Ano Novo",
        "{count} para {target}",
        "a véspera de Natal",
        "o Natal",
        "o Ano Novo",
        ("dia", "dias", "dias"),
        ("hora", "horas", "horas"),
    ),
    "cs": Words(
        "Veselé Vánoce",
        "Šťastný nový rok",
        "Ještě {count} do {target}",
        "Štědrého dne",
        "Vánoc",
        "Nového roku",
        ("den", "dny", "dní"),
        ("hodina", "hodiny", "hodin"),
        _czech,
    ),
}


def words(language: str) -> Words:
    return WORDS.get(language, WORDS["en"])


def parse_day(value: str) -> tuple[int, int]:
    """``MM-DD`` as (month, day); ``ValueError`` if it's no day of a year."""
    month, separator, day = value.strip().partition("-")
    if not separator:
        raise ValueError(f"not a day as MM-DD: {value!r}")
    date(2024, int(month), int(day))  # a leap year: 02-29 is a day
    return int(month), int(day)


def in_season(today: date, start: str, end: str) -> bool:
    """Whether ``today`` is between ``start`` and ``end`` (``MM-DD``, both
    included; a season may go over the New Year)."""
    day = (today.month, today.day)
    first, last = parse_day(start), parse_day(end)
    if first <= last:
        return first <= day <= last
    return day >= first or day <= last


def greeting(today: date, language: str) -> str:
    chosen = words(language)
    new_year = today.month != DECEMBER or today.day >= NEW_YEAR_FROM
    return chosen.new_year if new_year else chosen.christmas


def countdown(
    now: datetime, language: str, wanted: Collection[str], christmas_day: int
) -> str:
    """The countdown of ``wanted`` (of :data:`COUNTDOWNS`) shown ``now``: to
    Christmas until its day, then to the New Year (December only); ``""``:
    none."""
    if now.month != DECEMBER:
        return ""
    chosen = words(language)
    if CHRISTMAS in wanted and now.day < christmas_day:
        return _to_christmas(now, chosen, christmas_day)
    return _to_new_year(now, chosen) if NEW_YEAR in wanted else ""


def _to_christmas(now: datetime, chosen: Words, christmas_day: int) -> str:
    target = chosen.eve if christmas_day == CHRISTMAS_DAYS[0] else chosen.day
    count = chosen.count(christmas_day - now.day, chosen.days)
    return chosen.countdown.format(count=count, target=target)


def _to_new_year(now: datetime, chosen: Words) -> str:
    """In days; on 31 December in hours (rounded up: 1 at 23:30)."""
    midnight = datetime(now.year + 1, 1, 1, tzinfo=now.tzinfo)
    days = (midnight.date() - now.date()).days
    if days == 1:
        count = chosen.count(-((now - midnight) // HOUR), chosen.hours)
    else:
        count = chosen.count(days, chosen.days)
    return chosen.countdown.format(count=count, target=chosen.year)
