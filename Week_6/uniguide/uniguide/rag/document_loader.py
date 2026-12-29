from docx import Document
from docx.table import Table


def load_docx(file):
    """Return [(section, text)] in document order; each table row is one block."""
    section, blocks = "Introduction", []
    for item in Document(file).iter_inner_content():
        if isinstance(item, Table):
            rows = [[c.text.strip() for c in r.cells] for r in item.rows]
            for row in rows[1:]:
                blocks.append((section, "; ".join(f"{h}: {v}" for h, v in zip(rows[0], row))))
        elif item.text.strip():
            if item.style.name.startswith("Heading"):
                section = item.text.strip()
            else:
                blocks.append((section, item.text.strip()))
    return blocks
