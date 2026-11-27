
"""Read household pantry records and check approved recipes.

Read-only: never changes recipes, pantry records,
or shopping lists.
"""

import re

from sqlalchemy import select

from db import PantryItem
from pantry_checker import compare_pantry
from recipe_engine import RECIPES


# Ingredient names follow the five approved recipes.
# Each group allows only the choices stated in the recipe.
# Optional ingredients are checked separately.

RECIPE_INGREDIENTS = {
    "ewa riro": [
        ("Dry beans", ["beans", "brown beans", "honey beans"], False),
        ("Palm oil", ["palm oil"], False),
        ("Onions", ["onions"], False),
        ("Fresh pepper", ["ata rodo", "habanero peppers"], False),
        ("Smoked fish or crayfish", ["smoked fish", "ground crayfish"], True),
        ("Salt or Maggi seasoning", ["salt", "seasoning cubes"], False),
    ],

    "jollof rice": [
        ("Long-grain parboiled rice", ["rice"], False),
        ("Ripe tomatoes", ["tomatoes"], False),
        ("Tatashe", ["tatashe"], False),
        ("Ata rodo", ["ata rodo"], False),
        ("Onions", ["onions"], False),
        ("Tomato paste", ["tomato paste"], False),
        ("Vegetable or palm oil", ["vegetable oil", "palm oil"], False),
        ("Chicken or beef stock", ["chicken stock", "beef stock"], False),
        ("Curry powder", ["curry powder"], False),
        ("Dried thyme", ["thyme"], False),
        ("Bay leaves", ["bay leaves"], False),
        ("Seasoning cubes", ["seasoning cubes"], False),
        ("Salt", ["salt"], False),
        ("Butter", ["butter"], True),
        ("Green beans", ["green beans"], False),
        ("Sweet corn", ["sweet corn"], False),
        ("Carrots", ["carrots"], False),
        ("Green peas", ["green peas"], False),
    ],

    "white rice": [
        ("Long-grain parboiled white rice", ["rice"], False),
        ("Salt", ["salt"], False),
        ("Vegetable oil", ["vegetable oil"], False),
        ("Small onion", ["onions"], True),
    ],

    "nigerian fried rice": [
        ("Long-grain parboiled rice", ["rice"], False),
        ("Chicken or beef stock", ["chicken stock", "beef stock"], False),
        ("Curry powder", ["curry powder"], False),
        ("Thyme", ["thyme"], False),
        ("Seasoning cubes", ["seasoning cubes"], False),
        ("Salt", ["salt"], False),
        ("Vegetable oil", ["vegetable oil"], False),
        ("Carrots", ["carrots"], False),
        ("Green beans", ["green beans"], False),
        ("Cabbage", ["cabbage"], True),
        ("Green bell peppers", ["green bell peppers"], False),
        ("Green peas", ["green peas"], False),
        ("Sweet corn", ["sweet corn"], False),
        ("Onions", ["onions"], False),
        ("Spring onions", ["spring onions", "scallions"], False),
        ("Chicken or turkey", ["chicken", "turkey"], False),
        ("Cow liver", ["cow liver", "liver"], False),
    ],

    "egusi soup": [
        ("Ground egusi", ["ground egusi"], False),
        ("Assorted meat", ["assorted meat"], False),
        ("Dry fish", ["dry fish"], False),
        ("Palm oil", ["palm oil"], False),
        ("Beef or chicken stock", ["beef stock", "chicken stock"], False),
        ("Tatashe", ["tatashe"], False),
        ("Ata rodo", ["ata rodo"], False),
        ("Onions", ["onions"], False),
        ("Ground crayfish", ["ground crayfish"], False),
        ("Locust beans (iru)", ["locust beans"], False),
        ("Seasoning cubes", ["seasoning cubes"], False),
        ("Salt", ["salt"], False),
        ("Spinach or ugu", ["spinach", "ugu"], False),
    ],
}


def pantry_recipe_request(message):
    """Return a recipe name for an explicit pantry-check request."""

    text = " ".join(str(message).lower().split())

    if re.search(
        r"\b(add|remove|delete|purchase)\b",
        text,
    ):
        return None

    checking = re.search(
        r"\bpantry\b|"
        r"\bdo i have\b|"
        r"\bwhat(?: am i)? missing\b|"
        r"\bcheck (?:my |the )?ingredients\b|"
        r"\bingredients (?:available|missing)\b",
        text,
    )

    if not checking:
        return None

    matches = []

    for name, recipe in RECIPES.items():
        for alias in recipe["aliases"]:
            if re.search(
                r"\b" + re.escape(alias.lower()) + r"\b",
                text,
            ):
                matches.append((len(alias), name))

    if not matches:
        return None

    matches.sort(reverse=True)
    return matches[0][1]


def check_recipe_pantry(db, household_id, recipe_name):
    """Check a recipe against actual household pantry records."""

    if recipe_name not in RECIPE_INGREDIENTS:
        return "This recipe is not yet supported for pantry checking."

    pantry_items = db.scalars(
        select(PantryItem)
        .where(PantryItem.household_id == household_id)
        .order_by(PantryItem.id)
    ).all()

    available = []
    missing = []
    optional_missing = []

    for label, choices, optional in RECIPE_INGREDIENTS[recipe_name]:

        found = []

        for choice in choices:
            result = compare_pantry(
                [choice],
                pantry_items,
            )

            if result["available"]:
                for match in result["available"][0]["pantry_matches"]:
                    if match not in found:
                        found.append(match)

        if found:
            available.append((label, found))

        elif optional:
            optional_missing.append(label)

        else:
            missing.append(label)

    lines = [
        f"PANTRY CHECK: {recipe_name.title()}",
        "",
        "INGREDIENTS LISTED IN YOUR PANTRY",
    ]

    if available:
        for label, matches in available:
            details = ", ".join(
                (
                    item["name"]
                    + (
                        f" ({item['quantity']})"
                        if item["quantity"]
                        else ""
                    )
                )
                for item in matches
            )

            lines.append(f"- {label}: {details}")
    else:
        lines.append("- None of the checked ingredients are recorded")

    lines.extend([
        "",
        "INGREDIENTS NOT LISTED IN YOUR PANTRY",
    ])

    if missing:
        for label in missing:
            lines.append(f"- {label}")
    else:
        lines.append("- All required ingredient names are listed")

    if optional_missing:
        lines.extend([
            "",
            "OPTIONAL INGREDIENTS NOT LISTED",
        ])

        for label in optional_missing:
            lines.append(f"- {label}")

    lines.extend([
        "",
        "IMPORTANT",
        "This checks ingredient names, not sufficient quantities.",
        "An ingredient not listed may still be available at home.",
        "Some equivalent names may require a matching pantry name.",
        "No recipe, pantry record or shopping list was changed.",
    ])

    return "\n".join(lines)
