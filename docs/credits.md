# Artwork, credits and licensing

[Home](../README.md) · [Theme gallery](themes.md) · [Installation](installation.md) · [Source manifest](../rice/.config/rice/walls.manifest)

## What ships with the repo

The manifest lists **115 wallpaper files**. 73 are bundled, 19 have Wallhaven fetch recipes and 23 need manual installation. The gallery images are compressed desktop previews with overlays. Use the source files for your actual wallpaper.

| Restore method | How it works |
|---|---|
| Bundled | `rice-walls --install-bundled` copies missing artwork from the theme folders. Atmosphere includes all 40 scenes. Perilune, Shortwave and Lamplight have both defaults. Gulf 917, Vermeer, Bauhaus, Karesansui, Sumi and Yozakura include all their light and dark options. Phosphor includes two alternate charts. |
| Fetch | `rice-walls --fetch --theme dune` restores missing files with bundled or Wallhaven recipes. Review the source and its terms first. |
| Manual | Place your local image under `~/Pictures/walls/<slug>/<mode>/`. Use the filename listed in the manifest. A source link alone does not enable automatic fetching. |

Run `rice-walls --check` for a report on missing files and dimensions. The tables list each path relative to its theme folder. The gallery uses the first image in each mode. A few manual entries have artist credits but no source URL in the manifest.

## Attribution

- The 25 wallpapers for Gulf 917, Vermeer, Bauhaus, Karesansui, Sumi and Yozakura were generated with OpenAI image generation and scaled to 2560 × 1440 for the desktop. The Vermeer scenes are new compositions inspired by Dutch painting.
- The [Perilune relief renderer](../rice/.config/rice/themes/perilune/README.md) uses the [NASA SVS CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/) by Ernie Wright, with LRO imagery from the LROC team at Arizona State University and LOLA elevations from NASA Goddard. The lighting, orbit and scale are illustrative.
- Lamplight uses original theme artwork. The bundled Phosphor charts are identified in the local artwork notes. The gallery fits the images to 16∶9 and adds desktop controls. The Night Riviera night photographs were also darkened.
- The power menu credits [HyDE](https://github.com/prasanthrangan/hyprdots) for Attached and Grid and [HyprNova](https://github.com/zDyant/HyprNova) for Cards. The [Telegram palette](../telegram/.local/share/rice/telegram-base.tdesktop-palette) is an upstream reference.
- The desktop and documentation were developed with AI assistance. Screenshots and recordings use the local application components and staged examples. [How to reproduce the gallery](contributing.md#regenerate-the-gallery).

## Licensing

The repository has no top-level license file. The [SDDM metadata](../system/sddm/themes/rice/metadata.desktop) lists MIT for that component. Third-party artwork, fonts and logos have their own terms. Source and credit details below come from the manifest and local wallpaper notes. Check the linked originals for terms before reusing images.

### Perilune

[Preview](themes.md#perilune) · `~/Pictures/walls/perilune/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-selenography.jpg` | Bundled | [Bundled artwork](../rice/.config/rice/themes/perilune/wallpapers/light/01-selenography.jpg) · Perilune, near-side relief. NASA SVS CGI Moon Kit. |
| `dark/01-earthshine.jpg` | Bundled | [Bundled artwork](../rice/.config/rice/themes/perilune/wallpapers/dark/01-earthshine.jpg) · Perilune, earthshine. NASA SVS CGI Moon Kit. |

### Shortwave

[Preview](themes.md#shortwave) · `~/Pictures/walls/shortwave/`

Both scenes were generated with OpenAI image generation and scaled to 2560 × 1440. The morning image uses the night scene as its reference.

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-morning-session.webp` | Bundled | [Morning Session](../rice/.config/rice/themes/shortwave/wallpapers/light/01-morning-session.webp) |
| `dark/01-after-midnight.webp` | Bundled | [After Midnight](../rice/.config/rice/themes/shortwave/wallpapers/dark/01-after-midnight.webp) |

### Lamplight

[Preview](themes.md#lamplight) · `~/Pictures/walls/lamplight/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-lamplight-morning.jpg` | Bundled | [Bundled artwork](../rice/.config/rice/themes/lamplight/wallpapers/light/01-lamplight-morning.jpg) · Original artwork for Lamplight |
| `dark/01-lamplight-moonrise.jpg` | Bundled | [Bundled artwork](../rice/.config/rice/themes/lamplight/wallpapers/dark/01-lamplight-moonrise.jpg) · Original artwork for Lamplight |

### Gruvbox

[Preview](themes.md#gruvbox) · `~/Pictures/walls/gruvbox/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-gruvbox-autumn-mist.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/l3g26l>) · Misty red autumn trees on a foggy morning. |
| `light/02-gruvbox-retro-pilot.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/lm73rl>) · Retro illustration of a pilot in an orange suit on cream. |
| `dark/01-gruvbox-campfire-embers.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/5djkx1>) · Campfire flames and embers on charcoal. |
| `dark/02-gruvbox-solar-system.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/pokg2e>) · Flat solar system diagram in warm colours on charcoal. |

### Night Riviera

[Preview](themes.md#night-riviera) · `~/Pictures/walls/night-riviera/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-night-riviera-lostwithiel.jpg` | Manual | [Commons](<https://commons.wikimedia.org/wiki/File:Night_Riviera_sleeper_at_Lostwithiel_station_-_geograph.org.uk_-_8397498.jpg>) · "Night Riviera sleeper at Lostwithiel station" — Gareth James · [CC BY-SA 2.0](https://creativecommons.org/licenses/by-sa/2.0/) |
| `light/02-night-riviera-nameplate.jpg` | Manual | [Commons](<https://commons.wikimedia.org/wiki/File:The_first_night_of_the_Night_Riviera_train.jpg>) · "The first night of the Night Riviera train" — Paul Smith (Romfordian) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) |
| `dark/01-night-riviera-paddington.jpg` | Manual | [Commons](<https://commons.wikimedia.org/wiki/File:Night_Riviera_Sleeper_train_at_Paddington.jpg>) · "Night Riviera Sleeper train at Paddington" — Tom Corser · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |
| `dark/02-night-riviera-departure-board.jpg` | Manual | [Commons](<https://commons.wikimedia.org/wiki/File:Sleeper_train_departure_board.jpg>) · "Sleeper train departure board" — Tom Corser · [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) |

### Phosphor

[Preview](themes.md#phosphor) · `~/Pictures/walls/phosphor/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-phosphor-lab-desk.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/m9eo2m>) · Vintage computer on a sunlit lab desk by a window. |
| `light/02-phosphor-chart.jpg` | Bundled | [Bundled artwork](../rice/.config/rice/themes/phosphor/wallpapers/light/02-phosphor-chart.jpg) · A teal oscilloscope trace on ivory chart paper. |
| `dark/01-phosphor-green-glass.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/je1vgq>) · Green ASCII figure on phosphor-green terminal glass. |
| `dark/02-phosphor-scope.jpg` | Bundled | [Bundled artwork](../rice/.config/rice/themes/phosphor/wallpapers/dark/02-phosphor-scope.jpg) · A glowing mint trace on dark oscilloscope glass. |

### Blueprint

[Preview](themes.md#blueprint) · `~/Pictures/walls/blueprint/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-blueprint-stairs.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/architectural-drawings-of-curved-stairs-and-structures-1i1ncG9x1CE>) · "Architectural drawings of curved stairs" — Amsterdam City Archives |
| `light/02-blueprint-desk.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/architectural-blueprints-with-drafting-tools-Yn8D5B8C-eY>) · "Architectural blueprints with drafting pencils, ruler and tube" — Lucas Kepner |
| `dark/01-blueprint-wireframe.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/website-wireframe-sketches-on-blue-_dJCBtdUu74>) · "Hand-drawn wireframe sketches on blue" — Compagnons |
| `dark/02-blueprint-uboat.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/4lqpdl>) · Submarine blueprint on dark navy drafting paper. |

### Marginalia

[Preview](themes.md#marginalia) · `~/Pictures/walls/marginalia/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-marginalia-open-book.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/an-open-book-sitting-on-top-of-a-wooden-table--ge8TGfoSk8>) · "An open book on a wooden table" — Mario Amé |
| `light/02-marginalia-reading-room.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/9m1358>) · Daylit library reading room with green lamps. |
| `dark/01-marginalia-candle-shelves.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/1jwoqv>) · Candlelit library shelves with ladders. |
| `dark/02-marginalia-library.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/a-room-filled-with-lots-of-books-and-a-chandelier-HsHybQQHgWo>) · "A library room filled with books and a chandelier" — Anastasia Meraki |

### Atmosphere

[Preview](themes.md#atmosphere) · [Daylight prints](../rice/.config/rice/themes/atmosphere/wallpapers/light/) · [Night prints](../rice/.config/rice/themes/atmosphere/wallpapers/dark/)

All 40 Cape Meridian scenes are original procedural illustrations. The [renderer](../scripts/atmosphere_art.py) draws each scene from the same coastal geography. Weather data by [Open-Meteo](https://open-meteo.com/), location search data by [GeoNames](https://www.geonames.org/). The panel screenshot uses sample readings.

### Abyssal

[Preview](themes.md#abyssal) · `~/Pictures/walls/abyssal/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-abyssal-shore.jpg` | Manual | [Commons](<https://commons.wikimedia.org/wiki/File:Beach_Life_(Unsplash).jpg>) · "Beach Life" — Unsplash CC0 1.0 (public domain dedication) |
| `light/02-abyssal-lagoon.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/28wp5m>) · Aerial turquoise lagoon with a white sand island. |
| `dark/01-abyssal-jellyfish.jpg` | Manual | [Commons](<https://commons.wikimedia.org/wiki/File:Lion%27s_mane_jellyfish_in_Gullmarn_fjord_at_S%C3%A4mstad_8_-_edited.jpg>) · "Lion's mane jellyfish in Gullmarn fjord at Sämstad 8" (edited) CC0 1.0 (public domain dedication) |
| `dark/02-abyssal-whale-shark.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/2y71ry>) · A whale shark in deep blue water. |

### Alpenglow

[Preview](themes.md#alpenglow) · `~/Pictures/walls/alpenglow/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-alpenglow-ridge.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/mountain-ranges-covered-in-snow-ePpaQC2c1xA>) · "Snow-covered mountain range at first light" — Jerry Zhang |
| `light/02-alpenglow-glacier.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/bright-blue-glacier-ice-formations-Gm1U36tpL1Y>) · "Jagged blue ice formations of a glacier above calm water" — Pablo Lopez |
| `dark/01-alpenglow-moon.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/a-full-moon-rising-over-a-snowy-mountain-a1BlhTu0lMI>) · "A full moon rising over a snowy mountain" — Mateusz Klein |
| `dark/02-alpenglow-aurora.jpg` | Manual | [Unsplash](<https://unsplash.com/photos/aurora-borealis-over-snow-capped-mountains-and-starry-sky-2vVhfhbj5-s>) · "Aurora borealis over snow-capped mountains and starry sky" — Jonny Gios |

### Dune

[Preview](themes.md#dune) · `~/Pictures/walls/dune/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-dune-pale-erg.jpg` | Manual | [Wallhaven](<https://wallhaven.cc/w/nmlgd9>) · Pale sand dunes under a hazy sky. |
| `light/02-dune-golden-ridge.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/g7rdzq>) · Sunlit golden dune ridge under a clear blue sky. |
| `dark/01-dune-milky-way-dunes.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/5ydwp7>) · The Milky Way over dark desert dunes. |
| `dark/02-dune-milky-way-erg.jpg` | Manual | [Wallhaven](<https://wallhaven.cc/w/jewvlw>) · Desert rock formations under the Milky Way. |

### Provence

[Preview](themes.md#provence) · `~/Pictures/walls/provence/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-provence-shasta-lavender.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/nekygk>) · Lavender rows under a snowy mountain in pastel evening light. |
| `light/02-provence-lavender-sky.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/nz55dw>) · Lavender field under a bright cloudy sky. |
| `dark/01-provence-heath-twilight.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/gpjk37>) · Violet heath and a sand track under a pink and indigo twilight sky. |
| `dark/02-provence-misty-dawn.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/p8kyvm>) · Misty purple heath with a lone tree at sunrise. |

### Karesansui

[Preview](themes.md#karesansui) · `~/Pictures/walls/karesansui/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-islands-of-moss.webp` | Bundled | [Islands Of Moss](../rice/.config/rice/themes/karesansui/wallpapers/light/01-islands-of-moss.webp) |
| `light/02-gravel-tide.webp` | Bundled | [Gravel Tide](../rice/.config/rice/themes/karesansui/wallpapers/light/02-gravel-tide.webp) |
| `dark/01-the-moon-gate.webp` | Bundled | [The Moon Gate](../rice/.config/rice/themes/karesansui/wallpapers/dark/01-the-moon-gate.webp) |
| `dark/02-rain-on-stone.webp` | Bundled | [Rain On Stone](../rice/.config/rice/themes/karesansui/wallpapers/dark/02-rain-on-stone.webp) |

### Sumi

[Preview](themes.md#sumi) · `~/Pictures/walls/sumi/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-crane-crossing.webp` | Bundled | [Crane Crossing](../rice/.config/rice/themes/sumi/wallpapers/light/01-crane-crossing.webp) |
| `light/02-pines-in-mist.webp` | Bundled | [Pines In Mist](../rice/.config/rice/themes/sumi/wallpapers/light/02-pines-in-mist.webp) |
| `dark/01-vermilion-moon.webp` | Bundled | [Vermilion Moon](../rice/.config/rice/themes/sumi/wallpapers/dark/01-vermilion-moon.webp) |
| `dark/02-winter-river.webp` | Bundled | [Winter River](../rice/.config/rice/themes/sumi/wallpapers/dark/02-winter-river.webp) |

### Yozakura

[Preview](themes.md#yozakura) · `~/Pictures/walls/yozakura/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-spring-tram.webp` | Bundled | [Spring Tram](../rice/.config/rice/themes/yozakura/wallpapers/light/01-spring-tram.webp) |
| `light/02-petal-tide.webp` | Bundled | [Petal Tide](../rice/.config/rice/themes/yozakura/wallpapers/light/02-petal-tide.webp) |
| `light/03-blossom-hill.webp` | Bundled | [Blossom Hill](../rice/.config/rice/themes/yozakura/wallpapers/light/03-blossom-hill.webp) |
| `dark/01-lantern-canal.webp` | Bundled | [Lantern Canal](../rice/.config/rice/themes/yozakura/wallpapers/dark/01-lantern-canal.webp) |
| `dark/02-starfall.webp` | Bundled | [Starfall](../rice/.config/rice/themes/yozakura/wallpapers/dark/02-starfall.webp) |

### Bauhaus

[Preview](themes.md#bauhaus) · `~/Pictures/walls/bauhaus/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-counterweight.webp` | Bundled | [Counterweight](../rice/.config/rice/themes/bauhaus/wallpapers/light/01-counterweight.webp) |
| `light/02-sun-stair.webp` | Bundled | [Sun Stair](../rice/.config/rice/themes/bauhaus/wallpapers/light/02-sun-stair.webp) |
| `dark/01-eclipse.webp` | Bundled | [Eclipse](../rice/.config/rice/themes/bauhaus/wallpapers/dark/01-eclipse.webp) |
| `dark/02-after-hours.webp` | Bundled | [After Hours](../rice/.config/rice/themes/bauhaus/wallpapers/dark/02-after-hours.webp) |

### Vermeer

[Preview](themes.md#vermeer) · `~/Pictures/walls/vermeer/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-delft-window.webp` | Bundled | [Delft Window](../rice/.config/rice/themes/vermeer/wallpapers/light/01-delft-window.webp) |
| `light/02-the-harbour.webp` | Bundled | [The Harbour](../rice/.config/rice/themes/vermeer/wallpapers/light/02-the-harbour.webp) |
| `dark/01-celestial-globe.webp` | Bundled | [Celestial Globe](../rice/.config/rice/themes/vermeer/wallpapers/dark/01-celestial-globe.webp) |
| `dark/02-blue-hour.webp` | Bundled | [Blue Hour](../rice/.config/rice/themes/vermeer/wallpapers/dark/02-blue-hour.webp) |

### Gulf 917

[Preview](themes.md#gulf-917) · `~/Pictures/walls/gulf/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-coastal-sprint.webp` | Bundled | [Coastal Sprint](../rice/.config/rice/themes/gulf/wallpapers/light/01-coastal-sprint.webp) |
| `light/02-parabolica.webp` | Bundled | [Parabolica](../rice/.config/rice/themes/gulf/wallpapers/light/02-parabolica.webp) |
| `dark/01-midnight-pit.webp` | Bundled | [Midnight Pit](../rice/.config/rice/themes/gulf/wallpapers/dark/01-midnight-pit.webp) |
| `dark/02-long-exposure.webp` | Bundled | [Long Exposure](../rice/.config/rice/themes/gulf/wallpapers/dark/02-long-exposure.webp) |

### McLaren F1

[Preview](themes.md#mclaren-f1) · `~/Pictures/walls/mclaren/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-mclaren-miami-2026.jpg` | Manual | Oscar Piastri, Miami Grand Prix 2026 — McLaren Racing |
| `light/02-mclaren-australia-2024.jpg` | Manual | Australian Grand Prix 2024, Melbourne — McLaren Racing |
| `dark/01-mclaren-papaya-beam.jpg` | Manual | Papaya livery under a light beam, 2024 — McLaren Racing |
| `dark/02-mclaren-night-sparks.jpg` | Manual | Night-race sparks behind the McLaren — McLaren Racing |

### Red Bull Racing

[Preview](themes.md#red-bull-racing) · `~/Pictures/walls/redbull/`

| Image | Restore | Source and credits |
|---|---|---|
| `light/01-redbull-rb19-spa.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/zyk2ry>) · Red Bull RB19 at Spa-Francorchamps in daylight. |
| `light/02-redbull-rb22-airfield.jpg` | Manual | Oracle Red Bull Racing RB22 with a stunt plane overhead — Samo Vidic / Red Bull Content Pool |
| `dark/01-redbull-night-lap.jpg` | Fetch | [Wallhaven](<https://wallhaven.cc/w/zyemxg>) · Red Bull on a floodlit night street circuit. |
| `dark/02-redbull-rb22-logo.jpg` | Manual | Oracle Red Bull Racing RB22 on the team logo — Red Bull Content Pool |
