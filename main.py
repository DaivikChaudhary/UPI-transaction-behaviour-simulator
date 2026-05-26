import pandas as pd
import numpy as np
import random
import os
import traceback
from faker import Faker
from datetime import datetime, timedelta
from db_connection import get_connection

# ==============================
# CONFIGURATION
# ==============================
SEED = 42
NUM_TRANSACTIONS = 10000

fake = Faker('en_IN')
random.seed(SEED)
np.random.seed(SEED)

CATEGORIES = ['Food', 'Transport', 'Shopping', 'Bills', 'Entertainment', 'Healthcare']
CITIES = ['Mumbai', 'Delhi', 'Bangalore', 'Hyderabad', 'Chennai', 'Pune']
AGE_GROUPS = ['18-25', '26-35', '36-45', '46+']

# Category multipliers (for amount scaling)
CATEGORY_MULTIPLIER = {
    'Food': 0.5,
    'Transport': 0.7,
    'Shopping': 1.2,
    'Bills': 2.5,
    'Entertainment': 1.5,
    'Healthcare': 1.8
}

# Weekend category bias
WEEKEND_BOOST = {
    'Food': 1.3,
    'Entertainment': 1.4,
    'Bills': 0.6
}

# City-based behavior modifiers
CITY_MULTIPLIER = {
    'Mumbai': 1.2,
    'Delhi': 1.0,
    'Bangalore': 1.1,
    'Hyderabad': 0.9,
    'Chennai': 0.95,
    'Pune': 0.85
}

# ==============================
# UTILITY FUNCTIONS
# ==============================

def generate_timestamp():
    now = datetime.now()
    random_days = int(random.randint(0, 29))

    hour_weights = np.ones(24)
    hour_weights[2:5] = 0.2
    hour_weights = hour_weights / hour_weights.sum()

    # ✅ FORCE Python int
    hour = int(np.random.choice(range(24), p=hour_weights))
    minute = int(random.randint(0, 59))
    second = int(random.randint(0, 59))

    return now - timedelta(
        days=random_days,
        hours=int(23 - hour),
        minutes=minute,
        seconds=second
    )


def get_category(timestamp):
    """Category selection with time + weekend bias"""
    hour = timestamp.hour
    is_weekend = 1 if timestamp.weekday() >= 5 else 0

    weights = np.ones(len(CATEGORIES))

    for i, cat in enumerate(CATEGORIES):
        # Time-based peaks
        if cat == 'Food' and hour in [13, 20]:
            weights[i] *= 2.5
        elif cat == 'Transport' and hour == 9:
            weights[i] *= 2.5
        elif cat == 'Entertainment' and 20 <= hour <= 23:
            weights[i] *= 2.5

        # Weekend effect
        if is_weekend:
            weights[i] *= WEEKEND_BOOST.get(cat, 1)

    weights /= weights.sum()
    return np.random.choice(CATEGORIES, p=weights)

def generate_amount(category, city):
    """Generate lognormal distributed amount with scaling"""
    base = np.random.lognormal(mean=3, sigma=1)

    amount = base * CATEGORY_MULTIPLIER[category] * CITY_MULTIPLIER[city]

    return round(amount * 100, 2)  # scale to INR-like values

def get_age_group():
    return random.choice(AGE_GROUPS)

def get_success_flag():
    """95% success rate"""
    return 1 if random.random() < 0.95 else 0

def get_fraud_flag(amount, hour):
    """Fraud rule"""
    if amount > 50000 and 2 <= hour <= 4:
        return 1
    return 0

# ==============================
# MAIN GENERATOR FUNCTION
# ==============================

def generate_transactions(n=NUM_TRANSACTIONS):
    data = []

    for i in range(n):
        transaction_id = f"TXN{i+1:06d}"
        user_id = f"USER{random.randint(1000, 9999)}"
        
        timestamp = generate_timestamp()
        hour = timestamp.hour
        is_weekend = 1 if timestamp.weekday() >= 5 else 0

        city = random.choices(
            CITIES,
            weights=[0.25, 0.2, 0.2, 0.15, 0.1, 0.1]  # Mumbai highest volume
        )[0]

        category = get_category(timestamp)
        amount = generate_amount(category, city)
        age_group = get_age_group()
        success_flag = get_success_flag()
        fraud_flag = get_fraud_flag(amount, hour)

        record = {
            "transaction_id": transaction_id,
            "user_id": user_id,
            "amount": amount,
            "merchant_category": category,
            "city": city,
            "timestamp": timestamp,
            "hour": hour,
            "age_group": age_group,
            "success_flag": success_flag,
            "is_weekend": is_weekend,
            "fraud_flag": fraud_flag
        }

        data.append(record)

    return pd.DataFrame(data)

# ==============================
# RUN GENERATION
# ==============================

if __name__ == "__main__":
    df = generate_transactions()

    #Basic sanity checks
    print(df.head())
    print("\nFraud rate:", df['fraud_flag'].mean())
    print("Success rate:", df['success_flag'].mean())

    #Save dataset
    df.to_csv("synthetic_upi_transactions.csv", index=False)

def load_to_mysql(file_path):
    print("🚀 Function started...")

    try:
        if not os.path.exists(file_path):
            print(f" File not found: {file_path}")
            return

        df = pd.read_csv(file_path)
        print("✅ CSV loaded successfully")

        # FIX 1: timestamp convert
        df['timestamp'] = pd.to_datetime(df['timestamp'])

        # FIX 2: null handle
        df = df.fillna("")

        # Safer types
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df = df.fillna("")

    except Exception as e:
        print("CONNECTION ERROR:")
        traceback.print_exc()

def run():
    conn = get_connection()

    # 🔥 IMPORTANT check
    if conn is None:
        print("❌ Connection failed → conn is None")
        return

    cursor = conn.cursor()

    print("✅ Connection working")
       

     # create table (all TEXT to avoid type errors)
        
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS upi_transactions (
        transaction_id VARCHAR(50),
        user_id VARCHAR(50),
        amount FLOAT,
        merchant_category VARCHAR(50),
        city VARCHAR(50),
        ts DATETIME,
        hour INT,
        age_group VARCHAR(20),
        success_flag INT,
        is_weekend INT,
        fraud_flag INT
        )
        """)

    conn.commit()
    print("✅ Table created")
    # 🔥 NO EXTRA SPACE HERE
    df.rename(columns={'timestamp': 'ts'}, inplace=True)

    insert_query = """
    INSERT INTO upi_transactions
    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
    """

    data = [tuple(row) for row in df.to_numpy()]

    BATCH_SIZE = 500

    print("➡️ Inserting data...")

    for i in range(0, len(data), BATCH_SIZE):
        batch = data[i:i+BATCH_SIZE]
        cursor.executemany(insert_query, batch)
        conn.commit()
        print(f"Inserted: {i + len(batch)}") 
if __name__ == "__main__":
    run()                        
        

if __name__ == "__main__":
    load_to_mysql(r"D:\UPI TRANSACTION\synthetic_upi_transactions.csv")

# ==========================================
# Run SQL Query
# ==========================================
def run_query(query, conn):
    """
    Execute SQL query and return DataFrame
    """

    df = pd.read_sql(query, conn)
    return df
# ==========================================
# Main Function
# ==========================================
def main():

    print("🚀 Connecting to MySQL Database...\n")

    conn = get_connection()

    print("✅ Database Connected\n")
    # =====================================================
    # 1. Weekend vs Weekday Transaction Volume by Category
    # =====================================================

    query1 = """
    SELECT
        merchant_category AS category,

        SUM(
            CASE
                WHEN is_weekend = 1 THEN 1
                ELSE 0
            END
        ) AS weekend_volume,

        SUM(
            CASE
                WHEN is_weekend = 0 THEN 1
                ELSE 0
            END
        ) AS weekday_volume,

        ROUND(
            100 * SUM(
                CASE
                    WHEN is_weekend = 1 THEN 1
                    ELSE 0
                END
            ) / COUNT(*)
        ) AS weekend_percentage

    FROM upi_transactions

    GROUP BY merchant_category

    ORDER BY weekend_percentage DESC;
    """

    print("===================================================")
    print("1. Weekend vs Weekday Transaction Volume by Category")
    print("===================================================\n")

    result1 = run_query(query1, conn)

    print(result1)
    print("\n")


    # ==========================================
    # 2. Late-Night Transactions (11 PM – 2 AM)
    # ==========================================

    query2 = """
    SELECT
        city,
        COUNT(*) AS total_transactions,
        ROUND(AVG(amount)) AS average_amount

    FROM upi_transactions

    WHERE hour >= 23
       OR hour <= 2

    GROUP BY city

    ORDER BY total_transactions DESC;
    """

    print("==============================================")
    print("2. Late-Night Transactions (11 PM – 2 AM)")
    print("==============================================\n")

    result2 = run_query(query2, conn)

    print(result2)
    print("\n")


    # ==========================================
    # 3. Average Transaction Value by Age Group
    # ==========================================

    query3 = """
    SELECT
        age_group,
        ROUND(AVG(amount)) AS avg_amount

    FROM upi_transactions

    GROUP BY age_group

    ORDER BY avg_amount DESC;
    """

    print("================================================")
    print("3. Average Transaction Value by Age Group")
    print("================================================\n")

    result3 = run_query(query3, conn)

    print(result3)
    print("\n")


    # ==========================================
    # 4. Top 3 Cities by Fraud Rate
    # ==========================================

    query4 = """
    SELECT
        city,

        COUNT(
            CASE
                WHEN fraud_flag = 1 THEN 1
            END
        ) AS fraud_transactions,

        COUNT(*) AS total_transactions,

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

    LIMIT 3;
    """

    print("===================================")
    print("4. Top 3 Cities by Fraud Rate")
    print("===================================\n")

    result4 = run_query(query4, conn)

    print(result4)
    print("\n")


    # ==========================================
    # 5. Category-wise Total Revenue
    # ==========================================

    query5 = """
    SELECT
        merchant_category AS category,

        ROUND(SUM(amount)) AS total_revenue

    FROM upi_transactions

    GROUP BY merchant_category

    ORDER BY total_revenue DESC;
    """

    print("===================================")
    print("5. Category-wise Total Revenue")
    print("===================================\n")

    result5 = run_query(query5, conn)

    print(result5)
    print("\n")
    conn.close()
if __name__ == "__main__":
    main()
