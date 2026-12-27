
import streamlit as st
import pandas as pd
import secrets
import string
import hashlib
import json
import base64
import os
from cryptography.fernet import Fernet

st.set_page_config(
    page_title="Vaultify",
    page_icon="🔐",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: #0b1020;
    color: #f1f5f9;
}
[data-testid="stSidebar"] {
    background: #111827;
}
div[data-testid="stMetric"] {
    background: #151e32;
    border: 1px solid #26334d;
    padding: 16px;
    border-radius: 14px;
}
h1, h2, h3 {
    color: #f8fafc;
}
</style>
""", unsafe_allow_html=True)

st.title("🔐 Vaultify")
st.caption("Your personal credential organization workspace.")

# DEMO ONLY: session memory is not persistent secure storage.
if "vault" not in st.session_state:
    st.session_state.vault = []

if "vault_key" not in st.session_state:
    st.session_state.vault_key = Fernet.generate_key()

cipher = Fernet(st.session_state.vault_key)

def encrypt(value):
    return cipher.encrypt(value.encode()).decode()

def decrypt(value):
    return cipher.decrypt(value.encode()).decode()

def generate_password(length, symbols=True):
    characters = string.ascii_letters + string.digits
    if symbols:
        characters += "!@#$%^&*()-_=+?"
    return ''.join(secrets.choice(characters) for _ in range(length))

def strength(password):
    score = 0
    if len(password) >= 8:
        score += 1
    if len(password) >= 12:
        score += 1
    if any(c.islower() for c in password) and any(c.isupper() for c in password):
        score += 1
    if any(c.isdigit() for c in password):
        score += 1
    if any(c in string.punctuation for c in password):
        score += 1

    if score <= 2:
        return "Weak"
    elif score <= 4:
        return "Medium"
    return "Strong"

vault = st.session_state.vault

st.sidebar.title("🔐 Vaultify")
st.sidebar.caption("Credential workspace")

page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Add Credential", "My Vault", "Password Studio", "Settings"]
)

if page == "Dashboard":
    st.subheader("Your Vault Overview")

    a, b, c = st.columns(3)
    a.metric("Saved Accounts", len(vault))
    b.metric("Categories", len(set(x["category"] for x in vault)))
    c.metric("Strong Passwords", sum(
        1 for x in vault if x["strength"] == "Strong"
    ))

    st.divider()
    st.subheader("Recently Added")

    if vault:
        for item in reversed(vault[-5:]):
            st.write(
                f"🔑 **{item['website']}** · "
                f"{item['username']} · {item['category']}"
            )
    else:
        st.info("Your vault is empty. Add your first credential!")

    st.warning(
        "Demo project only. Do not enter real passwords. "
        "Data is held in temporary session memory."
    )

elif page == "Add Credential":
    st.subheader("➕ Add New Credential")

    with st.form("credential_form"):
        website = st.text_input("Website / App Name")
        username = st.text_input("Username / Email")
        password = st.text_input("Password", type="password")
        category = st.selectbox(
            "Category",
            ["Social Media", "Work", "Education", "Finance", "Shopping", "Other"]
        )
        notes = st.text_area("Notes (optional)")

        submitted = st.form_submit_button("Save Credential")

        if submitted:
            if not website or not username or not password:
                st.error("Please complete all required fields.")
            else:
                entry = {
                    "website": website,
                    "username": username,
                    "password": encrypt(password),
                    "category": category,
                    "notes": notes,
                    "strength": strength(password)
                }
                vault.append(entry)
                st.success("Credential added to your demo vault!")
                st.rerun()

elif page == "My Vault":
    st.subheader("🗂️ My Credentials")

    if not vault:
        st.info("No credentials saved yet.")
    else:
        search = st.text_input("🔎 Search by website or username")
        category_filter = st.selectbox(
            "Filter category",
            ["All"] + sorted(set(x["category"] for x in vault))
        )

        for index, item in enumerate(vault):
            if search.lower() not in (
                item["website"] + " " + item["username"]
            ).lower():
                continue

            if category_filter != "All" and item["category"] != category_filter:
                continue

            with st.expander(f"🔑 {item['website']} — {item['username']}"):
                st.write("**Category:**", item["category"])
                st.write("**Password strength:**", item["strength"])
                st.write("**Notes:**", item["notes"] or "No notes")

                reveal = st.checkbox(
                    "Reveal password",
                    key=f"reveal_{index}"
                )

                if reveal:
                    try:
                        st.code(decrypt(item["password"]))
                    except Exception:
                        st.error("Unable to decrypt this entry.")

                if st.button("Delete Credential", key=f"delete_{index}"):
                    vault.pop(index)
                    st.rerun()

elif page == "Password Studio":
    st.subheader("⚡ Password Generator")

    length = st.slider("Password length", 8, 40, 16)
    symbols = st.checkbox("Include special characters", value=True)

    if st.button("Generate Password", type="primary"):
        st.session_state.generated_password = generate_password(
            length, symbols
        )

    if "generated_password" in st.session_state:
        st.code(st.session_state.generated_password)
        st.caption(
            "Strength: " + strength(st.session_state.generated_password)
        )

        st.download_button(
            "Download Password",
            st.session_state.generated_password,
            file_name="generated_password.txt"
        )

    st.divider()
    st.subheader("Password Strength Checker")

    check_password = st.text_input(
        "Enter a sample password",
        type="password"
    )

    if check_password:
        result = strength(check_password)
        if result == "Strong":
            st.success("Strong password")
        elif result == "Medium":
            st.warning("Medium password")
        else:
            st.error("Weak password")

elif page == "Settings":
    st.subheader("⚙️ Vault Settings")

    st.write("**Export demo vault**")

    if vault:
        export_data = []
        for item in vault:
            export_data.append({
                "website": item["website"],
                "username": item["username"],
                "encrypted_password": item["password"],
                "category": item["category"],
                "notes": item["notes"],
                "strength": item["strength"]
            })

        st.download_button(
            "📥 Export Vault JSON",
            data=json.dumps(export_data, indent=4),
            file_name="vaultify_backup.json",
            mime="application/json"
        )
    else:
        st.info("Add credentials before exporting.")

    st.divider()
    st.subheader("Clear Demo Vault")

    if st.button("Delete All Credentials"):
        st.session_state.vault = []
        st.success("Demo vault cleared.")
        st.rerun()

    st.warning(
        "The encryption key is temporary and generated per session. "
        "Exported data is not a restorable secure backup. "
        "This project is not suitable for real credentials."
    )

st.sidebar.divider()
st.sidebar.caption("Vaultify · Privacy starts with awareness.")
