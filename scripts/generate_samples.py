"""Generate synthetic sample PDF and DOCX resumes from sample_resume.txt."""

from pathlib import Path

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "data" / "samples"
TXT_PATH = SAMPLES_DIR / "sample_resume.txt"


def generate_docx(text: str, output_path: Path) -> None:
    from docx import Document

    doc = Document()
    for line in text.splitlines():
        clean = line.strip()
        if not clean:
            continue
        if clean.isupper() and len(clean) < 40:
            doc.add_heading(clean.title(), level=2)
        elif clean.startswith("AARAV MEHTA"):
            doc.add_heading(clean, level=1)
        else:
            doc.add_paragraph(clean)
    doc.save(str(output_path))


def generate_pdf(text: str, output_path: Path) -> None:
    from fpdf import FPDF

    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()
    pdf.set_font("Helvetica", size=10)

    # Replace non-latin1 punctuation cleanly for built-in Helvetica font
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2022": "-",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
    }
    safe_text = text
    for old, new in replacements.items():
        safe_text = safe_text.replace(old, new)

    for line in safe_text.splitlines():
        clean = line.strip()
        if not clean:
            pdf.ln(3)
            continue
        if clean.startswith("AARAV MEHTA"):
            pdf.set_font("Helvetica", "B", 13)
            pdf.multi_cell(pdf.epw, 6.5, clean, new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", size=10)
        elif clean.isupper() and len(clean) < 40:
            pdf.ln(1)
            pdf.set_font("Helvetica", "B", 11)
            pdf.multi_cell(pdf.epw, 6, clean, new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", size=10)
        else:
            pdf.multi_cell(pdf.epw, 5.2, clean, new_x="LMARGIN", new_y="NEXT")

    pdf.output(str(output_path))


def main() -> None:
    text = TXT_PATH.read_text(encoding="utf-8")
    generate_docx(text, SAMPLES_DIR / "sample_resume.docx")
    generate_pdf(text, SAMPLES_DIR / "sample_resume.pdf")
    print("Generated sample_resume.docx and sample_resume.pdf")


if __name__ == "__main__":
    main()
