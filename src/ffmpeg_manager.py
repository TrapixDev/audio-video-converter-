import os
import shutil
import sys
import subprocess
import json
import re

_FFMPEG_CACHE = None


def encontrar_ffmpeg():
    global _FFMPEG_CACHE

    if _FFMPEG_CACHE and os.path.exists(_FFMPEG_CACHE):
        return _FFMPEG_CACHE

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg:
        _FFMPEG_CACHE = ffmpeg
        return ffmpeg

    try:
        from imageio_ffmpeg import get_ffmpeg_exe as _get
        print("FFmpeg no encontrado en el sistema. Descargando...")
        path = _get()
        _FFMPEG_CACHE = path
        print(f"FFmpeg listo: {path}")
        return path
    except Exception as e:
        print(f"Error al descargar FFmpeg: {e}")
        print("\nDescargalo manualmente desde: https://ffmpeg.org/download.html")
        sys.exit(1)


def _parse_desde_ffmpeg(ruta):
    ffmpeg = encontrar_ffmpeg()
    try:
        cmd = [ffmpeg, "-i", ruta, "-f", "null", "-"]
        result = subprocess.run(cmd, capture_output=True, text=True,
                                encoding="utf-8", errors="replace")
        stderr = result.stderr

        info = {}

        dur_match = re.search(r"Duration: (\d+):(\d+):(\d+)\.(\d+)", stderr)
        if dur_match:
            h, m, s, ms = map(int, dur_match.groups())
            info["duration"] = h * 3600 + m * 60 + s + ms / 100

        streams = []
        for line in stderr.split("\n"):
            stream_match = re.search(r"Stream .*?: (\w+): (.+)", line)
            if stream_match:
                stype = stream_match.group(1)
                sdesc = stream_match.group(2)

                stream_info = {"codec_type": stype, "raw": sdesc}

                codec_match = re.match(r"(\w+)", sdesc)
                if codec_match:
                    stream_info["codec_name"] = codec_match.group(1)

                res_matches = re.findall(r"(\d+)x(\d+)", sdesc)
                for w_str, h_str in reversed(res_matches):
                    w, h = int(w_str), int(h_str)
                    if w <= 7680 and h <= 4320:
                        stream_info["width"] = w
                        stream_info["height"] = h
                        break

                sr_match = re.search(r"(\d+)\s*Hz", sdesc)
                if sr_match:
                    stream_info["sample_rate"] = int(sr_match.group(1))

                ch_match = re.search(r"(\d+)\s*ch(?:annel)?s?", sdesc)
                if ch_match:
                    stream_info["channels"] = int(ch_match.group(1))
                elif "mono" in sdesc:
                    stream_info["channels"] = 1
                elif "stereo" in sdesc:
                    stream_info["channels"] = 2

                streams.append(stream_info)

        info["streams"] = streams
        return info
    except Exception:
        return None


def obtener_info_media(ruta):
    return _parse_desde_ffmpeg(ruta)


def obtener_duracion(ruta):
    info = obtener_info_media(ruta)
    if info and "duration" in info:
        return info["duration"]
    return None


def formatear_tamano(bytes_val):
    if bytes_val is None:
        return "?"
    for unidad in ["B", "KB", "MB", "GB"]:
        if bytes_val < 1024:
            return f"{bytes_val:.1f} {unidad}"
        bytes_val /= 1024
    return f"{bytes_val:.1f} TB"
