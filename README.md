# GeoClock 99/4A

A world time clock with a day/night map for the Texas Instruments TI-99/4A.

GeoClock is inspired by [GeoClock](https://archive.org/details/msdos_shareware_fb_GEOCLOCK) from the MS-DOS days, recreated (to at least some degree) on the TI-99/4A.

<p align="center"><img src="https://stridertr.github.io/ClassicGeekSoftware/geoclock.jpg" alt="GeoClock 99/4A screenshot"></p>

## Download

**[Get the latest release](https://github.com/StriderTR/GeoClock/releases/latest)**

Please see the PDF manual for detailed instructions. (The manual still describes the v1.0 file names. Use the banked files listed below.)

## Two versions

Each version comes as a single banked ROM file. It works on both the PicoPEB and the FinalGROM 99.

| Version | File | Runs on |
|---|---|---|
| Graphics II | `GeoClock8.bin` | A stock TI-99/4A. Also works with an F18A or Pico9918. |
| Pico9918/F18A | `GeoClockF18-8.bin` | Only systems with a Pico9918 or F18A. |

Two more files are included for special cases:

- `GeoClockManual8.bin`: a Graphics II edition that skips the clock check at startup (manual time entry only).
- `GeoClockF18Alt8.bin`: an F18A edition with an alternate pixel order.

The Pico9918/F18A version has enhanced graphics and more features, such as world city times and other information. Move the cursor onto a city dot to see details about that city.

### Older two-file versions (release v1.0)

Release v1.0 used a ROM file plus a GROM file (`GEOCLOCKC.bin` + `GEOCLOCKG.bin`, and the F18 pair). Those files need no 32K expansion, but they load only on the PicoPEB. The FinalGROM 99 needs the new banked files. Version 1.0 stays available under Releases for consoles without the 32K expansion.

## Requirements

- A Texas Instruments TI-99/4A
- A **32K memory expansion**. The banked versions copy the program into expansion RAM and run it from there.
- A ROM loader such as PicoPEB or FinalGROM 99
- SAMS is not needed

## FinalGROM 99 file names

The FinalGROM 99 reads SD card names in the old 8.3 style. A banked image such as `GeoClock8.bin` loads fine, because it is one file. If you ever rename or add games that come as separate C, D and G files, keep each name at 8 characters or fewer before `.bin` (the final C, D or G letter counts), with no spaces. Longer names get shortened by the SD card, and the FinalGROM then loses track of which file is which.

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

**Banked editions** (the current release):

```
python3 banked/make_banked.py
python3 banked/test_banked.py
```

The files appear in `banked/out/`. `make_banked.py` takes the same sources as the older build and converts every GROM read into a read from a ROM data bank. See the notes at the top of that script for how the banks are laid out.

**Older two-file editions** (release v1.0):

```
cd build_tools
python3 build.py

cd ../F18C/build_tools
python3 build_f18.py
```

The ROM and GROM files appear in the folder where you ran the build. `GEOCLOCKF18ALTG.bin` in the v1.0 release is a copy of `GEOCLOCKF18G.bin`.

| File or folder | Contents |
|---|---|
| `geoclock.a99`, `F18C/geoclock_f18.a99` | Full assembly listings, written by the older build |
| `build_tools/geoclock_code.a99` | Main code (both `build_tools` folders have a copy, so change both) |
| `build_tools/`, `F18C/build_tools/` | Build scripts, data, assembler, test emulators and tests |
| `banked/` | Banked build and test scripts (`make_banked.py`, `bank_common.py`, `test_banked.py`) |

## Credits

Created by **The Classic Geek** using Claude (Claude Sonnet 5.5).

Visit [The Classic Geek blog](https://theclassicgeek.blogspot.com) and the [Software Repository](https://stridertr.github.io/ClassicGeekSoftware/).

## License

GeoClock is 100% freeware and open source, released under the Unlicense (see `LICENSE.txt`), for anyone to do with as they please. I would appreciate a link back to [The Classic Geek blog](https://theclassicgeek.blogspot.com) for as long as it exists.

One exception: most of the 5x7 text font matches the classic Adafruit GFX font, which keeps its BSD license. If you pass GeoClock on, include `THIRD_PARTY_NOTICES.txt`.
