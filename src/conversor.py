import subprocess
import re
import os
import sys
from tqdm import tqdm
from src.ffmpeg_manager import encontrar_ffmpeg, obtener_duracion

EXT_VIDEO = {'.mp4', '.avi', '.mkv', '.mov', '.webm', '.m4v', '.flv', '.wmv', '.ts'}
EXT_AUDIO = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.opus', '.wma'}

VIDEO_CODECS = {
    '.mp4': ('libx264', 'aac'),
    '.avi': ('libx264', 'aac'),
    '.mkv': ('libx264', 'aac'),
    '.mov': ('libx264', 'aac'),
    '.webm': ('libvpx-vp9', 'libvorbis'),
    '.m4v': ('libx264', 'aac'),
    '.flv': ('libx264', 'aac'),
    '.wmv': ('libx264', 'aac'),
}

AUDIO_CODECS = {
    '.mp3': 'libmp3lame',
    '.wav': 'pcm_s16le',
    '.flac': 'flac',
    '.aac': 'aac',
    '.ogg': 'libvorbis',
    '.m4a': 'aac',
    '.opus': 'libopus',
    '.wma': 'wmav2',
}

PRESETS_CALIDAD = {
    "baja": {"crf": "28", "preset": "fast", "desc": "Baja (archivo pequeno, menor calidad)"},
    "media": {"crf": "23", "preset": "medium", "desc": "Media (balance calidad/tamano)"},
    "alta": {"crf": "18", "preset": "slow", "desc": "Alta (mejor calidad, archivo grande)"},
}


def _ejecutar_ffmpeg(cmd, desc="Procesando", total_duracion=None):
    ffmpeg = encontrar_ffmpeg()
    comando = [ffmpeg] + cmd

    proceso = subprocess.Popen(
        comando,
        stderr=subprocess.PIPE,
        stdout=subprocess.PIPE,
        universal_newlines=True,
        encoding="utf-8",
        errors="replace"
    )

    if total_duracion and total_duracion > 0:
        with tqdm(total=100, desc=desc, unit="%", bar_format="{l_bar}{bar}| {percentage:.0f}%",
                  ncols=70, colour="green") as pbar:
            ultimo_progreso = 0
            for linea in iter(proceso.stderr.readline, ""):
                match = re.search(r"time=(\d+):(\d+):(\d+)\.(\d+)", linea)
                if match:
                    h, m, s, ms = map(int, match.groups())
                    actual = h * 3600 + m * 60 + s + ms / 100
                    progreso = min(int((actual / total_duracion) * 100), 100)
                    if progreso > ultimo_progreso:
                        pbar.update(progreso - ultimo_progreso)
                        ultimo_progreso = progreso
    else:
        for _ in iter(proceso.stderr.readline, ""):
            pass

    proceso.wait()

    if proceso.returncode != 0:
        print(f"\nError durante la conversion (codigo: {proceso.returncode})")
        return False

    pbar.update(100 - ultimo_progreso) if total_duracion else None
    return True


def _validar_extension(archivo, extensiones_validas):
    ext = os.path.splitext(archivo)[1].lower()
    if ext not in extensiones_validas:
        print(f"Extension no soportada: {ext}")
        print(f"Extensiones validas: {', '.join(extensiones_validas)}")
        return False
    if not os.path.exists(archivo):
        print(f"Archivo no encontrado: {archivo}")
        return False
    return True


def convertir_video(origen, destino):
    ext_origen = os.path.splitext(origen)[1].lower()
    ext_destino = os.path.splitext(destino)[1].lower()

    if not _validar_extension(origen, EXT_VIDEO):
        return False
    if ext_destino not in VIDEO_CODECS:
        print(f"Formato de destino no soportado: {ext_destino}")
        return False

    vcodec, acodec = VIDEO_CODECS[ext_destino]
    duracion = obtener_duracion(origen)

    print(f"\nConvirtiendo: {os.path.basename(origen)}")
    print(f"  -> {os.path.basename(destino)}")
    if duracion:
        mins, segs = divmod(int(duracion), 60)
        print(f"  Duracion: {mins}:{segs:02d}")

    cmd = [
        "-i", origen,
        "-c:v", vcodec,
        "-c:a", acodec,
        "-y",
        destino
    ]

    return _ejecutar_ffmpeg(cmd, desc="Convirtiendo video", total_duracion=duracion)


def convertir_audio(origen, destino):
    ext_origen = os.path.splitext(origen)[1].lower()
    ext_destino = os.path.splitext(destino)[1].lower()

    if not _validar_extension(origen, EXT_AUDIO | EXT_VIDEO):
        return False
    if ext_destino not in AUDIO_CODECS:
        print(f"Formato de audio no soportado: {ext_destino}")
        return False

    codec = AUDIO_CODECS[ext_destino]
    duracion = obtener_duracion(origen)

    print(f"\nConvirtiendo: {os.path.basename(origen)}")
    print(f"  -> {os.path.basename(destino)}")
    if duracion:
        mins, segs = divmod(int(duracion), 60)
        print(f"  Duracion: {mins}:{segs:02d}")

    cmd = [
        "-i", origen,
        "-vn",
        "-c:a", codec,
        "-y",
        destino
    ]

    return _ejecutar_ffmpeg(cmd, desc="Convirtiendo audio", total_duracion=duracion)


def extraer_audio(origen, destino):
    ext_origen = os.path.splitext(origen)[1].lower()
    ext_destino = os.path.splitext(destino)[1].lower()

    if not _validar_extension(origen, EXT_VIDEO | EXT_AUDIO):
        return False
    if ext_destino not in AUDIO_CODECS:
        print(f"Formato de audio no soportado: {ext_destino}")
        return False

    codec = AUDIO_CODECS[ext_destino]
    duracion = obtener_duracion(origen)

    print(f"\nExtrayendo audio de: {os.path.basename(origen)}")
    print(f"  -> {os.path.basename(destino)}")
    if duracion:
        mins, segs = divmod(int(duracion), 60)
        print(f"  Duracion: {mins}:{segs:02d}")

    cmd = [
        "-i", origen,
        "-vn",
        "-c:a", codec,
        "-y",
        destino
    ]

    return _ejecutar_ffmpeg(cmd, desc="Extrayendo audio", total_duracion=duracion)


def comprimir_video(origen, destino, calidad="media", max_resolucion=None):
    ext_origen = os.path.splitext(origen)[1].lower()
    ext_destino = os.path.splitext(destino)[1].lower()

    if not _validar_extension(origen, EXT_VIDEO):
        return False

    if ext_destino not in VIDEO_CODECS:
        ext_destino = ext_origen
        destino = os.path.splitext(destino)[0] + ext_origen

    if calidad not in PRESETS_CALIDAD:
        print(f"Calidad no valida: {calidad}")
        print(f"Opciones: {', '.join(PRESETS_CALIDAD.keys())}")
        return False

    preset = PRESETS_CALIDAD[calidad]
    vcodec, acodec = VIDEO_CODECS[ext_destino]
    duracion = obtener_duracion(origen)

    print(f"\nComprimiendo: {os.path.basename(origen)}")
    print(f"  -> {os.path.basename(destino)}")
    print(f"  Calidad: {preset['desc']}")
    if duracion:
        mins, segs = divmod(int(duracion), 60)
        print(f"  Duracion: {mins}:{segs:02d}")

    cmd = [
        "-i", origen,
        "-c:v", vcodec,
        "-preset", preset["preset"],
        "-crf", preset["crf"],
        "-c:a", acodec,
        "-y",
        destino
    ]

    if max_resolucion:
        cmd[cmd.index("-c:v"):cmd.index("-c:v")] = [
            "-vf", f"scale='min({max_resolucion},iw)':'min(trunc(ow/a/2)*2,ih)'"
        ]

    return _ejecutar_ffmpeg(cmd, desc="Comprimiendo video", total_duracion=duracion)


def listar_formatos_soportados():
    print("\nFormatos de video soportados:")
    for ext, (vc, ac) in sorted(VIDEO_CODECS.items()):
        print(f"  {ext:6s} -> Codec video: {vc}, audio: {ac}")

    print("\nFormatos de audio soportados:")
    for ext, codec in sorted(AUDIO_CODECS.items()):
        print(f"  {ext:6s} -> Codec: {codec}")

    print("\nPresets de compresion:")
    for nombre, datos in PRESETS_CALIDAD.items():
        print(f"  {nombre:8s} -> {datos['desc']}")
