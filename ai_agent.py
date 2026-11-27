from dotenv import load_dotenv
from groq import Groq
import os
import re
import json
import datetime
from zoneinfo import ZoneInfo
from sqlalchemy import select
from db import (
    Household,
    ShoppingItem,
    Task,
    Reminder,
    Event,
    Budget,
    PantryItem,
    ChatMessage,
)
from cooking_guide import COOKING_GUIDE
from recipe_engine import build_recipe_reply, identify_recipe
from pantry_service import pantry_recipe_request, check_recipe_pantry
from shopping_suggestions import shopping_suggestion_request, suggest_recipe_shopping
from shopping_approval import (
    is_shopping_approval,
    approve_recipe_shopping,
)
from portion_calculator import detect_recipe_portion
load_dotenv()
client = Groq(
    api_key=os.environ.get("GROQ_API_KEY"),
    timeout=30.0,
)
MODEL = "openai/gpt-oss-120b"
MAX_ROUNDS = 8
# ---------- Tool definitions ----------
def tool(name, description, properties, required):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties,
                "required": required,
            },
        },
    }
def s(desc):
    return {
        "type": "string",
        "description": desc,
    }
def b(desc):
    return {
        "type": "boolean",
        "description": desc,
    }
def names_list(desc):
    return {
        "type": "array",
        "items": {"type": "string"},
        "description": desc,
    }
TOOLS = [
    tool(
        "add_shopping_items",
        "Add multiple household shopping items. "
        "Pass each item separately.",
        {
            "names": names_list(
                "Items to add to the shopping list"
            )
        },
        ["names"],
    ),
    tool(
        "remove_shopping_items",
        "Remove multiple shopping items.",
        {
            "names": names_list(
                "Items to remove"
            )
        },
        ["names"],
    ),
    tool(
        "edit_shopping_item",
        "Rename a shopping item.",
        {
            "old_name": s("Current item name"),
            "new_name": s("New item name"),
        },
        ["old_name", "new_name"],
    ),
    tool(
        "add_task",
        "Add a household task with an optional deadline.",
        {
            "title": s("Task title"),
            "due_at": s(
                "Optional date/time YYYY-MM-DD HH:MM"
            ),
        },
        ["title"],
    ),
    tool(
        "remove_task",
        "Remove or complete a task.",
        {
            "title": s("Task title"),
        },
        ["title"],
    ),
    tool(
        "edit_task",
        "Update a task title or deadline.",
        {
            "title": s("Current task title"),
            "new_title": s("Optional new title"),
            "new_due_at": s(
                "Optional new date/time YYYY-MM-DD HH:MM"
            ),
            "remove_due_date": b(
                "Remove task deadline"
            ),
        },
        ["title"],
    ),
    tool(
        "add_reminder",
        "Create a reminder.",
        {
            "text": s("Reminder text"),
            "remind_at": s(
                "Date/time YYYY-MM-DD HH:MM"
            ),
        },
        ["text", "remind_at"],
    ),
    tool(
        "remove_reminder",
        "Remove a reminder.",
        {
            "text": s("Reminder text"),
        },
        ["text"],
    ),
    tool(
        "edit_reminder",
        "Edit reminder text or date.",
        {
            "text": s("Current reminder text"),
            "new_text": s("Optional new text"),
            "new_remind_at": s(
                "Optional date/time YYYY-MM-DD HH:MM"
            ),
        },
        ["text"],
    ),
    tool(
        "add_event",
        "Add an event to the household calendar.",
        {
            "title": s("Event title"),
            "starts_at": s(
                "Date/time YYYY-MM-DD HH:MM"
            ),
        },
        ["title", "starts_at"],
    ),
    tool(
        "remove_event",
        "Remove an event.",
        {
            "title": s("Event title"),
        },
        ["title"],
    ),
    tool(
        "edit_event",
        "Edit an existing event.",
        {
            "title": s("Current event title"),
            "new_title": s("Optional new title"),
            "new_starts_at": s(
                "Optional date/time YYYY-MM-DD HH:MM"
            ),
        },
        ["title"],
    ),
    {
        "type": "function",
        "function": {
            "name": "set_budget",
            "description": (
                "Set the household budget. "
                "Include a total, period, and categories."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "total": {
                        "type": "number",
                    },
                    "period": {
                        "type": "string",
                    },
                    "categories": {
                        "type": "object",
                        "additionalProperties": {
                            "type": "number",
                        },
                    },
                },
                "required": [
                    "total",
                    "period",
                    "categories",
                ],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "adjust_budget_category",
            "description": (
                "Update the amount allocated "
                "to a budget category."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                    },
                    "amount": {
                        "type": "number",
                    },
                },
                "required": [
                    "category",
                    "amount",
                ],
            },
        },
    },
    tool(
        "remove_budget_category",
        "Remove a budget category.",
        {
            "category": s("Category name"),
        },
        ["category"],
    ),
    tool(
        "add_pantry_items",
        "Add or update household pantry items.",
        {
            "items": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": s("Item name"),
                        "quantity": s(
                            "Optional quantity"
                        ),
                    },
                    "required": ["name"],
                },
            }
        },
        ["items"],
    ),
    tool(
        "remove_pantry_items",
        "Remove pantry items.",
        {
            "names": names_list(
                "Pantry items to remove"
            )
        },
        ["names"],
    ),
]
# ---------- Database helpers ----------
def rows(db, Model, household_id):
    return list(
        db.scalars(
            select(Model)
            .where(
                Model.household_id == household_id
            )
            .order_by(Model.id)
        ).all()
    )
def find_match(items, key, query):
    query = str(query).strip().lower()
    exact = [
        item
        for item in items
        if key(item).lower() == query
    ]
    candidates = exact or [
        item
        for item in items
        if query in key(item).lower()
    ]
    if not candidates and query:
        words = query.split()
        candidates = [
            item
            for item in items
            if all(
                word in key(item).lower()
                for word in words
            )
        ]
    if len(candidates) == 1:
        return candidates[0], None
    if not candidates:
        return None, {
            "status": "not_found",
            "searched_for": query,
            "available": [
                key(item)
                for item in items
            ],
        }
    return None, {
        "status": "ambiguous",
        "matches": [
            key(item)
            for item in candidates
        ],
    }
def need(args, key):
    value = str(
        args.get(key, "")
    ).strip()
    if not value:
        raise ValueError(
            f"'{key}' cannot be empty"
        )
    return value
def as_list(value):
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    output = []
    seen = set()
    for entry in value:
        for part in re.split(
            r"[,;\n]+",
            str(entry),
        ):
            part = part.strip()
            if (
                part
                and part.lower() not in seen
            ):
                seen.add(part.lower())
                output.append(part)
    return output
def bad_datetime(value):
    try:
        datetime.datetime.strptime(
            value,
            "%Y-%m-%d %H:%M",
        )
        return None
    except Exception:
        return {
            "error": (
                f"Invalid date/time: {value}. "
                "Use YYYY-MM-DD HH:MM."
            )
        }
def reset_flags(obj):
    if hasattr(
        obj,
        "day_before_announced",
    ):
        obj.day_before_announced = False
        obj.hour_before_announced = False
def budget_numbers(budget):
    allocated = sum(
        (budget.categories or {}).values()
    )
    return {
        "allocated_total": allocated,
        "unallocated_amount": (
            budget.total - allocated
        ),
    }
def remove_many(
    db,
    Model,
    household_id,
    names,
    key,
):
    items = rows(
        db,
        Model,
        household_id,
    )
    removed = []
    problems = []
    for name in names:
        obj, error = find_match(
            items,
            key,
            name,
        )
        if error:
            problems.append(error)
            continue
        removed.append(key(obj))
        items.remove(obj)
        db.delete(obj)
    db.commit()
    return {
        "status": (
            "removed"
            if removed
            else "nothing_removed"
        ),
        "removed": removed,
        "problems": problems,
    }
# ---------- Household tool execution ----------
def run_tool(db, household_id, name, args):
    # Shopping
    if name in (
        "add_shopping_items",
        "add_shopping_item",
    ):
        names = as_list(
            args.get(
                "names",
                args.get("name"),
            )
        )
        if not names:
            raise ValueError(
                "No shopping items provided"
            )
        existing = {
            row.name.lower()
            for row in rows(
                db,
                ShoppingItem,
                household_id,
            )
        }
        added = []
        already = []
        for item in names:
            if item.lower() in existing:
                already.append(item)
            else:
                db.add(
                    ShoppingItem(
                        household_id=household_id,
                        name=item,
                    )
                )
                existing.add(item.lower())
                added.append(item)
        db.commit()
        return {
            "status": "added",
            "added": added,
            "already_on_list": already,
        }
    if name in (
        "remove_shopping_items",
        "remove_shopping_item",
    ):
        names = as_list(
            args.get(
                "names",
                args.get("name"),
            )
        )
        if not names:
            raise ValueError(
                "No shopping items provided"
            )
        return remove_many(
            db,
            ShoppingItem,
            household_id,
            names,
            lambda row: row.name,
        )
    if name == "edit_shopping_item":
        obj, error = find_match(
            rows(
                db,
                ShoppingItem,
                household_id,
            ),
            lambda row: row.name,
            args["old_name"],
        )
        if error:
            return error
        old_name = obj.name
        obj.name = need(args, "new_name")
        db.commit()
        return {
            "status": "updated",
            "from": old_name,
            "to": obj.name,
        }
    # Tasks
    if name == "add_task":
        due_at = str(
            args.get("due_at") or ""
        ).strip()
        if due_at:
            error = bad_datetime(due_at)
            if error:
                return error
        title = need(args, "title")
        db.add(
            Task(
                household_id=household_id,
                title=title,
                due_at=due_at,
            )
        )
        db.commit()
        return {
            "status": "added",
            "task": title,
            "due_at": due_at,
        }
    if name == "remove_task":
        obj, error = find_match(
            rows(db, Task, household_id),
            lambda row: row.title,
            args["title"],
        )
        if error:
            return error
        title = obj.title
        db.delete(obj)
        db.commit()
        return {
            "status": "removed",
            "task": title,
        }
    if name == "edit_task":
        obj, error = find_match(
            rows(db, Task, household_id),
            lambda row: row.title,
            args["title"],
        )
        if error:
            return error
        if args.get("remove_due_date"):
            obj.due_at = ""
        elif args.get("new_due_at"):
            error = bad_datetime(
                args["new_due_at"]
            )
            if error:
                return error
            obj.due_at = args["new_due_at"]
        if args.get("new_title"):
            obj.title = need(
                args,
                "new_title",
            )
        reset_flags(obj)
        db.commit()
        return {
            "status": "updated",
            "task": {
                "title": obj.title,
                "due_at": obj.due_at,
            },
        }
    # Reminders
    if name == "add_reminder":
        error = bad_datetime(
            args["remind_at"]
        )
        if error:
            return error
        reminder_text = need(
            args,
            "text",
        )
        db.add(
            Reminder(
                household_id=household_id,
                text=reminder_text,
                remind_at=args["remind_at"],
            )
        )
        db.commit()
        return {
            "status": "added",
            "reminder": reminder_text,
            "remind_at": args["remind_at"],
        }
    if name == "remove_reminder":
        obj, error = find_match(
            rows(
                db,
                Reminder,
                household_id,
            ),
            lambda row: row.text,
            args["text"],
        )
        if error:
            return error
        info = {
            "status": "removed",
            "reminder": obj.text,
            "remind_at": obj.remind_at,
        }
        db.delete(obj)
        db.commit()
        return info
    if name == "edit_reminder":
        if args.get("new_remind_at"):
            error = bad_datetime(
                args["new_remind_at"]
            )
            if error:
                return error
        obj, error = find_match(
            rows(
                db,
                Reminder,
                household_id,
            ),
            lambda row: row.text,
            args["text"],
        )
        if error:
            return error
        if args.get("new_text"):
            obj.text = need(
                args,
                "new_text",
            )
        if args.get("new_remind_at"):
            obj.remind_at = args[
                "new_remind_at"
            ]
        reset_flags(obj)
        db.commit()
        return {
            "status": "updated",
            "reminder": {
                "text": obj.text,
                "remind_at": obj.remind_at,
            },
        }
    # Events
    if name == "add_event":
        error = bad_datetime(
            args["starts_at"]
        )
        if error:
            return error
        title = need(
            args,
            "title",
        )
        db.add(
            Event(
                household_id=household_id,
                title=title,
                starts_at=args["starts_at"],
            )
        )
        db.commit()
        return {
            "status": "added",
            "event": title,
            "starts_at": args["starts_at"],
        }
    if name == "remove_event":
        obj, error = find_match(
            rows(
                db,
                Event,
                household_id,
            ),
            lambda row: row.title,
            args["title"],
        )
        if error:
            return error
        info = {
            "status": "removed",
            "event": obj.title,
            "starts_at": obj.starts_at,
        }
        db.delete(obj)
        db.commit()
        return info
    if name == "edit_event":
        if args.get("new_starts_at"):
            error = bad_datetime(
                args["new_starts_at"]
            )
            if error:
                return error
        obj, error = find_match(
            rows(
                db,
                Event,
                household_id,
            ),
            lambda row: row.title,
            args["title"],
        )
        if error:
            return error
        if args.get("new_title"):
            obj.title = need(
                args,
                "new_title",
            )
        if args.get("new_starts_at"):
            obj.starts_at = args[
                "new_starts_at"
            ]
        reset_flags(obj)
        db.commit()
        return {
            "status": "updated",
            "event": {
                "title": obj.title,
                "starts_at": obj.starts_at,
            },
        }
    # Budget
    if name == "set_budget":
        categories = {
            str(key).strip(): float(value)
            for key, value
            in args["categories"].items()
            if str(key).strip()
        }
        budget = (
            db.get(Budget, household_id)
            or Budget(
                household_id=household_id
            )
        )
        budget.total = float(
            args["total"]
        )
        budget.period = need(
            args,
            "period",
        )
        budget.categories = categories
        db.add(budget)
        db.commit()
        return {
            "status": "set",
            "budget": {
                "total": budget.total,
                "period": budget.period,
                "categories": categories,
            },
            **budget_numbers(budget),
        }
    if name in (
        "adjust_budget_category",
        "remove_budget_category",
    ):
        budget = db.get(
            Budget,
            household_id,
        )
        if not budget:
            return {
                "error": "No budget has been set"
            }
        categories = dict(
            budget.categories or {}
        )
        if name == "adjust_budget_category":
            category = need(
                args,
                "category",
            )
            categories[category] = float(
                args["amount"]
            )
            status = "updated"
        else:
            key, error = find_match(
                list(categories.keys()),
                lambda item: item,
                args["category"],
            )
            if error:
                return error
            del categories[key]
            status = "removed"
        budget.categories = categories
        db.commit()
        return {
            "status": status,
            "budget": {
                "total": budget.total,
                "period": budget.period,
                "categories": categories,
            },
            **budget_numbers(budget),
        }
    # Pantry
    if name in (
        "add_pantry_items",
        "add_pantry_item",
    ):
        entries = args.get("items")
        if entries is None:
            entries = [
                {
                    "name": args.get(
                        "name",
                        "",
                    ),
                    "quantity": args.get(
                        "quantity",
                        "",
                    ),
                }
            ]
        wanted = []
        for entry in entries:
            if isinstance(entry, str):
                wanted.extend(
                    {
                        "name": item,
                        "quantity": "",
                    }
                    for item in as_list(entry)
                )
            elif isinstance(entry, dict):
                wanted.append(
                    {
                        "name": str(
                            entry.get(
                                "name",
                                "",
                            )
                        ).strip(),
                        "quantity": str(
                            entry.get(
                                "quantity",
                                "",
                            ) or ""
                        ).strip(),
                    }
                )
        wanted = [
            item
            for item in wanted
            if item["name"]
        ]
        if not wanted:
            raise ValueError(
                "No pantry items provided"
            )
        existing = {
            row.name.lower(): row
            for row in rows(
                db,
                PantryItem,
                household_id,
            )
        }
        completed = []
        for item in wanted:
            row = existing.get(
                item["name"].lower()
            )
            if row:
                row.quantity = item[
                    "quantity"
                ]
                completed.append(
                    {
                        "item": row.name,
                        "quantity": row.quantity,
                        "status": "updated",
                    }
                )
            else:
                row = PantryItem(
                    household_id=household_id,
                    name=item["name"],
                    quantity=item["quantity"],
                )
                db.add(row)
                existing[
                    item["name"].lower()
                ] = row
                completed.append(
                    {
                        "item": row.name,
                        "quantity": row.quantity,
                        "status": "added",
                    }
                )
        db.commit()
        return {
            "status": "done",
            "items": completed,
        }
    if name in (
        "remove_pantry_items",
        "remove_pantry_item",
    ):
        names = as_list(
            args.get(
                "names",
                args.get("name"),
            )
        )
        if not names:
            raise ValueError(
                "No pantry items provided"
            )
        return remove_many(
            db,
            PantryItem,
            household_id,
            names,
            lambda row: row.name,
        )
    return {
        "error": f"Unknown tool: {name}"
    }
# ---------- Household time ----------
def household_now(household):
    try:
        zone = ZoneInfo(
            household.timezone
        )
    except Exception:
        zone = ZoneInfo("UTC")
    return datetime.datetime.now(zone)
# ---------- System prompt ----------
def build_system_message(db, household, user):
    household_id = household.id
    now = household_now(household)
    shopping = [
        row.name
        for row in rows(
            db,
            ShoppingItem,
            household_id,
        )
    ]
    tasks = [
        {
            "title": row.title,
            "due_at": row.due_at,
        }
        for row in rows(
            db,
            Task,
            household_id,
        )
    ]
    reminders = [
        {
            "text": row.text,
            "remind_at": row.remind_at,
        }
        for row in rows(
            db,
            Reminder,
            household_id,
        )
    ]
    events = [
        {
            "title": row.title,
            "starts_at": row.starts_at,
        }
        for row in rows(
            db,
            Event,
            household_id,
        )
    ]
    pantry = [
        {
            "name": row.name,
            "quantity": row.quantity,
        }
        for row in rows(
            db,
            PantryItem,
            household_id,
        )
    ]
    budget = db.get(
        Budget,
        household_id,
    )
    if not budget:
        budget_text = (
            "No budget has been set yet."
        )
    else:
        numbers = budget_numbers(budget)
        budget_text = (
            f"{json.dumps({'total': budget.total, 'period': budget.period, 'categories': budget.categories})}\n"
            f"Allocated: {numbers['allocated_total']}\n"
            f"Unallocated: {numbers['unallocated_amount']}"
        )
    def show(items, empty):
        if not items:
            return empty
        return json.dumps(
            items,
            ensure_ascii=False,
        )
    content = (
        f"You are a helpful household manager assistant "
        f"for the '{household.name}' household.\n"
        f"You are talking with {user.name}.\n"
        "Household members share the same household data.\n"
        "Use tools to change stored shopping lists, tasks, "
        "reminders, events, budgets, and pantry items.\n\n"
        f"Current date/time: "
        f"{now.strftime('%Y-%m-%d %H:%M')}\n"
        f"Current weekday: {now.strftime('%A')}\n"
        f"Household timezone: {household.timezone}\n\n"
        "For relative dates such as tomorrow or Friday, "
        "calculate the actual date using the household timezone.\n"
        "Dates and times must use YYYY-MM-DD HH:MM.\n"
        "If no time is provided, assume a reasonable time "
        "and clearly mention the assumption.\n\n"
        "When several shopping or pantry items are provided, "
        "add all items separately in one tool call.\n"
        "Never combine several items into one database entry.\n\n"
        "Use add_task for household tasks with deadlines.\n"
        "Use add_reminder for direct reminder requests.\n"
        "Use edit or remove tools for changes and cancellations.\n"
        "Never claim a database action succeeded unless the "
        "tool confirms success.\n\n"
        "CURRENT HOUSEHOLD DATA\n\n"
        f"SHOPPING LIST:\n"
        f"{show(shopping, 'empty')}\n\n"
        f"TASKS:\n"
        f"{show(tasks, 'none')}\n\n"
        f"REMINDERS:\n"
        f"{show(reminders, 'none')}\n\n"
        f"EVENTS:\n"
        f"{show(events, 'none')}\n\n"
        f"BUDGET:\n{budget_text}\n\n"
        f"PANTRY:\n"
        f"{show(pantry, 'The pantry is empty.')}\n\n"
        "Answer household questions using the stored data.\n"
        "Use tools only when changing stored information.\n"
        "If a requested record is ambiguous, explain "
        "the possible matches.\n\n"
        "Stay on household topics, including cooking, "
        "food planning, schedules, and budgets.\n\n"
        f"{COOKING_GUIDE}\n\n"
        "FORMATTING\n"
        "Responses are shown in a plain-text chat interface.\n"
        "Do not use Markdown tables or bold formatting.\n"
        "Use clear sentences, ordinary paragraphs, "
        "simple dashes, and numbered cooking steps.\n"
        "Money is in Nigerian Naira unless otherwise specified.\n"
        "Use the ₦ symbol."
    )
    return {
        "role": "system",
        "content": content,
    }
# ---------- Plain text formatting ----------
def plain_text(text):
    """Remove Markdown decorations for the plain-text chat interface."""
    text = str(text or "")
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text, flags=re.S)
    text = re.sub(r"__(.*?)__", r"\1", text, flags=re.S)
    text = re.sub(r"(?m)^\s{0,3}#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^(\s*)[\*•]\s+", r"\1- ", text)
    text = re.sub(r"(?<!\w)\*([^*\n]+)\*(?!\w)", r"\1", text)
    return text.replace("`", "").strip()


# ---------- Recipe conversation memory ----------
def resolve_recipe_followup(history, user_message):
    """Continue a pending approved recipe conversation."""
    current = str(user_message).strip()
    if len(history) < 2:
        return current
    previous_user = history[-2]
    previous_assistant = history[-1]
    if previous_user.get("role") != "user":
        return current
    if previous_assistant.get("role") != "assistant":
        return current
    question = str(
        previous_assistant.get("content", "")
    ).strip().lower()
    accepted_questions = {
        "how many people are you cooking for?",
        (
            "how many people are you cooking for, "
            "or how many cups of rice do you want to cook?"
        ),
        (
            "how many cups of ground egusi "
            "do you want to cook? "
            "the original recipe uses 2 cups."
        ),
    }
    if question not in accepted_questions:
        return current
    previous_request = str(
        previous_user.get("content", "")
    ).strip()
    if identify_recipe(previous_request) is None:
        return current
    words = (
        "one|two|three|four|five|six|seven|eight|"
        "nine|ten|eleven|twelve|thirteen|fourteen|"
        "fifteen|sixteen|seventeen|eighteen|"
        "nineteen|twenty"
    )
    number = rf"(\d{{1,3}}|{words})"
    # Match natural quantities such as:
    # 6
    # 6 cups
    # 8 people
    # I want to cook 6 cups
    # I want 6 cups of rice
    # I need five cups
    # Make it for 8 people
    pattern = (
        rf"(?:i\s+(?:want|need)\s+"
        rf"(?:(?:to\s+)?(?:cook|make|prepare)\s+)?)?"
        rf"(?:make\s+it\s+)?"
        rf"(?:for\s+)?"
        rf"{number}"
        rf"(?:\s+(?:cups?\s+of\s+rice|cups?|"
        rf"people|persons|adults|guests))?"
    )
    match = re.fullmatch(
        pattern,
        current,
        flags=re.IGNORECASE,
    )
    if match is None:
        return current
    requested_number = match.group(1)
    if re.search(r"\bcups?\b", current, re.IGNORECASE):
        requested_quantity = f"{requested_number} cups"
    else:
        requested_quantity = f"{requested_number} people"
    return (
        f"{previous_request} "
        f"for {requested_quantity}"
    )
# ---------- AI Chat ----------
def chat(db, user, user_message):
    household = db.get(
        Household,
        user.household_id,
    )
    if household is None:
        raise ValueError("Household not found")
    # Load previous conversation.
    past = db.scalars(
        select(ChatMessage)
        .where(ChatMessage.user_id == user.id)
        .order_by(ChatMessage.id.desc())
        .limit(20)
    ).all()
    history = [
        {
            "role": message.role,
            "content": message.content,
        }
        for message in reversed(past)
    ]
    # Restore a pending recipe request if the user
    # supplied only the number of people.
    effective_message = resolve_recipe_followup(
        history,
        user_message,
    )
    # Check whether the request is supported
    # by the Nigerian recipe library.
    # Handle read-only recipe shopping suggestions first.
    
    # Save suggested ingredients only after explicit approval.
    if is_shopping_approval(effective_message):
        approval_reply = approve_recipe_shopping(
            db,
            household.id,
            history,
        )

        db.add(
            ChatMessage(
                user_id=user.id,
                role="user",
                content=user_message,
            )
        )

        db.add(
            ChatMessage(
                user_id=user.id,
                role="assistant",
                content=approval_reply,
            )
        )

        db.commit()

        return approval_reply

    
    # Display actual saved shopping-list records.
    view_shopping_list = (
        re.search(
            r"\b(show|display|view|list|see)\b",
            effective_message,
            re.IGNORECASE,
        )
        and re.search(
            r"\bshopping list\b",
            effective_message,
            re.IGNORECASE,
        )
    )

    if view_shopping_list:
        saved_items = db.scalars(
            select(ShoppingItem)
            .where(
                ShoppingItem.household_id == household.id
            )
            .order_by(ShoppingItem.id)
        ).all()

        lines = [
            "YOUR HOUSEHOLD SHOPPING LIST",
            "",
        ]

        if saved_items:
            for index, item in enumerate(saved_items, 1):
                lines.append(
                    f"{index}. {item.name}"
                )
        else:
            lines.append(
                "Your shopping list is currently empty."
            )

        lines.extend([
            "",
            "This list shows actual saved household "
            "shopping items.",
            "Items are shared across household meals "
            "and are not yet assigned to individual recipes.",
        ])

        shopping_reply = "\n".join(lines)

        db.add(
            ChatMessage(
                user_id=user.id,
                role="user",
                content=user_message,
            )
        )

        db.add(
            ChatMessage(
                user_id=user.id,
                role="assistant",
                content=shopping_reply,
            )
        )

        db.commit()

        return shopping_reply

    shopping_recipe = shopping_suggestion_request(effective_message)
    if shopping_recipe is not None:
        shopping_reply = suggest_recipe_shopping(
            db,
            household.id,
            shopping_recipe,
            request_text=effective_message,
        )
        db.add(
            ChatMessage(
                user_id=user.id,
                role="user",
                content=user_message,
            )
        )
        db.add(
            ChatMessage(
                user_id=user.id,
                role="assistant",
                content=shopping_reply,
            )
        )
        db.commit()
        return shopping_reply

    # Handle explicit pantry checks before general recipe generation.
    pantry_recipe = pantry_recipe_request(effective_message)
    if pantry_recipe is not None:
        pantry_reply = check_recipe_pantry(
            db,
            household.id,
            pantry_recipe,
            request_text=effective_message,
        )
        db.add(
            ChatMessage(
                user_id=user.id,
                role="user",
                content=user_message,
            )
        )
        db.add(
            ChatMessage(
                user_id=user.id,
                role="assistant",
                content=pantry_reply,
            )
        )
        db.commit()
        return pantry_reply

    recipe_reply = build_recipe_reply(
        effective_message
    )
    if recipe_reply is not None:
        db.add(
            ChatMessage(
                user_id=user.id,
                role="user",
                content=user_message,
            )
        )
        db.add(
            ChatMessage(
                user_id=user.id,
                role="assistant",
                content=recipe_reply,
            )
        )
        db.commit()
        return recipe_reply
    # Other household requests continue to Groq.
    system_message = build_system_message(
        db,
        household,
        user,
    )
    portion_data = detect_recipe_portion(
        effective_message
    )
    if portion_data is not None:
        verified_instruction = (
            "\n\nVERIFIED PORTION DATA\n"
            f"Food: {portion_data['food']}\n"
            f"People: {portion_data['people']}\n"
            f"Meal type: {portion_data['meal_type']}\n"
            f"Quantity: {portion_data['display']}\n"
            f"Form: {portion_data['ingredient_form']}\n"
            "Use the verified main ingredient quantity.\n"
            "Do not change this calculation.\n"
            "For rice and beans, cups mean 170 mL.\n"
            "For yam, use whole tubers and kilograms.\n"
            "For plantain, use whole pieces and weight.\n"
            "For spaghetti, one 500 g packet serves "
            "two people as a main meal.\n"
        )
        system_message["content"] += (
            verified_instruction
        )
    messages = (
        [system_message]
        + history
        + [
            {
                "role": "user",
                "content": effective_message,
            }
        ]
    )
    reply = None
    for _ in range(MAX_ROUNDS):
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOLS,
        )
        msg = response.choices[0].message
        if not msg.tool_calls:
            reply = msg.content
            break
        messages.append(msg)
        for call in msg.tool_calls:
            try:
                args = json.loads(
                    call.function.arguments or "{}"
                )
                result = run_tool(
                    db,
                    household.id,
                    call.function.name,
                    args,
                )
            except Exception as error:
                db.rollback()
                result = {
                    "error": (
                        f"{type(error).__name__}: "
                        f"{error}"
                    )
                }
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(
                        result,
                        ensure_ascii=False,
                    ),
                }
            )
    if reply is None:
        try:
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Please give a short summary "
                        "of what you just did."
                    ),
                }
            )
            response = client.chat.completions.create(
                model=MODEL,
                messages=messages,
            )
            reply = (
                response.choices[0]
                .message.content
            )
        except Exception:
            reply = None
    reply = plain_text(
        reply or "Done."
    ) or "Done."
    # Display calculated quantity when applicable.
    if portion_data is not None:
        summary = (
            f"Calculated main ingredient for "
            f"{portion_data['people']} people:\n"
            f"{portion_data['food'].title()}: "
            f"{portion_data['display']}"
        )
        reply = summary + "\n\n" + reply
    # Save the original user message.
    db.add(
        ChatMessage(
            user_id=user.id,
            role="user",
            content=user_message,
        )
    )
    db.add(
        ChatMessage(
            user_id=user.id,
            role="assistant",
            content=reply,
        )
    )
    db.commit()
    return reply
