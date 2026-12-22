"""Genera la narración TTS por segmentos con timings de palabras (edge-tts)."""
import asyncio
import json
import os

import edge_tts

VOICE = "es-ES-AlvaroNeural"
RATE = "+12%"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")

SEGMENTS = [
    ("01_gancho", "Y si te dijera que todo lo que ves está conectado por campos invisibles?"),
    ("02_desarrollo", "En física, la materia no es solo un conjunto de pequeñas bolitas. La física moderna describe las partículas como excitaciones de campos cuánticos que existen en todo el espacio."),
    ("03_electromagnetico", "El campo electromagnético, por ejemplo, nos permite comprender la luz y muchas de las interacciones que experimentamos a diario."),
    ("04_reflexion", "Esto nos recuerda algo fascinante: el universo es mucho más dinámico y complejo de lo que nuestros sentidos pueden percibir."),
    ("05_cierre", "Pero atención: la física cuántica no demuestra que tus pensamientos puedan materializar cualquier cosa. La realidad es mucho más interesante que cualquier mito."),
]


async def render_segment(name: str, text: str) -> dict:
    for attempt in range(4):
        try:
            communicate = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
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
            print(f"{name}: {len(audio)} bytes, {len(words)} palabras")
            return {"name": name, "text": text, "mp3": mp3_path, "words": words}
        except Exception as e:
            print(f"{name} intento {attempt + 1} falló: {type(e).__name__}: {e}")
            await asyncio.sleep(3)
    raise RuntimeError(f"No se pudo generar el segmento {name}")


async def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    results = []
    for name, text in SEGMENTS:
        results.append(await render_segment(name, text))
    with open(os.path.join(OUT_DIR, "narration_segments.json"), "w") as f:
        json.dump([{k: v for k, v in r.items() if k != "words"} for r in results], f, ensure_ascii=False, indent=2)
    print("Narración completa generados.")


asyncio.run(main())
