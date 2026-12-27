"""Draws blurry tables with known answers, reads every cell 5 ways, saves the reads.
Input: a random seed. Output: data/<name>.json. Needs: pip install rapidocr-onnxruntime pillow opencv-python numpy
The reader here (RapidOCR) is only a STAND-IN. In the real project Patram does the reading.
Usage: python make_pages.py mytest 4242 30"""
import sys, json, random, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from rapidocr_onnxruntime import RapidOCR
L, D = '/usr/share/fonts/truetype/liberation/', '/usr/share/fonts/truetype/dejavu/'
FONTS = [L+'LiberationSans-Regular.ttf', L+'LiberationSerif-Regular.ttf', L+'LiberationMono-Regular.ttf', D+'DejaVuSans.ttf', D+'DejaVuSerif.ttf']
W, H, R, C = 300, 56, 8, 4          # 8 rows + total row, 4 columns + total column

def indian(v):                      # 123456 -> 1,23,456
    s = str(v)
    if len(s) <= 3: return s
    h, t, p = s[:-3], s[-3:], []
    while len(h) > 2: p.insert(0, h[-2:]); h = h[:-2]
    return ','.join(([h] if h else []) + p + [t])

def draw(text, font, size):
    im = Image.new('L', (W, H), 255)
    ImageDraw.Draw(im).text((14, H//2), text, font=ImageFont.truetype(font, size), fill=0, anchor='lm')
    return np.array(im)

def degrade(a, blur, contrast, noise, q):
    a = cv2.GaussianBlur(a, (0, 0), blur); a = cv2.addWeighted(a, contrast, a, 0, 255*(1-contrast)*.8)
    n = np.zeros(a.shape, np.int16); cv2.randn(n, 0, noise)
    a = np.clip(a.astype(np.int16)+n, 0, 255).astype(np.uint8)
    return cv2.imdecode(cv2.imencode('.jpg', a, [1, q])[1], 0)

def page():
    scale = [random.choice([300, 3000, 20000]) for _ in range(C)]
    body = np.array([[random.randint(scale[c]//10, scale[c]) for c in range(C)] for _ in range(R)])
    T = np.zeros((R+1, C+1), int); T[:R, :C] = body; T[:R, C] = body.sum(1); T[R] = T[:R].sum(0)
    P, wrong = T.copy(), None
    if random.random() < .4:        # the PAPER is wrong: one printed digit differs from the true table
        i, j = random.randint(0, R), random.randint(0, C); s = str(T[i, j]); k = random.randrange(len(s))
        d = random.choice([x for x in '0123456789' if x != s[k] and not (k == 0 and x == '0')])
        P[i, j] = int(s[:k]+d+s[k+1:]); wrong = i*(C+1)+j
    f, sz = random.choice(FONTS), random.randint(17, 25)
    blur, con, no, q = random.uniform(.6, 1.9), random.uniform(.45, 1), random.uniform(2, 11), random.randint(40, 90)
    imgs = []
    for v in P.ravel():
        a = draw(indian(v), f, sz)
        if random.random() < .03:   # a smudge covering about one digit
            x = random.randint(16, 16+int(sz*.55*len(str(v))))
            cv2.ellipse(a, (x, 28+random.randint(-3, 3)), (int(sz*.35), int(sz*.4)), 0, 0, 360, int(random.uniform(60, 150)), -1)
        imgs.append(degrade(a, blur*random.uniform(.92, 1.08), con, no, q))
    return T, P, wrong, imgs

def views(a):                       # five different looks at the same cell; the tight crop is the best single one
    enh = cv2.normalize(cv2.GaussianBlur(a, (0, 0), .9), None, 0, 255, cv2.NORM_MINMAX)
    b = cv2.normalize(cv2.GaussianBlur(a, (0, 0), 1.2), None, 0, 255, cv2.NORM_MINMAX)
    x, y, w, h = cv2.boundingRect(cv2.morphologyEx((b < 150).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
    tight = a[max(0, y-7):y+h+7, max(0, x-9):x+w+9] if w > 6 and h > 6 else a
    return [tight, a[8:-8], cv2.resize(a, None, fx=1.6, fy=1.6, interpolation=cv2.INTER_CUBIC), enh,
            cv2.addWeighted(enh, 1.7, cv2.GaussianBlur(enh, (0, 0), 2.5), -.7, 0)]

if __name__ == '__main__':
    name, seed, n = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
    random.seed(seed); cv2.setRNGSeed(seed); eng = RapidOCR(intra_op_num_threads=2); out = []
    for _ in range(n):
        T, P, wrong, imgs = page(); V = [views(a) for a in imgs]; cols = []
        for j in range(5):
            r = eng.text_recognizer([cv2.cvtColor(np.ascontiguousarray(v[j]), cv2.COLOR_GRAY2BGR) for v in V])[0]
            cols.append([[''.join(c for c in x[0] if c.isdigit()), float(x[1])] for x in r])
        out.append(dict(printed=P.ravel().tolist(), true=T.ravel().tolist(), wrong_cell=wrong, reads=[list(t) for t in zip(*cols)]))
    json.dump(out, open(f'data/{name}.json', 'w')); print('saved', len(out), 'pages')
