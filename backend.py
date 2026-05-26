from flask import Flask, jsonify
from flask_cors import CORS
import pandas as pd
import pymysql
import os


# ======================================================
# Flask App Initialization
# ======================================================

app = Flask(__name__)
CORS(app)


# ======================================================
# Database Configuration
# ======================================================

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",   # Replace with your password
    "database": "upi_data",
    "port": 3306
}


# ======================================================
# Database Connection Function
# ======================================================

def get_connection():
    """
    Create and return MySQL database connection
    """

    try:
        conn = pymysql.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            database=DB_CONFIG["database"],
            port=DB_CONFIG["port"]
        )

        return conn

    except Exception as e:
        print("❌ Database Connection Error:", e)
        return None


# ======================================================
# Home Route
# ======================================================

@app.route("/")
def home():
    """
    Health check endpoint
    """

    return jsonify({
        "message": "UPI Analytics API Running"
    })


# ======================================================
# Transactions Endpoint
# ======================================================

@app.route("/transactions")
def get_transactions():
    """
    Return first 100 transactions
    """

    try:
        conn = get_connection()

        if conn is None:
            return jsonify({
                "error": "Database connection failed"
            }), 500

        query = """
        SELECT *
        FROM upi_transactions
        """

        df = pd.read_sql(query, conn)

        conn.close()

        return jsonify(df.to_dict(orient="records"))

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500


# ======================================================
# Category Analysis Endpoint
# ======================================================

@app.route("/category-analysis")
def category_analysis():
    """
    Category-wise transaction analysis
    """

    try:
        conn = get_connection()

        query = """
        SELECT
            merchant_category AS category,
            COUNT(*) AS total_transactions,
            ROUND(AVG(amount)) AS avg_amount,
            ROUND(SUM(amount)) AS total_volume

        FROM upi_transactions

        GROUP BY merchant_category

        ORDER BY total_volume DESC
        """

        df = pd.read_sql(query, conn)

        conn.close()

        return jsonify(df.to_dict(orient="records"))

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500


# ======================================================
# Late Night Analysis Endpoint
# ======================================================

@app.route("/late-night-analysis")
def late_night_analysis():
    """
    Analyze transactions between 11 PM and 2 AM
    """

    try:
        conn = get_connection()

        query = """
        SELECT
            city,
            COUNT(*) AS transaction_count,
            ROUND(AVG(amount)) AS avg_amount

        FROM upi_transactions

        WHERE hour >= 23
           OR hour <= 2

        GROUP BY city

        ORDER BY transaction_count DESC
        """

        df = pd.read_sql(query, conn)

        conn.close()

        return jsonify(df.to_dict(orient="records"))

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500


# ======================================================
# Fraud Analysis Endpoint
# ======================================================

@app.route("/fraud-analysis")
def fraud_analysis():
    """
    City-wise fraud analysis
    """

    try:
        conn = get_connection()

        query = """
        SELECT
            city,

            COUNT(
                CASE
                    WHEN fraud_flag = 1 THEN 1
                END
            ) AS fraud_count,

            ROUND(
                COUNT(
                    CASE
                        WHEN fraud_flag = 1 THEN 1
                    END
                ) * 100 / COUNT(*)
            ) AS fraud_rate

        FROM upi_transactions

        GROUP BY city

        ORDER BY fraud_rate DESC
        """

        df = pd.read_sql(query, conn)

        conn.close()

        return jsonify(df.to_dict(orient="records"))

    except Exception as e:
        return jsonify({
            "error": str(e)
        }), 500


# ======================================================
# Run Flask Server
# ======================================================

if __name__ == "__main__":

    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000
    )