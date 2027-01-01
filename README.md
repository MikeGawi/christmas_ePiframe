<img src="https://github.com/MikeGawi/christmas_ePiframe/blob/master/assets/christmas.png" width="800">

# Christmas_ePiframe

<img src="https://raw.githubusercontent.com/MikeGawi/christmas_ePiframe/badges/tests.svg" alt="tests"> <img src="https://raw.githubusercontent.com/MikeGawi/christmas_ePiframe/badges/coverage.svg" alt="coverage"> <img src="https://raw.githubusercontent.com/MikeGawi/christmas_ePiframe/badges/ruff.svg" alt="ruff"> <img src="https://raw.githubusercontent.com/MikeGawi/christmas_ePiframe/badges/mypy.svg" alt="mypy"> <img src="https://raw.githubusercontent.com/MikeGawi/christmas_ePiframe/badges/epiframe.svg" alt="ePiframe">

Puts festive frames round the photos of [ePiframe](https://github.com/MikeGawi/ePiframe) in the Christmas season:
a fir garland with baubles, a string of lights, snowflakes with a snow drift, a candy cane stripe or holly in the
corners. A card at the bottom has the greeting and a countdown to Christmas and to the New Year, in the language of
the frame. Everything is drawn in code, in the colors of the display. Out of the season the photos are left as they
are, so the plugin can stay installed all year. No external service.

This plugin has been created with the [ePiframe_plugin](https://github.com/MikeGawi/ePiframe_plugin) template.

## Requirements

* [ePiframe](https://github.com/MikeGawi/ePiframe) 2.7 or newer (the size of the photo and the settings of the
  conversion for the plugins). An older ePiframe doesn't load the plugin and says so in the log and on the *Plugins*
  page.
* Nothing else to install.

## How it works

<img src="https://github.com/MikeGawi/christmas_ePiframe/blob/master/assets/epaper.png" width="800">

* The frame is drawn **before the conversion for the display**, at the size the photo takes on the display (without
  the strips of tiles, the outside of the photo area and the safe margins kept by the photo): it goes round the photo,
  not under the tiles. The conversion then only scales and dithers it, so the frame gets dithered with the photo.
* The photo is fitted in as ePiframe fits it (`background_color`: cut to fill with `crop`, whole on the blurred photo
  or on a color otherwise; `auto` as in ePiframe).
* **The styles:** `garland`, `lights`, `snowflakes`, `candy`, `holly`, or `random` (one of them for each photo). A photo
  always gets the same style and the same places of the baubles and snowflakes, so it looks the same when it is shown
  again.
* **The frame:** `edges` lays the decor over the edges of the photo (the photo keeps its size); `inside` makes the
  photo smaller inside a band (white, dark behind the lights, night blue behind the snowflakes), as in a mat.
* **The colors** are those of the display: red, green and gold on HDMI and 7 colors; red and yellow with black on
  4 colors; red or yellow with black and white on BW+Red and BW+Yellow; grays on 4 grays; black and white on BW. Every
  shape is outlined, so white baubles and snowflakes show on a bright photo too.
* **The greeting:** "Merry Christmas", from 27 December "Happy New Year", handwritten, in the language of ePiframe
  (English, Polish, German, French, Spanish, Italian, Dutch, Portuguese, Czech; English for another one).
* **The countdown** (December only): to Christmas until its day (`christmas_day`: 24, Christmas Eve, or 25), then to
  the New Year, in days, on 31 December in hours ("7 days to Christmas Eve", "Jeszcze 2 dni do Wigilii", "6 hours to
  the New Year"). The text changes with the photo: a frame that changes the photo once a day shows the day's count.
* **The season:** `season_start` to `season_end` (1 December to 6 January by default). The previews of the WebUI
  (*Plugins → Preview*, `epiframe preview`) show the decor on any day.
* The tiles, the weather and the photo info stamps are put over the picture as usual.

## Installation

On ePiframe 2.7 or newer: *Plugins - Install* in the WebUI (the service restarts by itself after a short countdown).

By hand, on working ePiframe:

* Clone to ePiframe plugins path:
	```
	cd <ePiframe path>/plugins
	git clone https://github.com/MikeGawi/christmas_ePiframe christmas_ePiframe
	```

OR

* Download and extract:
	```
	cd <ePiframe path>/plugins
	wget -q https://github.com/MikeGawi/christmas_ePiframe/archive/master.zip -O christmas_ePiframe.zip
	unzip christmas_ePiframe.zip
	mv christmas_ePiframe-master christmas_ePiframe
	rm christmas_ePiframe.zip
	```

With the ePiframe DEB package the plugins folder is */var/lib/epiframe/plugins* (owned by the `epiframe` user:
`cd /var/lib/epiframe/plugins` and `sudo -u epiframe git clone ...`).

The plugin folder name must stay a valid Python name (letters, digits, `_`), e.g. `christmas_ePiframe`: ePiframe
skips plugins in folders with dashes or dots.

## Configuration

* Configure with the file [*config.cfg*](https://github.com/MikeGawi/christmas_ePiframe/blob/master/config.cfg) inside
  *ePiframe_path/plugins/christmas_ePiframe*

OR

* In ePiframe WebUI (if enabled) under *Plugins - Christmas*

| Entry | Default | |
|-------|---------|---|
| `is_enabled` | `0` | Turn the plugin on |
| `style` | `random` | `garland`, `lights`, `snowflakes`, `candy`, `holly` or `random` (one of them for each photo) |
| `frame` | `edges` | `edges` (over the edges of the photo) or `inside` (the photo smaller inside the frame) |
| `width` | `8` | The width of the frame, in percent of the shorter side of the photo (3 - 15) |
| `greeting` | `1` | The greeting on the card at the bottom |
| `countdown` | `christmas,new_year` | The countdowns under the greeting: `christmas`, `new_year` (comma separated; empty: none) |
| `christmas_day` | `24` | The day of Christmas the countdown goes to: `24` (Christmas Eve) or `25` |
| `season_start` | `12-01` | The first day of the season (MM-DD) |
| `season_end` | `01-06` | The last day of the season (MM-DD) |

Check the configuration with `epiframe check-config`. *Plugins → Preview* in the WebUI (or `epiframe preview`) shows
the frame on other kinds of display.

## Development

The tests run in the ePiframe environment (a checkout of ePiframe 2.7 or newer, set up with `uv sync`; the test
fixtures are in `epiframe.plugins.testing`):

```
cd <ePiframe checkout>/plugins
git clone https://github.com/MikeGawi/christmas_ePiframe christmas_ePiframe
cd christmas_ePiframe
uv run --project ../.. ruff check . && uv run --project ../.. ruff format --check .
uv run --project ../.. pytest --cov
(cd .. && uv run --project .. mypy --config-file christmas_ePiframe/pyproject.toml -p christmas_ePiframe)
```

The [workflow](.github/workflows/plugin.yml) runs the same on every push and pull request (the shared workflow of
[ePiframe_plugin](https://github.com/MikeGawi/ePiframe_plugin/blob/master/docs/SETUP.md#ci-and-badges)) and keeps
the badges up to date.

## Credits

* The handwriting font: [Caveat](https://github.com/googlefonts/caveat), © 2014 The Caveat Project Authors, SIL Open
  Font License 1.1 ([fonts/OFL.txt](fonts/OFL.txt)).
* The photo of the sample pictures (only in `assets/`, not in the plugin): NASA/Danny Nowlin,
  [NASA Stennis Becomes Winter Wonderland](https://images.nasa.gov/details/SSC-20250123-s00064).

## License

[LGPL-2.1](LICENSE), the font as in *Credits*. The countdown is written in Noto Sans, the font of ePiframe.
