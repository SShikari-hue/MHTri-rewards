#!/usr/bin/env python3
"""MHTri rewards - the odds of every quest reward in Monster Hunter Tri, and what you actually got the moment the
game rolls it, read live from Dolphin.

Command-line twin of the app: same calculation and the same live reading (rewards_core), the same roll detection.
Works on Windows, Linux and macOS (macOS: run with sudo), with Dolphin (Flatpak, installed or portable), for the
European (RMHP08) and North American (RMHE08) versions. Only Python 3 is needed.

  python rewards_portable.py                   watch: odds while you play, the rewards at each roll
  python rewards_portable.py --target 172      the same, with Rathian Plate (item 172) as the target
  python rewards_portable.py --target "rathian plate,rath wing"   targets by name (any of the five languages)
  python rewards_portable.py --once            print what the game shows right now and exit
  --lang it|en|fr|es|de                        language of the item names (default: en)

How to use it (no cheats, no game changes, only Dolphin save states):
  1. when "Main Quest complete!" appears, make a save state (Shift+F1);
  2. let the quest end (turn off the speed limit, Tab, to go faster): the rewards are printed the moment the
     game rolls them, about 2 seconds after the countdown, before the result screen;
  3. no target in them? Load the state (F1) and do something different during the countdown (move, attack, use
     an item): any action changes the roll. Loading and doing nothing gives the same result again.
"""
import argparse, json, sys, time

import rewards_core as rc
import dolphin_mem as dm

DATA = None          # the portable file fills this in; from source it is read from ../data/rewards.json
BOXES = ('main', 'extra', 'sub_a', 'sub_b')
LABEL = {'main': 'Main', 'extra': 'Extra', 'sub_a': 'Subquest A', 'sub_b': 'Subquest B', 'breaks': 'Breaks',
         'capture': 'Capture', 'other': 'Other', 'others': 'Other monsters'}


def parse_targets(D, text):
    out = []
    for part in [p.strip() for p in (text or '').split(',') if p.strip()]:
        if part.isdigit():
            out.append(int(part))
            continue
        low = part.lower()
        hits = [i for i, names in D['items'].items() if any(n.lower() == low for n in names.values())]
        if not hits:
            hits = [i for i, names in D['items'].items() if any(low in n.lower() for n in names.values())]
        if len(hits) != 1:
            sys.exit('item "%s": %s' % (part, 'not found' if not hits else 'ambiguous (%s)' % ', '.join(
                '%d %s' % (i, D['items'][i]['en']) for i in hits[:8])))
        out.append(hits[0])
    return out


def show_quest(D, m, lang):
    name = lambda i: rc.item_name(D, i, lang)
    goals = ['Main Quest', 'Subquest A', 'Subquest B']
    print('\n== %s' % m['quest'])
    print('   goals: ' + ', '.join('%s %s' % (g, 'complete' if v else 'not complete')
                                   for g, v in zip(goals, m['goals']) if v is not None))
    sk = [rc.skill_name(D, k, lang) for k in (m['luck'], m['cat']) if k]
    print('   skills: ' + (', '.join(sk) or 'none that affects rewards'))
    if m['arena']:
        print('   arena: the odds are for a gold-medal time (with silver or no medal fewer items come out)')
    names = [g for g, v in zip(goals, m['assumed']) if v and (g == goals[0] or m['subs_count'])]
    print('   odds if you complete: ' + ', '.join(names) + '   ("any" = chance of getting it at least once)')
    print('   %-26s %8s  %s' % ('item', 'any', '  '.join('%10s' % LABEL[b] for b in BOXES)))
    for item, d in sorted(m['odds'].items(), key=lambda kv: (-kv[1].get('any', 0), kv[0])):
        mark = '*' if item in m['targets'] else ' '
        print(' %s %-26s %7.1f%%  %s' % (mark, name(item)[:26], d.get('any', 0) * 100, '  '.join(
            ('%9.1f%%' % (d[b] * 100)) if d.get(b) else '%10s' % '' for b in BOXES)))
    if m['targets']:
        p = m['tchance']
        print('   target: %s - %s' % (', '.join(name(i) for i in m['targets']),
                                      'chance per attempt %.1f%% (1 in %.1f)' % (p * 100, 1 / p) if p
                                      else 'never comes out with the goals completed so far'))


def show_roll(D, rolled, targets, tries, lang):
    name = lambda i: rc.item_name(D, i, lang)
    print('\n-- ROLLED %s' % time.strftime('%H:%M:%S'))
    for sec in ('main', 'extra', 'sub_a', 'sub_b', 'breaks', 'capture', 'other', 'others'):
        if sec in rolled:
            print('   %-15s %s' % (LABEL[sec], ',  '.join('%s x%d' % (name(i), n) for i, n in rolled[sec])))
    if targets:
        got = {i for lst in rolled.values() for i, _ in lst}
        hit = [i for i in targets if i in got]
        print('   >>> ' + ('GOT IT: ' + ', '.join(name(i) for i in hit) if hit else
                           'not there: load the state (F1) and do something different during the countdown '
                           '(move, attack, use an item)'))
    if tries:
        print('   attempts on this quest: %d, hits: %d' % tries)
    print('   (breaks, captures and other monsters are not included in the odds)')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--target', help='target items: ids or names, comma-separated')
    ap.add_argument('--lang', default='en', choices=['it', 'en', 'fr', 'es', 'de'])
    ap.add_argument('--once', action='store_true', help='print the current state and exit')
    a = ap.parse_args()
    D = rc.load_data(DATA)
    targets = parse_targets(D, a.target)
    w = rc.Watcher()
    mem = None
    shown = None
    print('MHTri rewards - Ctrl+C to quit')
    try:
        while True:
            if mem is None or not mem.alive():
                try:
                    mem = dm.attach()
                except PermissionError:
                    sys.exit('macOS: run it with sudo to read Dolphin\'s memory')
                if mem is None:
                    if a.once:
                        sys.exit('Dolphin is not running Monster Hunter Tri')
                    if shown != 'nogame':
                        print('waiting for Dolphin running Monster Hunter Tri...')
                        shown = 'nogame'
                    time.sleep(2)
                    continue
            try:
                m = w.update(mem, targets)
            except (OSError, ValueError):
                mem = None
                continue
            ph = m['phase']
            if ph == 'unsupported':
                sys.exit('Japanese version: not supported')
            key = (ph, m.get('qid'))
            if ph == 'idle':
                if key != shown:
                    print('\nwaiting for a quest...')
            else:
                if key != shown and ph != 'rolled' or a.once:
                    show_quest(D, m, a.lang)
                    if ph == 'failed':
                        print('   the quest was not completed: no rewards')
                    elif ph == 'quest' and not m['goals'][0]:
                        print('   next: complete the quest; at "Main Quest complete!" make a save state (Shift+F1)')
                    elif ph == 'quest':
                        print('   next: make the save state now if you haven\'t (Shift+F1), then wait for the roll '
                              '(about 2 s after the countdown)')
                if m['new_roll'] or a.once and ph == 'rolled':
                    show_roll(D, m['rolled'], m['targets'], m['tries'], a.lang)
            shown = key
            if a.once:
                return
            time.sleep(0.25)
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
