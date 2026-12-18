#!/usr/bin/env python3
"""Builds data/rewards.json from the game disc: item names and the reward-related skill names in the five
languages of the European release (it, en, fr, es, de).

  python tools/extract.py --disc <extracted DATA partition>     (or set MHTRI_DISC)

Extract the disc with Dolphin (right click > Properties > Filesystem > Extract Entire Disc, or
`dolphin-tool extract`); the folder passed is the one holding files/ and sys/.
Sources: files/00/data00_<lang>.bin, an "OMOM" text archive: block 0 table 0 = item names (index = item id),
block 4 table 2 = skill names (index = skill id), block 4 table 4 = Felyne skill names.
"""
import argparse, json, os, struct

LANGS = {'it': 'ita', 'en': 'eng', 'fr': 'fre', 'es': 'spa', 'de': 'ger'}
SKILLS = {'good': 0x91, 'great': 0x92, 'bad': 0x93, 'horrible': 0x94}       # Pl_Skill ids
CAT_SKILLS = {'ultra': 0x10, 'lucky': 0x11}                                  # Felyne skill ids


def omom(path):
    """tables[block][table] -> list of strings"""
    b = open(path, 'rb').read()
    if b[:4] != b'OMOM':
        raise ValueError('not an OMOM archive: ' + path)
    n = struct.unpack('>I', b[4:8])[0]
    off, out = 0x40, []
    for i in range(n):
        size = struct.unpack('>I', b[0x0C + i * 8:0x10 + i * 8])[0]
        tables = []
        if off + 4 <= len(b):
            first = struct.unpack('>I', b[off:off + 4])[0]
            h = 0
            while h < first and h + 8 <= size:
                to, cnt = struct.unpack('>II', b[off + h:off + h + 8])
                if not cnt or to >= size or off + to + cnt * 4 > len(b):
                    break
                t = []
                for k in range(cnt):
                    s = off + struct.unpack('>I', b[off + to + 4 * k:off + to + 4 * k + 4])[0]
                    e = b.find(b'\0', s)
                    t.append(b[s:e if e >= 0 else len(b)].decode('utf-8', 'replace'))
                tables.append(t)
                h += 8
        out.append(tables)
        off += size
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--disc', default=os.environ.get('MHTRI_DISC'), help='extracted DATA partition')
    a = ap.parse_args()
    if not a.disc:
        ap.error('--disc (or MHTRI_DISC) is required')
    T = {l: omom(os.path.join(a.disc, 'files', '00', 'data00_%s.bin' % f)) for l, f in LANGS.items()}
    items = {}
    for i in range(1, len(T['en'][0][0])):
        if T['en'][0][0][i]:
            items[str(i)] = {l: T[l][0][0][i] for l in LANGS}
    skills = {k: {l: T[l][4][2][v] for l in LANGS} for k, v in SKILLS.items()}
    skills.update({k: {l: T[l][4][4][v] for l in LANGS} for k, v in CAT_SKILLS.items()})
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'rewards.json')
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'items': items, 'skills': skills}, f, ensure_ascii=False, separators=(',', ':'))
    print(os.path.normpath(out), len(items), 'items;', skills['good'])


if __name__ == '__main__':
    main()
