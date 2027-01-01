# Theme gallery

[Home](../README.md) · [Install artwork](credits.md) · [Customize a theme](customization.md) · [Preview method](contributing.md#regenerate-the-gallery)

Open **Rice Control Center** or press **Super + Shift + T** to compare themes. Select a preview below to open it at 1920 × 1080. The light version is on the left. The right side shows the same theme after dark.

**[Daily drivers](#daily-drivers)** · [Perilune](#perilune) · [Shortwave](#shortwave) · [Lamplight](#lamplight) · [Gruvbox](#gruvbox) · [Night Riviera](#night-riviera)

**[Technical](#technical)** · [Phosphor](#phosphor) · [Blueprint](#blueprint) · [Marginalia](#marginalia)

**[Nature](#nature)** · [Atmosphere](#atmosphere) · [Abyssal](#abyssal) · [Alpenglow](#alpenglow) · [Dune](#dune) · [Provence](#provence)

**[Japanese](#japanese)** · [Karesansui](#karesansui) · [Sumi](#sumi) · [Yozakura](#yozakura)

**[Art & design](#art--design)** · [Bauhaus](#bauhaus) · [Vermeer](#vermeer)

**[Motorsport](#motorsport)** · [Gulf 917](#gulf-917) · [McLaren F1](#mclaren-f1) · [Red Bull Racing](#red-bull-racing)

## Reading the previews

The strips show **background, foreground, accent, alternate accent, selection background and success**, in that order. Each label is the exact hex value in the palette. Click a mode label for all the color roles.

The previews use the default wallpapers, real GTK desktop widgets and Waybar’s preview renderer. Activity, weather and clock readings are fixtures. Layouts assume automatic selection. Pinned styles and Control Center window overrides can change the result.

**Geometry** uses pixels. Gaps are listed as inner, outer and single-window outer. Motion lists the animation duration multiplier, opening scale and workspace slide distance. A smaller multiplier means a faster transition.

## Daily drivers

### Perilune

A survey of the Moon in bone, midnight ink and signal orange. The phase estimate sits below the clock, with a matching calendar in Waybar. The second display gets a separate lunar horizon. [Read the renderer notes](../rice/.config/rice/themes/perilune/README.md).

| [Light palette](../rice/.config/rice/themes/perilune/light.env) | [Dark palette](../rice/.config/rice/themes/perilune/dark.env) |
|:---:|:---:|
| [![Perilune light desktop](../assets/themes/perilune-light.webp)](../assets/themes/perilune-light.webp) | [![Perilune dark desktop](../assets/themes/perilune-dark.webp)](../assets/themes/perilune-dark.webp) |
| ![Perilune light colors](../assets/palettes/perilune-light.svg) | ![Perilune dark colors](../assets/palettes/perilune-dark.svg) |

**Waybar** Perilune · **Rofi** Orbit · **Power** Orbit · **Lock and login** Perilune

**Gaps** 7 / 16 / 19 · **Corners** 18 px · **Border** 2 px · **Motion** 0.94× / 94% / 19%

`theme-set perilune` · [Window profile](../rice/.config/rice/themes/perilune/theme.conf) · [Wallpaper sources](credits.md#perilune) · [Top](#theme-gallery)

### Shortwave

Morning sunlight and midnight rain frame the same walnut stereo. The flip clock has a minute scale. Play a track in an MPRIS-compatible player to spin the record, show available cover art on its label and wake the stereo meters. Pause playback to let the record coast to a stop.

| [Light palette](../rice/.config/rice/themes/shortwave/light.env) | [Dark palette](../rice/.config/rice/themes/shortwave/dark.env) |
|:---:|:---:|
| [![Shortwave light desktop](../assets/themes/shortwave-light.webp)](../assets/themes/shortwave-light.webp) | [![Shortwave dark desktop](../assets/themes/shortwave-dark.webp)](../assets/themes/shortwave-dark.webp) |
| ![Shortwave light colors](../assets/palettes/shortwave-light.svg) | ![Shortwave dark colors](../assets/palettes/shortwave-dark.svg) |

**Waybar** Receiver · **Rofi** Receiver · **Power** Switches · **Lock and login** Receiver

**Gaps** 5 / 13 / 14 · **Corners** 7 px · **Border** 2 px · **Motion** 0.97× / 91% / 13%

Enable **Music** in the widget settings. The meters and Waybar equalizer use Cava with the default PulseAudio output monitor, including PipeWire-Pulse. They show relative levels across frequency bands. The volume overlay shows the volume setting itself. The brightness slider uses a tuning dial. Choose **Follow desktop theme** to clear pinned menu and bar styles.

`theme-set shortwave` · [Window profile](../rice/.config/rice/themes/shortwave/theme.conf) · [Wallpaper sources](credits.md#shortwave) · [Top](#theme-gallery)

### Lamplight

A boathouse sits across the lake from a line of spruce trees. In daylight, the UI picks up the amber sun and deep green water. After sunset, a single lit window carries that warmth into a blue-green palette.

| [Light palette](../rice/.config/rice/themes/lamplight/light.env) | [Dark palette](../rice/.config/rice/themes/lamplight/dark.env) |
|:---:|:---:|
| [![Lamplight light desktop](../assets/themes/lamplight-light.webp)](../assets/themes/lamplight-light.webp) | [![Lamplight dark desktop](../assets/themes/lamplight-dark.webp)](../assets/themes/lamplight-dark.webp) |
| ![Lamplight light colors](../assets/palettes/lamplight-light.svg) | ![Lamplight dark colors](../assets/palettes/lamplight-dark.svg) |

**Waybar** Warm · **Rofi** Vista · **Power** Cards · **Lock and login** Almanac

**Gaps** 5 / 9 / 11 · **Corners** 12 px · **Border** 2 px · **Motion** 0.90× / 86% / 12%

`theme-set lamplight` · [Window profile](../rice/.config/rice/themes/lamplight/theme.conf) · [Wallpaper sources](credits.md#lamplight) · [Top](#theme-gallery)

### Gruvbox

Autumn foliage gives the cream and charcoal palette its burnt orange. At night, campsite embers replace the leaves and mustard accents keep the controls visible.

| [Light palette](../rice/.config/rice/themes/gruvbox/light.env) | [Dark palette](../rice/.config/rice/themes/gruvbox/dark.env) |
|:---:|:---:|
| [![Gruvbox light desktop](../assets/themes/gruvbox-light.webp)](../assets/themes/gruvbox-light.webp) | [![Gruvbox dark desktop](../assets/themes/gruvbox-dark.webp)](../assets/themes/gruvbox-dark.webp) |
| ![Gruvbox light colors](../assets/palettes/gruvbox-light.svg) | ![Gruvbox dark colors](../assets/palettes/gruvbox-dark.svg) |

**Waybar** Warm · **Rofi** Gallery · **Power** Attached · **Lock and login** Gallery

**Gaps** 4 / 7 / 8 · **Corners** 6 px · **Border** 2 px · **Motion** 0.85× / 90% / 9%

`theme-set gruvbox` · [Window profile](../rice/.config/rice/themes/gruvbox/theme.conf) · [Wallpaper sources](credits.md#gruvbox) · [Top](#theme-gallery)

### Night Riviera

Follow the sleeper from Lostwithiel to Paddington. Stationery cream, brass and signal red carry through to platform labels P01–P10. Switch between the departure board, bottom island and minimal bar with `Super+Shift+B`.

| [Light palette](../rice/.config/rice/themes/night-riviera/light.env) | [Dark palette](../rice/.config/rice/themes/night-riviera/dark.env) |
|:---:|:---:|
| [![Night Riviera light desktop](../assets/themes/night-riviera-light.webp)](../assets/themes/night-riviera-light.webp) | [![Night Riviera dark desktop](../assets/themes/night-riviera-dark.webp)](../assets/themes/night-riviera-dark.webp) |
| ![Night Riviera light colors](../assets/palettes/night-riviera-light.svg) | ![Night Riviera dark colors](../assets/palettes/night-riviera-dark.svg) |

**Waybar** Board · **Rofi** Folio · **Power** Ledger · **Lock and login** Folio

**Gaps** 6 / 10 / 10 · **Corners** 2 px · **Border** 1 px · **Motion** 1.15× / 82% / 15%

`theme-set night-riviera` · [Window profile](../rice/.config/rice/themes/night-riviera/theme.conf) · [Wallpaper sources](credits.md#night-riviera) · [Top](#theme-gallery)

## Technical

### Phosphor

A sunlit computer lab gives way to green terminal glass. Mint traces, ruled surfaces and monospaced type carry the instrument theme into the launcher and lock screen. Two alternate oscilloscope wallpapers are bundled.

| [Light palette](../rice/.config/rice/themes/phosphor/light.env) | [Dark palette](../rice/.config/rice/themes/phosphor/dark.env) |
|:---:|:---:|
| [![Phosphor light desktop](../assets/themes/phosphor-light.webp)](../assets/themes/phosphor-light.webp) | [![Phosphor dark desktop](../assets/themes/phosphor-dark.webp)](../assets/themes/phosphor-dark.webp) |
| ![Phosphor light colors](../assets/palettes/phosphor-light.svg) | ![Phosphor dark colors](../assets/palettes/phosphor-dark.svg) |

**Waybar** Technical · **Rofi** Console · **Power** Grid · **Lock and login** Instrument

**Gaps** 3 / 6 / 6 · **Corners** 4 px · **Border** 1 px · **Motion** 0.72× / 95% / 6%

`theme-set phosphor` · [Window profile](../rice/.config/rice/themes/phosphor/theme.conf) · [Wallpaper sources](credits.md#phosphor) · [Top](#theme-gallery)

### Blueprint

Architectural plans in pencil and blue wireframes share a straight-edged panel and drafting marks. Red pencil accents pick out active controls on the pale drawing sheet.

| [Light palette](../rice/.config/rice/themes/blueprint/light.env) | [Dark palette](../rice/.config/rice/themes/blueprint/dark.env) |
|:---:|:---:|
| [![Blueprint light desktop](../assets/themes/blueprint-light.webp)](../assets/themes/blueprint-light.webp) | [![Blueprint dark desktop](../assets/themes/blueprint-dark.webp)](../assets/themes/blueprint-dark.webp) |
| ![Blueprint light colors](../assets/palettes/blueprint-light.svg) | ![Blueprint dark colors](../assets/palettes/blueprint-dark.svg) |

**Waybar** Technical · **Rofi** Console · **Power** Grid · **Lock and login** Instrument

**Gaps** 4 / 8 / 8 · **Corners** 0 px · **Border** 1 px · **Motion** 0.80× / 94% / 8%

`theme-set blueprint` · [Window profile](../rice/.config/rice/themes/blueprint/theme.conf) · [Wallpaper sources](credits.md#blueprint) · [Top](#theme-gallery)

### Marginalia

The daylight palette pairs forest ink with paper and oxblood. At night the open book gives way to candlelit shelves, with brass highlights and a serif clock.

| [Light palette](../rice/.config/rice/themes/marginalia/light.env) | [Dark palette](../rice/.config/rice/themes/marginalia/dark.env) |
|:---:|:---:|
| [![Marginalia light desktop](../assets/themes/marginalia-light.webp)](../assets/themes/marginalia-light.webp) | [![Marginalia dark desktop](../assets/themes/marginalia-dark.webp)](../assets/themes/marginalia-dark.webp) |
| ![Marginalia light colors](../assets/palettes/marginalia-light.svg) | ![Marginalia dark colors](../assets/palettes/marginalia-dark.svg) |

**Waybar** Warm · **Rofi** Folio · **Power** Ledger · **Lock and login** Folio

**Gaps** 7 / 12 / 14 · **Corners** 7 px · **Border** 2 px · **Motion** 1.04× / 91% / 11%

`theme-set marginalia` · [Window profile](../rice/.config/rice/themes/marginalia/theme.conf) · [Wallpaper sources](credits.md#marginalia) · [Top](#theme-gallery)

## Nature

### Atmosphere

A lighthouse watches over a changing coast. [Set your location once](atmosphere.md) to follow live weather across 40 scenes. These clear skies show the starting palettes. Temperature, weather and sunlight adjust colors and motion.

| [Light palette](../rice/.config/rice/themes/atmosphere/light.env) | [Dark palette](../rice/.config/rice/themes/atmosphere/dark.env) |
|:---:|:---:|
| [![Atmosphere light desktop](../assets/themes/atmosphere-light.webp)](../assets/themes/atmosphere-light.webp) | [![Atmosphere dark desktop](../assets/themes/atmosphere-dark.webp)](../assets/themes/atmosphere-dark.webp) |
| ![Atmosphere light colors](../assets/palettes/atmosphere-light.svg) | ![Atmosphere dark colors](../assets/palettes/atmosphere-dark.svg) |

**Waybar** Nature · **Rofi** Vista · **Power** Cards · **Lock and login** Almanac

**Gaps** 6 / 13 / 17 · **Corners** 17 px · **Border** 2 px · **Motion** 1.03× / 93% / 16%

`theme-set atmosphere` · [Window profile](../rice/.config/rice/themes/atmosphere/theme.conf) · [Wallpaper sources](credits.md#atmosphere) · [Top](#theme-gallery)

### Abyssal

The white sand and shallow water of the daytime shore become ink blue at depth. Cyan highlights and coral accents follow the jellyfish against the dark water.

| [Light palette](../rice/.config/rice/themes/abyssal/light.env) | [Dark palette](../rice/.config/rice/themes/abyssal/dark.env) |
|:---:|:---:|
| [![Abyssal light desktop](../assets/themes/abyssal-light.webp)](../assets/themes/abyssal-light.webp) | [![Abyssal dark desktop](../assets/themes/abyssal-dark.webp)](../assets/themes/abyssal-dark.webp) |
| ![Abyssal light colors](../assets/palettes/abyssal-light.svg) | ![Abyssal dark colors](../assets/palettes/abyssal-dark.svg) |

**Waybar** Nature · **Rofi** Orbit · **Power** Orbit · **Lock and login** Almanac

**Gaps** 6 / 11 / 13 · **Corners** 16 px · **Border** 2 px · **Motion** 1.10× / 80% / 18%

`theme-set abyssal` · [Window profile](../rice/.config/rice/themes/abyssal/theme.conf) · [Wallpaper sources](credits.md#abyssal) · [Top](#theme-gallery)

### Alpenglow

A rose-lit alpine ridge becomes moonlit granite. Cool stone surfaces keep the warm light on the peaks distinct from the desktop controls.

| [Light palette](../rice/.config/rice/themes/alpenglow/light.env) | [Dark palette](../rice/.config/rice/themes/alpenglow/dark.env) |
|:---:|:---:|
| [![Alpenglow light desktop](../assets/themes/alpenglow-light.webp)](../assets/themes/alpenglow-light.webp) | [![Alpenglow dark desktop](../assets/themes/alpenglow-dark.webp)](../assets/themes/alpenglow-dark.webp) |
| ![Alpenglow light colors](../assets/palettes/alpenglow-light.svg) | ![Alpenglow dark colors](../assets/palettes/alpenglow-dark.svg) |

**Waybar** Nature · **Rofi** Vista · **Power** Cards · **Lock and login** Almanac

**Gaps** 5 / 10 / 12 · **Corners** 9 px · **Border** 2 px · **Motion** 1.02× / 87% / 14%

`theme-set alpenglow` · [Window profile](../rice/.config/rice/themes/alpenglow/theme.conf) · [Wallpaper sources](credits.md#alpenglow) · [Top](#theme-gallery)

### Dune

Copper and petrol blue tie a pale field of dunes to the Milky Way at night. The clock stays low on the left so the horizon remains clear.

| [Light palette](../rice/.config/rice/themes/dune/light.env) | [Dark palette](../rice/.config/rice/themes/dune/dark.env) |
|:---:|:---:|
| [![Dune light desktop](../assets/themes/dune-light.webp)](../assets/themes/dune-light.webp) | [![Dune dark desktop](../assets/themes/dune-dark.webp)](../assets/themes/dune-dark.webp) |
| ![Dune light colors](../assets/palettes/dune-light.svg) | ![Dune dark colors](../assets/palettes/dune-dark.svg) |

**Waybar** Nature · **Rofi** Vista · **Power** Cards · **Lock and login** Almanac

**Gaps** 7 / 13 / 15 · **Corners** 14 px · **Border** 1 px · **Motion** 1.08× / 84% / 17%

`theme-set dune` · [Window profile](../rice/.config/rice/themes/dune/theme.conf) · [Wallpaper sources](credits.md#dune) · [Top](#theme-gallery)

### Provence

Lavender rows and limestone tones lead into a violet evening sky. Honey highlights warm the dark palette, and the power menu uses paired petals.

| [Light palette](../rice/.config/rice/themes/provence/light.env) | [Dark palette](../rice/.config/rice/themes/provence/dark.env) |
|:---:|:---:|
| [![Provence light desktop](../assets/themes/provence-light.webp)](../assets/themes/provence-light.webp) | [![Provence dark desktop](../assets/themes/provence-dark.webp)](../assets/themes/provence-dark.webp) |
| ![Provence light colors](../assets/palettes/provence-light.svg) | ![Provence dark colors](../assets/palettes/provence-dark.svg) |

**Waybar** Nature · **Rofi** Vista · **Power** Bloom · **Lock and login** Almanac

**Gaps** 6 / 11 / 13 · **Corners** 15 px · **Border** 2 px · **Motion** 1.05× / 83% / 15%

`theme-set provence` · [Window profile](../rice/.config/rice/themes/provence/theme.conf) · [Wallpaper sources](credits.md#provence) · [Top](#theme-gallery)

## Japanese

### Karesansui

Moss islands interrupt the lines in a pale gravel garden. After dark, a round window frames the lantern and pine. The alternate pair looks closer at the raked patterns and a rain-wet stone basin.

| [Light palette](../rice/.config/rice/themes/karesansui/light.env) | [Dark palette](../rice/.config/rice/themes/karesansui/dark.env) |
|:---:|:---:|
| [![Karesansui light desktop](../assets/themes/karesansui-light.webp)](../assets/themes/karesansui-light.webp) | [![Karesansui dark desktop](../assets/themes/karesansui-dark.webp)](../assets/themes/karesansui-dark.webp) |
| ![Karesansui light colors](../assets/palettes/karesansui-light.svg) | ![Karesansui dark colors](../assets/palettes/karesansui-dark.svg) |

**Waybar** Ink · **Rofi** Ink · **Power** Bloom · **Lock and login** Ink

**Gaps** 8 / 15 / 16 · **Corners** 5 px · **Border** 1 px · **Motion** 1.12× / 96% / 6%

`theme-set karesansui` · [Window profile](../rice/.config/rice/themes/karesansui/theme.conf) · [Wallpaper sources](credits.md#karesansui) · [Top](#theme-gallery)

### Sumi

Cranes cross an ink-wash view of Fuji on pale washi. A vermilion moon lights a small sail on an indigo lake after dark. The second pair travels from a misty mountain pass to a snowbound river.

| [Light palette](../rice/.config/rice/themes/sumi/light.env) | [Dark palette](../rice/.config/rice/themes/sumi/dark.env) |
|:---:|:---:|
| [![Sumi light desktop](../assets/themes/sumi-light.webp)](../assets/themes/sumi-light.webp) | [![Sumi dark desktop](../assets/themes/sumi-dark.webp)](../assets/themes/sumi-dark.webp) |
| ![Sumi light colors](../assets/palettes/sumi-light.svg) | ![Sumi dark colors](../assets/palettes/sumi-dark.svg) |

**Waybar** Ink · **Rofi** Ink · **Power** Bloom · **Lock and login** Ink

**Gaps** 6 / 12 / 14 · **Corners** 3 px · **Border** 2 px · **Motion** 0.94× / 92% / 10%

`theme-set sumi` · [Window profile](../rice/.config/rice/themes/sumi/theme.conf) · [Wallpaper sources](credits.md#sumi) · [Top](#theme-gallery)

### Yozakura

A spring train crosses the river below Fuji. At night, lanterns reflect in a canal beneath the cherry trees. The other views follow koi through fallen petals, a lone tree on a hill and a shooting star over the lake.

| [Light palette](../rice/.config/rice/themes/yozakura/light.env) | [Dark palette](../rice/.config/rice/themes/yozakura/dark.env) |
|:---:|:---:|
| [![Yozakura light desktop](../assets/themes/yozakura-light.webp)](../assets/themes/yozakura-light.webp) | [![Yozakura dark desktop](../assets/themes/yozakura-dark.webp)](../assets/themes/yozakura-dark.webp) |
| ![Yozakura light colors](../assets/palettes/yozakura-light.svg) | ![Yozakura dark colors](../assets/palettes/yozakura-dark.svg) |

**Waybar** Ink · **Rofi** Ink · **Power** Bloom · **Lock and login** Ink

**Gaps** 6 / 10 / 12 · **Corners** 17 px · **Border** 2 px · **Motion** 1.02× / 77% / 17%

`theme-set yozakura` · [Window profile](../rice/.config/rice/themes/yozakura/theme.conf) · [Wallpaper sources](credits.md#yozakura) · [Top](#theme-gallery)

## Art & design

### Bauhaus

A vermilion disc balances on a black beam by day. At night an ochre crescent emerges from charcoal. The alternate pair follows the same geometry through a sunlit staircase and a glass workshop.

| [Light palette](../rice/.config/rice/themes/bauhaus/light.env) | [Dark palette](../rice/.config/rice/themes/bauhaus/dark.env) |
|:---:|:---:|
| [![Bauhaus light desktop](../assets/themes/bauhaus-light.webp)](../assets/themes/bauhaus-light.webp) | [![Bauhaus dark desktop](../assets/themes/bauhaus-dark.webp)](../assets/themes/bauhaus-dark.webp) |
| ![Bauhaus light colors](../assets/palettes/bauhaus-light.svg) | ![Bauhaus dark colors](../assets/palettes/bauhaus-dark.svg) |

**Waybar** Gallery · **Rofi** Gallery · **Power** Attached · **Lock and login** Gallery

**Gaps** 5 / 10 / 10 · **Corners** 0 px · **Border** 3 px · **Motion** 0.78× / 88% / 14%

`theme-set bauhaus` · [Window profile](../rice/.config/rice/themes/bauhaus/theme.conf) · [Wallpaper sources](credits.md#bauhaus) · [Top](#theme-gallery)

### Vermeer

Morning light falls across a jug and ultramarine cloth. After dark, a brass celestial globe catches the light. The alternate scenes look out over the harbour and through a candlelit window.

| [Light palette](../rice/.config/rice/themes/vermeer/light.env) | [Dark palette](../rice/.config/rice/themes/vermeer/dark.env) |
|:---:|:---:|
| [![Vermeer light desktop](../assets/themes/vermeer-light.webp)](../assets/themes/vermeer-light.webp) | [![Vermeer dark desktop](../assets/themes/vermeer-dark.webp)](../assets/themes/vermeer-dark.webp) |
| ![Vermeer light colors](../assets/palettes/vermeer-light.svg) | ![Vermeer dark colors](../assets/palettes/vermeer-dark.svg) |

**Waybar** Gallery · **Rofi** Folio · **Power** Ledger · **Lock and login** Folio

**Gaps** 7 / 14 / 16 · **Corners** 8 px · **Border** 2 px · **Motion** 1.14× / 93% / 8%

`theme-set vermeer` · [Window profile](../rice/.config/rice/themes/vermeer/theme.conf) · [Wallpaper sources](credits.md#vermeer) · [Top](#theme-gallery)

## Motorsport

### Gulf 917

The powder-blue 917 takes a coastal bend in daylight and rests under amber pit lights at midnight. Two GT40 studies pair an overhead view of the track with the streaks of a night race.

| [Light palette](../rice/.config/rice/themes/gulf/light.env) | [Dark palette](../rice/.config/rice/themes/gulf/dark.env) |
|:---:|:---:|
| [![Gulf 917 light desktop](../assets/themes/gulf-light.webp)](../assets/themes/gulf-light.webp) | [![Gulf 917 dark desktop](../assets/themes/gulf-dark.webp)](../assets/themes/gulf-dark.webp) |
| ![Gulf 917 light colors](../assets/palettes/gulf-light.svg) | ![Gulf 917 dark colors](../assets/palettes/gulf-dark.svg) |

**Waybar** Racing · **Rofi** Paddock · **Power** Pit Lane · **Lock and login** Racing

**Gaps** 5 / 9 / 10 · **Corners** 10 px · **Border** 2 px · **Motion** 0.88× / 85% / 19%

`theme-set gulf` · [Window profile](../rice/.config/rice/themes/gulf/theme.conf) · [Wallpaper sources](credits.md#gulf-917) · [Top](#theme-gallery)

### McLaren F1

Papaya stands out against the Miami circuit in daylight and a carbon-black studio at night. The login panel changes sides to keep the car in view.

| [Light palette](../rice/.config/rice/themes/mclaren/light.env) | [Dark palette](../rice/.config/rice/themes/mclaren/dark.env) |
|:---:|:---:|
| [![McLaren F1 light desktop](../assets/themes/mclaren-light.webp)](../assets/themes/mclaren-light.webp) | [![McLaren F1 dark desktop](../assets/themes/mclaren-dark.webp)](../assets/themes/mclaren-dark.webp) |
| ![McLaren F1 light colors](../assets/palettes/mclaren-light.svg) | ![McLaren F1 dark colors](../assets/palettes/mclaren-dark.svg) |

**Waybar** Racing · **Rofi** Paddock · **Power** Pit Lane · **Lock and login** Racing

**Gaps** 3 / 7 / 8 · **Corners** 5 px · **Border** 2 px · **Motion** 0.70× / 88% / 21%

`theme-set mclaren` · [Window profile](../rice/.config/rice/themes/mclaren/theme.conf) · [Wallpaper sources](credits.md#mclaren-f1) · [Top](#theme-gallery)

### Red Bull Racing

Spa in daylight and a floodlit night race bring navy, race red and yellow into the same palette. The launcher keeps six shortcuts along the bottom.

| [Light palette](../rice/.config/rice/themes/redbull/light.env) | [Dark palette](../rice/.config/rice/themes/redbull/dark.env) |
|:---:|:---:|
| [![Red Bull Racing light desktop](../assets/themes/redbull-light.webp)](../assets/themes/redbull-light.webp) | [![Red Bull Racing dark desktop](../assets/themes/redbull-dark.webp)](../assets/themes/redbull-dark.webp) |
| ![Red Bull Racing light colors](../assets/palettes/redbull-light.svg) | ![Red Bull Racing dark colors](../assets/palettes/redbull-dark.svg) |

**Waybar** Racing · **Rofi** Paddock · **Power** Pit Lane · **Lock and login** Racing

**Gaps** 4 / 8 / 9 · **Corners** 7 px · **Border** 2 px · **Motion** 0.76× / 81% / 22%

`theme-set redbull` · [Window profile](../rice/.config/rice/themes/redbull/theme.conf) · [Wallpaper sources](credits.md#red-bull-racing) · [Top](#theme-gallery)
