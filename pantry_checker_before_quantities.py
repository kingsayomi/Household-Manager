
"""Household pantry ingredient checker.

Compares required recipe ingredients with pantry records.

Does not modify recipes, pantry data, or shopping lists.
"""

import re
import unicodedata


# Only explicit, equivalent ingredient names are grouped.
# Different ingredients must never be treated as substitutes.
INGREDIENT_ALIASES = {
    "rice": {
        "rice",
        "long grain rice",
        "long grain parboiled rice",
        "long grain parboiled white rice",
        "parboiled rice",
        "white rice",
    },
    "tomatoes": {
        "tomato",
        "tomatoes",
        "fresh tomatoes",
        "ripe tomatoes",
    },
    "tomato paste": {
        "tomato paste",
        "tomato puree concentrate",
    },
    "tatashe": {
        "tatashe",
        "red bell pepper",
        "red bell peppers",
    },
    "ata rodo": {
        "ata rodo",
        "scotch bonnet",
        "scotch bonnet pepper",
        "scotch bonnet peppers",
    },
    "onions": {
        "onion",
        "onions",
    },
    "vegetable oil": {
        "vegetable oil",
        "cooking vegetable oil",
    },
    "palm oil": {
        "palm oil",
        "red palm oil",
    },
    "curry powder": {
        "curry",
        "curry powder",
    },
    "thyme": {
        "thyme",
        "dried thyme",
    },
    "seasoning cubes": {
        "seasoning cubes",
        "seasoning cube",
        "maggi cubes",
        "knorr cubes",
    },
    "green peas": {
        "green peas",
        "peas",
    },
    "sweet corn": {
        "sweet corn",
        "sweetcorn",
        "corn kernels",
    },
    "green beans": {
        "green beans",
        "green bean",
    },
    "ground egusi": {
        "egusi",
        "ground egusi",
        "ground egusi seeds",
        "ground melon seeds",
    },
    "ground crayfish": {
        "ground crayfish",
        "crayfish",
    },
    "locust beans": {
        "locust beans",
        "iru",
    },
    "ugu": {
        "ugu",
        "pumpkin leaves",
        "ugu leaves",
    },
}


def clean_name(value):
    """Normalise spelling and spacing for comparisons."""

    value = unicodedata.normalize(
        "NFKC",
        str(value or ""),
    )

    value = value.casefold()

    value = re.sub(
        r"[^a-z0-9]+",
        " ",
        value,
    )

    return " ".join(value.split())


def canonical_name(value):
    """Match only known equivalent ingredient names."""

    cleaned = clean_name(value)

    for canonical, names in INGREDIENT_ALIASES.items():
        if cleaned == clean_name(canonical):
            return canonical

        if any(
            cleaned == clean_name(alias)
            for alias in names
        ):
            return canonical

    return cleaned


def read_pantry_item(item):
    """Accept a dictionary or a database PantryItem object."""

    if isinstance(item, dict):
        return {
            "name": str(item.get("name", "")).strip(),
            "quantity": str(
                item.get("quantity") or ""
            ).strip(),
        }

    return {
        "name": str(
            getattr(item, "name", "")
        ).strip(),
        "quantity": str(
            getattr(item, "quantity", "") or ""
        ).strip(),
    }


def compare_pantry(recipe_ingredients, pantry_items):
    """Compare ingredient names against pantry records.

    Parameters:
        recipe_ingredients:
            List of ingredient names required by a recipe.

        pantry_items:
            List of dictionaries or PantryItem objects.

    Returns:
        available:
            Ingredients listed in the pantry.

        missing:
            Ingredients not listed in the pantry.

    Important:
        Listed does not mean sufficient quantity.
        Missing means not recorded, not necessarily absent.
    """

    pantry = []

    for raw_item in pantry_items:
        item = read_pantry_item(raw_item)

        if item["name"]:
            item["canonical"] = canonical_name(
                item["name"]
            )
            pantry.append(item)

    available = []
    missing = []
    seen = set()

    for ingredient in recipe_ingredients:
        name = str(ingredient).strip()

        if not name:
            continue

        canonical = canonical_name(name)

        if canonical in seen:
            continue

        seen.add(canonical)

        matches = [
            item for item in pantry
            if item["canonical"] == canonical
        ]

        if matches:
            available.append({
                "ingredient": name,
                "pantry_matches": [
                    {
                        "name": item["name"],
                        "quantity": item["quantity"],
                    }
                    for item in matches
                ],
                "status": "listed_quantity_unverified",
            })
        else:
            missing.append({
                "ingredient": name,
                "status": "not_listed_in_pantry",
            })

    return {
        "available": available,
        "missing": missing,
        "available_count": len(available),
        "missing_count": len(missing),
    }


def format_pantry_report(result):
    """Produce a simple, user-friendly report."""

    lines = [
        "PANTRY INGREDIENT CHECK",
        "",
        "INGREDIENTS LISTED IN YOUR PANTRY",
    ]

    if result["available"]:
        for item in result["available"]:
            matches = ", ".join(
                (
                    match["name"]
                    + (
                        f" ({match['quantity']})"
                        if match["quantity"]
                        else ""
                    )
                )
                for match in item["pantry_matches"]
            )

            lines.append(
                f"- {item['ingredient']}: {matches}"
            )
    else:
        lines.append("- None recorded")

    lines.extend([
        "",
        "INGREDIENTS NOT LISTED IN YOUR PANTRY",
    ])

    if result["missing"]:
        for item in result["missing"]:
            lines.append(
                f"- {item['ingredient']}"
            )
    else:
        lines.append("- All checked ingredients are listed")

    lines.extend([
        "",
        "Note: Pantry quantities have not been verified. "
        "Check that you have enough before cooking. "
        "Unlisted ingredients may still be available "
        "at home.",
    ])

    return "\n".join(lines)
