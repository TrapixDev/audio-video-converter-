#!/usr/bin/env python3
import sys
import os
import signal
import shutil

from src.conversor import (
    convertir_video, convertir_audio, extraer_audio,
    comprimir_video, listar_formatos_soportados
)
from src.ffmpeg_manager import (
    encontrar_ffmpeg, obtener_info_media, formatear_tamano
)


ANCHO = 58


def limpiar():
    os.system("cls" if os.name == "nt" else "clear")


def pausa():
    input("\nPresiona Enter para continuar...")


def mostrar_banner():
    print("=" * ANCHO)
    print("   CONVERTIDOR DE VIDEO Y AUDIO v0.9".center(ANCHO))
    print("=" * ANCHO)


def mostrar_menu():
    limpiar()
    mostrar_banner()
    print()
    print("  1. Convertir video")
    print("  2. Convertir audio")
    print("  3. Extraer audio de video")
    print("  4. Comprimir video (reducir tamano)")
    print("  5. Ver formatos soportados")
    print("  6. Salir")
    print()
    print("-" * ANCHO)


def pedir_archivo(mensaje, extensiones_validas=None):
    while True:
        ruta = input(f"  {mensaje}: ").strip().strip('"').strip("'")

        if not ruta:
            return None

        if not os.path.exists(ruta):
            print(f"  [!] Archivo no encontrado: {ruta}")
            continue

        if extensiones_validas:
            ext = os.path.splitext(ruta)[1].lower()
            if ext not in extensiones_validas:
                print(f"  [!] Extension '{ext}' no soportada")
                print(f"      Soporta: {', '.join(extensiones_validas)}")
                continue

        return ruta


def pedir_destino(mensaje, ext_defecto=""):
    while True:
        ruta = input(f"  {mensaje}: ").strip().strip('"').strip("'")

        if not ruta:
            return None

        if not os.path.splitext(ruta)[1]:
            ruta += ext_defecto

        dir_dest = os.path.dirname(ruta)
        if dir_dest and not os.path.exists(dir_dest):
            try:
                os.makedirs(dir_dest)
            except OSError as e:
                print(f"  [!] No se pudo crear el directorio: {e}")
                continue

        return ruta


def mostrar_info_archivo(ruta):
    info = obtener_info_media(ruta)
    if not info:
        return

    try:
        tamano = formatear_tamano(os.path.getsize(ruta))
    except OSError:
        tamano = "?"

    print(f"\n  Archivo: {os.path.basename(ruta)}")
    print(f"  Tamano:  {tamano}")

    duracion = info.get("duration")
    if duracion:
        mins, segs = divmod(int(duracion), 60)
        print(f"  Duracion: {mins}:{segs:02d}")

    for stream in info.get("streams", []):
        codec_type = stream.get("codec_type", "").lower()
        codec_name = stream.get("codec_name", "?")
        if codec_type == "video":
            res = f"{stream.get('width', '?')}x{stream.get('height', '?')}"
            print(f"  Video:    {codec_name} @ {res}")
        elif codec_type == "audio":
            ch = stream.get("channels", "?")
            sr = stream.get("sample_rate", "?")
            print(f"  Audio:    {codec_name} ({ch}ch, {sr}Hz)")
            break


def manejar_convertir_video():
    print("\n--- CONVERTIR VIDEO ---")
    ext_video = {'.mp4', '.avi', '.mkv', '.mov', '.webm', '.m4v', '.flv', '.wmv'}

    origen = pedir_archivo("Video de origen", ext_video)
    if not origen:
        return

    mostrar_info_archivo(origen)

    destino = pedir_destino("Video de destino (ej: salida.mp4)")
    if not destino:
        return

    if os.path.exists(destino):
        resp = input(f"  [!] {os.path.basename(destino)} ya existe. ¿Sobrescribir? (s/N): ").strip().lower()
        if resp != "s":
            print("  Cancelado.")
            return

    if convertir_video(origen, destino):
        print(f"\n  [!] Conversion completada!")
        try:
            print(f"      Tamano: {formatear_tamano(os.path.getsize(destino))}")
        except OSError:
            pass

    pausa()


def manejar_convertir_audio():
    print("\n--- CONVERTIR AUDIO ---")
    ext_aud = {'.mp3', '.wav', '.flac', '.aac', '.ogg', '.m4a', '.opus', '.wma',
               '.mp4', '.avi', '.mkv', '.mov', '.webm', '.m4v'}

    origen = pedir_archivo("Archivo de origen", ext_aud)
    if not origen:
        return

    mostrar_info_archivo(origen)

    destino = pedir_destino("Audio de destino (ej: salida.mp3)")
    if not destino:
        return

    if os.path.exists(destino):
        resp = input(f"  [!] {os.path.basename(destino)} ya existe. ¿Sobrescribir? (s/N): ").strip().lower()
        if resp != "s":
            print("  Cancelado.")
            return

    if convertir_audio(origen, destino):
        print(f"\n  [!] Conversion completada!")
        try:
            print(f"      Tamano: {formatear_tamano(os.path.getsize(destino))}")
        except OSError:
            pass

    pausa()


def manejar_extraer_audio():
    print("\n--- EXTRAER AUDIO DE VIDEO ---")
    ext_vid = {'.mp4', '.avi', '.mkv', '.mov', '.webm', '.m4v', '.flv', '.wmv'}

    origen = pedir_archivo("Video de origen", ext_vid)
    if not origen:
        return

    mostrar_info_archivo(origen)

    destino = pedir_destino("Audio de destino (ej: audio.mp3)", ".mp3")
    if not destino:
        return

    if os.path.exists(destino):
        resp = input(f"  [!] {os.path.basename(destino)} ya existe. ¿Sobrescribir? (s/N): ").strip().lower()
        if resp != "s":
            print("  Cancelado.")
            return

    if extraer_audio(origen, destino):
        print(f"\n  [!] Audio extraido exitosamente!")
        try:
            print(f"      Tamano: {formatear_tamano(os.path.getsize(destino))}")
        except OSError:
            pass

    pausa()


def manejar_comprimir():
    print("\n--- COMPRIMIR VIDEO ---")
    ext_video = {'.mp4', '.avi', '.mkv', '.mov', '.webm', '.m4v', '.flv', '.wmv'}

    origen = pedir_archivo("Video de origen", ext_video)
    if not origen:
        return

    mostrar_info_archivo(origen)

    destino = pedir_destino("Video de destino (ej: comprimido.mp4)")
    if not destino:
        return

    if os.path.exists(destino):
        resp = input(f"  [!] {os.path.basename(destino)} ya existe. ¿Sobrescribir? (s/N): ").strip().lower()
        if resp != "s":
            print("  Cancelado.")
            return

    print("\n  Presets de calidad:")
    print("    1. Baja  (archivo pequeno, calidad reducida)")
    print("    2. Media (balance calidad/tamano) [RECOMENDADO]")
    print("    3. Alta  (mejor calidad, archivo grande)")

    op = input("\n  Elige calidad (1-3) [2]: ").strip()
    mapa = {"1": "baja", "2": "media", "3": "alta"}
    calidad = mapa.get(op, "media")

    resp = input("  ¿Limitar resolucion? (ej: 720p, 1080p, o Enter para mantener): ").strip()
    max_res = None
    if resp:
        resp = resp.lower().replace("p", "")
        if resp.isdigit():
            max_res = int(resp)

    if comprimir_video(origen, destino, calidad, max_res):
        print(f"\n  [!] Compresion completada!")
        try:
            tam_orig = os.path.getsize(origen)
            tam_dest = os.path.getsize(destino)
            reduccion = (1 - tam_dest / tam_orig) * 100
            print(f"      Original: {formatear_tamano(tam_orig)}")
            print(f"      Comprimido: {formatear_tamano(tam_dest)}")
            print(f"      Reduccion: {reduccion:.1f}%")
        except OSError:
            pass

    pausa()


def main():
    signal.signal(signal.SIGINT, lambda s, f: sys.exit(0))

    try:
        encontrar_ffmpeg()
    except SystemExit:
        pausa()
        return

    if len(sys.argv) > 1:
        modo_directo(sys.argv[1:])
        return

    while True:
        mostrar_menu()
        op = input("  Opcion: ").strip()

        if op == "1":
            manejar_convertir_video()
        elif op == "2":
            manejar_convertir_audio()
        elif op == "3":
            manejar_extraer_audio()
        elif op == "4":
            manejar_comprimir()
        elif op == "5":
            limpiar()
            mostrar_banner()
            listar_formatos_soportados()
            pausa()
        elif op == "6":
            print("\n  Hasta luego!")
            break
        else:
            print("\n  Opcion no valida. Intenta de nuevo.")
            pausa()


def modo_directo(args):
    comando = args[0]

    if comando in ("v", "video", "convertir"):
        if len(args) < 3:
            print("Uso: python convertidor.py convertir <origen> <destino>")
            return
        convertir_video(args[1], args[2])

    elif comando in ("a", "audio"):
        if len(args) < 3:
            print("Uso: python convertidor.py audio <origen> <destino>")
            return
        convertir_audio(args[1], args[2])

    elif comando in ("e", "extraer"):
        if len(args) < 3:
            print("Uso: python convertidor.py extraer <video> <audio>")
            return
        extraer_audio(args[1], args[2])

    elif comando in ("c", "comprimir"):
        if len(args) < 3:
            print("Uso: python convertidor.py comprimir <origen> <destino> [calidad]")
            return
        calidad = args[3] if len(args) > 3 else "media"
        comprimir_video(args[1], args[2], calidad)

    elif comando in ("info",):
        if len(args) < 2:
            print("Uso: python convertidor.py info <archivo>")
            return
        mostrar_info_archivo(args[1])

    elif comando in ("formatos",):
        listar_formatos_soportados()

    else:
        print(f"Comando desconocido: {comando}")
        print("Comandos: convertir, audio, extraer, comprimir, info, formatos")


if __name__ == "__main__":
    main()
