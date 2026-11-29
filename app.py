

import streamlit as st
import requests
import json
import gspread
from datetime import datetime
from zoneinfo import ZoneInfo

st.set_page_config(
    page_title="My AI Expense Tracker",
    page_icon="💰",
    layout="centered"
)

st.title("💰 My AI Expense Tracker")
st.caption("Your personal AI-powered expense assistant")

# Connect to Gemini
def extract_expense(message):

    today = datetime.now(
        ZoneInfo("Asia/Kolkata")
    ).strftime("%d/%m/%y")

    url = (
        "https://generativelanguage.googleapis.com/"
        "v1beta/models/gemini-3.6-flash:generateContent"
    )

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": st.secrets["GEMINI_API_KEY"]
    }

    payload = {
        "contents": [{
            "parts": [{
                "text": f"""
                Extract expense details from this message.

                Return only valid JSON with:
                description, amount, category,
                payment_mode, date.

                Use null if information is missing.
                Today's date is {today}.

                User message: {message}
                """
            }]
        }],
        "generationConfig": {
            "responseMimeType": "application/json"
        }
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload,
        timeout=90
    )

    response.raise_for_status()

    result = response.json()

    return json.loads(
        result["candidates"][0]["content"]["parts"][0]["text"]
    )


# Expense input
message = st.text_input(
    "What did you spend today?",
    placeholder="Example: I spent 500 rupees on petrol using UPI"
)

if st.button("🤖 Analyse Expense"):
    if message.strip():
        try:
            with st.spinner("Gemini is analysing your expense..."):
                st.session_state.expense = extract_expense(message)
        except Exception as e:
            st.error(f"AI error: {e}")
    else:
        st.warning("Please enter an expense.")

# Show extracted details
if "expense" in st.session_state:

    st.subheader("📋 Review Your Expense")

    expense = st.session_state.expense

    description = st.text_input(
        "Description",
        value=str(expense.get("description") or "")
    )

    amount = st.number_input(
        "Amount (₹)",
        min_value=0.0,
        value=float(expense.get("amount") or 0)
    )

    category = st.text_input(
        "Category",
        value=str(expense.get("category") or "")
    )

    payment_mode = st.selectbox(
        "Payment Mode",
        ["Select", "UPI", "Cash", "Credit Card", "Debit Card", "Net Banking", "Other"],
        index=(
            ["UPI", "Cash", "Credit Card", "Debit Card", "Net Banking", "Other"].index(
                expense["payment_mode"]
            ) + 1
            if expense.get("payment_mode") in
            ["UPI", "Cash", "Credit Card", "Debit Card", "Net Banking", "Other"]
            else 0
        )
    )

    date = st.text_input(
        "Date (DD/MM/YY)",
        value=str(expense.get("date") or "")
    )

    if st.button("✅ Confirm & Save"):

        if not all([
            description.strip(),
            amount > 0,
            category.strip(),
            payment_mode != "Select",
            date.strip()
        ]):
            st.warning("Please complete all expense details.")
        else:
            try:
                credentials = dict(st.secrets["gcp_service_account"])

                gc = gspread.service_account_from_dict(
                    credentials
                )

                spreadsheet = gc.open_by_key(
                    "135ZJvC6JS5QXQ3eUxLyrhqzvQ7_624Evzim6LpIiZnM"
                )

                sheet = spreadsheet.sheet1

                row = [
                    date,
                    description,
                    category,
                    amount,
                    payment_mode,
                    "Added by Gemini AI Web App"
                ]

                sheet.append_row(
                    row,
                    value_input_option="USER_ENTERED",
                    table_range="K:P"
                )

                st.success("Expense successfully saved to Google Sheets! 🎉")
                del st.session_state.expense

            except Exception as e:
                st.error(f"Google Sheets error: {e}")

st.divider()
st.caption("Powered by Gemini AI + Python + Google Sheets")
