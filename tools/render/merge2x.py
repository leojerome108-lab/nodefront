# Interleave a show's original frames with its rendered in-between frames, then rebuild the web frames.
# usage: python merge2x.py BASE_DIR MID_DIR OUT_WEB_DIR POSTER_FRAME
# original frame f becomes 2f-1; in-between frame k (even) keeps its number.
import os, sys, shutil, subprocess, glob, re
base, mid, out, poster = sys.argv[1:5]
dst = base.rstrip('/') + '_x2'
shutil.rmtree(dst, ignore_errors=True); os.makedirs(dst)
n = 0
for p in glob.glob(os.path.join(base, 'f*.png')):
    f = int(re.search(r'f(\d+)\.png$', p).group(1)); os.link(p, os.path.join(dst, 'f%03d.png' % (2 * f - 1))); n += 1
m = 0
for p in glob.glob(os.path.join(mid, 'f*.png')):
    k = int(re.search(r'f(\d+)\.png$', p).group(1)); assert k % 2 == 0, p
    os.link(p, os.path.join(dst, 'f%03d.png' % k)); m += 1
nums = sorted(int(re.search(r'f(\d+)', x).group(1)) for x in os.listdir(dst))
assert nums == list(range(1, len(nums) + 1)), 'gap in frames'
print('merged', n, '+', m, '=', len(nums))
for sub in ('d', 'm'):
    shutil.rmtree(os.path.join(out, sub), ignore_errors=True)
for fn in ('bounds.json', 'poster.webp'):
    if os.path.exists(os.path.join(out, fn)): os.remove(os.path.join(out, fn))
subprocess.run([sys.executable, 'seq.py', dst, out, '800', poster], check=True)
