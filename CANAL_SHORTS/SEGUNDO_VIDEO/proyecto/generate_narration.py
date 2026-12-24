"""Narracion TTS del segundo Short: experimento de las dos manos y el agua tibia."""
import asyncio
import json
import os

import edge_tts

VOICE = "es-ES-AlvaroNeural"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")

SEGMENTS = [
    ("01_gancho", "Y si te dijera que una misma agua puede sentirse fría y caliente a la vez?", "+4%"),
    ("02_frio", "Pon una mano en agua fría...", "+10%"),
    ("03_tibia", "...y la otra en agua tibia. Espera unos segundos.", "+10%"),
    ("04_mismo", "Ahora mete las dos manos en el mismo recipiente con agua tibia. Una sentirá que está más caliente... y la otra, que está más fría. Es la misma agua.", "+10%"),
    ("05_explicacion", "Tus termorreceptores se adaptan a cada agua y luego comparan. Percibes diferencias... pero la temperatura es la misma.", "+10%"),
    ("06_cierre", "Qué otra ilusión quieres que pruebe? Suscríbete y acompáñame.", "+4%"),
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
