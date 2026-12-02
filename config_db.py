# Mode database:
#   "auto"   -> pakai MySQL bila bisa terhubung (XAMPP di laptop), selain itu SQLite (Streamlit Cloud)
#   "mysql"  -> wajib MySQL
#   "sqlite" -> selalu SQLite (tanpa XAMPP)
MODE = "auto"

# Pengaturan MySQL XAMPP (bawaan XAMPP: user root tanpa password)
DB = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "sipandai_bmd",
}
