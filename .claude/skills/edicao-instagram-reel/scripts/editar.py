#!/usr/bin/env python3
"""Edita um vídeo falado no estilo "criador cinematográfico" para Reels/TikTok (1080x1920).

  editar.py transcrever video.mp4 pasta/            -> pasta/palavras.json
  editar.py quadro      video.mp4 pasta/ roteiro.json 12.5 saida.jpg   (prévia de um instante da saída)
  editar.py render      video.mp4 pasta/ roteiro.json saida.mp4
"""
import json, multiprocessing as mp, os, re, subprocess, sys, wave
import numpy as np

FPS, SR, W, H = 30, 48000, 1080, 1920
M = 8                      # quadros da transição que esconde cada emenda
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
CREME, PRETO = (240, 234, 222, 255), (14, 14, 16, 255)
CORES = {
    # escuro, dessaturado, sombras frias e pele quente
    'cinema': "curves=all='0/0.015 0.2/0.14 0.5/0.475 0.8/0.79 1/0.94',"
              "colorbalance=rs=-0.05:gs=0.0:bs=0.05:rm=0.03:bm=-0.02:rh=0.01:bh=0.0,eq=saturation=0.84,vignette=PI/5.5",
    'suave': "curves=all='0/0.01 0.2/0.165 0.5/0.515 0.8/0.82 1/0.985',eq=saturation=1.05,vignette=PI/7",
    'nenhuma': "null",
}


def run(cmd, **k):
    return subprocess.run(cmd, check=True, **k)


def sonda(v):
    o = run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
             'stream=width,height:stream_side_data=rotation:format=duration', '-of', 'json', v], capture_output=True, text=True).stdout
    j = json.loads(o); s = j['streams'][0]; w, h = s['width'], s['height']
    if any(abs(int(d.get('rotation', 0))) % 180 == 90 for d in s.get('side_data_list', [])):
        w, h = h, w
    return w, h, float(j['format']['duration'])


# ---------------------------------------------------------------- transcrição
def transcrever(video, pasta, modelo='large-v3'):
    import whisper
    os.makedirs(pasta, exist_ok=True); a = f'{pasta}/a.wav'
    run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vn', '-ac', '1', '-ar', '16000', '-af', 'aresample=async=1:first_pts=0', a])
    r = whisper.load_model(modelo, device='cpu', download_root=os.environ.get('WHISPER_DIR')).transcribe(
        a, language='pt', word_timestamps=True, fp16=False, beam_size=1, condition_on_previous_text=False)
    P = [dict(word=w['word'].strip(), start=round(float(w['start']), 2), end=round(float(w['end']), 2)) for s in r['segments'] for w in s['words']]
    json.dump(dict(palavras=P, silencios=silencios(a)), open(f'{pasta}/palavras.json', 'w'), ensure_ascii=False)
    print(' '.join(f"{i}:{p['word']}[{p['start']:.1f}]" for i, p in enumerate(P)))


def silencios(a, db=-34, d=.55):
    e = run(['ffmpeg', '-i', a, '-af', f'silencedetect=noise={db}dB:d={d}', '-f', 'null', '-'], capture_output=True, text=True).stderr
    s = [float(x) for x in re.findall(r'silence_start: (-?[\d.]+)', e)]; f = [float(x) for x in re.findall(r'silence_end: ([\d.]+)', e)]
    return [(max(0, x), y) for x, y in zip(s, f)]


# ---------------------------------------------------------------- pausas sem emenda visível
def fluxo(A, B, al, g=None):
    """Quadro intermediário entre A e B, movendo a imagem em vez de só misturar."""
    import cv2
    h, w = A.shape[:2]; e = min(1, 386 / w); d = fluxo.d = getattr(fluxo, 'd', None) or cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    p = lambda q: cv2.resize(q if q.ndim == 2 else cv2.cvtColor(q, cv2.COLOR_RGB2GRAY), None, fx=e, fy=e, interpolation=cv2.INTER_AREA)
    a, b = p(A), p(B); f, v = d.calc(a, b, None), d.calc(b, a, None)
    if e < 1: f, v = (cv2.resize(q, (w, h)) / e for q in (f, v))
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    k = dict(interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    wa = cv2.remap(A, x - al * f[..., 0], y - al * f[..., 1], **k).astype(np.float32)
    wb = cv2.remap(B, x - (1 - al) * v[..., 0], y - (1 - al) * v[..., 1], **k).astype(np.float32)
    r = float(np.abs(wa - wb)[int(h * .33):int(h * .66), int(w * .25):int(w * .72)].mean())
    return np.clip(wa * (1 - al) + wb * al, 0, 255).astype(np.uint8), r


def _pausa(x):
    import cv2
    a, b, livre, arq, forma, alvo = x; cv2.setNumThreads(1)
    G = np.memmap(arq, np.uint8, 'r', shape=forma)
    fa, fb = int(np.ceil(a * FPS)) + 1, min(int(b * FPS) - 1, len(G) - 1); K = max(M + 2, round(alvo * FPS) - 2)
    if livre:                                   # coberta por cartão: a emenda não aparece
        i = fa + 1; j = fb - (K - M - 1)
        return (i, j, round((K + 2) / FPS, 2)) if j - M > i else None
    sm = {n: cv2.resize(G[n], (97, 171), interpolation=cv2.INTER_AREA).astype(np.float32) for n in range(fa, fb + 1)}
    pe = np.full((171, 97), .5, np.float32); pe[58:112, 25:68] = 3
    C = {}
    for i in range(fa, fb - M):
        for j in range(i + M + 1, fb + 1):
            k = (i - fa) + M + (fb - j)
            if k >= K:
                C.setdefault(k, []).append((float(np.mean([(np.abs(sm[i + q] - sm[j - M + q]) * pe).mean() for q in (0, 4, 8)])), i, j))
    # do mais curto ao mais longo; aceita o primeiro que não deixa fantasma
    for k, lim in [(k, 6.3) for k in sorted(C) if k <= 25] + [(k, 8.5) for k in sorted(C)]:
        for d, i, j in sorted(C[k])[:2]:
            if d <= 12.6 and max(fluxo(G[i + q], G[j - M + q], q / 8)[1] for q in (3, 5)) <= lim:
                return i, j, round((k + 2) / FPS, 2)


class Tempo:
    """Converte tempo da gravação em tempo da edição."""
    def __init__(s, ini, fim, cortes):
        s.itens, s.seg = [], []; p = round(ini * FPS); q = p / FPS; f = int(fim * FPS)
        for i, j, *_ in cortes:
            s.itens += range(p, i); s.itens += [(i + k, j - M + k, (k + .5) / M) for k in range(M)]; p = j
            s.seg.append((q, (i + M / 2) / FPS)); q = (j - M / 2) / FPS
        s.itens += range(p, f); s.seg.append((q, f / FPS)); s.n = len(s.itens)

    def q(s, t):                                # -> quadro da edição
        o = 0
        for x, y in s.seg:
            if t <= y: return round((o + max(0, t - x)) * FPS)
            o += y - x
        return s.n


# ---------------------------------------------------------------- letras
def _fonte(it, z):
    from PIL import ImageFont
    return ImageFont.truetype(f"{ASSETS}/{'InstrumentSerif-Italic.ttf' if it else 'InterDisplay-Bold.otf'}", round(z * (1.2 if it else 1)))


def _trechos(t):
    r, it = [], False
    for q in t.split('*'):
        if q: r.append((q, it))
        it = not it
    return r


def _larg(t, z):
    return sum(sum(_fonte(i, z).getlength(c) + (0 if i else -.045 * z) for c in q) for q, i in _trechos(t))


def _linha(d, x, y, t, z, cor):
    for q, it in _trechos(t):
        f = _fonte(it, z)
        for n, c in enumerate(q):               # espaçamento apertado, letra a letra, com kerning
            d.text((x, y), c, font=f, fill=cor, anchor='ls')
            av = f.getlength(q[n:n + 2]) - f.getlength(q[n + 1:n + 2]) if n + 1 < len(q) else f.getlength(c)
            x += av + (0 if it else -.045 * z)


def legenda(t, z=64, mx=830):
    from PIL import Image, ImageDraw
    ws = []; it = False
    for w in t.split(' '):                      # fecha o itálico em cada palavra para poder quebrar
        n = w.count('*'); ws.append(('*' if it and not w.startswith('*') else '') + w + ('*' if (it ^ (n % 2 == 1)) else ''))
        it ^= n % 2 == 1
    ls = [' '.join(ws)]
    if _larg(ls[0], z) > mx:
        k = min(range(1, len(ws)), key=lambda k: max(_larg(' '.join(ws[:k]), z), _larg(' '.join(ws[k:]), z)))
        ls = [' '.join(ws[:k]), ' '.join(ws[k:])]
        if max(_larg(l, z) for l in ls) > mx: sys.exit(f'Legenda longa demais, divida em duas: {t}')
    im = Image.new('RGBA', (W, 230)); d = ImageDraw.Draw(im)
    for n, l in enumerate(ls):
        w = _larg(l, z); y = 14 + n * 84
        d.rounded_rectangle((W / 2 - w / 2 - 22, y, W / 2 + w / 2 + 18, y + 88), 12, fill=(10, 10, 12, 205))
    for n, l in enumerate(ls): _linha(d, W / 2 - _larg(l, z) / 2, 14 + n * 84 + 65, l, z, CREME)
    return im


def pilha(linhas, vis, cor=CREME, centro=False, zmax=150, larg=880, alt=390, sombra=True):
    """Linhas empilhadas e coladas; só as `vis` primeiras aparecem, mas o tamanho já é o final."""
    from PIL import Image, ImageDraw, ImageFilter
    z = zmax
    while z > 40 and (max(_larg(l, z) for l in linhas) > larg or .84 * z * len(linhas) > alt): z -= 2
    im = Image.new('RGBA', (W, H if centro else alt + 90)); d = ImageDraw.Draw(im); passo = .84 * z
    y0 = H / 2 - passo * len(linhas) / 2 + z * .7 if centro else z * .95
    for n, l in enumerate(linhas[:vis]):
        _linha(d, W / 2 - _larg(l, z) / 2 if centro else 84, y0 + n * passo, l, z, cor)
    if sombra and not centro:
        a = im.getchannel('A').filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * .55)
        s = Image.new('RGBA', im.size, (0, 0, 0, 255)); s.putalpha(a); s.alpha_composite(im); im = s
    return im


def _pre(im):
    """RGBA -> (y0, y1, x0, x1, cor pré-multiplicada, 1-alfa) recortado ao conteúdo."""
    b = im.getbbox()
    if not b: return None
    q = np.asarray(im.crop(b)).astype(np.float32); a = q[..., 3:] / 255
    return b[1], b[3], b[0], b[2], q[..., :3] * a, 1 - a


def cola(f, p, y):
    if p is None: return
    a, b, x0, x1, c, k = p; r = f[y + a:y + b, x0:x1]; r[:] = (r * k + c).astype(np.uint8)


# ---------------------------------------------------------------- plano da edição
def planejar(video, pasta, R):
    D = json.load(open(f'{pasta}/palavras.json')); P, S = D['palavras'], D['silencios']; w, h, dur = sonda(video)
    ini, fim = R.get('inicio', 0), min(R.get('fim', dur), dur - .05); arq = f'{pasta}/cinza.raw'

    def st(k):                                  # começo real da palavra k (a transcrição às vezes "invade" o silêncio)
        if k is None or k >= len(P): return fim
        s, e = P[k]['start'], P[k]['end']
        for a, b in S:
            if a - .12 <= s < b and e > b: return b - .05
        return s
    T0 = lambda c: c['t'] if 't' in c else st(c['linhas'][0][0])
    cob = [(T0(c), st(c['ate'])) for c in R.get('cartoes', [])] + [(st(c['de']), st(c['ate'])) for c in R.get('imagens', [])]
    if not os.path.exists(arq):
        run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-an', '-vf', f'fps={FPS},scale=386:684:force_original_aspect_ratio=increase,crop=386:684,format=gray', '-f', 'rawvideo', arq])
    nq = os.path.getsize(arq) // (386 * 684); fim = min(fim, nq / FPS)
    alvo = R.get('pausa', .4); mn = max(.58, alvo + .15)
    X = [(a, b, any(x <= a + .1 and b <= y + .1 for x, y in cob), arq, (nq, 684, 386), alvo) for a, b in S if a > ini and b < fim and b - a >= mn]
    with mp.get_context('spawn').Pool(4) as pool: C = [c for c in pool.map(_pausa, X, 1) if c]
    T = Tempo(ini, fim, C)
    print(f'{len(X)} pausas longas, {len(C)} encurtadas; {T.n / FPS:.1f}s'); q = lambda k: T.q(st(k))
    ev = dict(leg=[], pil=[], car=[], zoom=[], img=[])
    for c in R.get('cartoes', []):
        ev['car'].append((T.q(T0(c)), q(c['ate']), [(T.q(T0(c)) if n == 0 else q(l[0])) for n, l in enumerate(c['linhas'])], [l[1] for l in c['linhas']], c.get('fundo', 'branco')))
    g = R.get('gancho')
    if g: ev['pil'].append((0, round(g['dura'] * FPS), [2 + n * 8 for n in range(len(g['linhas']))], g['linhas'], False))
    for c in R.get('palavras', []):
        ev['pil'].append((q(c['linhas'][0][0]), q(c['ate']), [q(l[0]) for l in c['linhas']], [l[1] for l in c['linhas']], not c.get('com_legenda', False)))
    for c in R.get('imagens', []): ev['img'].append((q(c['de']), q(c['ate']), os.path.join(R.get('pasta_imagens', ''), c['arquivo'])))
    L = [l for l in R['legendas'] if l[2]]
    for n, (a, b, t) in enumerate(L):
        s, e = q(a), T.q(P[b]['end']) + 8; nx = q(L[n + 1][0]) if n + 1 < len(L) else T.n
        e = nx if nx - e < 20 else min(e, nx)
        # um texto por vez: a legenda sai quando há texto grande ou cartão na mesma hora
        for x, y in [(p[0], p[1]) for p in ev['pil'] if p[4]] + [(p[0], p[1]) for p in ev['car']]:
            if min(e, y) - max(s, x) > .3 * (e - s): s = e
            elif s < x < e: e = x
            elif s < y < e: s = y
        if e - s > 8: ev['leg'].append((s, e, t))
    for c in R.get('zooms', []): ev['zoom'].append((q(c['de']), q(c['ate']), c.get('z', 1.12)))
    return T, ev, (w, h)


def curva_zoom(n, zs, base=.05):
    """Aproximação lenta e contínua + reforço suave nas frases-chave. Nunca salta."""
    t = np.arange(n) / FPS; z = 1.015 + base * (1 - np.cos(2 * np.pi * t / 22)) / 2
    for a, b, k in zs:
        r = 14; s = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1)); i = np.arange(n)
        z = z + (k - 1) * np.minimum(s((i - a) / r), s((b + 20 - i) / 20))
    return z


def quadros(video, dim, R, itens, lo, hi):
    """Gera os quadros lo..hi já corrigidos de cor, lendo a gravação em ordem (pouca memória)."""
    w, h = dim; e = min(1, W / w); w, h = round(w * e / 2) * 2, round(h * e / 2) * 2
    ds = lambda x: (x, x) if isinstance(x, int) else x[:2]
    p0 = ds(itens[lo])[0]; vf = f"fps={FPS}" + (',hqdn3d=1.2:1.2:4:4' if dim[0] < 1000 else '') + (',hflip' if R.get('espelhar') else '') + f",scale={w}:{h}:flags=lanczos,{CORES[R.get('cor', 'cinema')]},format=rgb24"
    pr = subprocess.Popen(['ffmpeg', '-v', 'fatal', '-ss', f'{max(0, p0 / FPS - .001):.4f}', '-i', video, '-an', '-vf', vf, '-threads', '2', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    buf, prox, ult = {}, p0, None
    def pega(n):
        nonlocal prox, ult
        while prox <= n:
            d = pr.stdout.read(w * h * 3)
            if len(d) == w * h * 3: ult = np.frombuffer(d, np.uint8).reshape(h, w, 3)
            if ult is None: sys.exit('Não consegui ler a imagem da gravação')
            buf[prox] = ult; prox += 1
        return buf[n]
    for n in range(lo, hi):
        a, b = ds(itens[n])
        if a == b: f = pega(a)
        else: B = pega(b); f = fluxo(buf[a], B, itens[n][2])[0]
        for k in [k for k in buf if k < a]: del buf[k]
        yield n, f
    pr.kill(); pr.wait()


def imagem(arq, k, n, inverte):
    """Foto (movimento lento) ou vídeo de apoio, em tela cheia, com a mesma cor do resto."""
    import cv2
    if arq.lower().endswith(('.mp4', '.mov', '.webm')):
        c = cv2.VideoCapture(arq); c.set(cv2.CAP_PROP_POS_MSEC, 1000 * k / FPS); ok, f = c.read()
        if not ok: sys.exit(f'Vídeo de apoio curto demais: {arq}')
        f, z = cv2.cvtColor(f, cv2.COLOR_BGR2RGB), 1
    else:
        c = getattr(imagem, 'c', {}); imagem.c = c
        if arq not in c:
            if not os.path.exists(arq): sys.exit(f'Imagem não encontrada: {arq}')
            f = cv2.cvtColor(cv2.imread(arq), cv2.COLOR_BGR2RGB).astype(np.float32); y = f.mean(2, keepdims=True)
            f = (y + (f - y) * .88) * .9; h, w = f.shape[:2]; a, b = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
            c.clear(); c[arq] = np.clip(f * (1 - .22 * np.clip(a * a + b * b - .5, 0, 1.5))[..., None], 0, 255).astype(np.uint8)
        f = c[arq]; p = k / max(1, n); z = 1.02 + .10 * (1 - p if inverte else p)
    h, w = f.shape[:2]; e = max(W / w, H / h) * z
    return cv2.warpAffine(f, np.float32([[e, 0, (W - w * e) / 2], [0, e, (H - h * e) / 2]]), (W, H), flags=cv2.INTER_AREA if e < .6 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def pedaco(x):
    video, dim, R, T, ev, lo, hi, saida = x
    import cv2; cv2.setNumThreads(1)
    z = curva_zoom(T.n, ev['zoom'], R.get('zoom_lento', .05)); cx, cy = R.get('rosto', [.5, .48]); cache = {}
    def art(k, f):
        if k not in cache:
            if len(cache) > 6: cache.pop(next(iter(cache)))
            cache[k] = f()
        return cache[k]
    pr = None if saida is None else subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-threads', '1', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '19', '-maxrate', '10M', '-bufsize', '20M',
        '-profile:v', 'high', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-video_track_timescale', '15360', saida], stdin=subprocess.PIPE)
    for n, f in quadros(video, dim, R, T.itens, lo, hi):
        car = next((c for c in ev['car'] if c[0] <= n < c[1]), None)
        if car:
            a, b, ts, ls, fundo = car; v = max(1, sum(n >= t for t in ts)); br = fundo == 'branco'
            q = np.full((H, W, 3), 250 if br else 12, np.uint8)
            cola(q, art(('c', a, v), lambda: _pre(pilha(ls, v, PRETO if br else CREME, True, 190, 900, 900))), 0)
        else:
            im = next((c for c in enumerate(ev['img']) if c[1][0] <= n < c[1][1]), None)
            h, w = f.shape[:2]; e = max(W / w, H / h) * z[n]; px, py = cx * w, cy * h
            tx = min(0, max(W - w * e, W * cx - px * e)); ty = min(0, max(H - h * e, H * cy - py * e))
            if im: q = imagem(im[1][2], n - im[1][0], im[1][1] - im[1][0], im[0] % 2)
            else: q = cv2.warpAffine(f, np.float32([[e, 0, tx], [0, e, ty]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
            s = .55 if w < 700 else .12; q = cv2.addWeighted(q, 1 + s, cv2.GaussianBlur(q, (0, 0), 2.2), -s, 0)
            if n < 9 and R.get('abertura_pb', True):       # preto e branco -> cor
                k = max(0, (n - 2) / 7); g = cv2.cvtColor(cv2.cvtColor(q, cv2.COLOR_RGB2GRAY), cv2.COLOR_GRAY2RGB); q = cv2.addWeighted(q, k, g, 1 - k, 0)
            p = next((c for c in ev['pil'] if c[0] <= n < c[1]), None)
            if p:
                v = sum(n >= t for t in p[2])
                if v: cola(q, art(('p', p[0], v), lambda: _pre(pilha(p[3], v))), R.get('altura_palavras', 250))
            if not (p and p[4]):
                l = next((c for c in ev['leg'] if c[0] <= n < c[1]), None)
                if l: cola(q, art(('l', l[0]), lambda: _pre(legenda(l[2]))), R.get('altura_legenda', 1235))
        if pr is None: return q
        pr.stdin.write(q.tobytes())
    pr.stdin.close(); assert pr.wait() == 0, saida


# ---------------------------------------------------------------- som
def limpa_voz(pasta):
    """Tira ruído de carro/ambiente com DeepFilterNet (gratuito, local). Sem ele, usa o filtro simples do ffmpeg."""
    b = f'{pasta}/deep-filter'
    try:
        if not os.path.exists(b):
            import urllib.request
            urllib.request.urlretrieve('https://github.com/Rikorose/DeepFilterNet/releases/download/v0.5.6/deep-filter-0.5.6-x86_64-unknown-linux-musl', b); os.chmod(b, 0o755)
        run([b, '-D', '--atten-lim-db', '20', '-o', f'{pasta}/limpo', f'{pasta}/full.wav'], capture_output=True); return f'{pasta}/limpo/full.wav', ''
    except Exception as x:
        print('Limpeza de voz indisponível, usando filtro simples:', x); return f'{pasta}/full.wav', 'afftdn=nr=8:nf=-45,'


def som(video, pasta, T):
    run(['ffmpeg', '-v', 'error', '-y', '-i', video, '-vn', '-ac', '1', '-ar', str(SR), '-af', 'aresample=async=1:first_pts=0', f'{pasta}/full.wav'])
    arq, extra = limpa_voz(pasta); w = wave.open(arq); B = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)
    out = np.zeros(int(T.n / FPS * SR) + SR, np.float32); h = int(.04 * SR); r = np.linspace(0, 1, 2 * h); o = 0
    for n, (x, y) in enumerate(T.seg):
        i, f = n > 0, n < len(T.seg) - 1; z = B[round(x * SR) - h * i:round(y * SR) + h * f].copy()
        if i: z[:2 * h] *= r
        if f: z[-2 * h:] *= r[::-1]
        d = round(o * SR) - h * i; out[d:d + len(z)] += z; o += y - x
    c = wave.open(f'{pasta}/cut.wav', 'w'); c.setnchannels(1); c.setsampwidth(2); c.setframerate(SR)
    c.writeframes(np.clip(out[:int(T.n / FPS * SR)], -32768, 32767).astype(np.int16).tobytes()); c.close()
    af = 'highpass=f=80,' + extra + ('equalizer=f=300:t=q:w=1:g=-2.5,equalizer=f=3400:t=q:w=1:g=3,treble=g=2.5:f=8000,deesser=i=0.25,'
          'acompressor=threshold=-24dB:ratio=2.5:attack=10:release=180:makeup=2')
    e = run(['ffmpeg', '-hide_banner', '-i', f'{pasta}/cut.wav', '-af', af + ',loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    m = json.loads(e[e.rindex('{'):e.rindex('}') + 1])
    return (f"{af},loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
            f":measured_thresh={m['input_thresh']}:offset={m['target_offset']},aresample={SR}")


def confere(R, n):
    i = 0
    for a, b, t in R['legendas']:
        if a != i: sys.exit(f'Legendas: esperava começar na palavra {i}, veio {a} ("{t}")')
        i = b + 1
    if i != n: sys.exit(f'Legendas terminam na palavra {i - 1}, a transcrição vai até {n - 1}')


def main():
    if len(sys.argv) < 4: sys.exit(__doc__)
    op, video, pasta = sys.argv[1:4]
    if op == 'transcrever': return transcrever(video, pasta, *sys.argv[4:5])
    R = json.load(open(sys.argv[4])); confere(R, len(json.load(open(f'{pasta}/palavras.json'))['palavras']))
    T, ev, dim = planejar(video, pasta, R)
    if op == 'quadro':
        from PIL import Image
        for t, s in zip(sys.argv[5::2], sys.argv[6::2]):
            n = min(T.n - 1, round(float(t) * FPS)); Image.fromarray(pedaco((video, dim, R, T, ev, n, n + 1, None))).save(s)
        return
    saida = sys.argv[5]; n = 4; ps = [f'{pasta}/p{k}.mp4' for k in range(n)]
    with mp.get_context('spawn').Pool(n) as pool:
        r = pool.map_async(pedaco, [(video, dim, R, T, ev, T.n * k // n, T.n * (k + 1) // n, ps[k]) for k in range(n)], 1)
        af = som(video, pasta, T); r.get()
    open(f'{pasta}/p.txt', 'w').write(''.join(f"file 'p{k}.mp4'\n" for k in range(n)))
    run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-i', f'{pasta}/p.txt', '-i', f'{pasta}/cut.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', af,
         '-c:a', 'aac', '-b:a', '192k', '-ac', '2', '-movflags', '+faststart', saida])
    json.dump(dict(eventos=ev, n=T.n), open(f'{pasta}/plano.json', 'w'), ensure_ascii=False); print('pronto', saida)


if __name__ == '__main__': main()
