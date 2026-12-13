from datetime import date, timedelta
import os
import re
import time
from fpdf import FPDF
import streamlit as st
from google import genai
from PIL import Image
import pypdf

st.set_page_config(
    page_title="LocalVendor & MSME Compliance Auditor AI",
    page_icon="🛡️",
    layout="centered"
)


def clean_text_for_export(text: str) -> str:
    """Clean Markdown syntax and replace rupee symbol with Rs. for clean .txt/.pdf export."""
    cleaned = text.replace("₹", "Rs. ")
    cleaned = re.sub(r"^#{1,6}\s*", "", cleaned, flags=re.MULTILINE)
    cleaned = cleaned.replace("**", "").replace("__", "")
    cleaned = re.sub(r"`([^`]+)`", r"\1", cleaned)
    return cleaned.strip()


def generate_pdf_bytes(report_body: str, vendor_category: str, lang: str) -> bytes:
    """Generate a clean PDF report supporting English and Unicode/Devanagari fallback."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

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

    pdf.set_font(font_family, size=14)
    pdf.multi_cell(0, 8, "LocalVendor & MSME Compliance Audit Report")
    pdf.ln(2)

    pdf.set_font(font_family, size=10)
    pdf.multi_cell(0, 6, f"Enterprise Category: {vendor_category} | Language: {lang}")
    pdf.ln(3)

    pdf.set_font(font_family, size=10)
    for line in clean_body.splitlines():
        if line.strip():
            pdf.multi_cell(0, 6, line)
        else:
            pdf.ln(3)

    return bytes(pdf.output())


def get_status_label(report_text: str, check_type: str, lang: str) -> str:
    """Derive a concise mobile-friendly status label from report keywords."""
    lower = report_text.lower()
    if check_type == "gstin":
        if "invalid" in lower or "not valid" in lower or "missing" in lower:
            return "Check GSTIN" if lang == "English" else "GSTIN जाँचें"
        return "Valid Format" if lang == "English" else "जाँचा गया"
    if check_type == "math":
        if "mismatch" in lower or "incorrect" in lower or "error" in lower:
            return "Check Math" if lang == "English" else "गणना जाँचें"
        return "Verified" if lang == "English" else "समीक्षा पूर्ण"
    return "45-Day Rule" if lang == "English" else "45-दिन नियम"


st.title("🛡️ LocalVendor & MSME Compliance Auditor")
st.caption("GSTIN format, invoice basics, aur MSME compliance guidance — Free & Pro Ready.")

st.warning(
    "⚠️ **Disclaimer:** Yeh AI tool sirf initial guidance aur compliance awareness ke liye hai. "
    "Yeh koi legal, tax, ya Chartered Accountant (CA) ki official salah nahi hai. Final filing ya tax decision se pehle apne CA ya tax advisor se confirm karein."
)

with st.expander("ℹ️ How It Works & Client Usage Note"):
    st.markdown(
        """
        * **Step 1:** Apni Gemini API key enter karein, enterprise category aur report language (`Hindi` ya `English`) chunein.
        * **Step 2:** GSTIN/bill text paste karein ya Invoice (`PDF`, `PNG`, `JPG`) upload karein.
        * **Step 3:** Audit report, quick compliance snapshot, action checklist dekhein, aur `.pdf` ya `.txt` file download karein.
        * **Note:** Free tier API keys par daily/minute quota ya temporary high demand (`503`) aa sakti hai. Aise me 15–20 seconds baad dubara try karein.
        """
    )

api_key = st.text_input("Apni Gemini API Key enter karein:", type="password")

if api_key:
    client = genai.Client(api_key=api_key.strip())

    vendor_type = st.selectbox(
        "Vendor / Enterprise Category chunein:",
        [
            "Micro Enterprise (MSME)",
            "Small Enterprise (MSME)",
            "Medium Enterprise (MSME)",
            "Unregistered Local Vendor"
        ]
    )

    report_lang = st.selectbox(
        "Report Language chunein:",
        [
            "Hindi",
            "English"
        ]
    )

    input_mode = st.radio(
        "Data kaise dena chahte hain?",
        ["Text / GSTIN paste karein", "Invoice File (PDF/Image) upload karein"]
    )

    input_text = ""
    uploaded_file = None

    if input_mode == "Text / GSTIN paste karein":
        input_text = st.text_area("Yahan GSTIN, bill details, ya payment terms paste karein:")
    else:
        uploaded_file = st.file_uploader(
            "Invoice upload karein (PDF, PNG, JPG):",
            type=["pdf", "png", "jpg", "jpeg"]
        )

    if st.button("🚀 Run Free Basic Audit"):
        file_content = None
        if uploaded_file is not None:
            if uploaded_file.type == "application/pdf":
                reader = pypdf.PdfReader(uploaded_file)
                file_content = "".join([page.extract_text() or "" for page in reader.pages])
            else:
                file_content = Image.open(uploaded_file)

        final_data = input_text.strip() if input_mode == "Text / GSTIN paste karein" else file_content

        if final_data:
            if report_lang == "English":
                spinner_text = "Checking compliance details..."
                lang_instruction = (
                    "Write the entire report in clear, professional, easy-to-understand English "
                    "suitable for Indian small business owners."
                )
            else:
                spinner_text = "अनुपालन विवरण की जाँच की जा रही है..."
                lang_instruction = (
                    "Write the entire report in clear, simple Hindi (Devanagari script), "
                    "while keeping standard GST, tax, and MSME abbreviations/terms like GSTIN, HSN/SAC, "
                    "CGST, SGST, IGST, Invoice, Udyam, MSMED Act, Section 43B(h), and Input Tax Credit clear and readable."
                )

            with st.spinner(spinner_text):
                prompt = f"""
                You are an Indian GST and MSME Compliance Assistant for local vendors and small businesses.
                Analyze the following details for a {vendor_type}:

                Data: {final_data}

                Language & Style Rules:
                - {lang_instruction}
                - Keep formatting crisp, structured, and easy to read on a mobile screen.

                Structure the report into these 4 sections:
                1. **GSTIN Format & Structure Check**: Check if a GSTIN is present and whether its 15-character structure looks valid (state code, PAN format, entity/check structure). Clearly note that live active/inactive status requires official GST portal verification.
                2. **Invoice Basics Check**: Check key details like Invoice No, Invoice Date, HSN/SAC code, Place of Supply, and tax breakup (CGST/SGST/IGST) along with basic calculation accuracy, highlighting anything missing or unclear.
                3. **MSME & Payment Awareness**: Highlight relevant MSME compliance points (such as Udyam registration details and timely payment rules / 45-day awareness where applicable) based on the provided info.
                4. **Next Steps**: Give 3 practical, actionable steps for the small business owner.
                """

                contents = [prompt, file_content] if (uploaded_file and not isinstance(file_content, str)) else prompt

                report_text = None
                last_error = None
                models_to_try = ["gemini-3.8-flash"]

                for model_name in models_to_try:
                    for attempt in range(3):
                        try:
                            response = client.models.generate_content(
                                model=model_name,
                                contents=contents
                            )
                            if response and response.text:
                                report_text = response.text
                                break
                        except Exception as e:
                            last_error = e
                            err_str = str(e)
                            if "503" in err_str or "UNAVAILABLE" in err_str:
                                time.sleep(2 * (attempt + 1))
                                continue
                            break
                    if report_text:
                        break

                if report_text is None:
                    err_msg = str(last_error) if last_error else ""
                    if "503" in err_msg or "UNAVAILABLE" in err_msg:
                        st.warning(
                            "⏳ Abhi model par temporary high demand hai. Kripya 15–20 seconds ruk kar "
                            "**Run Free Basic Audit** par dubara click karein."
                        )
                    elif "429" in err_msg or "RESOURCE_EXHAUSTED" in err_msg:
                        st.warning(
                            "⚠️ Is API key / project ki request limit abhi reach ho chuki hai. "
                            "Kripya thodi der baad try karein ya doosri API key daal kar check karein."
                        )
                    else:
                        st.error("❌ Audit generate nahi ho paya. Kripya apni API key aur input check karke dubara try karein.")
                    st.stop()

                st.session_state["last_report_text"] = report_text
                st.session_state["last_vendor_type"] = vendor_type
                st.session_state["last_report_lang"] = report_lang
        else:
            st.warning("Kripya audit ke liye text enter karein ya file upload karein.")
else:
    st.info("💡 Aage badhne ke liye upar apni Gemini API key daalein.")

if st.session_state.get("last_report_text"):
    report_text = st.session_state["last_report_text"]
    active_vendor = st.session_state.get("last_vendor_type", "Micro Enterprise (MSME)")
    active_lang = st.session_state.get("last_report_lang", "Hindi")

    st.subheader("📌 Quick Compliance Snapshot")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(
            label="GSTIN Check" if active_lang == "English" else "GSTIN जाँच",
            value=get_status_label(report_text, "gstin", active_lang)
        )
    with col2:
        st.metric(
            label="Invoice & Tax" if active_lang == "English" else "इनवॉइस व टैक्स",
            value=get_status_label(report_text, "math", active_lang)
        )
    with col3:
        st.metric(
            label="MSME Rule" if active_lang == "English" else "MSME नियम",
            value=get_status_label(report_text, "msme", active_lang)
        )

    st.subheader("📊 Basic Audit Report")
    st.markdown(report_text)

    st.subheader("✅ Action Checklist" if active_lang == "English" else "✅ कार्य चेकलिस्ट")
    if active_lang == "English":
        st.checkbox("Verify GSTIN active status & filing on official GST portal", key="chk_gst")
        st.checkbox("Match invoice in GSTR-2B before claiming Input Tax Credit (ITC)", key="chk_itc")
        st.checkbox("Track payment due date / 45-day MSME & Section 43B(h) timeline", key="chk_msme")
        st.checkbox("Save invoice & Udyam details in digital/CA records", key="chk_rec")
    else:
        st.checkbox("आधिकारिक GST पोर्टल पर GSTIN की सक्रिय स्थिति और फाइलिंग जाँचें", key="chk_gst")
        st.checkbox("Input Tax Credit (ITC) लेने से पहले इनवॉइस को GSTR-2B से मिलाएँ", key="chk_itc")
        st.checkbox("भुगतान की अंतिम तिथि / 45-दिन MSME व Section 43B(h) समय-सीमा नोट करें", key="chk_msme")
        st.checkbox("इनवॉइस और उद्यम विवरण को डिजिटल या CA रिकॉर्ड में सुरक्षित रखें", key="chk_rec")

    pdf_bytes = generate_pdf_bytes(report_text, active_vendor, active_lang)
    clean_txt_report = (
        f"LocalVendor & MSME Compliance Audit Report\n"
        f"Enterprise Category: {active_vendor}\n"
        f"Report Language: {active_lang}\n"
        f"{'=' * 45}\n\n"
        f"{clean_text_for_export(report_text)}\n"
    )

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            label="📄 Download PDF Report",
            data=pdf_bytes,
            file_name="gst_msme_audit_report.pdf",
            mime="application/pdf"
        )
    with dl_col2:
        st.download_button(
            label="📥 Download TXT Report",
            data=clean_txt_report,
            file_name="gst_msme_audit_report.txt",
            mime="text/plain"
        )

st.divider()
with st.expander("💎 Pro / Paid Features Preview & 45-Day Due Date Helper"):
    st.markdown(
        """
        **Upcoming Pro Features:**
        * **Multi-Invoice / Batch Summary:** Ek saath multiple bills/invoices ka consolidated compliance view.
        * **Vendor & ITC Tracker:** Supplier-wise GSTR-2B / payment status notes.
        * **CA-Ready Export:** Clean structured summary for accountants & tax filing.
        """
    )

    st.markdown("**🗓️ 45-Day MSME / Section 43B(h) Due Date Helper**")
    inv_date = st.date_input("Invoice Date chunein:", value=date.today())
    due_45 = inv_date + timedelta(days=45)
    today_val = date.today()
    days_left = (due_45 - today_val).days

    st.write(f"**45-Day Deadline:** {due_45.strftime('%d-%m-%Y')}")
    if days_left > 0:
        st.caption(f"Aaj se {days_left} din baaki hain (45-day window ke andar).")
    elif days_left == 0:
        st.caption("Aaj 45-day deadline ka aakhiri din hai.")
    else:
        st.caption(f"45-day window {abs(days_left)} din pehle nikal chuki hai — apne CA se Section 43B(h) impact confirm karein.")
