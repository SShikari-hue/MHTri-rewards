#!/usr/bin/env python3
"""Draws the app icon (a reward chest) -> icon.png (AppImage, window) and icon.ico (Windows). Needs Pillow."""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024
img = Image.new('RGBA', (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((40, 40, S - 40, S - 40), radius=200, fill='#15201e')
gold, dark, wood, wood2, sea = '#eac54f', '#a8851f', '#8a5a2b', '#6b431f', '#5cbcb2'
for x, y, r in ((300, 250, 46), (512, 190, 60), (724, 250, 46)):                 # gems above the chest
    d.polygon([(x, y - r), (x + r, y), (x, y + r), (x - r, y)], fill=sea)
    d.polygon([(x, y - r), (x + r, y), (x, y)], fill='#8fd8cf')
d.rounded_rectangle((200, 470, 824, 850), radius=40, fill=wood)                  # body
d.pieslice((200, 330, 824, 610), 180, 360, fill=wood2)                           # lid
d.rectangle((200, 466, 824, 500), fill=dark)                                     # rim
for x in (250, 740):                                                             # bands
    d.rectangle((x, 380, x + 34, 850), fill=gold)
d.rounded_rectangle((452, 500, 572, 640), radius=18, fill=gold)                  # lock
d.ellipse((494, 540, 530, 576), fill='#15201e')
d.rectangle((505, 568, 519, 610), fill='#15201e')
img = img.resize((256, 256), Image.LANCZOS)
img.save(os.path.join(HERE, 'icon.png'))
img.save(os.path.join(HERE, 'icon.ico'), sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print('icon.png, icon.ico')
