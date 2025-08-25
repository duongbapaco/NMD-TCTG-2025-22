
# DCS OCR → Danh mục Công tơ (Streamlit)

## Cách chạy
```bash
pip install -r requirements.txt
# Cài thêm Tesseract trên máy:
# - Windows: tải bộ cài https://github.com/UB-Mannheim/tesseract/wiki
# - Ubuntu: sudo apt-get install tesseract-ocr tesseract-ocr-vie
streamlit run app.py
```

## Sử dụng
1. (Tuỳ chọn) Tải lên file master `danh_muc_cong_to.xlsx`. Nếu không, app dùng bản mặc định trong thư mục `data/`.
2. Tải ảnh chụp DCS (có thể nhiều ảnh).
3. Bấm **Thực hiện OCR & Ghép danh mục**.
4. Xem bảng kết quả và bấm **Tải kết quả (Excel)**.

## Cấu trúc
```
DCS_OCR_Streamlit/
 ├─ app.py
 ├─ requirements.txt
 ├─ data/
 │   ├─ danh_muc_cong_to.xlsx
 │   └─ sample_dcs.png  (nếu có)
 └─ README.md
```
