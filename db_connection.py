import pymysql
import pandas as pd

def get_connection():
    try:
        conn = pymysql.connect(
            host="localhost",
            user="root",
            password="",   # ⚠️ apna correct password daalo
            port=3306,
            database="upi_data",
            connect_timeout=5
        )
        print("✅ MySQL Connected")
        return conn

    except Exception as e:
        print("❌ DB Connection Error:", e)
        return None
