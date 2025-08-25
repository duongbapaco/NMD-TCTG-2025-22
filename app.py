
import streamlit as st
import pandas as pd
import numpy as np
import pytesseract
from PIL import Image
import io, re, os
from rapidfuzz import fuzz, process

st.set_page_config(page_title="DCS OCR ↔ Danh mục công tơ", layout="wide")
st.title("📟 DCS OCR → Tham chiếu Danh mục Công tơ")
st.caption("Đọc số/chuỗi từ ảnh chụp DCS và ghép với bảng mã công tơ của NMĐ")

with st.expander("⚙️ Tùy chọn OCR nâng cao", expanded=False):
    psm = st.selectbox("Tesseract Page Segmentation Mode (psm)", ["6","4","11","3"], index=0)
    oem = st.selectbox("OCR Engine Mode (oem)", ["3","1"], index=0)
    lang = st.text_input("Ngôn ngữ OCR", value="eng+vie")
    min_ratio = st.slider("Ngưỡng khớp tên (fuzzy ratio)", 60, 100, 85, 1)
    st.write("Nếu chưa cài Tesseract, ứng dụng vẫn chạy nhưng OCR sẽ không hoạt động. Vui lòng cài `tesseract-ocr` và ngôn ngữ `vie`.")

# Load master
default_master_path = "data/danh_muc_cong_to.xlsx"
master_file = st.file_uploader("Tải master danh mục công tơ (Excel)", type=["xlsx"], accept_multiple_files=False)
if master_file:
    df_master = pd.read_excel(master_file)
else:
    if not os.path.exists(default_master_path):
        st.error("Không tìm thấy master mặc định.")
        st.stop()
    df_master = pd.read_excel(default_master_path)

# Chuẩn hóa
for col in ["Mã công tơ","Tên công tơ","Khu vực","Nhóm","Ghi chú"]:
    if col in df_master.columns:
        df_master[col] = df_master[col].astype(str).str.strip()

st.subheader("📋 Danh mục công tơ (master)")
st.dataframe(df_master, use_container_width=True)

st.markdown("---")
imgs = st.file_uploader("Tải ảnh chụp DCS (PNG/JPG), có thể chọn nhiều", type=["png","jpg","jpeg"], accept_multiple_files=True)
if not imgs:
    st.info("Bạn có thể dùng ảnh mẫu tại: `data/sample_dcs.png` (nếu được đính kèm trong gói).")
run = st.button("🚀 Thực hiện OCR & Ghép danh mục", use_container_width=True)

def ocr_image(file):
    try:
        image = Image.open(file).convert("RGB")
    except Exception as e:
        return "", f"Lỗi mở ảnh: {e}"
    custom = f"--oem {oem} --psm {psm}"
    try:
        text = pytesseract.image_to_string(image, config=custom, lang=lang)
        return text, None
    except Exception as e:
        return "", f"Lỗi OCR: {e}. Vui lòng cài đặt `tesseract-ocr` với ngôn ngữ phù hợp."

def explode_codes(code_cell):
    if not isinstance(code_cell, str):
        return []
    # Split by separators ; , / linebreak space
    parts = re.split(r"[;\n,/]+", code_cell)
    return [p.strip().upper() for p in parts if p.strip()]

def match_lines_with_master(lines, df_master, min_ratio=85):
    results = []
    # Precompute code set
    all_codes = set()
    code_to_rows = {}
    for idx, row in df_master.iterrows():
        codes = explode_codes(row.get("Mã công tơ",""))
        if not codes:
            continue
        for c in codes:
            all_codes.add(c)
            code_to_rows.setdefault(c, []).append(idx)

    for line in lines:
        l_up = line.upper()
        # 1) Exact code hit inside line
        exact_hits = [c for c in all_codes if c in l_up]
        candidate_rows = set()
        for c in exact_hits:
            for rid in code_to_rows.get(c, []):
                candidate_rows.add(rid)

        # 2) Fuzzy by meter name
        name_match_rowid = None
        name_ratio = 0
        best_name = None
        if "Tên công tơ" in df_master.columns:
            choices = df_master["Tên công tơ"].astype(str).tolist()
            best_name, name_ratio, best_idx = process.extractOne(l_up, choices, scorer=fuzz.token_set_ratio)
            if best_name and name_ratio >= min_ratio:
                name_match_rowid = int(df_master.index[best_idx])

        if candidate_rows or name_match_rowid is not None:
            if not candidate_rows:
                candidate_rows = {name_match_rowid}
            for rid in candidate_rows:
                row = df_master.loc[rid]
                results.append({
                    "Dòng OCR": line,
                    "Mã công tơ (master)": row.get("Mã công tơ",""),
                    "Tên công tơ (master)": row.get("Tên công tơ",""),
                    "Khu vực": row.get("Khu vực",""),
                    "Nhóm": row.get("Nhóm",""),
                    "Ghi chú": row.get("Ghi chú",""),
                    "Độ khớp tên (%)": name_ratio if name_match_rowid==rid else None
                })
    return pd.DataFrame(results)

if run and imgs:
    all_rows = []
    raw_texts = []
    for f in imgs:
        text, err = ocr_image(f)
        raw_texts.append({"File": f.name, "Lỗi": err, "OCR": text})
        if text:
            lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
            matched = match_lines_with_master(lines, df_master, min_ratio=min_ratio)
            if not matched.empty:
                matched.insert(0, "File", f.name)
                all_rows.append(matched)

    st.subheader("🧾 Kết quả ghép")
    if all_rows:
        df_result = pd.concat(all_rows, ignore_index=True)
        st.dataframe(df_result, use_container_width=True)
        # download
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
            df_result.to_excel(writer, index=False, sheet_name="Ket_qua")
            pd.DataFrame(raw_texts).to_excel(writer, index=False, sheet_name="OCR thô")
        st.download_button("⬇️ Tải kết quả (Excel)", data=buf.getvalue(), file_name="ket_qua_doc_DCS.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
    else:
        st.warning("Không tìm thấy dòng nào khớp trong ảnh đã chọn. Hãy thử điều chỉnh psm/oem hoặc ảnh chất lượng cao hơn.")

    st.subheader("📄 OCR thô theo file")
    df_raw = pd.DataFrame(raw_texts)
    st.dataframe(df_raw, use_container_width=True)

st.markdown("---")
st.caption("© Vinapaco DCS OCR demo • Sử dụng Tesseract thông qua `pytesseract`.")
