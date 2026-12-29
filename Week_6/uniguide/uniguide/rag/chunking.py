def chunk_blocks(blocks, source, max_chars=700):
    """Merge neighbouring blocks of one section; never mix sections."""
    chunks = []
    for section, text in blocks:
        for start in range(0, len(text), max_chars):
            part = text[start:start + max_chars]
            last = chunks[-1] if chunks else None
            if last and last["section"] == section and len(last["text"]) + len(part) < max_chars:
                last["text"] += "\n" + part
            else:
                chunks.append({"source": source, "section": section, "text": part})
    return chunks
