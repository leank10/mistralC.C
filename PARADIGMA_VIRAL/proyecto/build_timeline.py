"""Linea de tiempo viral: segmentos, keywords, subtitulos karaoke, SRT y tarjeta final."""
import json
import os
import subprocess

from PIL import ImageFont

BASE = os.path.join(os.path.dirname(__file__), "..")
AUDIO = os.path.join(BASE, "audio")
FFMPEG = subprocess.check_output(
    ["python3", "-c", "import imageio_ffmpeg; print(imageio_ffmpeg.get_ffmpeg_exe())"]
).decode().strip()

FPS = 30
TOTAL_DUR = 70.0
LEAD_IN = 0.3
GAP = 0.45

KEYWORD_COLORS = {
    "PARADIGMA": "violet", "CONSCIENTE": "cyan", "SUBCONSCIENTE": "violet",
    "IMAGEN": "cyan", "GRABADO": "violet", "PROGRAMA": "cyan",
    "RESULTADOS": "cyan", "LIMITANTE": "violet", "REALIDAD": "violet",
    "REESCRIBIR": "cyan", "REEMPLAZA": "cyan", "CAMBIARLO": "cyan",
}

KEYWORD_TARGETS = {
    "01_coldopen": ["realidad", "interpretación", "programa"],
    "02_proctor": ["proctor", "paradigma"],
    "03_mentes": ["consciente", "subconsciente", "doce", "ochenta"],
    "04_entrada": ["imagen", "subconsciente", "grabado"],
    "05_paradigma": ["combinan", "paradigma", "programa", "resultados"],
    "06_loop": ["limitante", "resultados", "disco"],
    "07_reprograma": ["reescribir", "reemplaza"],
    "08_cierre": ["programa", "cambiarlo"],
}
KEY_LABEL = {
    "realidad": "REALIDAD", "interpretación": "INTERPRETACIÓN", "programa": "PROGRAMA",
    "proctor": "BOB PROCTOR", "paradigma": "PARADIGMA", "consciente": "CONSCIENTE",
    "subconsciente": "SUBCONSCIENTE", "doce": "12%", "ochenta": "88%",
    "imagen": "IMAGEN", "grabado": "GRABADO", "combinan": "COMBINAN",
    "resultados": "RESULTADOS", "limitante": "LIMITANTE", "disco": "DISCO RAYADO",
    "reescribir": "REESCRIBIR", "reemplaza": "REEMPLAZA", "cambiarlo": "CAMBIARLO",
}

SCENE_NAMES = {
    "01_coldopen": "coldopen", "02_proctor": "proctor", "03_mentes": "mentes",
    "04_entrada": "entrada", "05_paradigma": "paradigma", "06_loop": "loop",
    "07_reprograma": "reprograma", "08_cierre": "cierre",
}

FONT_SUB = ImageFont.truetype(
    os.path.join(BASE, "recursos", "fuentes", "Montserrat-Bold.ttf"), 56)
MAX_LINE_W = 940
SPACE_W = FONT_SUB.getlength(" ")


def decode_duration(mp3_path: str) -> float:
    wav_path = mp3_path.replace(".mp3", ".wav")
    subprocess.run([FFMPEG, "-y", "-i", mp3_path, "-ar", "44100", "-ac", "1", wav_path],
                   check=True, capture_output=True)
    out = subprocess.run([FFMPEG, "-i", wav_path], capture_output=True, text=True).stderr
    for line in out.splitlines():
        if "Duration:" in line:
            ts = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = ts.split(":")
            return int(h) * 3600 + int(m) * 60 + float(s)
    raise RuntimeError(f"Sin duracion para {mp3_path}")


def strip_punct(word: str) -> str:
    return word.strip("¿?¡!.,;:'\"").upper()


def normalize(word: str) -> str:
    return word.strip("¿?¡!.,;:'\"").lower()


def line_width(words: list) -> float:
    return sum(FONT_SUB.getlength(w["text"]) for w in words) + SPACE_W * (len(words) - 1)


def align_punctuation(words: list, text: str, opening_token: str = None) -> list:
    tokens = text.split()
    if opening_token:
        for i, tok in enumerate(tokens):
            if normalize(tok) == normalize(opening_token):
                tokens[i] = "¿" + tok
                break
    out, ti = [], 0
    for w in words:
        nw = normalize(w["text"])
        found = None
        for j in range(ti, min(ti + 3, len(tokens))):
            if normalize(tokens[j]) == nw:
                found = j
                break
        if found is None and ti < len(tokens) and normalize(tokens[ti]) == nw:
            found = ti
        if found is None:
            print(f"  Warning: no se alineo '{w['text']}'")
            out.append(w)
        else:
            out.append({**w, "text": tokens[found]})
            ti = found + 1
    return out


def fits_two_lines(chunk: list) -> bool:
    if line_width(chunk) <= MAX_LINE_W:
        return True
    for i in range(1, len(chunk)):
        if line_width(chunk[:i]) <= MAX_LINE_W and line_width(chunk[i:]) <= MAX_LINE_W:
            return True
    return False


def best_split(chunk: list) -> list:
    if len(chunk) == 1 or line_width(chunk) <= MAX_LINE_W:
        return [chunk]
    best, best_score = None, None
    for i in range(1, len(chunk)):
        w1, w2 = line_width(chunk[:i]), line_width(chunk[i:])
        if w1 <= MAX_LINE_W and w2 <= MAX_LINE_W:
            score = abs(w1 - w2)
            if best_score is None or score < best_score:
                best, best_score = i, score
    if best is None:
        return [chunk]
    return [chunk[:best], chunk[best:]]


def chunk_words(words: list) -> list:
    chunks, current = [], []
    for w in words:
        trial = current + [w]
        if current and not fits_two_lines(trial):
            chunks.append(current)
            current = [w]
        else:
            current = trial
        if w["text"].rstrip().endswith((".", "?", ":")):
            chunks.append(current)
            current = []
    if current:
        chunks.append(current)
    merged = []
    for chunk in chunks:
        if merged and len(chunk) < 3 and fits_two_lines(merged[-1] + chunk):
            merged[-1] = merged[-1] + chunk
        else:
            merged.append(chunk)
    final = []
    for chunk in merged:
        if (final and len(chunk) <= 2
                and not final[-1][-1]["text"].rstrip().endswith((".", "?", ":"))):
            combined = final[-1] + chunk
            best, best_score = None, None
            for i in range(3, len(combined) - 2):
                p1, p2 = combined[:i], combined[i:]
                if fits_two_lines(p1) and fits_two_lines(p2):
                    score = abs(line_width(sum(best_split(p1), [])) - line_width(sum(best_split(p2), [])))
                    if best_score is None or score < best_score:
                        best, best_score = (p1, p2), score
            if best:
                final[-1] = best[0]
                final.append(best[1])
                continue
        final.append(chunk)
    i = 0
    while i < len(final) - 1:
        if len(final[i]) < 3 and fits_two_lines(final[i] + final[i + 1]):
            final[i + 1] = final[i] + final[i + 1]
            del final[i]
        else:
            i += 1
    return final


def srt_ts(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


OPENING_TOKENS = {"01_coldopen": "Y", "08_cierre": "qué"}


def main():
    with open(os.path.join(AUDIO, "narration_segments.json")) as f:
        segments = json.load(f)

    t = LEAD_IN
    timeline_segments = []
    all_captions = []
    keyword_events = []
    for seg in segments:
        dur = decode_duration(seg["mp3"])
        with open(seg["mp3"].replace(".mp3", "_words.json")) as f:
            words = json.load(f)
        words = align_punctuation(words, seg["text"], opening_token=OPENING_TOKENS.get(seg["name"]))
        targets = list(KEYWORD_TARGETS.get(seg["name"], []))
        for w in words:
            w["abs_offset"] = t + w["offset"]
            w["t1"] = w["abs_offset"] + w["duration"]
            nw = normalize(w["text"])
            if nw in targets:
                keyword_events.append({
                    "t": round(w["abs_offset"], 3), "seg": seg["name"],
                    "key": KEY_LABEL[nw], "word": w["text"],
                })
                targets.remove(nw)
        start, end = t, t + dur
        timeline_segments.append({
            "name": seg["name"], "text": seg["text"],
            "start": round(start, 3), "end": round(end, 3), "duration": round(dur, 3),
            "rate": seg.get("rate", "+0%"), "pitch": seg.get("pitch", "+0Hz"),
        })
        for chunk in chunk_words(words):
            cap_start = max(start, chunk[0]["abs_offset"] - 0.06)
            cap_end = chunk[-1]["t1"] + 0.28
            all_captions.append({
                "start": round(cap_start, 3),
                "end": round(cap_end, 3),
                "lines": [[{"text": w["text"], "key": strip_punct(w["text"]),
                            "t0": round(w["abs_offset"], 3), "t1": round(w["t1"], 3)}
                           for w in line] for line in best_split(chunk)],
            })
        t = end + GAP

    for i in range(len(all_captions) - 1):
        all_captions[i]["end"] = min(all_captions[i]["end"], all_captions[i + 1]["start"] - 0.04)

    narration_end = timeline_segments[-1]["end"]
    final_start = narration_end + 0.4
    total = max(TOTAL_DUR, final_start + 4.5)

    scenes = []
    for i, seg in enumerate(timeline_segments):
        sc_start = 0.0 if i == 0 else seg["start"]
        sc_end = timeline_segments[i + 1]["start"] if i + 1 < len(timeline_segments) else final_start
        scenes.append({"id": i + 1, "name": SCENE_NAMES[seg["name"]],
                       "start": round(sc_start, 3), "end": round(sc_end, 3)})
    scenes.append({"id": len(scenes) + 1, "name": "tarjeta_final",
                   "start": round(final_start, 3), "end": round(total, 3)})

    data = {
        "fps": FPS, "total_duration": round(total, 3),
        "width": 1080, "height": 1920,
        "segments": timeline_segments,
        "scenes": scenes,
        "captions": all_captions,
        "keyword_events": keyword_events,
        "keyword_colors": KEYWORD_COLORS,
        "narration_end": round(narration_end, 3),
        "final_card_start": round(final_start, 3),
        "final_card": {
            "kicker": "SEGÚN BOB PROCTOR",
            "title": "¿QUÉ PROGRAMA ESTÁS REPITIENDO?",
            "subtitle": "Reescribirlo cambia tus resultados",
        },
    }
    with open(os.path.join(BASE, "proyecto", "timeline.json"), "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    with open(os.path.join(BASE, "recursos", "subtitulos.srt"), "w") as f:
        for i, cap in enumerate(all_captions, 1):
            text = "\n".join(" ".join(w["text"] for w in line) for line in cap["lines"])
            f.write(f"{i}\n{srt_ts(cap['start'])} --> {srt_ts(cap['end'])}\n{text}\n\n")

    print(f"Duracion total: {total:.2f}s | fin narracion: {narration_end:.2f}s | tarjeta: {final_start:.2f}s")
    for s in timeline_segments:
        print(f"  {s['name']}: {s['start']:.2f} -> {s['end']:.2f} ({s['duration']:.2f}s)")
    for sc in scenes:
        print(f"  escena {sc['id']} {sc['name']}: {sc['start']:.2f} -> {sc['end']:.2f}")
    print(f"Subtitulos: {len(all_captions)} | eventos keyword: {len(keyword_events)}")
    for ev in keyword_events:
        print(f"  {ev['t']:6.2f}s  {ev['seg']:14s} {ev['key']}")


main()
