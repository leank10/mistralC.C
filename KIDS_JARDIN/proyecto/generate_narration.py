"""Narracion TTS del Short infantil: voz argentina masculina con tono jugueton."""
import asyncio
import json
import os

import edge_tts

VOICE = "es-AR-TomasNeural"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")

SEGMENTS = [
    ("01_gancho", "¡El loro se robó las llaves del jardín! ¿Podrán recuperarlas?", "+8%"),
    ("02_toby", "Toby el perrito sale corriendo a buscarlas, con todo su energía.", "+8%"),
    ("03_michi", "Michi el gatito va rapidísimo entre las flores.", "+8%"),
    ("04_nube", "Y Nube la cabra las busca... ¡comiendo las flores!", "+8%"),
    ("05_revelacion", "¡Ah! Las escondí porque quería jugar. ¡Hasta luego, amigos!", "+8%"),
    ("06_cta", "¡Las encontraron en su nido! ¿Qué aventura quieren ver ahora? ¡Suscríbete!", "+8%"),
]

SCENE_START = {"01_gancho": 0.3, "02_toby": 6.3, "03_michi": 13.3,
               "04_nube": 20.3, "05_revelacion": 27.3, "06_cta": 35.3}


async def render_segment(name: str, text: str, rate: str) -> dict:
    for attempt in range(4):
        try:
            communicate = edge_tts.Communicate(text, VOICE, rate=rate, pitch="+15Hz",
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
