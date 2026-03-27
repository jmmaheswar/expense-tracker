"""
Expense Tracker CLI
A command-line expense tracker built with PyMongo and MongoDB Atlas.
"""

import os
import sys
from datetime import datetime
from dotenv import load_dotenv
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, OperationFailure
from bson import ObjectId

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = "expense_tracker"
COLLECTION_NAME = "expenses"

CATEGORIES = ["food", "transport", "utilities", "entertainment", "health", "other"]


def get_collection():
    """Connect to MongoDB Atlas and return the expenses collection."""
    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        client.admin.command("ping")
        db = client[DB_NAME]
        return db[COLLECTION_NAME]
    except ConnectionFailure:
        print("Error: Could not connect to MongoDB. Check your MONGO_URI in .env")
        sys.exit(1)


# ── CREATE ────────────────────────────────────────────────────────────────────

def add_expense(collection):
    """Insert a new expense document into the collection."""
    print("\n── Add Expense ──")

    try:
        amount = float(input("Amount (€): "))
    except ValueError:
        print("Invalid amount. Please enter a number.")
        return

    print(f"Categories: {', '.join(CATEGORIES)}")
    category = input("Category: ").strip().lower()
    if category not in CATEGORIES:
        print(f"Invalid category. Defaulting to 'other'.")
        category = "other"

    description = input("Description: ").strip()

    expense = {
        "amount": amount,
        "category": category,
        "description": description,
        "date": datetime.utcnow(),
    }

    result = collection.insert_one(expense)
    print(f"\n✓ Expense added (ID: {result.inserted_id})")


# ── READ ──────────────────────────────────────────────────────────────────────

def view_expenses(collection):
    """Retrieve and display all expenses, optionally filtered by category."""
    print("\n── View Expenses ──")

    filter_by = input("Filter by category? (leave blank for all): ").strip().lower()

    query = {}
    if filter_by and filter_by in CATEGORIES:
        query["category"] = filter_by
    elif filter_by:
        print(f"Unknown category '{filter_by}', showing all expenses.")

    expenses = list(collection.find(query).sort("date", -1))

    if not expenses:
        print("No expenses found.")
        return

    print(f"\n{'ID':<26} {'Date':<12} {'Category':<14} {'Amount':>8}  Description")
    print("─" * 80)

    for e in expenses:
        date_str = e["date"].strftime("%Y-%m-%d")
        print(
            f"{str(e['_id']):<26} {date_str:<12} {e['category']:<14} "
            f"€{e['amount']:>7.2f}  {e['description']}"
        )

    total = sum(e["amount"] for e in expenses)
    print("─" * 80)
    print(f"{'Total':<54} €{total:>7.2f}")


# ── AGGREGATION ───────────────────────────────────────────────────────────────

def monthly_summary(collection):
    """
    Run an aggregation pipeline to summarise expenses by category
    for the current month.
    """
    print("\n── Monthly Summary ──")

    now = datetime.utcnow()
    start_of_month = datetime(now.year, now.month, 1)

    pipeline = [
        # Stage 1: filter to current month only
        {"$match": {"date": {"$gte": start_of_month}}},

        # Stage 2: group by category, sum amounts, count documents
        {
            "$group": {
                "_id": "$category",
                "total": {"$sum": "$amount"},
                "count": {"$sum": 1},
            }
        },

        # Stage 3: sort highest spend first
        {"$sort": {"total": -1}},
    ]

    results = list(collection.aggregate(pipeline))

    if not results:
        print(f"No expenses recorded for {now.strftime('%B %Y')}.")
        return

    print(f"\nSummary for {now.strftime('%B %Y')}:\n")
    print(f"{'Category':<16} {'Transactions':>14} {'Total':>10}")
    print("─" * 44)

    grand_total = 0
    for r in results:
        print(f"{r['_id']:<16} {r['count']:>14} €{r['total']:>8.2f}")
        grand_total += r["total"]

    print("─" * 44)
    print(f"{'Grand total':<16} {'':>14} €{grand_total:>8.2f}")


# ── DELETE ────────────────────────────────────────────────────────────────────

def delete_expense(collection):
    """Delete a single expense by its ObjectId."""
    print("\n── Delete Expense ──")

    expense_id = input("Enter the expense ID to delete: ").strip()

    try:
        object_id = ObjectId(expense_id)
    except Exception:
        print("Invalid ID format.")
        return

    result = collection.delete_one({"_id": object_id})

    if result.deleted_count == 1:
        print("✓ Expense deleted.")
    else:
        print("No expense found with that ID.")


# ── MENU ──────────────────────────────────────────────────────────────────────

def main():
    collection = get_collection()
    print("Connected to MongoDB Atlas ✓")

    menu = {
        "1": ("Add expense", add_expense),
        "2": ("View expenses", view_expenses),
        "3": ("Monthly summary", monthly_summary),
        "4": ("Delete expense", delete_expense),
        "5": ("Quit", None),
    }

    while True:
        print("\n── Expense Tracker ──")
        for key, (label, _) in menu.items():
            print(f"  {key}. {label}")

        choice = input("\nChoose an option: ").strip()

        if choice == "5":
            print("Bye!")
            break
        elif choice in menu:
            _, func = menu[choice]
            func(collection)
        else:
            print("Invalid choice. Try again.")


if __name__ == "__main__":
    main()