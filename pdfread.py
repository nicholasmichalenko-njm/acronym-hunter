"""A PDF's text and pictures (moved out of app_gui in 4.119.0, which reads a PDF's pictures several at a time while
its pages are read: picpool). PDF text and pictures with Google PDFium (pypdfium2); the file is only read.
extract_pdf(filepath, filename, status_callback, prefix, chunks) appends [(location label, text)] per page.
Rules only (No AI); nothing leaves the PC."""
import hashlib

import app_gui as A
import diag


def _pdf_picture(reader, png, page=False):
    """4.119.0: a PDF's picture handed to the reader that reads several at a time; its text is fetched at the end."""
    if not A._reads_pictures(page):
        return ""
    A._count_picture()
    return ("picture", reader.submit(png))

def extract_pdf(filepath, filename, status_callback, prefix, chunks):
    """PDF text and pictures with Google PDFium (pypdfium2). The file is only read. 4.119.0: pictures are read several
    at a time while the pages are read; each page's text is put together once all are read."""
    doc = A.pdfium.PdfDocument(filepath)
    reader = __import__("picpool").Reader(status_callback, f"{prefix} - Reading pictures")
    pages = []
    try:
        total_pages = len(doc)
        seen_images = set()
        for i in range(total_pages):
            A.check_cancel()
            pnum = i + 1
            status_callback(f"{prefix} - PDF page {pnum}/{total_pages}...")       # 4.30.3: every page, not every fifth
            try:
                page = doc[i]
                try:
                    digital_text = A._pdf_page_text(page)
                    parts = [digital_text]
                    if len(digital_text.strip()) < A.OCR_CFG["scanned_page_max_chars"]:  # scanned page: OCR it whole
                        __import__("scansay").pictures(1)
                        pil = page.render(scale=int(A.OCR_CFG["pdf_scan_dpi"]) / 72.0).to_pil().convert("RGB")
                        parts.append(_pdf_picture(reader, A._pil_png(pil), page=True))
                    else:  # digital page: OCR each embedded figure once per document
                        objs = list(page.get_objects(filter=[A._pdfium_raw.FPDF_PAGEOBJ_IMAGE], max_depth=5))
                        __import__("scansay").pictures(len(objs))
                        for obj in objs:
                            try:
                                pil = obj.get_bitmap(render=False).to_pil()
                                key = hashlib.sha1(pil.tobytes()).hexdigest()
                                if key in seen_images:
                                    continue
                                seen_images.add(key)
                                if pil.mode not in ("RGB", "L"):
                                    pil = __import__("imgops").on_white(pil)   # 4.22.0: no background: on white
                                parts.append(_pdf_picture(reader, A._pil_png(pil)))
                            except A.ScanCancelled:
                                raise
                            except Exception:
                                diag.swallowed()
                                pass
                    pages.append((f"{filename} (p.{pnum})", parts))
                finally:
                    page.close()
            except A.ScanCancelled:
                raise
            except Exception as e:
                A.log_error("PDF page could not be read", ext=".pdf")
                A.note_skip(f"{filename} (p.{pnum})", f"Page could not be read: {type(e).__name__}: {e}")
        reader.finish()
        for label, parts in pages:
            if any(isinstance(p, tuple) and p[1] in A._POOR for p in parts):
                A.note_skip(label, A.POOR)                                              # 4.373.0 (PR-2)
            chunks.append((label, "\n".join(A._OCR_CACHE.get(p[1], "") if isinstance(p, tuple) else p for p in parts)))
    finally:
        reader.close()
        doc.close()
