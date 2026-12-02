@echo off
title SIPANDAI-BMD
cd /d "%~dp0"
echo ============================================
echo   SIPANDAI-BMD - persiapan dan menjalankan
echo ============================================
set MYSQL=
for %%P in (C:\xampp\mysql\bin\mysql.exe D:\xampp\mysql\bin\mysql.exe E:\xampp\mysql\bin\mysql.exe) do if exist %%P set MYSQL=%%P
if "%MYSQL%"=="" (
  echo [!] mysql.exe XAMPP tidak ditemukan di C:\xampp, D:\xampp, atau E:\xampp.
  echo     Impor database\sipandai_bmd.sql secara manual lewat phpMyAdmin.
) else (
  echo [1/3] Mengimpor database ke MySQL XAMPP...
  "%MYSQL%" -u root --default-character-set=utf8mb4 < "database\sipandai_bmd.sql"
  if errorlevel 1 (
    echo [!] Gagal impor. Pastikan MySQL di XAMPP Control Panel sudah Start, lalu jalankan file ini lagi.
    pause
    exit /b 1
  )
  echo       Database sipandai_bmd siap.
)
echo [2/3] Memasang paket Python (streamlit, pymysql, pandas, openpyxl)...
python -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 (
  echo [!] Gagal memasang paket. Periksa koneksi internet.
  pause
  exit /b 1
)
echo [3/3] Menjalankan aplikasi di http://localhost:8501
echo       Biarkan jendela ini terbuka selama aplikasi dipakai.
start "" cmd /c "timeout /t 8 >nul & start http://localhost:8501"
python -m streamlit run app.py
pause
