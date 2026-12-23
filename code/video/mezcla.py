#!/usr/bin/env python3
"""Mezcla la narración (docs/audio/wav/esc_NN.wav) con el video master, escena por escena.
Cada escena del video se estira lo justo para que quepa su narración (+0,4 s de aire); luego saca el reel 9:16.
uso: python3 mezcla.py"""
import json, subprocess, os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
D = json.load(open('narracion.json'))['escenas']
SRC = '../../docs/tour_derrame_mapocho_v2_master.mp4'
WAV = '../../docs/audio/wav'
OUT16 = '../../docs/tour_derrame_mapocho_v2_voz.mp4'
OUTREEL = '../../docs/tour_derrame_mapocho_v2_reel.mp4'
AIRE, PAD_INI = 0.4, 0.15
def dur(f): return float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',f]).decode())
fc, vins, ains, total = [], [], [], 0
for i, e in enumerate(D):
    a = dur(f'{WAV}/esc_{e["n"]:02d}.wav')
    L = max(e['dur'], a + PAD_INI + AIRE); f = L / e['dur']; total += L
    print(f'escena {e["n"]:2d}: video {e["dur"]:5.1f}s · voz {a:5.2f}s → {L:5.2f}s (×{f:.2f})')
    fc.append(f'[0:v]trim=start={e["inicio"]}:end={e["inicio"]+e["dur"]},setpts=(PTS-STARTPTS)*{f:.5f},fps=30[v{i}]')
    fc.append(f'[{i+1}:a]adelay={int(PAD_INI*1000)}|{int(PAD_INI*1000)},apad=whole_dur={L:.3f},atrim=0:{L:.3f}[a{i}]')
    vins.append(f'[v{i}]'); ains.append(f'[a{i}]')
fc.append(''.join(vins) + f'concat=n={len(D)}:v=1:a=0[vout]')
fc.append(''.join(ains) + f'concat=n={len(D)}:v=0:a=1,loudnorm=I=-14:TP=-1.5:LRA=11[aout]')
print(f'duración final ≈ {total:.1f}s')
cmd = ['ffmpeg','-y','-loglevel','error','-stats','-i',SRC] + sum([['-i',f'{WAV}/esc_{e["n"]:02d}.wav'] for e in D],[]) + \
      ['-filter_complex',';'.join(fc),'-map','[vout]','-map','[aout]','-c:v','libx264','-crf','20','-preset','medium','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','48000','-movflags','+faststart',OUT16]
subprocess.run(cmd, check=True); print('→', OUT16)
# reel 9:16 (1080×1920): mapa con subtítulo arriba (recorte x 425–1355, sin la cinta SMA de arriba → 1080×1180) y huincha de 4 indicadores
# (predios, bajo riego, potencial, avalúo; recortes del panel derecho) justo debajo; el pie queda libre para la interfaz de Instagram
vf = ('[0:v]split=5[m][k1][k3][k4][k5];[m]crop=930:1016:425:64,scale=1080:1180[mapa];'
      '[k1]crop=194:146:1501:183,scale=242:-2[t1];[k3]crop=194:160:1501:344,scale=242:-2[t3];'
      '[k4]crop=194:160:1703:344,scale=242:-2[t4];[k5]crop=194:140:1501:517,scale=242:-2[t5];'
      'color=c=0x0b0f14:s=1080x1920:r=30[f];[f][mapa]overlay=0:0[a];[a][t1]overlay=24:1208[b];[b][t3]overlay=290:1208[c];'
      '[c][t4]overlay=556:1208[d];[d][t5]overlay=822:1208:shortest=1,format=yuv420p[v]')
subprocess.run(['ffmpeg','-y','-loglevel','error','-stats','-i',OUT16,'-filter_complex',vf,'-map','[v]','-map','0:a','-c:v','libx264','-crf','20','-preset','medium','-r','30','-c:a','copy','-movflags','+faststart',OUTREEL], check=True)
print('→', OUTREEL)
