
"""Read-only ingredient matching and quantity verification."""

import re
import unicodedata

CUP_ML = 170

INGREDIENT_ALIASES = {
    "rice": {
        "rice", "long grain rice",
        "long grain parboiled rice",
        "long grain parboiled white rice",
        "parboiled rice", "white rice",
    },
    "dry beans": {
        "beans", "brown beans", "honey beans",
        "dry beans", "dry brown beans",
    },
    "tomatoes": {
        "tomato", "tomatoes", "fresh tomatoes",
        "ripe tomatoes",
    },
    "tomato paste": {
        "tomato paste", "tomato puree concentrate",
    },
    "tatashe": {
        "tatashe", "red bell pepper", "red bell peppers",
    },
    "green bell peppers": {
        "green bell pepper", "green bell peppers",
    },
    "ata rodo": {
        "ata rodo", "scotch bonnet",
        "scotch bonnet pepper", "scotch bonnet peppers",
    },
    "habanero": {
        "habanero", "habanero pepper", "habanero peppers",
    },
    "onions": {"onion", "onions"},
    "vegetable oil": {
        "vegetable oil", "cooking vegetable oil",
    },
    "palm oil": {"palm oil", "red palm oil"},
    "chicken stock": {"chicken stock"},
    "beef stock": {"beef stock"},
    "curry powder": {"curry", "curry powder"},
    "thyme": {"thyme", "dried thyme"},
    "seasoning cubes": {
        "seasoning cube", "seasoning cubes",
        "maggi", "maggi cubes", "knorr", "knorr cubes",
    },
    "salt": {"salt", "table salt"},
    "butter": {"butter"},
    "bay leaves": {"bay leaf", "bay leaves"},
    "green peas": {"green pea", "green peas", "peas"},
    "sweet corn": {
        "sweet corn", "sweetcorn", "corn kernels",
    },
    "green beans": {"green beans", "green bean"},
    "carrots": {"carrot", "carrots"},
    "cabbage": {"cabbage"},
    "spring onions": {
        "spring onion", "spring onions",
        "scallion", "scallions",
    },
    "chicken": {"chicken"},
    "turkey": {"turkey"},
    "cow liver": {"cow liver", "liver"},
    "assorted meat": {"assorted meat", "mixed meat"},
    "dry fish": {"dry fish", "dried fish"},
    "smoked fish": {"smoked fish"},
    "ground egusi": {
        "egusi", "ground egusi",
        "ground egusi seeds", "ground melon seeds",
    },
    "ground crayfish": {"ground crayfish", "crayfish"},
    "locust beans": {"locust beans", "iru"},
    "ugu": {"ugu", "pumpkin leaves", "ugu leaves"},
    "spinach": {"spinach"},
}


def clean_name(value):
    value = unicodedata.normalize(
        "NFKC", str(value or "")
    ).casefold()

    return " ".join(
        re.sub(r"[^a-z0-9]+", " ", value).split()
    )


def canonical_name(value):
    name = clean_name(value)

    for canonical, aliases in INGREDIENT_ALIASES.items():
        if name == clean_name(canonical):
            return canonical

        if any(
            name == clean_name(alias)
            for alias in aliases
        ):
            return canonical

    return name


def read_pantry_item(item):
    if isinstance(item, dict):
        name = item.get("name")
        quantity = item.get("quantity")
    else:
        name = getattr(item, "name", "")
        quantity = getattr(item, "quantity", "")

    return {
        "name": str(name or "").strip(),
        "quantity": str(quantity or "").strip(),
    }


def compare_pantry(recipe_ingredients, pantry_items):
    """Preserve the existing name-only comparison API."""

    pantry = [
        read_pantry_item(item)
        for item in pantry_items
    ]
    pantry = [item for item in pantry if item["name"]]

    available = []
    missing = []
    seen = set()

    for raw in recipe_ingredients:
        name = str(raw).strip()
        canonical = canonical_name(name)

        if not name or canonical in seen:
            continue

        seen.add(canonical)

        matches = [
            item for item in pantry
            if canonical_name(item["name"]) == canonical
        ]

        if matches:
            available.append({
                "ingredient": name,
                "pantry_matches": matches,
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
    """Preserve the original name-only report."""

    lines = [
        "PANTRY INGREDIENT CHECK",
        "",
        "INGREDIENTS LISTED IN YOUR PANTRY",
    ]

    if result["available"]:
        for entry in result["available"]:
            matches = ", ".join(
                item["name"] + (
                    f" ({item['quantity']})"
                    if item["quantity"] else ""
                )
                for item in entry["pantry_matches"]
            )

            lines.append(
                f"- {entry['ingredient']}: {matches}"
            )
    else:
        lines.append("- None recorded")

    lines.extend([
        "",
        "INGREDIENTS NOT LISTED IN YOUR PANTRY",
    ])

    lines.extend(
        [f"- {item['ingredient']}" for item in result["missing"]]
        or ["- All checked ingredients are listed"]
    )

    lines.extend([
        "",
        "Note: Pantry quantities have not been verified. "
        "Check that you have enough before cooking. "
        "Unlisted ingredients may still be available at home.",
    ])

    return "\n".join(lines)


UNIT_MAP = {
    "cup": "cup",
    "cups": "cup",
    "tbsp": "tablespoon",
    "tablespoon": "tablespoon",
    "tablespoons": "tablespoon",
    "tsp": "teaspoon",
    "teaspoon": "teaspoon",
    "teaspoons": "teaspoon",
    "ml": "ml",
    "milliliter": "ml",
    "milliliters": "ml",
    "millilitre": "ml",
    "millilitres": "ml",
    "l": "l",
    "litre": "l",
    "litres": "l",
    "liter": "l",
    "liters": "l",
    "g": "g",
    "gram": "g",
    "grams": "g",
    "kg": "kg",
    "kilogram": "kg",
    "kilograms": "kg",
    "piece": "piece",
    "pieces": "piece",
    "pc": "piece",
    "pcs": "piece",
    "cube": "piece",
    "cubes": "piece",
    "onion": "piece",
    "onions": "piece",
    "handful": "handful",
    "handfuls": "handful",
}


def parse_quantity(value):
    """Read quantities such as 4 cups, 200 ml or 2 kg.

    Unsupported packages, ranges, or missing units
    are not guessed.
    """

    raw = unicodedata.normalize(
        "NFKC", str(value or "")
    ).lower().strip()

    raw = (
        raw.replace("½", "0.5")
        .replace("¼", "0.25")
        .replace("¾", "0.75")
    )

    match = re.fullmatch(
        r"(\d+(?:\.\d+)?)\s*([a-z]+)?",
        raw,
    )

    if not match:
        return None

    amount = float(match.group(1))
    unit = UNIT_MAP.get(match.group(2) or "piece")

    if not unit or amount < 0:
        return None

    return {
        "amount": amount,
        "unit": unit,
    }


def normalize_quantity(amount, unit):
    """Convert compatible units into a common measurement."""

    unit = UNIT_MAP.get(str(unit).lower())

    if unit is None:
        return None

    if unit in {
        "cup", "tablespoon", "teaspoon", "ml", "l"
    }:
        multiplier = {
            "cup": CUP_ML,
            "tablespoon": 15,
            "teaspoon": 5,
            "ml": 1,
            "l": 1000,
        }[unit]

        return ("volume_ml", float(amount) * multiplier)

    if unit in {"g", "kg"}:
        multiplier = 1000 if unit == "kg" else 1
        return ("mass_g", float(amount) * multiplier)

    if unit in {"piece", "handful"}:
        return (unit, float(amount))

    return None


def verify_quantity(
    needed_amount,
    needed_unit,
    pantry_matches,
    ingredient=None,
):
    """Return whether recorded ingredient quantity is sufficient."""

    # Approximate dry-rice conversion only.
    # One household cup is 170 mL.
    RICE_GRAMS_PER_CUP = 133.0

    if canonical_name(ingredient) == "rice":
        needed = normalize_quantity(
            needed_amount, needed_unit
        ) if needed_amount is not None and needed_unit else None

        if needed is None:
            return {
                "status": "quantity_unknown",
                "shortage": None,
            }

        def to_rice_grams(quantity):
            if quantity[0] == "mass_g":
                return quantity[1]

            if quantity[0] == "volume_ml":
                return (
                    quantity[1] / 170.0
                ) * RICE_GRAMS_PER_CUP

            return None

        required_grams = to_rice_grams(needed)

        if required_grams is None:
            return {
                "status": "quantity_unknown",
                "shortage": None,
            }

        total_grams = 0.0
        unknown = False

        for item in pantry_matches:
            parsed = parse_quantity(item["quantity"])

            converted = (
                normalize_quantity(
                    parsed["amount"],
                    parsed["unit"],
                )
                if parsed else None
            )

            grams = (
                to_rice_grams(converted)
                if converted else None
            )

            if grams is None:
                unknown = True
            else:
                total_grams += grams

        if total_grams >= required_grams:
            return {
                "status": "enough",
                "shortage": 0.0,
            }

        if unknown:
            return {
                "status": "quantity_unknown",
                "shortage": None,
            }

        shortage_grams = required_grams - total_grams

        if needed[0] == "mass_g":
            shortage = shortage_grams / (
                1000 if needed_unit == "kg" else 1
            )
        else:
            shortage = (
                shortage_grams / RICE_GRAMS_PER_CUP
            ) * (170.0 / normalize_quantity(
                1, needed_unit
            )[1])

        return {
            "status": "not_enough",
            "shortage": shortage,
        }
    if needed_amount is None or needed_unit is None:
        return {
            "status": "quantity_unknown",
            "shortage": None,
        }

    needed = normalize_quantity(
        needed_amount, needed_unit
    )

    if needed is None:
        return {
            "status": "quantity_unknown",
            "shortage": None,
        }

    total = 0.0
    unknown = False

    for item in pantry_matches:
        parsed = parse_quantity(item["quantity"])

        converted = (
            normalize_quantity(
                parsed["amount"], parsed["unit"]
            )
            if parsed else None
        )

        if (
            converted is None
            or converted[0] != needed[0]
        ):
            unknown = True
        else:
            total += converted[1]

    if total + 1e-8 >= needed[1]:
        return {
            "status": "enough",
            "shortage": 0.0,
        }

    if unknown:
        return {
            "status": "quantity_unknown",
            "shortage": None,
        }

    gap = needed[1] - total
    unit_size = normalize_quantity(
        1, needed_unit
    )[1]

    return {
        "status": "not_enough",
        "shortage": gap / unit_size,
    }
