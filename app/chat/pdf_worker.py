"""Reads one PDF in a process of its own: a damaged file may crash the PDF engine, and that must not close Efia.

    python pdf_worker.py <file.pdf> <result.json> <pictures prefix> <max scanned pages>

Writes {"pages": [text, ...], "scans": [page numbers drawn as pictures], "blank": [pages with no text]} or {"error": "password" | "damaged"}.
"""
import json
import struct
import sys
import zlib

SIDE = 1568  # the longer side of a drawn page, as much as models look at


def png(bitmap):
    """Grey or colour bitmap of pdfium as PNG, without an imaging library."""
    w, h, n, stride, raw = bitmap.width, bitmap.height, bitmap.n_channels, bitmap.stride, bytes(bitmap.buffer)
    rows = b"".join(b"\0" + raw[y * stride:y * stride + w * n] for y in range(h))
    chunk = lambda k, d: struct.pack(">I", len(d)) + k + d + struct.pack(">I", zlib.crc32(k + d))  # noqa: E731
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, {1: 0, 3: 2, 4: 6}[n], 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 3)) + chunk(b"IEND", b""))


def read(path, prefix, most):
    import pypdfium2 as pdfium
    try:
        pdf = pdfium.PdfDocument(path)
        count = len(pdf)
    except pdfium.PdfiumError as e:
        return {"error": "password" if "password" in str(e).lower() else "damaged"}
    pages, scans, blank = [], [], []
    for i in range(count):
        text = ""
        try:
            page = pdf[i]
            tp = page.get_textpage()
            # U+FFFE: a word broken by a hyphen at the end of a line
            text = tp.get_text_range().replace("\ufffe\r\n", "").replace("\ufffe", "").replace("\r\n", "\n").replace("\0", "").strip()
            tp.close()
            # a scan may carry a few letters, such as a stamp or a page number
            if len(text) < 20 and any(o.type == 3 for o in page.get_objects(max_depth=3)):  # 3: a picture
                if len(scans) < most:
                    w, h = page.get_size()
                    bitmap = page.render(scale=min(SIDE / max(w, h, 1), 6), rev_byteorder=True)
                    with open(f"{prefix}{i + 1}.png", "wb") as f:
                        f.write(png(bitmap))
                    scans.append(i + 1)
                blank.append(i + 1)
            page.close()
        except pdfium.PdfiumError:
            blank.append(i + 1)  # one broken page does not spoil the others
        pages.append(text)
    return {"pages": pages, "scans": scans, "blank": blank}


if __name__ == "__main__":
    res = read(sys.argv[1], sys.argv[3], int(sys.argv[4]))
    with open(sys.argv[2], "w", encoding="utf-8") as out:
        json.dump(res, out)
