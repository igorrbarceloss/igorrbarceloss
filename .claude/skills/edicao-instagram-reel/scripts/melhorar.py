#!/usr/bin/env python3
"""Aumenta a nitidez de vídeo comprimido, com Real-ESRGAN rodando aqui, sem custo. Não redesenha o rosto.

  melhorar.py video.mp4 pasta/ saida.mp4 [inicio] [duracao]
  melhorar.py foto.jpg pasta/ saida.jpg [x y altura]   (recorte 9:16; centro e altura de 0 a 1)

A rede roda em 1 a cada 3 quadros; o detalhe ganho é levado aos vizinhos seguindo o movimento.
"""
import os, subprocess, sys, time, urllib.request
import cv2, numpy as np, torch, torch.nn as nn, torch.nn.functional as F
FPS, PASSO, FORCA = 30, 3, .8
URL = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/'


class Rede(nn.Module):
    def __init__(s, nf=64, nc=32, up=4):
        super().__init__(); s.up = up; b = [nn.Conv2d(3, nf, 3, 1, 1), nn.PReLU(nf)]
        for _ in range(nc): b += [nn.Conv2d(nf, nf, 3, 1, 1), nn.PReLU(nf)]
        s.body = nn.ModuleList(b + [nn.Conv2d(nf, 3 * up * up, 3, 1, 1)]); s.ps = nn.PixelShuffle(up)

    def forward(s, x):
        o = x
        for l in s.body: o = l(o)
        return s.ps(o) + F.interpolate(x, scale_factor=s.up, mode='nearest')


def main():
    v, pasta, saida = sys.argv[1:4]; ini, dur = (sys.argv[4:6] + [None, None])[:2]; os.makedirs(pasta, exist_ok=True); P = []
    for n in ('realesr-general-x4v3.pth', 'realesr-general-wdn-x4v3.pth'):
        p = f'{pasta}/{n}'
        if not os.path.exists(p): urllib.request.urlretrieve(URL + n, p)
        P.append(torch.load(p, map_location='cpu', weights_only=True)['params'])
    m = Rede(); m.load_state_dict({k: (P[0][k] + P[1][k]) / 2 for k in P[0]}); m.eval()
    tipo = torch.bfloat16 if 'amx_bf16' in open('/proc/cpuinfo').read() else torch.float32
    m = m.to(tipo).to(memory_format=torch.channels_last)
    if saida.endswith('.jpg'):
        x, y, z = map(float, (sys.argv[4:7] + ['.5', '.5', '1'][len(sys.argv) - 4:]) if len(sys.argv) > 4 else (.5, .5, 1))
        a = cv2.cvtColor(cv2.imread(v), cv2.COLOR_BGR2RGB); h, w = a.shape[:2]; ch = min(h * z, w * 16 / 9); cw = ch * 9 / 16
        i = int(min(max(0, x * w - cw / 2), w - cw)); j = int(min(max(0, y * h - ch / 2), h - ch)); a = a[j:j + int(ch), i:i + int(cw)]
        a = cv2.resize(a, (360, 640), interpolation=cv2.INTER_AREA) if a.shape[0] > 700 else a
        with torch.inference_mode():
            o = m(torch.from_numpy(a.copy()).permute(2, 0, 1)[None].float().div(255).to(tipo))[0].float().clamp(0, 1).permute(1, 2, 0).numpy() * 255
        b = cv2.resize(a, (o.shape[1], o.shape[0]), interpolation=cv2.INTER_CUBIC)
        cv2.imwrite(saida, cv2.cvtColor((o * .85 + b * .15).astype(np.uint8), cv2.COLOR_RGB2BGR), [1, 93]); return
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from editar import sonda
    w, h, _ = sonda(v); e = min(1, 540 / w); w, h = round(w * e / 2) * 2, round(h * e / 2) * 2; W, H = 1080, round(1080 * h / w / 2) * 2
    t = (['-ss', ini] if ini else []) + (['-t', dur] if dur else [])
    le = subprocess.Popen(['ffmpeg', '-v', 'error', *t, '-i', v, '-an', '-vf', f'fps={FPS},hqdn3d=1.5:1.5:5:5,scale={w}:{h}:flags=lanczos,format=rgb24', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE)
    gr = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', *t, '-i', v, '-map', '0:v', '-map', '1:a?',
                           '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '13', '-threads', '2',
                           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'copy', saida], stdin=subprocess.PIPE)
    dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST); y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    lan = lambda a: cv2.resize(a, (W, H), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    cinza = lambda a: cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)

    def ganho(a):
        with torch.inference_mode():
            q = torch.from_numpy(a).permute(2, 0, 1)[None].float().div(255).to(tipo).contiguous(memory_format=torch.channels_last)
            o = m(q)[0].float().clamp(0, 1).permute(1, 2, 0).numpy() * 255
        return cv2.resize(o, (W, H), interpolation=cv2.INTER_AREA) - lan(a)

    def leva(D, de, para):                       # traz o detalhe do quadro-chave para o quadro vizinho
        f = cv2.resize(dis.calc(cinza(para), cinza(de), None), (W, H)); f[..., 0] *= W / w; f[..., 1] *= H / h
        r = cv2.remap(D, x + f[..., 0], y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        g = cv2.remap(lan(de), x + f[..., 0], y + f[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        er = cv2.GaussianBlur(np.abs(g - lan(para)).mean(2), (0, 0), 6)      # onde o movimento não bate, não usa
        return r, np.clip(1.6 - er / 9, 0, 1)[..., None]

    def grava(a, D): gr.stdin.write(np.clip(lan(a) + FORCA * D, 0, 255).astype(np.uint8).tobytes())
    A = DA = None; meio = []; n = 0; t0 = time.time()
    while True:
        b = le.stdout.read(w * h * 3); fim = len(b) < w * h * 3
        if not fim:
            a = np.frombuffer(b, np.uint8).reshape(h, w, 3).copy(); n += 1
            if A is None: A, DA = a, ganho(a); grava(A, DA); continue
            meio.append(a)
            if len(meio) < PASSO: continue
        if meio:
            B = meio[-1]; DB = ganho(B)
            for i, q in enumerate(meio[:-1], 1):
                k = i / len(meio); ra, ca = leva(DA, A, q); rb, cb = leva(DB, B, q); ca, cb = ca * (1 - k), cb * k
                grava(q, (ra * ca + rb * cb) / np.maximum(ca + cb, .35))
            grava(B, DB); A, DA, meio = B, DB, []
            if n % 150 < PASSO: print(n, round((time.time() - t0) / n, 2), 's/quadro', flush=True)
        if fim: break
    gr.stdin.close(); assert gr.wait() == 0; print('pronto', saida, n, 'quadros')


if __name__ == '__main__': main()
