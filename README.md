# The World in One Day — Thursday 3 December 2026

[![make.fun · news-image-20261203](https://make.fun/badge/news-image-20261203.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![rank](https://make.fun/badge/news-image-20261203/Huntter12/news-image-20261203-entry-v2/rank.svg)](https://make.fun/bounty/news-image-20261203/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![reward](https://make.fun/badge/news-image-20261203/Huntter12/news-image-20261203-entry-v2/reward.svg)](https://make.fun/bounty/news-image-20261203?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261203)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**news-image-20261203 · v2** — a newspaper front page that sums up
Thursday 3 December 2026 in one image: **35 verified stories, 8
regions, 23 drawn scenes** (3 pictured leads + 20 pictured briefs),
plus a 12-item "ALSO TODAY" strip, a pin map, and a DATE CHECK box.

![entry](entry.png)

## What is on the page

- **Leads:** Kim Jong Un arrives in Beijing by armoured train for his
  first state visit to China in 15 years · Warren Buffett dies aged 96
  · a magnitude 7.5 earthquake strikes near Alaska's Aleutian Islands.
- **The day in twenty:** the UN war-crimes finding on Lebanon, 224
  migrants dead off Mauritania, strikes on Kyiv, Michael Caine dies,
  the House votes 419–4 to force out Epstein files, Iran–Starlink,
  India's Delimitation Bill, Brent above $96, the California storm,
  the India–NZ Test draw, two MSF staff killed in Gaza, settlers
  torching West Bank churches, 41 elephants dead in the Kalahari, the
  La Paz transport strike, French poverty at its highest since 1996,
  Japan's PMI at a six-month low, eurozone joblessness at 6.6%, the US
  threatening UN food-agency funds, Cyprus joining Schengen, and
  South Africa's ODI win in Bangladesh.
- **Also today:** twelve more verified one-liners, from the Barcelona
  blaze to UNESCO heritage status for Jerusalem bread.
- **DATE CHECK:** items that are *not* 3 December news (the Estonia
  border closure, the Mexico quake, the Myanmar bus crash, the
  Wallis Annenberg crossing opening, and more) are labelled with
  their true dates instead of being presented as today's news.

Every story carries a named source (Reuters, AP, BBC, AFP, KCNA,
UN, USGS, NWS, Washington Post, The Hindu, ESPNcricinfo, and others)
and a badge: CONFIRMED = official count or several outlets,
REPORTED = a named outlet. The full verified list, with sources and
the stories deliberately cut for space, is in [stories.md](stories.md).

## How it is made

`build.py` (stdlib + Pillow) draws the whole page in code — every
scene is painted by hand, no AI images, no network at render time.
`main.py` (stdlib only) copies the rendered `entry.png` to the output
directory. The program runs twice and writes byte-identical files.

```sh
python3 build.py   # renders entry.png (1024x1024, deterministic)
python3 main.py    # copies entry.png to $MAKEFUN_OUTPUT_DIR
```

## Assumptions

- The day's news is the events that happened, or were first
  reported, on Thursday 3 December 2026 in any time zone.
- Region counts follow the story's dateline; the India–New Zealand
  Test counts as Oceania (New Zealand), and the November climate
  figure counts as global.
- Map pins are hand-placed for legibility; the Europe & the Med
  inset magnifies the eight pins that would otherwise collide.

## License

MIT — see [LICENSE](LICENSE).
