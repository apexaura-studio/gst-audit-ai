def generate_pdf_bytes(report_body: str, vendor_category: str, lang: str) -> bytes | None:
    """Generate a clean PDF report safely without crashing on narrow line breaks."""
    try:
        pdf = FPDF()
        pdf.set_margins(left=12, top=12, right=12)
        pdf.set_auto_page_break(auto=True, margin=12)
        pdf.add_page()
        usable_width = pdf.epw

        unicode_fonts = [
            "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
            "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        font_family = "Helvetica"
        is_unicode = False

        for f_path in unicode_fonts:
            if os.path.exists(f_path):
                try:
                    pdf.add_font("CustomUnicode", "", f_path)
                    font_family = "CustomUnicode"
                    is_unicode = True
                    break
                except Exception:
                    continue

        clean_body = clean_text_for_export(report_body)
        if not is_unicode:
            clean_body = clean_body.encode("latin-1", errors="replace").decode("latin-1")

        # Break overly long unbroken strings (like long URLs) so FPDF never runs out of width
        safe_lines = []
        for raw_line in clean_body.splitlines():
            wrapped_tokens = []
            for token in raw_line.split(" "):
                if len(token) > 45:
                    chunks = [token[i : i + 45] for i in range(0, len(token), 45)]
                    wrapped_tokens.append(" ".join(chunks))
                else:
                    wrapped_tokens.append(token)
            safe_lines.append(" ".join(wrapped_tokens))

        pdf.set_font(font_family, size=13)
        pdf.multi_cell(usable_width, 7, "LocalVendor & MSME Compliance Audit Report")
        pdf.ln(2)

        pdf.set_font(font_family, size=9.5)
        pdf.multi_cell(usable_width, 5.5, f"Enterprise Category: {vendor_category} | Language: {lang}")
        pdf.ln(3)

        pdf.set_font(font_family, size=9.5)
        for line in safe_lines:
            if line.strip():
                pdf.multi_cell(usable_width, 5.5, line)
            else:
                pdf.ln(2.5)

        return bytes(pdf.output())
    except Exception:
        return None
