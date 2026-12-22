"""Narracion TTS con tono curioso: rate/pitch por segmento + timings de palabras."""
import asyncio
import json
import os

import edge_tts

VOICE = "es-ES-AlvaroNeural"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")

# (nombre, texto, rate, pitch) - el gancho mas lento y con pitch alto para curiosidad
SEGMENTS = [
    ("01_coldopen", "Y si te dijera que... lo que ves no es la realidad... sino la interpretación de un programa que ni siquiera conoces?", "-6%", "+8Hz"),
    ("02_proctor", "Eso es lo que enseña Bob Proctor: tu realidad la escribe tu paradigma... no el mundo exterior.", "+0%", "+4Hz"),
    ("03_mentes", "Tu consciente procesa solo el doce por ciento de tus experiencias. El ochenta y ocho por ciento restante vive en el subconsciente... sin que lo notes.", "+8%", "+2Hz"),
    ("04_entrada", "Cada pensamiento entra como una imagen, baja al subconsciente y queda grabado ahí... una y otra vez.", "+8%", "+2Hz"),
    ("05_paradigma", "Esas grabaciones se combinan y forman tu paradigma: el programa invisible que decide qué resultados ves en tu vida.", "+8%", "+2Hz"),
    ("06_loop", "Si ese programa es limitante, repites los mismos resultados... como un disco rayado que nunca cambia de canción.", "+6%", "+2Hz"),
    ("07_reprograma", "La buena noticia: los programas se pueden reescribir. Una imagen nueva, repetida, reemplaza la grabación vieja.", "+8%", "+4Hz"),
    ("08_cierre", "Entonces... qué programa estás repitiendo hoy? Y estás dispuesto a cambiarlo?", "-2%", "+6Hz"),
]


async def render_segment(name: str, text: str, rate: str, pitch: str) -> dict:
    for attempt in range(4):
        try:
            communicate = edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch,
                                               boundary="WordBoundary")
            audio = bytearray()
            words = []
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    audio.extend(chunk["data"])
                elif chunk["type"] == "WordBoundary":
                    words.append({
                        "text": chunk["text"],
                        "offset": chunk["offset"] / 1e7,
                        "duration": chunk["duration"] / 1e7,
                    })
            if not audio:
                raise RuntimeError("sin audio")
            mp3_path = os.path.join(OUT_DIR, f"narr_{name}.mp3")
            with open(mp3_path, "wb") as f:
                f.write(audio)
            with open(os.path.join(OUT_DIR, f"narr_{name}_words.json"), "w") as f:
                json.dump(words, f, ensure_ascii=False, indent=2)
            print(f"{name}: {len(audio)} bytes, {len(words)} palabras (rate {rate}, pitch {pitch})")
            return {"name": name, "text": text, "mp3": mp3_path, "words": words,
                    "rate": rate, "pitch": pitch}
        except Exception as e:
            print(f"{name} intento {attempt + 1} falló: {type(e).__name__}: {e}")
            await asyncio.sleep(3)
    raise RuntimeError(f"No se pudo generar el segmento {name}")


async def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    results = []
    for name, text, rate, pitch in SEGMENTS:
        results.append(await render_segment(name, text, rate, pitch))
    with open(os.path.join(OUT_DIR, "narration_segments.json"), "w") as f:
        json.dump([{k: v for k, v in r.items() if k != "words"} for r in results], f,
                  ensure_ascii=False, indent=2)
    print("Narración completa generada.")


asyncio.run(main())
