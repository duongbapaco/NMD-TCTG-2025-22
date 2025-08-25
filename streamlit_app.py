import streamlit as st
import cv2
import numpy as np
import pytesseract

# Thử import EasyOCR
try:
    import easyocr
    easyocr_available = True
    reader = easyocr.Reader(['en', 'vi'])
except ImportError:
    easyocr_available = False

from PIL import Image

st.set_page_config(page_title="DCS OCR Tool", layout="wide")
st.title("📊 DCS OCR Tool (Tesseract + EasyOCR fallback)")

st.markdown("Tải lên **1 hoặc nhiều ảnh** để đọc dữ liệu từ bảng DCS.")

uploaded_files = st.file_uploader("Chọn ảnh đầu vào", type=["png", "jpg", "jpeg"], accept_multiple_files=True)

# Hàm tiền xử lý ảnh
def preprocess_image(image):
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY, 31, 10)
    kernel = np.ones((1, 1), np.uint8)
    proc = cv2.morphologyEx(thresh, cv2.MORPH_OPEN, kernel)
    return proc

# Hàm OCR với fallback EasyOCR
def run_ocr(image):
    text = ""
    try:
        text = pytesseract.image_to_string(image, lang="vie+eng")
    except Exception as e:
        st.warning(f"Tesseract lỗi: {e}")
    if not text.strip() and easyocr_available:
        st.info("⚠️ Tesseract không nhận dạng được, chuyển sang EasyOCR...")
        results = reader.readtext(image)
        text = "\n".join([r[1] for r in results])
    return text

# Hiển thị và xử lý từng ảnh
if uploaded_files:
    for file in uploaded_files:
        st.subheader(f"📂 File: {file.name}")
        image = Image.open(file).convert("RGB")
        img_array = np.array(image)
        st.image(image, caption="Ảnh gốc", use_column_width=True)

        proc = preprocess_image(img_array)
        st.image(proc, caption="Ảnh sau tiền xử lý", use_column_width=True, channels="GRAY")

        text = run_ocr(proc)
        st.text_area("📑 Kết quả OCR", text, height=200)

        # Xuất file text
        txt_filename = f"{file.name}_ocr.txt"
        with open(txt_filename, "w", encoding="utf-8") as f:
            f.write(text)
        with open(txt_filename, "rb") as f:
            st.download_button("⬇️ Tải kết quả OCR", f, file_name=txt_filename)
