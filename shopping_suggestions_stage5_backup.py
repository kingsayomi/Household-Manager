
"""Read-only shopping suggestions for approved recipes.

Uses pantry quantity verification.
Never changes shopping lists or pantry records.
"""

import re
from sqlalchemy import select

from db import PantryItem
from recipe_engine import RECIPES
from pantry_checker import read_pantry_item
from pantry_service import (
    RECIPE_REQUIREMENTS,
    request_factor,
    _matches,
    _verify_alternatives,
)



def shopping_suggestion_request(message):
    """Recognise recipe-specific shopping suggestion requests."""

    text = " ".join(str(message).lower().split())

    # Viewing an existing shopping list is not
    # a request to generate new suggestions.
    if re.search(
        r"\b(show|display|view|list|see)\b",
        text,
    ) and re.search(
        r"\bshopping list\b",
        text,
    ):
        return None

    text = " ".join(str(message).lower().split())

    # Explicit shopping-list modifications must not
    # be mistaken for read-only suggestions.
    if re.search(
        r"\b(add|remove|delete|clear|purchase)\b",
        text,
    ):
        return None

    suggestion_patterns = [
        r"\bsuggestions?\s+for\b",
        r"\bshopping suggestions?\b",
        r"\bshopping list for\b",
        r"\bwhat (?:should|do) i buy\b",
        r"\bwhat (?:should|do) i need to buy\b",
        r"\bwhat ingredients (?:should|do) i buy\b",
        r"\bwhat ingredients do i need to purchase\b",
        r"\bwhat (?:should|do) i shop for\b",
    ]

    if not any(
        re.search(pattern, text)
        for pattern in suggestion_patterns
    ):
        return None

    matches = []

    for name, recipe in RECIPES.items():
        for alias in recipe["aliases"]:
            if re.search(
                r"\b" + re.escape(alias.lower()) + r"\b",
                text,
            ):
                matches.append(
                    (len(alias), name)
                )

    if not matches:
        return None

    matches.sort(reverse=True)

    return matches[0][1]



def format_amount(amount):
    return f"{amount:.2f}".rstrip("0").rstrip(".")


def suggest_recipe_shopping(
    db,
    household_id,
    recipe_name,
    request_text=None,
):
    """Suggest purchases from actual pantry data.

    No insert, update, delete or commit operations.
    """

    requirements = RECIPE_REQUIREMENTS.get(recipe_name)

    if requirements is None:
        return "Shopping suggestions are unavailable for this recipe."

    records = db.scalars(
        select(PantryItem)
        .where(PantryItem.household_id == household_id)
        .order_by(PantryItem.id)
    ).all()

    pantry = [
        read_pantry_item(item)
        for item in records
    ]

    factor, basis = request_factor(
        recipe_name,
        request_text,
    )

    to_buy = []
    to_check = []
    available = []

    for label, choices, amount, unit, optional in requirements:
        required = (
            amount * factor
            if amount is not None
            else None
        )

        matching = _matches(pantry, choices)

        if not matching:
            if optional:
                continue

            if required is None:
                to_check.append(
                    f"- {label}: not recorded; quantity unspecified"
                )
            else:
                to_buy.append(
                    f"- {label}: "
                    f"{format_amount(required)} {unit} required "
                    "(not recorded in pantry)"
                )

            continue

        status, shortage = _verify_alternatives(
            choices,
            matching,
            required,
            unit,
        )

        if status == "enough":
            available.append(label)

        elif status == "not_enough":
            to_buy.append(
                f"- {label}: buy at least "
                f"{format_amount(shortage)} {unit} more"
            )

        else:
            to_check.append(
                f"- {label}: verify available quantity "
                "before buying"
            )

    lines = [
        f"SHOPPING SUGGESTIONS: {recipe_name.title()}",
        f"Recipe quantity: {basis}",
        "",
        "SUGGESTED ITEMS TO BUY",
    ]

    lines.extend(
        to_buy or ["- No confirmed shortages or unlisted required items"]
    )

    lines.extend([
        "",
        "CHECK QUANTITY BEFORE BUYING",
    ])

    lines.extend(
        to_check or ["- None"]
    )

    lines.extend([
        "",
        "INGREDIENTS WITH ENOUGH RECORDED",
    ])

    lines.extend(
        [f"- {name}" for name in available]
        or ["- None verified"]
    )

    lines.extend([
        "",
        "IMPORTANT",
        "These suggestions use recorded pantry quantities.",
        "Not listed does not necessarily mean unavailable.",
        "Recipe alternatives are not combined automatically.",
        "For ingredient ranges, minimum amounts are checked.",
        "No items have been added to your shopping list.",
    ])

    return "\n".join(lines)
