# GeoClock 99/4A

A world time clock with a day/night map for the Texas Instruments TI-99/4A.

GeoClock is inspired by [GeoClock](https://archive.org/details/msdos_shareware_fb_GEOCLOCK) from the MS-DOS days, recreated (to at least some degree) on the TI-99/4A.

## Download

**[Get the latest release](https://github.com/StriderTR/GeoClock/releases/latest)**

Please see the PDF manual for detailed instructions.

## Two versions

| Version | Source file | Runs on |
|---|---|---|
| Graphics II | `geoclock.a99` | A stock TI-99/4A. Also works with an F18A or Pico9918. |
| Pico9918/F18A | `geoclock_f18.a99` | Only systems with a Pico9918 or F18A. |

The Pico9918/F18A version has enhanced graphics and more features, such as world city times and other information. Move the cursor onto a city dot to see details about that city.

## Requirements

- A Texas Instruments TI-99/4A
- A ROM loader such as PicoPEB or FinalGROM
- Neither version needs 32K RAM expansion or SAMS

## Setting the time

**Automatic:** With a PicoPEB or TIPI configured to use NTP (Network Time Protocol), GeoClock gets the time by itself at startup.

**Manual:** Without one, GeoClock asks for the time and date, then does its best to keep time. The TI-99/4A has no real-time clock, so GeoClock counts display frames. This is adjustable for both 50Hz and 60Hz regions.

### TIPI users

If GeoClock hangs at startup, it is having trouble getting the time from your TIPI, or your TIPI isn't configured for NTP. Hold the space bar while GeoClock loads, until the loading screen disappears, to skip the time lookup and go straight to manual entry.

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

Both versions are written in TMS9900 assembly and build as 8K cartridge ROMs that load at `>6000`. The Pico9918/F18A version also needs its GROM data image, `GEOCLOCKF18G.bin`.

## Credits

Created by **The Classic Geek** using Claude (Claude Sonnet 5.5).

Visit [The Classic Geek blog](https://theclassicgeek.blogspot.com) and the [Software Repository](https://stridertr.github.io/ClassicGeekSoftware/).

## License

GeoClock is 100% freeware and open source, for anyone to do with as they please. I only ask that you link back to [The Classic Geek blog](https://theclassicgeek.blogspot.com) for as long as it exists.
