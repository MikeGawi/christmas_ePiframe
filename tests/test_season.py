from datetime import date, datetime

import pytest

from christmas_ePiframe import season

BOTH = (season.CHRISTMAS, season.NEW_YEAR)


@pytest.mark.parametrize(
    ("today", "expected"),
    [
        (date(2026, 11, 30), False),
        (date(2026, 12, 1), True),
        (date(2026, 12, 31), True),
        (date(2027, 1, 6), True),
        (date(2027, 1, 7), False),
    ],
)
def test_a_season_over_the_new_year(today: date, expected: bool) -> None:
    assert season.in_season(today, "12-01", "01-06") is expected


def test_a_season_in_one_year() -> None:
    assert season.in_season(date(2026, 12, 10), "12-06", "12-26")
    assert not season.in_season(date(2026, 12, 27), "12-06", "12-26")


@pytest.mark.parametrize("value", ["1201", "12-32", "13-01", "xx-01"])
def test_a_wrong_day(value: str) -> None:
    with pytest.raises(ValueError):  # noqa: PT011 - int(), date() or our own
        season.parse_day(value)


def test_the_greeting() -> None:
    assert season.greeting(date(2026, 12, 26), "en") == "Merry Christmas"
    assert season.greeting(date(2026, 12, 27), "pl") == "Szczęśliwego Nowego Roku"
    assert season.greeting(date(2027, 1, 3), "de") == "Frohes neues Jahr"
    assert season.greeting(date(2026, 12, 1), "xx") == "Merry Christmas"


@pytest.mark.parametrize(
    ("now", "language", "day", "expected"),
    [
        (datetime(2026, 12, 17, 9), "en", 24, "7 days to Christmas Eve"),
        (datetime(2026, 12, 23, 9), "en", 24, "1 day to Christmas Eve"),
        (datetime(2026, 12, 24, 9), "en", 25, "1 day to Christmas"),
        (datetime(2026, 12, 22, 9), "pl", 24, "Jeszcze 2 dni do Wigilii"),
        (datetime(2026, 12, 23, 9), "pl", 24, "Jeszcze 1 dzień do Wigilii"),
        (datetime(2026, 12, 24, 9), "pl", 24, "Jeszcze 8 dni do Nowego Roku"),
        (datetime(2026, 12, 31, 18, 30), "pl", 24, "Jeszcze 6 godzin do Nowego Roku"),
        (datetime(2026, 12, 31, 21), "pl", 24, "Jeszcze 3 godziny do Nowego Roku"),
        (datetime(2026, 12, 31, 23, 30), "cs", 24, "Ještě 1 hodina do Nového roku"),
        (datetime(2026, 12, 29, 9), "cs", 24, "Ještě 3 dny do Nového roku"),
        (datetime(2026, 12, 2, 9), "cs", 25, "Ještě 23 dní do Vánoc"),
        (datetime(2027, 1, 2, 9), "en", 24, ""),
    ],
)
def test_the_countdown(now: datetime, language: str, day: int, expected: str) -> None:
    assert season.countdown(now, language, BOTH, day) == expected


def test_polish_forms() -> None:
    forms = ("dzień", "dni", "dni")
    polish = season.words("pl")
    assert [polish.count(n, ("a", "b", "c")) for n in (1, 2, 5, 12, 22, 25)] == [
        "1 a", "2 b", "5 c", "12 c", "22 b", "25 c",
    ]  # fmt: skip
    assert polish.count(23, forms) == "23 dni"


def test_one_countdown_only() -> None:
    before = datetime(2026, 12, 10, 9)
    assert season.countdown(before, "en", [season.NEW_YEAR], 24) == (
        "22 days to the New Year"
    )
    after = datetime(2026, 12, 26, 9)
    assert season.countdown(after, "en", [season.CHRISTMAS], 24) == ""
    assert season.countdown(before, "en", [], 24) == ""


def test_every_language_has_all_words() -> None:
    for words in season.WORDS.values():
        assert "{count}" in words.countdown
        assert "{target}" in words.countdown
