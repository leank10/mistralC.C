"""Narracion TTS del spot publicitario: voz masculina en espanol argentino (es-AR-TomasNeural)."""
import asyncio
import json
import os

import edge_tts

VOICE = "es-AR-TomasNeural"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")

# (nombre, texto, rate) - voseo rioplatense, tono intrigante
SEGMENTS = [
    ("01_gancho", "Te quedaste sin tokens... ¿y si te dijera que podés usar Claude Code gratis?", "+10%"),
    ("02_solucion", "Conocé una nueva forma de acceder a Claude Code.", "+10%"),
    ("03_caracteristicas", "Servidores conectados, tokens fluyendo, aplicaciones que se construyen solas. Programá, creá y automatizá.", "+12%"),
    ("04_transformacion", "Dejá de limitar tus ideas. Aprovechá el poder de la inteligencia artificial.", "+18%"),
    ("05_cta", "¿Querés saber cómo conseguirlo? Escribime por WhatsApp.", "+15%"),
]

# Escenas fijas del spot de 30 s: (indice de escena, inicio en segundos)
SCENE_START = {"01_gancho": 0.2, "02_solucion": 5.4, "03_caracteristicas": 11.4,
               "04_transformacion": 20.2, "05_cta": 25.6}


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
