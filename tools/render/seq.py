# Render frames (RGBA PNG) -> page frames: composite on the page colour, WebP desktop + phone sizes.
# seq.py SRC_DIR OUT_DIR [mobile_width] [poster_frame] [#bg]
import sys
import numpy as np, os, glob, json
from PIL import Image, ImageFilter
src, out = sys.argv[1], sys.argv[2]
mw = int(sys.argv[3]) if len(sys.argv) > 3 else 600
poster = int(sys.argv[4]) if len(sys.argv) > 4 else 1
hexc = (sys.argv[5] if len(sys.argv) > 5 else '#ffffff').lstrip('#')
bg = tuple(int(hexc[i:i+2], 16) for i in (0, 2, 4))
os.makedirs(out + '/d', exist_ok=True); os.makedirs(out + '/m', exist_ok=True)
done = 0
bounds = {}
for f in sorted(glob.glob(os.path.join(src, 'f*.png'))):
    i = int(os.path.basename(f)[1:4])
    dd = os.path.join(out, 'd', '%03d.webp' % i)
    src_im = Image.open(f)
    opaque = None
    if 'A' in src_im.getbands() and np.asarray(src_im.getchannel('A')).min() < 250:
        a = src_im.getchannel('A'); m = np.asarray(a) > 100
    else:  # opaque render on a flat colour: the object is whatever clearly differs from the corners
        px = np.asarray(src_im.convert('RGB')).astype(int); a = src_im
        ref = np.median(np.concatenate([px[:8, :8].reshape(-1, 3), px[:8, -8:].reshape(-1, 3)]), 0)
        m = np.abs(px - ref).max(2) > 28
        opaque = ref
    # rows/columns need a few solid pixels, so faint smoke and stray render noise don't count as the object
    rows = np.where(m.sum(1) > max(2, a.width * 0.004))[0]; cols = np.where(m.sum(0) > max(2, a.height * 0.004))[0]
    bb = (cols[0], rows[0], cols[-1] + 1, rows[-1] + 1) if len(rows) and len(cols) else (0, 0, a.width, a.height)
    bounds[i] = [round(bb[1] / a.height, 3), round(bb[3] / a.height, 3), round(bb[0] / a.width, 3), round(bb[2] / a.width, 3)]
    if os.path.exists(dd) and os.path.getmtime(dd) > os.path.getmtime(f):
        continue
    im = Image.open(f).convert('RGBA')
    b = Image.new('RGBA', im.size, bg + (255,)); b.alpha_composite(im); rgb = b.convert('RGB')
    if opaque is not None:  # opaque frames fade into their flat colour at every edge, so no frame edge shows on the page
        h, w = rgb.height, rgb.width
        ry = np.clip(np.minimum(np.arange(h), np.arange(h)[::-1]) / (0.09 * h), 0, 1); ry = ry * ry * (3 - 2 * ry)
        rx = np.clip(np.minimum(np.arange(w), np.arange(w)[::-1]) / (0.09 * w), 0, 1); rx = rx * rx * (3 - 2 * rx)
        k = ry[:, None] * rx[None, :]
        tgt = np.array(bg, float) if len(sys.argv) > 5 else opaque  # the page colour when given, else the corners'
        px2 = np.asarray(rgb).astype(float); bw = max(4, int(0.03 * h))
        border = np.concatenate([px2[:bw].reshape(-1, 3), px2[-bw:].reshape(-1, 3), px2[:, :bw].reshape(-1, 3), px2[:, -bw:].reshape(-1, 3)])
        lit = float(np.clip(np.max(np.median(border, 0) - tgt) / 6.0, 0, 1))
        if lit > 0:  # the lit counter reaches the frame edge (close-ups): darken it in a round vignette, never the object
            yy = (np.arange(h) - (h - 1) / 2) / (h / 2); xx = (np.arange(w) - (w - 1) / 2) / (w / 2)
            v = np.clip((np.sqrt(yy[:, None] ** 2 + xx[None, :] ** 2) - 0.5) / 0.45, 0, 1); v = v * v * (3 - 2 * v)
            keep = Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(14))
            k = k * np.maximum(1 - lit * v, np.asarray(keep).astype(float) / 255)
        if os.environ.get('ROUND'):  # a whole lit scene (table, window light): fade out in a soft circle so no square edge shows
            yy = (np.arange(h) - (h - 1) / 2) / (h / 2); xx = (np.arange(w) - (w - 1) / 2) / (w / 2)
            r0 = float(os.environ['ROUND']) if os.environ['ROUND'] != '1' else 0.6   # where the fade starts (share of the half-width)
            v = np.clip((np.sqrt(yy[:, None] ** 2 + xx[None, :] ** 2) - r0) / (1 - r0), 0, 1); k = k * (1 - v * v * (3 - 2 * v))
        rgb = Image.fromarray((tgt + (np.asarray(rgb).astype(float) - tgt) * k[..., None]).round().clip(0, 255).astype(np.uint8))
    rgb.save(dd, 'WEBP', quality=86, method=6)
    mh = round(rgb.height * mw / rgb.width)
    rgb.resize((mw, mh), Image.LANCZOS).save(os.path.join(out, 'm', '%03d.webp' % i), 'WEBP', quality=80, method=6)
    if i == poster:
        rgb.save(os.path.join(out, 'poster.webp'), 'WEBP', quality=86, method=6)
    done += 1
# per-frame object box [top, bottom, left, right] as shares of the frame: the page keeps text clear of it
n = max(bounds) if bounds else 0
json.dump([bounds.get(k) for k in range(1, n + 1)], open(os.path.join(out, 'bounds.json'), 'w'), separators=(',', ':'))
print('converted', done, 'bounds', len(bounds))
