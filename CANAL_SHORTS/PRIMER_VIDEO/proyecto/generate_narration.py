"""Narracion TTS del primer Short del canal, con timings de palabras."""
import asyncio
import json
import os

import edge_tts

VOICE = "es-ES-AlvaroNeural"
OUT_DIR = os.path.join(os.path.dirname(__file__), "..", "audio")

SEGMENTS = [
    ("01_gancho", "Y si te dijera que tus pensamientos están grabando tu realidad... sin que lo notes?", "+4%"),
    ("02_cerebro", "Tu mente consciente procesa apenas una fracción de tus experiencias. El subconsciente graba cada imagen... una y otra vez, hasta formar tu programa.", "+10%"),
    ("03_pensamientos", "Cada pensamiento entra como una imagen... como cuando meditas y ves escenas en tu mente, una tras otra.", "+10%"),
    ("04_agua", "Lo grabado no es permanente: se puede limpiar... como manos en agua. Una imagen nueva, repetida, reemplaza la grabación vieja.", "+10%"),
    ("05_cierre", "Empieza hoy... Qué imagen vas a repetir? Suscríbete y acompáñame en este canal.", "+4%"),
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
