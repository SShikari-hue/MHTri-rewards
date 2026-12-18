# How it works: quest rewards in Monster Hunter Tri (PAL RMHP08)

Source: the decomp [InusualZ/mhtri-decomp](https://github.com/InusualZ/mhtri-decomp) (USA), with the key points
verified on the PAL `main.dol`, plus measurements of Dolphin's RAM.

## When the rewards are rolled

- Once per quest, in `quest_result_fill`. The quest-end scene (`quest_scene_end`, scene mode 3) starts when the
  post-quest countdown runs out; `quest_result_fill` runs when the scene's timer reaches 60 (2 seconds), while the
  screen fades. Every reward box is rolled there, in one go. The result screen only shows what was rolled.
- Only a cleared quest rolls (end kind 4). A failed or abandoned quest rolls nothing.
- The rolled items go to two tables of 48 (item, count) pairs, `quest_item_pair_tbl_a` / `_b` (PAL `0x806C79D8` /
  `0x806C7A98`), which the result screen copies as they are. **The game clears them only when it rolls**: during
  the next quest they still hold the previous quest's rewards. The app therefore waits for the quest-end scene to
  pass the roll (scene mode 3, end kind 4, timer past 60) before showing them.
- Online (MH3SP) works the same way: each player rolls their own rewards locally.

## The generator

Channel 0 of `ran_suu`: `s = (max(s,1) * 176) % 65363`, at `0x8065AA78` (PAL). All channels start at 16 and stay
on the same loop of **5400 values**, so for a given quest, goals and skills there are at most 5400 different
outcomes; the app's odds are exact counts over that loop.

Channel 0 is used by almost everything in the field: effects, monster and NPC AI, sounds. Measured in Dolphin
from a save state made at "Quest complete": it advances on every cycle (30 per second) by 1 to 6 steps, mostly
2-4, also during the quest-end scene. The roll starts from the value the previous cycle left.

## The roll (`quest_pair_roll_all`, normal quests)

Each quest has three reward rows (quest record `+0x394`, 0x60 bytes each: an 8-byte goal copy, then
`{u16 item, u8 count, u8 weight}` entries). Row 0 holds two lists: **A** (entries 0-10) and **B** (entries 11-21);
rows 1 and 2 are the Subquest A and B tables. The rows are copied into the quest work (`+0x94`), which is where
the app reads them, so event quests work too.

A pick walks a list: for each slot, unless it is guaranteed, one draw decides whether it exists
(`(draw & 31) < chance`, the first miss ends the list), and one draw picks an item by weight.

| Box | Slots | Chance per slot |
|---|---|---|
| Main (list A) | up to 8 | slot 1 is **always the first item of the list**, slots 1-3 sure, then 22/32 each |
| Extra (list B) | up to 8 | slot 1 sure, then 22/32 each |
| Subquest A, B (if completed) | up to 4 | slot 1 sure, then 22/32 each |

Skills replace the 22/32: Good Luck 26, Great Luck 29, Bad Luck 16, Horrible Luck 8 (`Pl_Skill` 0x91-0x94).
Ultra Lucky Cat (Felyne skill 0x10) makes the third extra slot sure once the second is there; Lucky Cat (0x11)
does the same half of the time, and that coin flip costs a draw, which shifts everything after it.

Then, in this order: part-break rewards (`em_bui_tbl`, per broken part, 1-3 picks by break count), capture
rewards (2 picks, +1 with Capture Expert, +1 for two or more captures) and other monsters. The app shows them when
they are rolled but leaves them out of the odds.

### Variants (quest record flags `+0x310`)

| Flag | Roll | Difference |
|---|---|---|
| `0x10` (arena) | `quest_element_clear` | one list, no skills; 3, 5 or 8 slots by time medal (the app's odds assume gold) |
| `0x02000000` | `quest_pair_roll_first` | main goal only, no subquest rewards; the extra list's first slot is also its first item |
| `0x04000000` | `quest_pair_roll_last` | main goal only, no subquest, break or capture rewards |

## Checks against the game

The model was run on all 5400 generator values and compared with the tables the game wrote:

| Quest | Rolled | Values that reproduce it |
|---|---|---|
| Into the Fire | 3 main + 5 extra, then the head-break reward | 1 |
| Roll the Uroktor (same tables as Best the Lava Beasts!) | 3 main + 8 extra | 1 |
| Big Game Hunting | 3 main + 2 extra + Subquest A + break | 1, and it is the value the previous cycle left |
| The Princess's Pride (flag `0x02000000`) | 3 main + 3 extra, both starting with the list's first item | 1 (0 with the normal roll) |
| Grudge Match: Qurupeco (arena, MH3SP event) | 3 main | 87-117 depending on the medal: consistent, not conclusive |

Roll detection was also checked live on real play: the app saw each cleared quest's roll about 3 seconds after
the end scene started, and no roll for failed or abandoned quests (end kinds 6 and 7).

Replaying the same save state gives the same generator values on every cycle and the same rewards. Writing
other values into the generator before the roll changed the rewards but barely the number of draws until the
roll (89 draws 32 cycles before, 461-464 172 cycles before): what consumes the generator depends on what is on
screen, not on its values.

## Why the roll can't be steered in advance

After any action of yours (attacks, walking), the number of draws until the roll changes by hundreds: a
prediction made from a recorded run was off by 100-1100 draws until the last 2-3 cycles, when nothing can be
done any more. So the practical method is the one the app supports: a save state at "Quest complete", a
different action each try, and the app telling you the result the moment it is rolled.

## Addresses (PAL; North American = .bss 0x2480 and .sbss 0x24C0 lower)

| What | PAL |
|---|---|
| generator channel 0 | `0x8065AA78` |
| game-loop counter | `0x8065AA6C` |
| `system_w` | `0x8065AA60` (`+0x27` my player, `+0xA4` move-work table, `+0x10` pointers) |
| quest scene (move work 0) | mode `+0`, step `+1`, timer `+4`, end kind `+0xFA` |
| player (move work 2, 0xB20 each) | active skills `+0x5F2` (8 × u16), Felyne skills `+0x612` (4 × u16) |
| `quest_work_ptr` | `0x80797100` → record `+0x3C`, reward rows `+0x94`, goal state `+0x2D8` |
| rolled rewards | `0x806C79D8`, `0x806C7A98` |
