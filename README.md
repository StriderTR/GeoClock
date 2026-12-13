# GeoClock 99/4A

A world time clock with a day/night map for the Texas Instruments TI-99/4A.

GeoClock is inspired by [GeoClock](https://archive.org/details/msdos_shareware_fb_GEOCLOCK) from the MS-DOS days, recreated (to at least some degree) on the TI-99/4A.

<p align="center"><img src="https://stridertr.github.io/ClassicGeekSoftware/geoclock.jpg" alt="GeoClock 99/4A screenshot"></p>

## Download

**[Get the latest release](https://github.com/StriderTR/GeoClock/releases/latest)**

Please see the PDF manual for detailed instructions.

## Two versions

| Version | ROM files | Runs on |
|---|---|---|
| Graphics II | `GEOCLOCKC.bin` + `GEOCLOCKG.bin` | A stock TI-99/4A. Also works with an F18A or Pico9918. |
| Pico9918/F18A | `GEOCLOCKF18C.bin` + `GEOCLOCKF18G.bin` | Only systems with a Pico9918 or F18A. |

The download also includes:

- `GEOCLOCK-MANUALC.bin`: a Graphics II ROM that skips the clock check at startup. Use it with `GEOCLOCKG.bin`.
- `GEOCLOCKF18ALTC.bin`: an F18A ROM with an alternate pixel order. Use it with `GEOCLOCKF18ALTG.bin`.

The Pico9918/F18A version has enhanced graphics and more features, such as world city times and other information. Move the cursor onto a city dot to see details about that city.

## Requirements

- A Texas Instruments TI-99/4A
- A ROM loader such as PicoPEB or FinalGROM
- Neither version needs 32K RAM expansion or SAMS

## Setting the time

**Automatic:** With a PicoPEB or TIPI configured to use NTP (Network Time Protocol), GeoClock gets the time by itself at startup.

**Manual:** Without one, GeoClock asks for the time and date, then does its best to keep time. The TI-99/4A has no real-time clock, so GeoClock counts display frames. This is adjustable for both 50Hz and 60Hz regions.

### TIPI users

If GeoClock hangs at startup, it is having trouble getting the time from your TIPI, or your TIPI isn't configured for NTP. Hold the space bar as GeoClock starts, until the loading screen disappears, to skip the time lookup and go straight to manual entry. GeoClock has not been tested by its author on a real TIPI.

## Controls

| Key | Action |
|---|---|
| FCTN+7 | Aid (help) screens |
| T | Set the time (local, as YYMMDDHHMM) |
| Z / X | Change the time zone |
| S | Sync with the PicoPEB/TIPI clock |
| U | Toggle whether the PicoPEB clock reports UTC |
| H | Switch between 12-hour and 24-hour display |
| E S D X | Move the home position (Graphics II) or the cursor (Pico9918/F18A) |
| , / . | Trim the clock rate |
| 5 / 6 | Choose 50Hz or 60Hz |
| Q | Quit |

## Building from source

GeoClock is written in TMS9900 assembly. You need Python 3 and Pillow. The assembler (`tms9900asm.py`) is included.

```
cd build_tools
python3 build.py

cd ../F18C/build_tools
python3 build_f18.py
```

The ROM and GROM files appear in the folder where you ran the build. `GEOCLOCKF18ALTG.bin` in the release is a copy of `GEOCLOCKF18G.bin`.

| File or folder | Contents |
|---|---|
| `geoclock.a99`, `F18C/geoclock_f18.a99` | Full assembly listings, written by the build |
| `build_tools/geoclock_code.a99` | Main code (both `build_tools` folders have a copy, so change both) |
| `build_tools/`, `F18C/build_tools/` | Build scripts, data, assembler, test emulators and tests |

## Credits

Created by **The Classic Geek** using Claude (Claude Sonnet 5.5).

Visit [The Classic Geek blog](https://theclassicgeek.blogspot.com) and the [Software Repository](https://stridertr.github.io/ClassicGeekSoftware/).

## License

GeoClock is 100% freeware and open source, released under the Unlicense (see `LICENSE.txt`), for anyone to do with as they please. I would appreciate a link back to [The Classic Geek blog](https://theclassicgeek.blogspot.com) for as long as it exists.

One exception: most of the 5x7 text font matches the classic Adafruit GFX font, which keeps its BSD license. If you pass GeoClock on, include `THIRD_PARTY_NOTICES.txt`.
