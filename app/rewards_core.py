"""MHTri rewards: the quest-reward roll of Monster Hunter Tri, read live from Dolphin.

How the game rolls (decomp quest/quest_entry.cpp, Pl/pl_motion.cpp; verified in game 2026-12-17):
  - once per quest, in quest_result_fill, 60 cycles into the quest-end scene, on RNG channel 0
    (ran_suu(0): s = (s or 1) * 176 % 65363, u16 at 0x8065AA78; one 5400-long cycle);
  - order: main list A (row 0 = always the first item; rows 1-2 sure; then chance/32 each, stop at the first
    miss), main list B (row 0 sure), sub A, sub B, part breaks, captures, other monsters;
  - extra-row chance 22/32, Good Luck 26, Great Luck 29, Bad Luck 16, Horrible Luck 8.
What we read (PAL; the North American build is the same 0x2480 / 0x24C0 lower, see ADDR):
  quest_work_ptr 0x80797100 -> QuestWork: +0x3C record (+0x00 name, +0x2C id, +0x310 flags),
     +0x94 3 goal elements of 0x60 (u32 flags; +8 reward table {u16 item, u8 count, u8 weight}),
     +0x2D8 u32 per goal (0x20 = done)
  quest_item_pair_tbl_a/b 0x806C79D8 / 0x806C7A98: the rolled rewards (0x30 pairs u16 item, s16 count each)
  system_w 0x8065AA60: +0x27 my player no, +0xA4 -> move-work table (+0x10 addr[7]); addr[0] = quest scene
     (mode +0, step +1, timer +4, end kind +0xFA); addr[2] = players (0xB20 each): +0x5F2 u16 active skills[8],
     +0x612 u16 Felyne skills[4]
"""
import json, os, struct

# PAL addresses; the US build (the decomp's own, RMHE08) has .bss 0x2480 and .sbss 0x24C0 lower
ADDR = {
    'eu': dict(CH0=0x8065AA78, FRAME=0x8065AA6C, SYSTEM_W=0x8065AA60, QUEST_WORK_PTR=0x80797100,
               TBL_A=0x806C79D8, TBL_B=0x806C7A98),
    'us': dict(CH0=0x806585F8, FRAME=0x806585EC, SYSTEM_W=0x806585E0, QUEST_WORK_PTR=0x80794C40,
               TBL_A=0x806C5558, TBL_B=0x806C5618),
}

CHANCE_A = [32, 32, 32, 22, 22, 22, 22, 22, 32, 22, 22, 22, 22, 22, 22, 22]   # quest_pair_chance_tbl_a
CHANCE_D = [32, 22, 22, 22]                                                # sub rewards
LUCK_SKILLS = {0x91: 'good', 0x92: 'great', 0x93: 'bad', 0x94: 'horrible'}
LUCK_CHANCE = {None: 22, 'good': 26, 'great': 29, 'bad': 16, 'horrible': 8}
CAT_SKILLS = {0x10: 'ultra', 0x11: 'lucky'}

# where each rolled pair lands in table A (quest_result_fill and the part/capture rolls)
SECTIONS_A = [(0, 8, 'main'), (8, 16, 'extra'), (16, 28, 'breaks'), (28, 32, 'capture'), (32, 36, 'sub_a'),
              (36, 40, 'sub_b'), (40, 44, 'other'), (44, 48, 'capture')]
# a quest with a second, different target: its breaks are packed from 32 (over the sub rewards) and its capture
# rewards at 44 (quest_part_reward_roll / quest_capture_reward_roll)
SECTIONS_A2 = [(0, 8, 'main'), (8, 16, 'extra'), (16, 28, 'breaks'), (28, 32, 'capture'), (32, 44, 'breaks'),
               (44, 48, 'capture')]


def load_data(data=None):
    """data/rewards.json (item and skill names in it/en/fr/es/de), from the executable's bundle or ../data."""
    if data is None:
        import sys
        here = os.path.dirname(os.path.abspath(__file__))
        for p in (os.path.join(getattr(sys, '_MEIPASS', here), 'rewards.json'),
                  os.path.join(here, '..', 'data', 'rewards.json')):
            if os.path.exists(p):
                with open(p, encoding='utf-8') as f:
                    data = json.load(f)
                break
        else:
            raise SystemExit('rewards.json not found')
    return {'items': {int(k): v for k, v in data['items'].items()}, 'skills': data['skills']}


def item_name(data, item, lang):
    d = data['items'].get(item)
    if not d:
        return '#%d' % item
    return d.get(lang) or d.get('en') or next(iter(d.values()))


def skill_name(data, key, lang):
    d = data['skills'].get(key, {})
    return d.get(lang) or d.get('en') or key


# ------------------------------------------------------------------ model

class Ring:
    def __init__(self, s):
        self.s = s

    def __call__(self):
        self.s = (self.s or 1) * 176 % 65363
        return self.s


def cycle(seed=16):
    out, s = [], seed
    while True:
        out.append(s)
        s = (s or 1) * 176 % 65363
        if s == seed:
            return out


CYCLE = cycle()


def lot_pick(r, chance, table, out, count, gate, first):
    """quest_lot_pick_first (gate, first) / quest_lot_pick_last (gate) / quest_lot_pick (neither)."""
    total = sum(w for _, _, w in table) & 0xFFFF
    if not table or total == 0:
        return 0
    n = 0
    for i in range(count):
        if gate and chance[i] <= (r() & 0x1F):
            break
        roll = r() % total
        if first and i == 0:
            roll = 0
        acc = 0
        for item, num, w in table:
            acc = (acc + w) & 0xFFFF
            if roll < acc:
                out.append((item, num))
                n += 1
                break
    return n


CHANCE_B = [32, 32, 22, 22, 22, 22, 22, 22, 32, 32, 22, 22, 22, 22, 22, 22]   # quest_pair_chance_tbl_b
ARENA_CHANCE = {0: [32, 22, 12], 1: [32, 22, 22, 12, 12], 2: [32, 32, 22, 22, 22, 12, 12, 12]}  # by time medal


def roll_kind(q):
    """Which roll quest_result_fill runs for this quest (record flags +0x310)."""
    f = q['flags']
    if f & 0x10:
        return 'arena'          # quest_element_clear
    if f & 0x02000000:
        return 'first'          # quest_pair_roll_first
    if f & 0x04000000:
        return 'last'           # quest_pair_roll_last (no break / capture rolls either)
    return 'all'                # quest_pair_roll_all


def roll_boxes(state, q, luck=None, cat=None, medal=2):
    """Main and sub rewards for one channel-0 state. q: dict from read_quest. medal: arena time medal
    (2 gold, 1 silver, 0 none)."""
    r = Ring(state)
    A, B, SA, SB = [], [], [], []
    kind = roll_kind(q)
    if kind == 'arena':                  # no skills; one table (list A), 3/5/8 rows by medal
        ch = ARENA_CHANCE[medal]
        lot_pick(r, ch, q['list_a'], A, len(ch), True, True)
        return {'main': A, 'extra': B, 'sub_a': SA, 'sub_b': SB}
    ch = list(CHANCE_A if kind == 'all' else CHANCE_B)
    ch = [LUCK_CHANCE[luck] if c == 22 else c for c in ch]   # quest_pl_skill_slot_set
    if cat == 'ultra' or (cat == 'lucky' and r() % 100 < 50):
        ch[2] = 32
        if kind == 'first':
            ch[9] = ch[13] = 32
        else:
            ch[10] = 32
    if kind == 'all':
        if q['main']:
            lot_pick(r, ch, q['list_a'], A, 8, True, True)
            lot_pick(r, ch[8:], q['list_b'], B, 8, True, False)
        if q['sub_a']:
            lot_pick(r, CHANCE_D, q['table_sa'], SA, 4, True, False)
        if q['sub_b']:
            lot_pick(r, CHANCE_D, q['table_sb'], SB, 4, True, False)
    elif q['main_picked']:               # 'first' / 'last': main goal only, no sub rewards
        lot_pick(r, ch, q['list_a'], A, 8, True, True)
        lot_pick(r, ch[8:], q['list_b'], B, 8, True, kind == 'first')
    return {'main': A, 'extra': B, 'sub_a': SA, 'sub_b': SB}


def odds(q, luck=None, cat=None):
    """For every item: share of the 5400 states in which it comes out at least once, per box and overall."""
    per = {}
    for s in CYCLE:
        got = roll_boxes(s, q, luck, cat)
        seen = set()
        for box, lst in got.items():
            for item, _ in lst:
                per.setdefault(item, {}).setdefault(box, 0)
                if (item, box) not in seen:
                    per[item][box] += 1
                    seen.add((item, box))
        for item in {i for lst in got.values() for i, _ in lst}:
            per[item]['any'] = per[item].get('any', 0) + 1
    n = float(len(CYCLE))
    return {item: {k: v / n for k, v in d.items()} for item, d in per.items()}


# ------------------------------------------------------------------ live

def _u32(m, a):
    return struct.unpack('>I', m.read(a, 4))[0]


def _ok(a):
    return 0x80000000 <= a < 0x81800000 or 0x90000000 <= a < 0x94000000


def read_table(m, addr, n=22):
    out = []
    for i in range(n):
        item, num, w = struct.unpack('>HBB', m.read(addr + 4 * i, 4))
        if item == 0:
            break
        out.append((item, num, w))
    return out


def read_quest(m, A):
    """The quest being played, or None (in the village / city / loading)."""
    qw = _u32(m, A['QUEST_WORK_PTR'])
    if not _ok(qw):
        return None
    rec = _u32(m, qw + 0x3C)
    if not _ok(rec):
        return None
    head = m.read(rec, 0x2E)
    qid = struct.unpack('>H', head[0x2C:0x2E])[0]
    if qid == 0:
        return None
    flags = _u32(m, rec + 0x310)
    el = [_u32(m, qw + 0x94 + 0x60 * k) for k in range(3)]
    done = [_u32(m, qw + 0x2D8 + 4 * k) for k in range(3)]

    def picked(k):                       # quest_element_pick_ck(work, k, 1)
        return bool(el[k] & 8) and not (el[k] & 0x40) and bool(done[k] & 0x20)

    def state_ck():                      # quest_element_state_ck
        return any((f & 0x10) and ((f & 0x404) == 0x404 or (f & 0x414) == 0x414) for f in el)
    base = qw + 0x94 + 8
    return {
        'id': qid, 'name': head[:0x2C].split(b'\0')[0].decode('utf-8', 'replace'), 'flags': flags,
        'list_a': read_table(m, base, 11), 'list_b': read_table(m, base + 0x2C, 11),
        'table_sa': read_table(m, base + 0x60), 'table_sb': read_table(m, base + 0xC0),
        'main': bool(flags & 0x00800000) or state_ck() or picked(0), 'main_picked': picked(0),
        # the main goal reached, as the player sees it: picked, or by the element state (e.g. Jhen Mohran repelled)
        'main_done': picked(0) or state_ck(),
        'sub_a': picked(1), 'sub_b': picked(2), 'has_sub': [el[1] != 0, el[2] != 0],
        'sub_failed': [bool(el[1] & 0x40), bool(el[2] & 0x40)],
        'two_targets': rec_slots(m, rec), 'arena': bool(flags & 0x10),
    }


def rec_slots(m, rec):
    """Whether the record's monster slots (+0x314, 8 bytes each; slot 2 unused under quest flag 0x100) name a
    second target different from the first."""
    b = m.read(rec + 0x314, 0x10)
    return b[8] != 0 and b[8] != b[0]


def read_skills(m, A):
    SYSTEM_W = A['SYSTEM_W']
    tab = _u32(m, SYSTEM_W + 0xA4)
    if not _ok(tab):
        return None, None
    players = _u32(m, tab + 0x10 + 2 * 4)
    if not _ok(players):
        return None, None
    me = m.read(SYSTEM_W + 0x27, 1)[0]
    p = players + (me if me < 4 else 0) * 0xB20
    active = struct.unpack('>8H', m.read(p + 0x5F2, 16))
    cat = struct.unpack('>4H', m.read(p + 0x612, 8))
    luck = next((LUCK_SKILLS[s] for s in active if s in LUCK_SKILLS), None)
    felyne = next((CAT_SKILLS[s] for s in (0x10, 0x11) if s in cat), None)
    return luck, felyne


def scene(m, A):
    """The quest scene (_PL_ROOT = move work 0): mode (2 playing, 3 ending), step, timer, end kind (4 = cleared)."""
    tab = _u32(m, A['SYSTEM_W'] + 0xA4)
    if not _ok(tab):
        return None
    root = _u32(m, tab + 0x10)
    if not _ok(root):
        return None
    r = m.read(root, 0x100)
    return {'mode': r[0], 'seq': r[1], 'timer': struct.unpack('>h', r[4:6])[0], 'end': r[0xFA]}


def roll_done(sc):
    """True once this quest's rewards are rolled: quest_scene_end calls quest_result_fill when its timer is 60
    (seq 0), and only a cleared quest (end kind 4) rolls.  The reward tables are NOT cleared when a quest starts:
    before this moment they still hold the previous quest's rewards."""
    if not sc or sc['end'] != 4:
        return False
    # mode 4: leaving the quest after the end scene (the tables are already filled)
    return sc['mode'] == 4 or sc['mode'] == 3 and (sc['seq'] > 0 or sc['timer'] > 60)


def read_rolled(m, A, two_targets=False):
    """The rewards in the tables, by section (call only after roll_done).  Read twice: a read that overlaps the
    game writing them would mix two states."""
    for _ in range(10):
        a = m.read(A['TBL_A'], 0xC0) + m.read(A['TBL_B'], 0xC0)
        if a == m.read(A['TBL_A'], 0xC0) + m.read(A['TBL_B'], 0xC0):
            break
    out = {}
    secs = SECTIONS_A2 if two_targets else SECTIONS_A
    for k, (base, sections) in enumerate(((A['TBL_A'], secs), (A['TBL_B'], [(0, 48, 'others')]))):
        raw = a[0xC0 * k:0xC0 * (k + 1)]
        pairs = [struct.unpack('>Hh', raw[i:i + 4]) for i in range(0, 0xC0, 4)]
        for lo, hi, name in sections:
            got = [(i, n) for i, n in pairs[lo:hi] if i]
            if got:
                out.setdefault(name, []).extend(got)
    return out


def snapshot(m):
    """Everything the app needs from RAM; None for a build we have no addresses for (JP)."""
    A = ADDR.get(getattr(m, 'region', 'eu'))
    if A is None:
        return None
    sc = scene(m, A)
    done = roll_done(sc)
    q = read_quest(m, A)
    return {
        'frame': _u32(m, A['FRAME']), 'ch0': struct.unpack('>H', m.read(A['CH0'], 2))[0],
        'quest': q, 'skills': read_skills(m, A), 'scene': sc, 'done': done,
        'failed': bool(sc) and sc['mode'] in (3, 4) and sc['end'] != 4,
        'rolled': read_rolled(m, A, bool(q and q['two_targets'])) if done else {},
    }


def chance_of(q, targets, luck=None, cat=None):  # arena: gold time assumed (as in odds)
    """Share of the 5400 states giving at least one of `targets` in the main/sub boxes."""
    t = set(targets)
    if not t:
        return None
    hit = 0
    for s in CYCLE:
        got = roll_boxes(s, q, luck, cat)
        if any(i in t for lst in got.values() for i, _ in lst):
            hit += 1
    return hit / float(len(CYCLE))


def assume_goals(q):
    """The quest as the odds should see it.  While the main goal is open, assume it and every open subquest get
    completed (the rewards you can still get); once the main goal is done (the countdown), the subquests are final.
    Returns (quest dict for the model, [main, sub A, sub B] assumed: True / False / None for no such goal)."""
    a = dict(q)
    main_done = q['main_done']
    a['main'] = a['main_picked'] = True
    for k, key in ((0, 'sub_a'), (1, 'sub_b')):
        if q['has_sub'][k] and not q[key] and not main_done and not q['sub_failed'][k]:
            a[key] = True
    goals = [True] + [a[key] if q['has_sub'][k] else None for k, key in ((0, 'sub_a'), (1, 'sub_b'))]
    return a, goals


class Watcher:
    """Turns successive RAM snapshots into what the app shows: the quest, the odds, and each roll once.

    A roll is counted when roll_done() turns true (the quest-end scene passed the roll), so a save state loaded
    before the roll and played again counts as a new attempt, while the stale tables of the previous quest (the
    game does not clear them when a quest starts) are never shown as this quest's rewards."""

    def __init__(self):
        self.tries = {}            # quest id -> [attempts, hits]
        self.last = None           # (quest name, rolled, targets) of the last roll seen
        self._was_done = False
        self._odds_key = self._odds = None
        self._tkey = self._tchance = None
        self._phase, self._rolled = None, {}

    def update(self, m, targets=()):
        s = snapshot(m)
        if s is None:
            return {'phase': 'unsupported'}
        q, rolled, done = s['quest'], s['rolled'], s['done']
        luck, cat = s['skills']
        tg = tuple(targets)
        new_roll = done and not self._was_done
        self._was_done = done
        if q is None:
            self._phase = 'idle'
            if new_roll:
                self.last = ('', rolled, tg)
            return {'phase': 'idle', 'last': self.last}
        qa, assumed = assume_goals(q)
        key = (q['id'], luck, cat, qa['main'], qa['sub_a'], qa['sub_b'], repr(q['list_a']), repr(q['list_b']),
               repr(q['table_sa']), repr(q['table_sb']))
        if key != self._odds_key:
            self._odds_key, self._odds = key, odds(qa, luck, cat)
        if (key, tg) != self._tkey:
            self._tkey, self._tchance = (key, tg), chance_of(qa, tg, luck, cat)
        if new_roll:
            t = self.tries.setdefault(q['id'], [0, 0])
            t[0] += 1
            if any(i in tg for lst in rolled.values() for i, _ in lst):
                t[1] += 1
            self.last = (q['name'], rolled, tg)
        phase = 'rolled' if done else ('failed' if s['failed'] else 'quest')
        if s['scene'] is None and self._phase in ('rolled', 'failed'):
            phase = self._phase          # leaving: the scene is gone a moment before the quest
            rolled = self._rolled
        self._phase, self._rolled = phase, rolled
        return {
            'phase': phase,
            'quest': q['name'], 'qid': q['id'], 'arena': q['arena'],
            'goals': [q['main_done'], q['sub_a'] if q['has_sub'][0] else None, q['sub_b'] if q['has_sub'][1] else None],
            'assumed': assumed, 'subs_count': roll_kind(q) == 'all',
            'luck': luck, 'cat': cat, 'odds': self._odds, 'targets': tg, 'tchance': self._tchance,
            'rolled': rolled, 'tries': tuple(self.tries.get(q['id'], [0, 0])), 'new_roll': new_roll,
        }
