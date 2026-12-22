"""Narracion TTS en espanol, ritmo rapido, con timings de palabras."""
import asyncio
import json
import os

import edge_tts

VOICE = "es-ES-AlvaroNeural"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")

# (nombre, texto, rate) - ritmo rapido para Shorts
SEGMENTS = [
    ("01_gancho", "Y si te dijera que todo tiene energía... y que la frecuencia lo explica?", "+8%"),
    ("02_frecuencia", "En física, la frecuencia es una magnitud medible: oscilaciones por segundo de una onda. La energía de un fotón es proporcional: E igual a h por frecuencia.", "+14%"),
    ("03_ley", "La ley de atracción es una creencia espiritual: propone que tus pensamientos atraen experiencias. Es una metáfora... no un hecho científico demostrado.", "+14%"),
    ("04_vibraciones", "Hablar de vibraciones altas o bajas es un símbolo de tu estado de ánimo... no una medición física.", "+14%"),
    ("05_nota", "En resumen: la frecuencia es ciencia. La ley de atracción, una creencia espiritual. Cada una en su lugar.", "+12%"),
    ("06_cierre", "Qué eliges creer... y por qué?", "+8%"),
]


async def render_segment(name: str, text: str, rate: str) -> dict:
    for attempt in range(4):
        try:
            communicate = edge_tts.Communicate(text, VOICE, rate=rate, boundary="WordBoundary")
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
            print(f"{name}: {len(audio)} bytes, {len(words)} palabras (rate {rate})")
            return {"name": name, "text": text, "mp3": mp3_path, "words": words, "rate": rate}
        except Exception as e:
            print(f"{name} intento {attempt + 1} falló: {type(e).__name__}: {e}")
            await asyncio.sleep(3)
    raise RuntimeError(f"No se pudo generar el segmento {name}")


async def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    results = []
    for name, text, rate in SEGMENTS:
        results.append(await render_segment(name, text, rate))
    with open(os.path.join(OUT_DIR, "narration_segments.json"), "w") as f:
        json.dump([{k: v for k, v in r.items() if k != "words"} for r in results], f,
                  ensure_ascii=False, indent=2)
    print("Narración completa generada.")


asyncio.run(main())
