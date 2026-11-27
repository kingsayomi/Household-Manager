
"""Pantry-aware and shopping-list-aware recipe suggestions.

Read-only: never modifies pantry or shopping records.
"""

import re

from sqlalchemy import select

from db import PantryItem, ShoppingItem
from recipe_engine import RECIPES
from pantry_checker import (
    canonical_name,
    read_pantry_item,
    verify_quantity,
    parse_quantity,
    normalize_quantity,
)
from pantry_service import (
    RECIPE_REQUIREMENTS,
    request_factor,
)


def shopping_suggestion_request(message):
    """Recognise requests for recipe shopping suggestions."""

    text = " ".join(str(message).lower().split())

    # Viewing existing records is not a suggestion request.
    if (
        re.search(r"\b(show|display|view|list|see)\b", text)
        and "shopping list" in text
    ):
        return None

    # Don't intercept modifications or approvals.
    if re.search(
        r"\b(add|remove|delete|clear|purchase)\b",
        text,
    ):
        return None

    patterns = [
        r"\bsuggestions?\s+for\b",
        r"\bshopping suggestions?\b",
        r"\bshopping list for\b",
        r"\bwhat (?:should|do) i buy\b",
        r"\bwhat (?:should|do) i need to buy\b",
        r"\bwhat ingredients (?:should|do) i buy\b",
        r"\bwhat (?:should|do) i shop for\b",
    ]

    if not any(re.search(p, text) for p in patterns):
        return None

    matches = []

    for name, recipe in RECIPES.items():
        for alias in recipe["aliases"]:
            if re.search(
                r"\b" + re.escape(alias.lower()) + r"\b",
                text,
            ):
                matches.append((len(alias), name))

    return max(matches)[1] if matches else None


def format_amount(amount):
    return f"{amount:.2f}".rstrip("0").rstrip(".")



def parse_shopping_record(item):
    """Read shopping records and display cooking oil in mL.

    Converts the displayed quantity without modifying
    the original database record.
    """

    saved_name = str(item.name).strip()

    if " - " in saved_name:
        name, quantity = saved_name.rsplit(" - ", 1)
    else:
        name = saved_name
        quantity = ""

    name = name.strip()
    quantity = quantity.strip()

    display_name = saved_name

    # Show vegetable oil and palm oil in millilitres.
    if canonical_name(name) in {"vegetable oil", "palm oil"}:
        parsed = parse_quantity(quantity)

        if parsed is not None:
            converted = normalize_quantity(
                parsed["amount"],
                parsed["unit"],
            )

            if converted is not None and converted[0] == "volume_ml":
                ml = converted[1]

                formatted = f"{ml:.2f}".rstrip("0").rstrip(".")

                display_name = f"{name} - {formatted} mL"

    return {
        "name": name,
        "quantity": quantity,
        "original": display_name,
    }



def matching_items(items, ingredient):
    target = canonical_name(ingredient)

    return [
        item for item in items
        if canonical_name(item["name"]) == target
    ]


def check_requirement(
    choices,
    required,
    unit,
    pantry,
    shopping,
):
    """Evaluate each allowed ingredient alternative separately.

    Never combine different alternatives to claim
    sufficient quantity.
    """

    results = []
    seen = set()

    for choice in choices:
        key = canonical_name(choice)

        if key in seen:
            continue

        seen.add(key)

        pantry_matches = matching_items(pantry, choice)
        shopping_matches = matching_items(shopping, choice)

        if not pantry_matches and not shopping_matches:
            continue

        pantry_check = (
            verify_quantity(
                required, unit, pantry_matches,
                ingredient=choice,
            )
            if pantry_matches
            else None
        )

        combined_check = verify_quantity(
            required,
            unit,
            pantry_matches + shopping_matches,
            ingredient=choice,
        )

        results.append({
            "choice": choice,
            "pantry": pantry_matches,
            "shopping": shopping_matches,
            "pantry_status": (
                pantry_check["status"]
                if pantry_check else "not_listed"
            ),
            "status": combined_check["status"],
            "shortage": combined_check["shortage"],
        })

    # Pantry alone satisfies the requirement.
    for result in results:
        if result["pantry_status"] == "enough":
            return "pantry_enough", result, None

    # Pantry + a recorded shopping quantity satisfies it.
    for result in results:
        if (
            result["status"] == "enough"
            and result["shopping"]
        ):
            return "shopping_covered", result, None

    # Any unverified quantity prevents a confident shortage.
    for result in results:
        if result["status"] == "quantity_unknown":
            return "quantity_unknown", result, None

    if results:
        # Consider the smallest confirmed shortage among
        # permitted alternatives, without adding them together.
        valid = [
            result for result in results
            if result["status"] == "not_enough"
            and result["shortage"] is not None
        ]

        if valid:
            best = min(
                valid,
                key=lambda result: result["shortage"],
            )
            return "shortage", best, best["shortage"]

    return "not_listed", None, required


def suggest_recipe_shopping(
    db,
    household_id,
    recipe_name,
    request_text=None,
):
    """Compare recipe requirements with pantry and shopping list."""

    requirements = RECIPE_REQUIREMENTS.get(recipe_name)

    if requirements is None:
        return "Shopping suggestions are unavailable for this recipe."

    pantry_records = db.scalars(
        select(PantryItem)
        .where(PantryItem.household_id == household_id)
        .order_by(PantryItem.id)
    ).all()

    shopping_records = db.scalars(
        select(ShoppingItem)
        .where(ShoppingItem.household_id == household_id)
        .order_by(ShoppingItem.id)
    ).all()

    pantry = [
        read_pantry_item(item)
        for item in pantry_records
    ]

    shopping = [
        parse_shopping_record(item)
        for item in shopping_records
    ]

    factor, basis = request_factor(
        recipe_name,
        request_text,
    )

    to_buy = []
    to_check = []
    in_pantry = []
    on_list = []
    optional = []

    for label, choices, amount, unit, is_optional in requirements:
        required = (
            amount * factor
            if amount is not None
            else None
        )

        status, detail, shortage = check_requirement(
            choices,
            required,
            unit,
            pantry,
            shopping,
        )

        if is_optional:
            # Optional items are never automatically recommended.
            if status not in ("pantry_enough", "shopping_covered"):
                optional.append(label)
            continue

        if status == "pantry_enough":
            in_pantry.append(label)
            continue

        if status == "shopping_covered":
            matches = ", ".join(
                item["original"]
                for item in detail["shopping"]
            )

            on_list.append(
                f"- {label}: {matches}"
            )
            continue

        if status == "quantity_unknown":
            to_check.append(
                f"- {label}: recorded quantity needs verification"
            )
            continue

        if status == "shortage":
            if required is None or shortage is None:
                to_check.append(
                    f"- {label}: quantity needs confirmation"
                )
            else:
                to_buy.append(
                    f"- {label}: buy at least "
                    f"{format_amount(shortage)} {unit} more"
                )
            continue

        # Not found in either the pantry or shopping list.
        if required is None:
            to_check.append(
                f"- {label}: quantity unspecified; not recorded"
            )
        else:
            to_buy.append(
                f"- {label}: "
                f"{format_amount(required)} {unit} required "
                "(not recorded in pantry)"
            )

    lines = [
        f"SHOPPING SUGGESTIONS: {recipe_name.title()}",
        f"Recipe quantity: {basis}",
        "",
        "SUGGESTED ITEMS TO BUY",
    ]

    lines.extend(
        to_buy or ["- No confirmed additional purchases"]
    )

    lines.extend([
        "",
        "CHECK QUANTITY BEFORE BUYING",
    ])

    lines.extend(to_check or ["- None"])

    lines.extend([
        "",
        "INGREDIENTS WITH ENOUGH RECORDED",
    ])

    lines.extend(
        [f"- {name}" for name in in_pantry]
        or ["- None"]
    )

    lines.extend([
        "",
        "ALREADY ON SHOPPING LIST",
    ])

    lines.extend(on_list or ["- None"])

    lines.extend([
        "",
        "OPTIONAL INGREDIENTS",
    ])

    lines.extend(
        [f"- {name} (not automatically suggested)" for name in optional]
        or ["- None requiring review"]
    )

    lines.extend([
        "",
        "IMPORTANT",
        "Pantry stock and planned purchases are checked separately.",
        "An unquantified shopping-list entry needs confirmation.",
        "Different ingredient alternatives are not combined.",
        "Dry rice weight conversion is approximate.",
        "No shopping-list or pantry records were changed.",
    ])

    return "\n".join(lines)
