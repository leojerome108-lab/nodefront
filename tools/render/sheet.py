# contact sheet: sheet.py outdir out.jpg [cols] [#bg]
import sys, glob, os
from PIL import Image
d, out = sys.argv[1], sys.argv[2]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 3
hexc = (sys.argv[4] if len(sys.argv) > 4 else '#f5f5f7').lstrip('#')
bg = tuple(int(hexc[i:i+2], 16) for i in (0, 2, 4))
fs = sorted(glob.glob(os.path.join(d, 'f*.png')))
ims = []
for f in fs:
    im = Image.open(f).convert('RGBA'); b = Image.new('RGBA', im.size, bg + (255,)); b.alpha_composite(im); ims.append(b.convert('RGB'))
w, h = ims[0].size
rows = (len(ims) + cols - 1) // cols
S = Image.new('RGB', (w * cols, h * rows), (255, 255, 255))
for i, im in enumerate(ims):
    S.paste(im, ((i % cols) * w, (i // cols) * h))
S.save(out, quality=88)
