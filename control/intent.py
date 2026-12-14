"""Bounded local grammar. Unknown constraints must never grant submit."""

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Intent:
    action: str
    allow_submit: bool
    max_revisions: int | None
    daily_limit: int | None
    interval: tuple | None


def parse(text, action):
    numbers = "nol satu dua tiga empat lima enam tujuh delapan sembilan sepuluh".split()
    normalized = re.sub(r"\b(" + "|".join(numbers) + r")\b",
                        lambda m: str(numbers.index(m[0])), text)

    def limit(unit):
        values = re.findall(r"(?:maksimal|max|maks) (\d+) " + unit + r"\b", normalized)
        if not values and re.search(r"(?:maksimal|max|maks) \S+ " + unit, normalized):
            raise ValueError("Gunakan batas berupa angka")
        return min(map(int, values)) if values else None

    schedule = re.search(r"\b(?:setiap|tiap) (\d+) jam selama (\d+) jam\b", normalized)
    if re.search(r"\b(?:setiap|tiap)\b", text) and not schedule:
        raise ValueError("Gunakan setiap N jam selama M jam")
    interval = tuple(map(int, schedule.groups())) if schedule else None
    if interval and not 0 < interval[0] <= interval[1] <= 8760:
        raise ValueError("Periksa interval dan durasi")
    if text.startswith(("setiap ", "tiap ")):
        if not re.search(r"\b(cari|carikan|scout|garap|kerjakan)\b", text):
            raise ValueError("Tentukan cari atau garap")
        action = "work" if re.search(r"\b(garap|kerjakan)\b", text) else "scout"
    if re.search(r"\b(jangan|tanpa|belum|tidak|gak|ga|nggak|jgn)\b.*\b(garap|kerjakan|build)\b", text):
        action = "scout"
    if action == "work" and re.search(r"\b(?:jangan|tidak|belum|jgn|ga|nggak|gak)\b.*\b(?:kerja|eksekusi|mulai)\b", text):
        raise ValueError("Gunakan /scout untuk mencari saja")
    if action in {"work", "execute", "plan", "research"} and "?" in text:
        raise ValueError("Pertanyaan belum menjadi instruksi. Gunakan /scout atau nyatakan tindakan tanpa tanda tanya")
    explicit = re.search(r"\b(sampai|langsung|hingga|dan) (submit|kirim)\b", text)
    restricted = re.search(r"\b(jangan|tanpa|belum|tidak|tahan|preview|sebelum|gak|ga|nggak|jgn|kecuali|jika|kalau|batal|nanti)\b", text)
    return Intent(action, bool(action == "work" and explicit and not restricted),
                  limit("revisi"), limit("submit"), interval)
