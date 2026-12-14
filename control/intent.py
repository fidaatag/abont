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
    period_limit: int | None
    target: int | None


def named_target(text):
    """Keep a specific work target separate from filters and delivery modifiers."""
    match = re.search(r"(?:^|[ /])(?:garap|kerjakan|work) ([a-z0-9-]+(?:@scout-[a-f0-9]+)?)(?=[ ,.!?]|$)", text)
    if not match:
        return None
    token = match[1]
    if token in {"satu", "1", "yang", "bounty", "reward", "gratis", "free", "entry", "masih", "open", "terbuka"}:
        return None
    if re.fullmatch(r"\d+-\d+", token):
        return None
    return token


def explicit_send(text):
    """Only a complete, supported work order can grant unattended delivery."""
    number = r"\d+(?:\.\d+)?"
    reward = rf"\$?{number}\s*[-–—]\s*\$?{number}"
    selector = (rf"(?:(?:satu|1|yang|bounty|reward|gratis|free|entry|masih|open|terbuka|{reward})"
                rf"(?:,\s*|\s+|$))+")
    order = re.fullmatch(
        r"(?:(?:setiap|tiap) \d+ jam selama \d+ jam,? )?"
        r"(?:(?:cari|carikan) (?:dan )?)?/?(?:garap|kerjakan|work) "
        r"(?P<who>.+?) (?:sampai|langsung|hingga|dan) (?:submit|kirim)"
        r"(?:(?:[,.]? )(?:(?:maksimal|max|maks) \d+ (?:revisi|submit(?: per hari(?: wib)?| selama periode)?)"
        r"|target \d+ receipt|(?:biaya|pengeluaran) \$0))*(?:[.!])?", text)
    if not order:
        return False
    who = order["who"]
    return bool(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:@scout-[a-f0-9]{32})?", who)
                or re.fullmatch(selector, who))


def parse(text, action):
    numbers = "nol satu dua tiga empat lima enam tujuh delapan sembilan sepuluh".split()
    normalized = re.sub(r"\b(" + "|".join(numbers) + r")\b",
                        lambda m: str(numbers.index(m[0])), text)

    def limit(unit, message):
        values = re.findall(r"(?:maksimal|max|maks) (\d+) " + unit + r"\b", message)
        if not values and re.search(r"(?:maksimal|max|maks) \S+ " + unit, message):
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
    if interval and action == "work" and named_target(text):
        raise ValueError("Jadwal memerlukan filter. Gunakan perintah terpisah untuk satu ID")
    periods = re.findall(r"(?:maksimal|max|maks) (\d+) submit selama periode\b", normalized)
    targets = re.findall(r"\btarget (\d+) receipt\b", normalized)
    if (periods or targets) and not interval:
        raise ValueError("Batas periode dan target receipt memerlukan jadwal")
    daily = re.sub(r"(?:maksimal|max|maks) \d+ submit selama periode\b", "", normalized)
    return Intent(action, action == "work" and explicit_send(normalized),
                  limit("revisi", normalized), limit("submit", daily), interval,
                  min(map(int, periods), default=None), min(map(int, targets), default=None))
