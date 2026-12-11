"""Check the fictional release note against the room's acceptance criteria."""

from pathlib import Path


def main() -> int:
    release_note = Path(__file__).with_name("RELEASE-NOTES.md")
    try:
        content = release_note.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as error:
        print(f"FAIL CHK-03 - {error}")
        return 1

    lines = content.splitlines()
    headings = [line for line in lines if line.startswith("## ")]
    expected_headings = ["## Fitur baru", "## Perbaikan", "## Yang perlu dilakukan"]
    correct_structure = lines[:1] == ["# Catatan rilis 1.4.0"] and headings == expected_headings

    expected_facts = ("stok ke CSV", "SKU yang memiliki spasi", "Muat ulang halaman")
    sections = content.split("\n## ")[1:]
    correct_facts = len(sections) == len(expected_facts) and all(
        fact in section for fact, section in zip(expected_facts, sections)
    )

    checks = (
        ("CHK-01", correct_structure, "judul dan urutan bagian"),
        ("CHK-02", correct_facts, "frasa fakta di setiap bagian"),
        ("CHK-03", True, "dokumen UTF-8 terbaca"),
    )
    for check, passed, description in checks:
        result = "PASS" if passed else "FAIL"
        print(f"{result} {check} - {description}")
    return 0 if all(passed for _, passed, _ in checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
