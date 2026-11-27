
"""Explicit approval for recipe shopping suggestions.

Uses existing ShoppingItem records.
Does not modify recipes or pantry quantities.
"""

import re

from sqlalchemy import select

from db import ShoppingItem
from pantry_checker import canonical_name
from shopping_suggestions import (
    shopping_suggestion_request,
    suggest_recipe_shopping,
)


def is_shopping_approval(message):
    """Recognise a direct request to save previous suggestions."""

    text = " ".join(str(message).lower().split())
    text = text.rstrip(".!")

    return bool(
        re.fullmatch(
            r"(?:please )?add "
            r"(?:all )?(?:the )?"
            r"(?:suggested ingredients|suggested items|"
            r"shopping suggestions|missing ingredients)"
            r" to (?:my|our|the) shopping list",
            text,
        )
    )


def shopping_key(name):
    """Identify an existing item regardless of displayed quantity."""

    name = str(name).strip()
    name = name.split(" - ", 1)[0]

    # Remove explanatory suffixes, not ingredient identities.
    name = re.sub(
        r"\s+\((?:minimum|adjust to taste)\)$",
        "",
        name,
        flags=re.I,
    )

    return canonical_name(name)


def parse_suggested_items(report):
    """Extract only confirmed shopping recommendations."""

    marker = "SUGGESTED ITEMS TO BUY"
    end_marker = "CHECK QUANTITY BEFORE BUYING"

    if marker not in report or end_marker not in report:
        return [], []

    section = report.split(marker, 1)[1]
    section = section.split(end_marker, 1)[0]

    items = []
    needs_choice = []

    for line in section.splitlines():
        line = line.strip()

        if not line.startswith("- "):
            continue

        match = re.fullmatch(
            r"- (.+?): (?:"
            r"buy at least ([\d.]+) (.+?) more"
            r"|"
            r"([\d.]+) (.+?) required "
            r"\(not recorded in pantry\)"
            r")",
            line,
        )

        if not match:
            continue

        label = match.group(1).strip()

        quantity = match.group(2) or match.group(4)
        unit = match.group(3) or match.group(5)

        # Do not select an alternative on the user's behalf.
        if re.search(r"\bor\b", label, re.I):
            needs_choice.append(label)
            continue

        # Do not interpret negative or zero amounts as purchases.
        try:
            if float(quantity) <= 0:
                continue
        except (ValueError, TypeError):
            continue

        items.append({
            "name": label,
            "quantity": f"{quantity} {unit}",
        })

    return items, needs_choice


def approve_recipe_shopping(db, household_id, history):
    """Stage approved shopping entries in the database session.

    The caller commits them with the conversation messages.
    """

    if len(history) < 2:
        return "There are no recent shopping suggestions to approve."

    previous_user = history[-2]
    previous_assistant = history[-1]

    if (
        previous_user.get("role") != "user"
        or previous_assistant.get("role") != "assistant"
    ):
        return "Please request recipe shopping suggestions first."

    original_request = previous_user.get("content", "")

    recipe_name = shopping_suggestion_request(original_request)

    if recipe_name is None:
        return "Please request recipe shopping suggestions first."

    previous_report = previous_assistant.get("content", "")

    if not previous_report.startswith(
        f"SHOPPING SUGGESTIONS: {recipe_name.title()}"
    ):
        return "Please generate shopping suggestions before approving them."

    # Refresh the report using the current household pantry.
    current_report = suggest_recipe_shopping(
        db,
        household_id,
        recipe_name,
        request_text=original_request,
    )

    if current_report != previous_report:
        return (
            "Your pantry information or shopping requirements "
            "have changed. Please generate fresh shopping "
            "suggestions and review them before approving."
        )

    items, needs_choice = parse_suggested_items(current_report)

    existing = db.scalars(
        select(ShoppingItem).where(
            ShoppingItem.household_id == household_id
        )
    ).all()

    existing_keys = {
        shopping_key(item.name)
        for item in existing
    }

    added = []
    skipped = []

    for item in items:
        key = shopping_key(item["name"])

        if key in existing_keys:
            skipped.append(item["name"])
            continue

        display_name = (
            f"{item['name']} - {item['quantity']}"
        )

        db.add(
            ShoppingItem(
                household_id=household_id,
                name=display_name,
            )
        )

        existing_keys.add(key)
        added.append(display_name)

    lines = ["SHOPPING LIST APPROVAL RESULT", ""]

    lines.append("ITEMS ADDED")
    lines.extend(
        [f"- {item}" for item in added]
        or ["- None"]
    )

    lines.extend(["", "ALREADY ON SHOPPING LIST"])
    lines.extend(
        [f"- {item}" for item in skipped]
        or ["- None"]
    )

    lines.extend(["", "NEED YOUR INGREDIENT CHOICE"])
    lines.extend(
        [f"- {item}" for item in needs_choice]
        or ["- None"]
    )

    lines.extend([
        "",
        "Ingredients with unknown quantities were not added.",
        "Optional ingredients were not added automatically.",
        "The approved recipes and pantry quantities are unchanged.",
    ])

    return "\n".join(lines)
