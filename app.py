import streamlit as st
import pandas as pd
import plotly.express as px
import requests
import joblib

# ==========================================
# Load ML Model
# ==========================================

model = joblib.load("fraud_model.pkl")

# ==========================================
# Streamlit Page Config
# ==========================================

st.set_page_config(
    page_title="UPI Analytics Dashboard",
    layout="wide"
)


# ==========================================
# Title
# ==========================================

st.title("💳 UPI Fintech Analytics Dashboard")
st.markdown("Real-time analytics using Flask APIs + MySQL")


# ==========================================
# API Base URL
# ==========================================

BASE_URL = "http://127.0.0.1:5000"


# ==========================================
# Fetch API Data Function
# ==========================================

@st.cache_data
def fetch_data(endpoint):

    url = f"{BASE_URL}/{endpoint}"

    response = requests.get(url)

    if response.status_code == 200:
        return pd.DataFrame(response.json())

    return pd.DataFrame()


# ==========================================
# Sidebar Navigation
# ==========================================

st.sidebar.title("Navigation")

option = st.sidebar.selectbox(
    "Select Analysis",
    [
        "Transactions",
        "Category Analysis",
        "Late Night Analysis",
        "Fraud Analysis",
        "Fraud Prediction"
    ]
)
# ======================================================
# Fraud Prediction Section
# ======================================================

if option == "Fraud Prediction":

    st.header("🤖 Fraud Prediction System")

    st.markdown(
        "Predict whether a transaction is fraudulent or legitimate."
    )

    # ==========================================
    # User Inputs
    # ==========================================

    amount = st.number_input(
        "Transaction Amount",
        min_value=0,
        value=1000
    )

    hour = st.slider(
        "Transaction Hour",
        0,
        23,
        12
    )

    is_weekend = st.selectbox(
        "Weekend Transaction",
        [0, 1]
    )

    success_flag = st.selectbox(
        "Transaction Success",
        [0, 1]
    )

    # ==========================================
    # Prediction Button
    # ==========================================

    if st.button("Predict Fraud"):

        # Create feature list
        features = [[
            amount,
            hour,
            is_weekend,
            success_flag
        ]]

        # Prediction
        prediction = model.predict(features)[0]

        # Fraud probability
        probability = model.predict_proba(
            features
        )[0][1]

        probability_percent = round(
            probability * 100,
            2
        )

        # ==========================================
        # Results
        # ==========================================

        st.subheader("Prediction Result")

        st.write(
            f"Fraud Probability: {probability_percent}%"
        )

        st.progress(
            min(probability, 1.0)
        )

        # Fraud detection result
        if prediction == 1:

            st.error(
                "⚠️ Fraudulent Transaction Detected"
            )

        else:

            st.success(
                "✅ Legitimate Transaction "
            )

        # ==========================================
        # Risk Level
        # ==========================================

        if probability_percent >= 80:

            st.error("🔴 High Risk Transaction")

        elif probability_percent >= 50:

            st.warning("🟠 Medium Risk Transaction")

        else:

            st.success("🟢 Low Risk Transaction")

# ==========================================
# Transactions
# ==========================================

if option == "Transactions":

    st.header("All Transactions")

    # Fetch data
    df = fetch_data("transactions")

    # Search box
    search_user = st.text_input(
        "Search User ID"
    )

    # Apply filter
    if search_user:

        df = df[
            df["user_id"]
            .astype(str)
            .str.contains(
                search_user,
                case=False,
                na=False
            )
        ]

    # Show dataframe
    st.dataframe(
        df,
        use_container_width=True
    )

    # KPI
    st.metric(
        "Total Rows",
        len(df)
    )
    city_df = (
    df["city"]
    .value_counts()
    .reset_index()
    )

    city_df.columns = [
        "city",
        "count"
    ]

    fig = px.bar(
    city_df,
    x="city",
    y="count",
    color="count",
    title="Transactions by City",
    text="count"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# Category Analysis
# ==========================================

elif option == "Category Analysis":

    st.header("Category Analysis")

    df = fetch_data("category-analysis")

    st.dataframe(df, use_container_width=True)

    fig = px.bar(
    df,
    x="category",
    y="total_volume",
    color="total_volume",
    title="Category Revenue Analysis",
    text="total_volume"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )


# ==========================================
# Fraud Analysis
# ==========================================
elif option == "Fraud Analysis":

    st.header("Fraud Analysis")

    # Fetch data
    df = fetch_data("fraud-analysis")

    # Check empty
    if df.empty:
        st.warning("No fraud data available")
    else:

        # Convert numeric
        df["fraud_rate"] = pd.to_numeric(
            df["fraud_rate"],
            errors="coerce"
        )

        # Show dataframe
        st.dataframe(
            df,
            use_container_width=True
        )

        # Plotly chart
        
        fig = px.bar(
        df,
        x="city",
        y="fraud_rate",
        color="fraud_rate",
        title="Fraud Rate by City",
        text="fraud_rate"
        )

        st.plotly_chart(
            fig,
            use_container_width=True
        )


# ==========================================
# Late night analysis
# ==========================================


elif option == "Late Night Analysis":

    st.header("Late Night Transactions")

    # Fetch data
    df = fetch_data("late-night-analysis")

    # Convert numeric columns
    df["transaction_count"] = pd.to_numeric(
        df["transaction_count"]
    )

    df["avg_amount"] = pd.to_numeric(
        df["avg_amount"]
    )

    # Show dataframe
    st.dataframe(
        df,
        use_container_width=True
    )

    # Visualization
    fig = px.bar(
    df,
    x="city",
    y="transaction_count",
    color="transaction_count",
    title="Late Night Transactions",
    text="transaction_count"
    )

    st.plotly_chart(
        fig,
        use_container_width=True
    )

# ==========================================
# KPI Metrics
# ==========================================

transactions_df = fetch_data("transactions")
category_df = fetch_data("category-analysis")
fraud_df = fetch_data("fraud-analysis")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Total Transactions",
        len(transactions_df)
    )
with col2:
    total_volume = category_df["total_volume"].sum()

    st.metric(
        "Total Revenue",
        f"₹ {int(total_volume):,}"
    )

with col3:
    avg_fraud_rate = fraud_df["fraud_rate"].mean()

    st.metric(
        "Avg Fraud Rate",
        f"{round(avg_fraud_rate, 2)}%"
    )
highest_category = category_df.sort_values(
    by="total_volume",
    ascending=False
).iloc[0]

st.metric(
    "Top Revenue Category",
    highest_category["category"],
    f"₹ {int(highest_category['total_volume']):,}"
)
late_df = fetch_data("late-night-analysis")

high_activity_city = late_df.sort_values(
    by="transaction_count",
    ascending=False
).iloc[0]

st.metric(
    "Highest Late-Night Activity",
    high_activity_city["city"],
    int(high_activity_city["transaction_count"])
)
fraud_percentage = round(
    fraud_df["fraud_rate"].mean(),
    2
)

st.progress(min(fraud_percentage / 100, 1.0))

st.write(f"Average Fraud Rate: {fraud_percentage}%")