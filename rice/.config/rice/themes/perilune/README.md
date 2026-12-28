# Perilune

Choose **Perilune** in **Super+Shift+T** or run `theme-set perilune`. This
keeps the existing day/night schedule. **Super+A** opens the launcher to
the left of the Moon. The theme has its own **Super+Alt+B** preference.
Choose **Follow desktop theme** there to restore the three-part bar.

The large Moon is a fixed illustration. The small disc beside the clock and
the percentage in Waybar follow the current lunar phase. Click that percentage
to see the lunar calendar. Left and Right change the month, Home returns to
the current month, and Escape closes the calendar. The calendar samples each
day at local noon. All phases are estimates for a northern-hemisphere view.

The desktop clock draws once a minute, below applications. It has no input
region and takes no keyboard focus. The session service starts and stops
with this theme. The primary panel at 0,0 shows the globe and clock. The
upper HDMI-A-1 display shows the horizon. Both use the 16∶9 aspect ratio.

## Artwork and sources

The four 3840 × 2160 images are orthographic renders of a sphere with
relief calculated from the Lunar Reconnaissance Orbiter laser altimeter
data. The terrain slopes are exaggerated for detail. Lighting, ink colors,
registration marks, scale and inclined orange orbit are illustrative.

The source is the [CGI Moon Kit](https://svs.gsfc.nasa.gov/4720/) by Ernie
Wright at NASA's Scientific Visualization Studio, using LRO mission data.
Color data come from the Lunar Reconnaissance Orbiter Camera team at
Arizona State University. Elevations come from the Lunar Orbiter Laser
Altimeter team at NASA Goddard.

The desktop and renderer were developed with AI assistance. Check the rules
of any competition before submitting. Hyprland's
[fifth competition](https://hypr.land/news/ricingComp5/) excluded significant
AI assistance.

## Optional reproduction

All artwork ships with the theme. Only rebuilding it needs the two original
TIFFs, a C++17 compiler with OpenMP, GLM, libtiff, libjpeg-turbo and Cairo.
From this directory, the following commands render copies in a temporary
folder and leave the installed wallpapers untouched.

```bash
src="$PWD/render.cpp"
work=$(mktemp -d)
cd "$work"
base=https://assets.science.nasa.gov/content/dam/science/cds/svs/a000000/a004700/a004720
curl -fLO "$base/ldem_16.tif"
curl -fLO "$base/lroc_color_poles_4k.tif"
g++ -O3 -std=c++17 -fopenmp "$src" -o render $(pkg-config --cflags --libs cairo libjpeg libtiff-4)
./render light globe 01-selenography.jpg
./render dark globe 01-earthshine.jpg
./render light horizon light.jpg
./render dark horizon dark.jpg
```
