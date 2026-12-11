"""
BANK MANAGEMENT SYSTEM
Educational OOP + File Handling + Streamlit project
----------------------------------------------------
Run:
    pip install streamlit
    streamlit run bank_management.py

All application code and JSON data storage are handled from this single Python file.
The app creates bank_data.json automatically beside this file.

IMPORTANT:
This is a classroom/demo project. It is NOT connected to a real bank and is
not suitable for storing real financial or personal information.
"""

import json
import os
import random
from datetime import datetime
from typing import Dict, List, Optional

import streamlit as st


# ----------------------------- FILE HANDLING ----------------------------- #

DATA_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bank_data.json")


class FileManager:
    """Handles saving and loading bank records using JSON file handling."""

    @staticmethod
    def load_data() -> Dict:
        if not os.path.exists(DATA_FILE):
            return {"accounts": {}, "transactions": []}

        try:
            with open(DATA_FILE, "r", encoding="utf-8") as file:
                data = json.load(file)
            data.setdefault("accounts", {})
            data.setdefault("transactions", [])
            return data
        except (json.JSONDecodeError, OSError):
            return {"accounts": {}, "transactions": []}

    @staticmethod
    def save_data(data: Dict) -> None:
        # Write to a temporary file first to reduce the chance of a partial save.
        temp_file = DATA_FILE + ".tmp"
        with open(temp_file, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
        os.replace(temp_file, DATA_FILE)


# ------------------------------- OOP MODEL ------------------------------- #

class BankAccount:
    """Represents one customer's bank account."""

    def __init__(
        self,
        account_number: str,
        holder_name: str,
        pin: str,
        balance: float = 0.0,
        account_type: str = "Savings",
    ):
        self.account_number = account_number
        self.holder_name = holder_name
        self.__pin = str(pin)  # Encapsulation: PIN is a private attribute.
        self.balance = float(balance)
        self.account_type = account_type
        self.created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    def check_pin(self, pin: str) -> bool:
        return self.__pin == str(pin)

    def deposit(self, amount: float) -> bool:
        if amount <= 0:
            raise ValueError("Deposit amount must be greater than zero.")
        self.balance += amount
        return True

    def withdraw(self, amount: float) -> bool:
        if amount <= 0:
            raise ValueError("Withdrawal amount must be greater than zero.")
        if amount > self.balance:
            raise ValueError("Insufficient balance.")
        self.balance -= amount
        return True

    def to_dict(self) -> Dict:
        return {
            "account_number": self.account_number,
            "holder_name": self.holder_name,
            "pin": self.__pin,
            "balance": round(self.balance, 2),
            "account_type": self.account_type,
            "created_at": self.created_at,
        }

    @classmethod
    def from_dict(cls, data: Dict):
        account = cls(
            account_number=data["account_number"],
            holder_name=data["holder_name"],
            pin=data["pin"],
            balance=data.get("balance", 0),
            account_type=data.get("account_type", "Savings"),
        )
        account.created_at = data.get("created_at", account.created_at)
        return account


class Bank:
    """Manages accounts and transactions."""

    def __init__(self):
        self.data = FileManager.load_data()
        self.accounts: Dict[str, BankAccount] = {}
        self.transactions: List[Dict] = []
        self._load_accounts()

    def _load_accounts(self):
        for account_number, details in self.data.get("accounts", {}).items():
            try:
                self.accounts[account_number] = BankAccount.from_dict(details)
            except (KeyError, TypeError, ValueError):
                continue
        self.transactions = self.data.get("transactions", [])

    def _save(self):
        self.data = {
            "accounts": {
                number: account.to_dict()
                for number, account in self.accounts.items()
            },
            "transactions": self.transactions,
        }
        FileManager.save_data(self.data)

    def _new_account_number(self) -> str:
        while True:
            number = str(random.randint(10000000, 99999999))
            if number not in self.accounts:
                return number

    def _record_transaction(
        self, account_number: str, transaction_type: str, amount: float, note: str = ""
    ):
        self.transactions.append({
            "account_number": account_number,
            "type": transaction_type,
            "amount": round(amount, 2),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": note,
        })
        self._save()

    def create_account(
        self, holder_name: str, pin: str, initial_deposit: float, account_type: str
    ) -> BankAccount:
        holder_name = holder_name.strip()
        if not holder_name:
            raise ValueError("Please enter the account holder's name.")
        if not pin.isdigit() or len(pin) != 4:
            raise ValueError("PIN must contain exactly 4 digits.")
        if initial_deposit < 0:
            raise ValueError("Initial deposit cannot be negative.")

        number = self._new_account_number()
        account = BankAccount(number, holder_name, pin, initial_deposit, account_type)
        self.accounts[number] = account
        self._save()

        if initial_deposit > 0:
            self._record_transaction(number, "Opening Deposit", initial_deposit)
        return account

    def get_account(self, account_number: str) -> Optional[BankAccount]:
        return self.accounts.get(str(account_number).strip())

    def authenticate(self, account_number: str, pin: str) -> Optional[BankAccount]:
        account = self.get_account(account_number)
        if account and account.check_pin(pin):
            return account
        return None

    def deposit(self, account_number: str, amount: float):
        account = self._required_account(account_number)
        account.deposit(amount)
        self._record_transaction(account_number, "Deposit", amount)

    def withdraw(self, account_number: str, amount: float):
        account = self._required_account(account_number)
        account.withdraw(amount)
        self._record_transaction(account_number, "Withdrawal", amount)

    def transfer(self, from_number: str, to_number: str, amount: float):
        sender = self._required_account(from_number)
        receiver = self._required_account(to_number)

        if from_number == to_number:
            raise ValueError("You cannot transfer money to the same account.")
        if amount <= 0:
            raise ValueError("Transfer amount must be greater than zero.")
        if amount > sender.balance:
            raise ValueError("Insufficient balance.")

        # Validate both accounts before changing either balance.
        sender.withdraw(amount)
        receiver.deposit(amount)
        self.transactions.append({
            "account_number": from_number,
            "type": "Transfer Sent",
            "amount": round(amount, 2),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": f"Transferred to {to_number}",
        })
        self.transactions.append({
            "account_number": to_number,
            "type": "Transfer Received",
            "amount": round(amount, 2),
            "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "note": f"Received from {from_number}",
        })
        self._save()

    def account_transactions(self, account_number: str) -> List[Dict]:
        return [
            transaction for transaction in self.transactions
            if transaction.get("account_number") == account_number
        ][::-1]

    def _required_account(self, account_number: str) -> BankAccount:
        account = self.get_account(account_number)
        if not account:
            raise ValueError("Account not found.")
        return account


# ------------------------------ STREAMLIT UI ------------------------------ #

st.set_page_config(
    page_title="Bank Management System",
    page_icon="🏦",
    layout="wide",
)

if "bank" not in st.session_state:
    st.session_state.bank = Bank()

bank: Bank = st.session_state.bank

st.title("🏦 Bank Management System")
st.caption("A Python OOP + JSON File Handling + Streamlit classroom project")
st.info(
    "Demo project only: use fictional names, PINs and amounts. "
    "This is not a real banking service."
)

with st.sidebar:
    st.header("Navigation")
    page = st.radio(
        "Choose an option",
        [
            "Home",
            "Create Account",
            "Account Login",
            "All Accounts (Admin Demo)",
            "About Project",
        ],
    )
    st.divider()
    st.caption(f"Total accounts: {len(bank.accounts)}")
    st.caption("Data file: bank_data.json")


def money(value: float) -> str:
    return f"Rs. {value:,.2f}"


if page == "Home":
    st.subheader("Dashboard")
    total_balance = sum(account.balance for account in bank.accounts.values())
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Accounts", len(bank.accounts))
    col2.metric("Total Demo Balance", money(total_balance))
    col3.metric("Transactions", len(bank.transactions))

    st.markdown("### Available features")
    feature_cols = st.columns(2)
    feature_cols[0].success("Create a new bank account")
    feature_cols[1].success("Login using account number and PIN")
    feature_cols[0].success("Deposit and withdraw money")
    feature_cols[1].success("Transfer between accounts")
    feature_cols[0].success("View account balance")
    feature_cols[1].success("View transaction history")
    st.write("Choose an option from the sidebar to get started.")

elif page == "Create Account":
    st.subheader("Create New Account")
    with st.form("create_account_form"):
        name = st.text_input("Account holder name")
        pin = st.text_input("Create 4-digit PIN", type="password", max_chars=4)
        account_type = st.selectbox("Account type", ["Savings", "Current"])
        initial_deposit = st.number_input(
            "Initial deposit (Rs.)", min_value=0.0, value=500.0, step=100.0
        )
        submitted = st.form_submit_button("Create Account", type="primary")

    if submitted:
        try:
            new_account = bank.create_account(
                name, pin, initial_deposit, account_type
            )
            st.success("Account created successfully!")
            st.write(f"**Account holder:** {new_account.holder_name}")
            st.code(new_account.account_number, language=None)
            st.warning("Save your account number. You need it to log in.")
        except ValueError as error:
            st.error(str(error))

elif page == "Account Login":
    st.subheader("Customer Account")
    with st.form("login_form"):
        account_number = st.text_input("Account number")
        login_pin = st.text_input("4-digit PIN", type="password", max_chars=4)
        login = st.form_submit_button("Login", type="primary")

    if login:
        account = bank.authenticate(account_number, login_pin)
        if account:
            st.session_state.logged_in_account = account.account_number
            st.success(f"Welcome, {account.holder_name}!")
        else:
            st.error("Incorrect account number or PIN.")

    active_number = st.session_state.get("logged_in_account")
    active_account = bank.get_account(active_number) if active_number else None

    if active_account:
        st.divider()
        st.markdown(f"### Welcome, {active_account.holder_name}")
        c1, c2, c3 = st.columns(3)
        c1.metric("Account Number", active_account.account_number)
        c2.metric("Account Type", active_account.account_type)
        c3.metric("Available Balance", money(active_account.balance))

        action = st.selectbox(
            "Choose an account operation",
            ["Deposit", "Withdraw", "Transfer", "Transaction History"],
        )

        if action in ("Deposit", "Withdraw"):
            amount = st.number_input(
                f"{action} amount (Rs.)", min_value=0.0, value=100.0, step=100.0,
                key=f"{action}_amount",
            )
            if st.button(action, type="primary"):
                try:
                    if action == "Deposit":
                        bank.deposit(active_account.account_number, amount)
                        st.success(f"Deposited {money(amount)} successfully.")
                    else:
                        bank.withdraw(active_account.account_number, amount)
                        st.success(f"Withdrew {money(amount)} successfully.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))

        elif action == "Transfer":
            recipient = st.text_input("Receiver account number")
            transfer_amount = st.number_input(
                "Transfer amount (Rs.)", min_value=0.0, value=100.0, step=100.0
            )
            if st.button("Transfer Money", type="primary"):
                try:
                    bank.transfer(
                        active_account.account_number, recipient, transfer_amount
                    )
                    st.success("Transfer completed successfully.")
                    st.rerun()
                except ValueError as error:
                    st.error(str(error))

        else:
            history = bank.account_transactions(active_account.account_number)
            if history:
                st.dataframe(history, use_container_width=True, hide_index=True)
            else:
                st.info("No transactions found for this account.")

        if st.button("Logout"):
            st.session_state.pop("logged_in_account", None)
            st.rerun()

elif page == "All Accounts (Admin Demo)":
    st.subheader("All Accounts")
    st.warning(
        "For classroom demonstration only. A real banking system would require "
        "proper staff authentication and access controls."
    )
    if bank.accounts:
        rows = []
        for account in bank.accounts.values():
            rows.append({
                "Account Number": account.account_number,
                "Holder Name": account.holder_name,
                "Account Type": account.account_type,
                "Balance (Rs.)": round(account.balance, 2),
                "Created At": account.created_at,
            })
        st.dataframe(rows, use_container_width=True, hide_index=True)
    else:
        st.info("No accounts have been created yet.")

elif page == "About Project":
    st.subheader("Project Overview")
    st.markdown(
        """
        **Project title:** Bank Management System

        **Technologies:** Python, Object-Oriented Programming, JSON File Handling,
        Streamlit.

        **OOP concepts used**
        - **Class and Object:** `BankAccount` and `Bank` are classes; customer
          accounts are objects.
        - **Encapsulation:** the account PIN is stored as a private attribute
          (`__pin`) and checked through `check_pin()`.
        - **Methods:** deposit, withdraw, transfer, authentication and saving
          are implemented as methods.
        - **Constructor:** `__init__()` initializes each account and the bank.

        **File handling**
        - `open()` reads and writes the JSON data file.
        - `json.load()` loads saved account information.
        - `json.dump()` stores account and transaction information.
        - Data remains available after the app is closed and started again.

        **Streamlit**
        - Sidebar navigation, forms, buttons, metrics, tables and status messages
          provide the user interface.
        """
    )
    st.code(
        "BankAccount -> represents one account\\n"
        "Bank        -> manages all accounts\\n"
        "FileManager -> loads and saves JSON data\\n"
        "Streamlit   -> displays the graphical web interface",
        language="text",
    )

st.divider()
st.caption("Bank Management System | OOP + File Handling + Streamlit")
