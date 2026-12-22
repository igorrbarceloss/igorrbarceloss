#!/usr/bin/env python3
"""Edita um lance de futebol em vertical 9:16. Uso: editar.py folha|render -h"""
import argparse
import json
import os
import subprocess
import sys
import tempfile

import cv2
import numpy as np

CORES = {
    "cinema": "eq=contrast=1.08:saturation=1.10,curves=all='0/0 0.25/0.19 0.6/0.6 1/0.98'",
    "forte": "eq=contrast=1.15:saturation=1.30,curves=all='0/0 0.25/0.18 0.7/0.75 1/1'",
    "nenhuma": "null",
}


def rodar(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg falhou:\n" + r.stderr[-2000:])
    return r.stdout


def info(video):
    if not os.path.isfile(video):
        sys.exit(f"Arquivo não encontrado: {video}")
    d = json.loads(rodar(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", video]))
    tipos = [s["codec_type"] for s in d["streams"]]
    if "video" not in tipos:
        sys.exit("O arquivo não tem imagem.")
    return float(d["format"]["duration"]), "audio" in tipos


def intervalo(a, dur):
    fim = dur if a.fim is None else min(a.fim, dur)
    if not 0 <= a.inicio < fim:
        sys.exit(f"Trecho inválido: o vídeo tem {dur:.2f} s.")
    return a.inicio, fim


def folha(a):
    dur, _ = info(a.video)
    ini, fim = intervalo(a, dur)
    cap = cv2.VideoCapture(a.video)
    quadros = []
    for t in np.linspace(ini, max(ini, fim - 0.05), a.quadros):
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if not ok:
            continue
        h, w = f.shape[:2]
        larg = 640 if w > h else 360
        f = cv2.resize(f, (larg, round(h * larg / w)))
        h, w = f.shape[:2]
        for i in range(1, 10):
            cor = (0, 255, 255) if i == 5 else (190, 190, 190)
            cv2.line(f, (w * i // 10, 0), (w * i // 10, h), cor, 1)
            cv2.line(f, (0, h * i // 10), (w, h * i // 10), cor, 1)
            cv2.putText(f, str(i * 10), (w * i // 10 + 2, h - 5), 0, 0.4, (0, 255, 255), 1)
            cv2.putText(f, str(i * 10), (2, h * i // 10 - 2), 0, 0.4, (0, 255, 255), 1)
        cv2.rectangle(f, (0, 0), (90, 24), (0, 0, 0), -1)
        cv2.putText(f, f"{t:.2f}s", (4, 18), 0, 0.6, (0, 255, 255), 2)
        quadros.append(f)
    if not quadros:
        sys.exit("Não consegui ler nenhum quadro.")
    col = 3 if quadros[0].shape[1] == 640 else 5
    while len(quadros) % col:
        quadros.append(np.zeros_like(quadros[0]))
    cv2.imwrite(a.saida, np.vstack([np.hstack(quadros[i:i + col]) for i in range(0, len(quadros), col)]))
    print(f"{a.saida}: {ini:.2f}s a {fim:.2f}s de {dur:.2f}s")


def trechos(ini, fim, lentos):
    """Divide [ini, fim] em (início, fim, velocidade)."""
    partes, t = [], ini
    for s in sorted(lentos or []):
        a, b, v = s
        a, b = max(a, ini), min(b, fim)
        if a >= b:
            sys.exit("Um trecho --lento está fora do intervalo escolhido.")
        if a < t:
            sys.exit("Os trechos --lento não podem se sobrepor.")
        if a > t:
            partes.append((t, a, 1.0))
        partes.append((a, b, v))
        t = b
    if t < fim:
        partes.append((t, fim, 1.0))
    return partes


def ler_lento(s):
    try:
        faixa, v = s.split(":")
        a, b = map(float, faixa.split("-"))
        v = float(v)
    except ValueError:
        raise argparse.ArgumentTypeError("use início-fim:velocidade, ex. 5-7:0.5")
    if not (a < b and 0.1 <= v <= 4):
        raise argparse.ArgumentTypeError("início deve vir antes do fim; velocidade entre 0.1 e 4")
    return a, b, v


def ler_foco(s):
    try:
        pts = []
        for p in s.split():
            t, resto = p.split(":")
            v = [float(x) for x in resto.split(",")]
            pts.append((float(t), v[0], v[1], v[2] if len(v) > 2 else 1.0))
    except (ValueError, IndexError):
        raise argparse.ArgumentTypeError('use "tempo:x,y,zoom ...", ex. "3:40,55,1 7:60,45,1.4"')
    if not pts or any(not (0 <= x <= 100 and 0 <= y <= 100 and z >= 1) for _, x, y, z in pts):
        raise argparse.ArgumentTypeError("x e y vão de 0 a 100; zoom a partir de 1")
    return sorted(pts)


def atempo(v):
    f = []
    while v < 0.5:
        f.append("atempo=0.5")
        v /= 0.5
    while v > 2:
        f.append("atempo=2")
        v /= 2
    return ",".join(f + [f"atempo={v:.6f}"])


def render(a):
    dur, tem_audio = info(a.video)
    ini, fim = intervalo(a, dur)
    for extra in (a.logo, a.musica):
        if extra and not os.path.isfile(extra):
            sys.exit(f"Arquivo não encontrado: {extra}")
    if a.som_original and not tem_audio:
        sys.exit("O vídeo não tem som; tire --som-original.")
    if os.path.abspath(a.saida) == os.path.abspath(a.video):
        sys.exit("A saída não pode sobrescrever o vídeo original.")
    partes = trechos(ini, fim, a.lento)
    src = np.array([partes[0][0]] + [p[1] for p in partes])
    out = np.concatenate([[0], np.cumsum([(f - i) / v for i, f, v in partes])])
    total, fps = float(out[-1]), a.fps
    W, H = 1080, 1920

    with tempfile.TemporaryDirectory() as tmp:
        # 1. corte e velocidade
        meio = os.path.join(tmp, "meio.mkv")
        g, nomes = [], ""
        for k, (i, f, v) in enumerate(partes):
            suave = f",minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if a.suave and v < 1 else ""
            g.append(f"[0:v]trim={i}:{f},setpts=(PTS-STARTPTS)/{v}{suave},fps={fps},setsar=1[v{k}]")
            nomes += f"[v{k}]"
        g.append(f"{nomes}concat=n={len(partes)}:v=1[v]")
        rodar(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-filter_complex", ";".join(g), "-map", "[v]",
               "-c:v", "libx264", "-preset", "ultrafast", "-crf", "8", "-pix_fmt", "yuv420p", meio])

        # 2. câmera virtual
        cap = cv2.VideoCapture(meio)
        n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        cw, ch = min(w, h * W / H), min(h, w * H / W)
        pts = np.array(a.foco or [(ini, 50, 50, 1)])
        ts = np.interp(np.arange(n) / fps, out, src)
        cam = np.stack([np.interp(ts, pts[:, 0], pts[:, j]) for j in (1, 2, 3)], 1)
        r = max(1, int(fps * 0.35))
        nucleo = np.hanning(2 * r + 3)[1:-1]
        nucleo /= nucleo.sum()
        cam = np.stack([np.convolve(np.pad(cam[:, j], r, mode="edge"), nucleo, "valid") for j in range(3)], 1)

        # 3. cor, logo e som
        cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}",
               "-r", str(fps), "-i", "-"]
        fc = [f"[0:v]{CORES[a.cor]}[c]"]
        idx, video = 1, "[c]"
        if a.logo:
            cmd += ["-i", a.logo]
            fc.append(f"[{idx}:v]format=rgba,scale={int(W * a.logo_tamanho / 100)}:-1,"
                      f"colorchannelmixer=aa={a.logo_opacidade}[l]")
            fc.append(f"[c][l]overlay=x=W*0.88-w/2:y=H*0.16-h/2[o]")
            video, idx = "[o]", idx + 1
        fc.append(f"{video}format=yuv420p[vf]")
        sons = []
        if a.musica:
            cmd += ["-ss", str(a.musica_inicio), "-i", a.musica]
            fc.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo"
                      f"{',lowpass=f=2500' if a.abafar else ''}[m]")
            sons.append("[m]")
            idx += 1
        if a.som_original:
            cmd += ["-i", a.video]
            for k, (i, f, v) in enumerate(partes):
                fc.append(f"[{idx}:a]atrim={i}:{f},asetpts=PTS-STARTPTS,{atempo(v)},"
                          f"aresample=48000,aformat=channel_layouts=stereo[s{k}]")
            fc.append("".join(f"[s{k}]" for k in range(len(partes))) +
                      f"concat=n={len(partes)}:v=0:a=1,volume={0.4 if a.musica else 1}[s]")
            sons.append("[s]")
        mapa = ["-map", "[vf]"]
        if sons:
            mix = f"amix=inputs={len(sons)}:normalize=0," if len(sons) > 1 else ""
            fc.append(f"{''.join(sons)}{mix}apad,atrim=0:{total},loudnorm=I=-14:TP=-1.5:LRA=11,"
                      f"aresample=48000,afade=t=in:d=0.5,afade=t=out:st={max(0, total - 0.3)}:d=0.3[af]")
            mapa += ["-map", "[af]", "-c:a", "aac", "-b:a", "192k"]
        cmd += ["-filter_complex", ";".join(fc), *mapa, "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                "-t", str(total), "-movflags", "+faststart", a.saida]
        with open(os.path.join(tmp, "erro.txt"), "w+") as erro:
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=erro)
            try:
                for x, y, z in cam:
                    ok, f = cap.read()
                    if not ok:
                        break
                    lw, lh = cw / z, ch / z
                    x0 = np.clip(x / 100 * w - lw / 2, 0, w - lw)
                    y0 = np.clip(y / 100 * h - lh / 2, 0, h - lh)
                    e = W / lw
                    M = np.float32([[e, 0, -x0 * e], [0, e, -y0 * e]])
                    p.stdin.write(cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_CUBIC,
                                                 borderMode=cv2.BORDER_REPLICATE).tobytes())
                p.stdin.close()
            except BrokenPipeError:
                pass
            if p.wait():
                erro.seek(0)
                sys.exit("ffmpeg falhou:\n" + erro.read()[-2000:])
    real = cw / cam[:, 2].max()
    print(f"{a.saida}: {total:.2f}s, {W}x{H}, {fps} fps")
    if real < 540:
        print(f"Aviso: no maior zoom só há {real:.0f} px reais de largura; a imagem pode ficar mole.")
    if not sons:
        print("Aviso: o vídeo saiu sem som.")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="acao", required=True)
    for nome, fn in (("folha", folha), ("render", render)):
        s = sub.add_parser(nome)
        s.set_defaults(fn=fn)
        s.add_argument("video")
        s.add_argument("saida")
        s.add_argument("--inicio", type=float, default=0)
        s.add_argument("--fim", type=float)
        if nome == "folha":
            s.add_argument("--quadros", type=int, default=15)
            continue
        s.add_argument("--lento", type=ler_lento, action="append", help="início-fim:velocidade (pode repetir)")
        s.add_argument("--foco", type=ler_foco, help='"tempo:x,y,zoom ..." em %% do quadro')
        s.add_argument("--suave", action="store_true")
        s.add_argument("--cor", choices=CORES, default="cinema")
        s.add_argument("--logo")
        s.add_argument("--logo-tamanho", type=float, default=7, help="%% da largura")
        s.add_argument("--logo-opacidade", type=float, default=0.95)
        s.add_argument("--musica")
        s.add_argument("--musica-inicio", type=float, default=0)
        s.add_argument("--abafar", action="store_true")
        s.add_argument("--som-original", action="store_true")
        s.add_argument("--fps", type=int, default=30)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
