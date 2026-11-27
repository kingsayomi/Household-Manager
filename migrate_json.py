"""One-time import of the old data/*.json files into the new database.

Run:  python migrate_json.py
It creates your account and household, then copies your lists across."""
import os
import json
import getpass
import secrets
from sqlalchemy import select
from db import (init_db, SessionLocal, Household, User, ShoppingItem, Task, Reminder,
                Event, PantryItem, Budget)
from auth import hash_password, EMAIL_RE

DATA_DIR = "data"


def load(name, default):
    path = os.path.join(DATA_DIR, f"{name}.json")
    if os.path.exists(path):
        with open(path, "r") as f:
            return json.load(f)
    return default


def main():
    init_db()
    db = SessionLocal()
    print("Create the account that will own your existing data.\n")
    name = input("Your name: ").strip()
    email = input("Email: ").strip().lower()
    if not EMAIL_RE.match(email):
        raise SystemExit("That doesn't look like an email address.")
    if db.scalar(select(User).where(User.email == email)):
        raise SystemExit("An account with that email already exists. Nothing was changed.")
    show = input("Show the password while you type? (y/n) [n]: ").strip().lower().startswith("y")
    if show:
        password = input("Password (8+ characters): ")
    else:
        password = getpass.getpass("Password (8+ characters, hidden as you type): ")
    if len(password) < 8:
        raise SystemExit("Password must be at least 8 characters.")
    hname = input("Household name [My household]: ").strip() or "My household"
    tz = input("Timezone [Africa/Lagos]: ").strip() or "Africa/Lagos"

    household = Household(name=hname, timezone=tz, invite_code=secrets.token_hex(4).upper())
    db.add(household)
    db.flush()
    db.add(User(email=email, name=name or "Me", password_hash=hash_password(password),
                household_id=household.id))
    hid = household.id
    counts = {}

    shopping = load("shopping_list", [])
    for item in shopping:
        db.add(ShoppingItem(household_id=hid, name=str(item)[:200]))
    counts["shopping"] = len(shopping)

    tasks = load("tasks", [])
    for t in tasks:
        if isinstance(t, str):
            t = {"title": t, "due_at": ""}
        db.add(Task(household_id=hid, title=t.get("title", "")[:200], due_at=t.get("due_at", "")))
    counts["tasks"] = len(tasks)

    reminders = load("reminders", [])
    for r in reminders:
        db.add(Reminder(household_id=hid, text=r["text"][:200], remind_at=r["remind_at"]))
    counts["reminders"] = len(reminders)

    events = load("events", [])
    for e in events:
        db.add(Event(household_id=hid, title=e["title"][:200], starts_at=e["starts_at"]))
    counts["events"] = len(events)

    pantry = load("pantry", [])
    for p in pantry:
        db.add(PantryItem(household_id=hid, name=p["name"][:200],
                          quantity=str(p.get("quantity", ""))[:50]))
    counts["pantry"] = len(pantry)

    budget = load("budget", {})
    if budget.get("total"):
        db.add(Budget(household_id=hid, total=float(budget["total"]),
                      period=budget.get("period", "month"),
                      categories={k: float(v) for k, v in budget.get("categories", {}).items()}))
        counts["budget"] = "yes"

    db.commit()
    print("\nDone! Imported:", counts)
    print("Your household invite code is:", household.invite_code)
    print("Now start the server and sign in with your new email and password.")


if __name__ == "__main__":
    main()