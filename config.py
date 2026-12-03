# config.py
# Central settings for the whole project.

import os

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

DATABASE_PATH = os.path.join(BASE_DIR, "database.db").replace("\\", "/")
DATABASE_URI = "sqlite:///" + DATABASE_PATH

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
REPORT_FOLDER = os.path.join(BASE_DIR, "reports")
SAMPLE_CSV = os.path.join(BASE_DIR, "data", "sample_sales.csv")

ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls"}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024   # 16 MB upload limit
SECRET_KEY = "change-this-secret-key"