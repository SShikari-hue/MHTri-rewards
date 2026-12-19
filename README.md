# MHTri rewards

An app for Monster Hunter Tri (Wii, Dolphin) that shows **the odds of every quest reward** while you play and
**what you actually got the moment the game rolls it**, before the result screen. It reads the game live from
Dolphin's memory and tells you at once whether the item you're after came out, so retrying from a save state
is quick.

> **Status (v0.2.1):** the roll model reproduces real rolls exactly: six quests checked against the game's own
> tables, including the special "first item also in the extra box" variant and a Jhen Mohran quest with a
> subquest, each matched by one single generator value. v0.1.0 fixed a prototype bug (the previous quest's rewards
> shown as the new ones: the game does not clear its reward tables when a quest starts). v0.2.0 adds a
> step-by-step guide in the window and shows the odds from the start of the quest; v0.2.1 fixes how quests whose
> main goal is reached by the monster's state (Jhen Mohran) and the way back to the village are shown. The arena
> roll is consistent with a real roll but not proven by it.

![screenshot](app/docs/screenshot.png)

## Usage

1. Download the file for your system from the [*Releases*](../../releases) page and run it (nothing to install).
2. Start Monster Hunter Tri in Dolphin: the app connects by itself.
3. The box at the top, *What to do now*, always tells you the next step (quest, target, save state, roll).
4. On a quest it shows the goals you've completed, the skills that matter (Good / Great Luck, Bad / Horrible
   Luck, Lucky Cat, Ultra Lucky Cat, read from your equipment and meal) and, for every item, the chance that it
   comes out, in total and per reward box (main, extra, Subquest A, Subquest B). While the quest is on, the odds
   assume you complete the main quest and the subquests still open; from the countdown on, they use the goals
   you actually completed.
5. Click one or more items (☐ → ☑) to make them your **target**: the app gives the chance per attempt and how many
   attempts that means on average.
6. When the quest ends the app shows every reward rolled (main, extra, subquests, breaks, captures, other
   monsters), with **GOT IT** or **not there**, and counts your attempts on that quest.

The interface and the item names are in the five languages of the European release: Italiano, English,
Français, Español, Deutsch (official names from the game's own text).

## Getting the reward you want (no cheats)

The rewards are rolled once, when the quest ends, from the game's random number generator. What that generator
holds at that moment depends on everything that happens on screen during the countdown, so it can't be predicted
in advance; but a Dolphin save state replays exactly, so:

1. When "Main Quest complete!" appears, make a save state (Shift+F1).
2. Let the quest end. To go faster, turn off Dolphin's speed limit (Tab, unless you changed it).
3. The app shows the rewards about 2 seconds after the countdown, while the screen fades. Got your target? Done.
4. If not, load the state (F1) and **do something different during the countdown**: move, attack, use an item.
   Any action changes the roll. Loading and doing nothing gives exactly the same rewards again.

Only Dolphin's save states are used: no cheat codes, no memory writes, no game changes.
How the roll works and why it can't be steered in advance: [research.md](research.md).

## Help test it

If you try it, please open an [issue](../../issues) with:

- the app version and your system (Windows / Linux, x86-64 / ARM64), and the game version (RMHP08 / RMHE08);
- the quest, what the app showed after the roll and what the result screen showed, if they differ;
- whether it was offline or online.

## Live reading

| System | How it reads memory | Permissions |
|---|---|---|
| Linux (Flatpak too) | Dolphin's shared memory file, through `/proc/<pid>/fd` | none |
| Windows | `ReadProcessMemory` on the Dolphin process | none |
| macOS | `task_for_pid` | must be started with `sudo` from Terminal |

Versions: European RMHP08 (measured in Dolphin) and North American RMHE08 (the addresses are the decomp's own,
not tried in game yet). The Japanese version is a different build and isn't supported. The app only works live:
the rewards are not in the save file.

## Downloads

| | x86-64 | ARM64 |
|---|---|---|
| Windows 10/11 | `MHTri-rewards-windows-x64.exe` | `MHTri-rewards-windows-arm64.exe` |
| Linux (glibc 2.35+) | `MHTri-rewards-linux-x64.AppImage` | `MHTri-rewards-linux-arm64.AppImage` |

There is no ready-made macOS build; you can run it from source (see below).
The executables are not signed. On Windows, the first time: *More info* → *Run anyway*.
On Linux: `chmod +x MHTri-rewards-linux-*.AppImage`, then double-click it (works with Flatpak Dolphin too).

## Command line

`rewards_portable.py` is the same tool without a window: one file, only Python 3 needed, same results as the app.

    python rewards_portable.py                          odds while you play, the rewards at each roll
    python rewards_portable.py --target 172             the same, with Rathian Plate (item 172) as the target
    python rewards_portable.py --target "rathian plate,rath wing" --lang it    targets by name, Italian names
    python rewards_portable.py --once                   print what the game shows now and exit

## From source

You need Python 3.8+ with tkinter (on Linux the `python3-tk` package):

    cd app
    python rewards_app.py

To build the executable for the system you're on: `python -m pip install pyinstaller`, then `python build.py`
(on Linux it downloads `appimagetool` and creates the AppImage). The workflow `.github/workflows/build-app.yml`
builds all four executables (Actions → *Run workflow*, or a `v*` tag, which attaches them to the release).
After changing the app modules, `python make_portable.py` regenerates `rewards_portable.py`.
`tools/extract.py --disc <extracted disc>` rebuilds `data/rewards.json` (item and skill names) from the game.

The app stores its settings (targets, language) in `mhtri-tools/rewards.json`, in the user's configuration
folder.

Unofficial project, not affiliated with Capcom. Monster Hunter is a trademark of Capcom.
