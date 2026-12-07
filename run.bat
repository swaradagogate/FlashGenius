@echo off
call .venv\Scripts\activate.bat
set FLASHGENIUS_OLLAMA_MODEL=llama3.1
python -m streamlit run app.py
pause