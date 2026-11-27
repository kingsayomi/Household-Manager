
"""Read-only quantity checks against household pantry records."""

import re

from sqlalchemy import select
from db import PantryItem

from pantry_checker import (
    canonical_name,
    read_pantry_item,
    verify_quantity,
)

from recipe_engine import (
    RECIPES,
    extract_people,
    extract_rice_quantity,
)


# (Ingredient label, allowed pantry names,
#  original amount, unit, optional)
#
# Alternatives are checked independently.
# None means the recipe says "to taste" or
# has no reliably numeric requirement.

RECIPE_REQUIREMENTS = {
    "ewa riro": [
        ("Dry beans", ["beans", "brown beans", "honey beans"],
         8, "cup", False),
        ("Palm oil", ["palm oil"], 2, "cup", False),
        ("Onions", ["onions"], 2, "piece", False),
        ("Fresh pepper", ["ata rodo", "habanero"],
         None, None, False),
        ("Smoked fish or crayfish",
         ["smoked fish", "ground crayfish"],
         None, None, True),
        ("Salt or Maggi seasoning",
         ["salt", "seasoning cubes"],
         None, None, False),
    ],

    "jollof rice": [
        ("Long-grain parboiled rice", ["rice"],
         3, "cup", False),
        ("Ripe tomatoes", ["tomatoes"],
         5, "piece", False),
        ("Tatashe", ["tatashe"],
         3, "piece", False),
        ("Ata rodo", ["ata rodo"],
         2, "piece", False),
        ("Onions", ["onions"],
         2, "piece", False),
        ("Tomato paste", ["tomato paste"],
         4, "tablespoon", False),
        ("Vegetable or palm oil",
        ["vegetable oil", "palm oil"],
        120, "ml", False),
        ("Chicken or beef stock",
         ["chicken stock", "beef stock"],
         2, "cup", False),
        ("Curry powder", ["curry powder"],
         2, "teaspoon", False),
        ("Dried thyme", ["thyme"],
         1, "teaspoon", False),
        ("Bay leaves", ["bay leaves"],
         3, "piece", False),
        ("Seasoning cubes", ["seasoning cubes"],
         2, "piece", False),
        ("Salt (adjust to taste)", ["salt"],
         1, "teaspoon", False),
        ("Butter", ["butter"],
         1, "tablespoon", True),
        ("Green beans", ["green beans"],
         1, "cup", False),
        ("Sweet corn", ["sweet corn"],
         1, "cup", False),
        ("Carrots", ["carrots"],
         2, "piece", False),
        ("Green peas", ["green peas"],
         8, "tablespoon", False),
    ],

    "white rice": [
        ("Long-grain parboiled white rice", ["rice"],
         3, "cup", False),
        ("Salt", ["salt"],
         2, "teaspoon", False),
        ("Vegetable oil", ["vegetable oil"],
         30, "ml", False),
        ("Small onion", ["onions"],
         1, "piece", True),
    ],

    "nigerian fried rice": [
        ("Long-grain parboiled rice", ["rice"],
         4, "cup", False),
        ("Chicken or beef stock (minimum)",
         ["chicken stock", "beef stock"],
         2, "cup", False),
        ("Curry powder", ["curry powder"],
         2, "tablespoon", False),
        ("Thyme", ["thyme"],
         1, "teaspoon", False),
        ("Seasoning cubes (minimum)",
         ["seasoning cubes"], 2, "piece", False),
        ("Salt", ["salt"], None, None, False),
        ("Vegetable oil", ["vegetable oil"],
         200, "ml", False),
        ("Carrots", ["carrots"],
         2, "cup", False),
        ("Green beans", ["green beans"],
         2, "cup", False),
        ("Cabbage", ["cabbage"],
         5, "cup", True),
        ("Green bell peppers", ["green bell peppers"],
         1, "cup", False),
        ("Green peas", ["green peas"],
         0.5, "cup", False),
        ("Sweet corn (minimum)", ["sweet corn"],
         0.5, "cup", False),
        ("Onions", ["onions"],
         1, "cup", False),
        ("Spring onions", ["spring onions"],
         1, "handful", False),
        ("Chicken or turkey (minimum)",
         ["chicken", "turkey"],
         1.5, "kg", False),
        ("Cow liver", ["cow liver"],
         300, "g", False),
    ],

    "egusi soup": [
        ("Ground egusi", ["ground egusi"],
         2, "cup", False),
        ("Assorted meat", ["assorted meat"],
         3, "cup", False),
        ("Medium dry fish", ["dry fish"],
         1, "piece", False),
        ("Palm oil", ["palm oil"],
         120, "ml", False),
        ("Beef or chicken stock",
         ["beef stock", "chicken stock"],
         4, "cup", False),
        ("Tatashe", ["tatashe"],
         2, "piece", False),
        ("Ata rodo", ["ata rodo"],
         2, "piece", False),
        ("Onions", ["onions"],
         2, "piece", False),
        ("Ground crayfish", ["ground crayfish"],
         4, "tablespoon", False),
        ("Locust beans (iru)", ["locust beans"],
         2, "tablespoon", False),
        ("Seasoning cubes (to taste)",
         ["seasoning cubes"], None, None, False),
        ("Salt (to taste)", ["salt"],
         None, None, False),
        ("Spinach or ugu", ["spinach", "ugu"],
         4, "cup", False),
    ],
}


# Retain the previous constant for compatibility.
RECIPE_INGREDIENTS = {
    name: [
        (label, choices, optional)
        for label, choices, _, _, optional in entries
    ]
    for name, entries in RECIPE_REQUIREMENTS.items()
}


def pantry_recipe_request(message):
    """Recognise explicit pantry checks."""

    text = " ".join(
        str(message).lower().split()
    )

    if re.search(
        r"\b(add|remove|delete|purchase)\b",
        text,
    ):
        return None

    if not re.search(
        r"\bpantry\b|"
        r"\bdo i have\b|"
        r"\bwhat(?: am i)? missing\b|"
        r"\bcheck (?:my |the )?ingredients\b|"
        r"\bingredients (?:available|missing)\b",
        text,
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

    return sorted(matches, reverse=True)[0][1]


def request_factor(recipe_name, request_text=None):
    """Calculate recipe scaling without modifying recipes."""

    text = request_text or ""

    if recipe_name == "ewa riro":
        people = extract_people(text)

        if people is not None:
            return people / 8, f"{people} people"

        return (
            1,
            "original recipe for 8 people "
            "(no amount specified)",
        )

    if recipe_name == "egusi soup":
        match = re.search(
            r"\b(\d{1,3})\s+cups?\b",
            text.lower(),
        )

        if match:
            cups = int(match.group(1))

            if 1 <= cups <= 100:
                return (
                    cups / 2,
                    f"{cups} cups of ground egusi",
                )

        return (
            1,
            "original recipe using 2 cups ground egusi "
            "(no amount specified)",
        )

    base = {
        "jollof rice": 3,
        "white rice": 3,
        "nigerian fried rice": 4,
    }[recipe_name]

    requested = extract_rice_quantity(text)

    if requested:
        factor = requested["cups"] / base

        if requested["requested_by"] == "cups":
            basis = f"{requested['cups']} cups of rice"
        else:
            basis = f"{requested['people']} people"

        return factor, basis

    return (
        1,
        f"original {base}-cup recipe "
        "(no amount specified)",
    )


def _fmt(number):
    return (
        f"{number:.2f}"
        .rstrip("0")
        .rstrip(".")
    )


def _matches(pantry_items, choices):
    allowed = {
        canonical_name(choice)
        for choice in choices
    }

    return [
        item for item in pantry_items
        if canonical_name(item["name"]) in allowed
    ]


def _verify_alternatives(choices, items, needed, unit):
    """Do not add different permitted alternatives together."""

    groups = []
    seen = set()

    for choice in choices:
        canonical = canonical_name(choice)

        if canonical in seen:
            continue

        seen.add(canonical)

        group = [
            item for item in items
            if canonical_name(item["name"]) == canonical
        ]

        if group:
            groups.append(group)

        checks = [
        verify_quantity(
            needed,
            unit,
            group,
            ingredient=canonical_name(group[0]["name"]),
        )
        for group in groups
    ]

    if any(
        result["status"] == "enough"
        for result in checks
    ):
        return "enough", 0

    if any(
        result["status"] == "quantity_unknown"
        for result in checks
    ):
        return "quantity_unknown", None

    if checks:
        shortage = min(
            result["shortage"]
            for result in checks
        )

        return "not_enough", shortage

    return "not_listed", None


def check_recipe_pantry(
    db,
    household_id,
    recipe_name,
    request_text=None,
):
    """Compare approved recipe needs with household pantry.

    Read-only. Does not modify stored information.
    """

    if recipe_name not in RECIPE_REQUIREMENTS:
        return (
            "This recipe is not yet supported "
            "for pantry checking."
        )

    records = db.scalars(
        select(PantryItem)
        .where(
            PantryItem.household_id == household_id
        )
        .order_by(PantryItem.id)
    ).all()

    pantry = [
        read_pantry_item(item)
        for item in records
    ]

    pantry = [
        item for item in pantry
        if item["name"]
    ]

    factor, basis = request_factor(
        recipe_name,
        request_text,
    )

    groups = {
        "enough": [],
        "not_enough": [],
        "quantity_unknown": [],
        "not_listed": [],
        "optional": [],
    }

    for (
        label,
        choices,
        base_amount,
        unit,
        optional,
    ) in RECIPE_REQUIREMENTS[recipe_name]:

        needed = (
            base_amount * factor
            if base_amount is not None
            else None
        )

        matching = _matches(
            pantry,
            choices,
        )

        if not matching:
            status = "not_listed"
            gap = None

        else:
            status, gap = _verify_alternatives(
                choices,
                matching,
                needed,
                unit,
            )

        group_name = (
            "optional"
            if optional and status == "not_listed"
            else status
        )

        if needed is None:
            required_text = "to taste / unspecified"
        else:
            required_text = (
                f"{_fmt(needed)} {unit}"
            )

        pantry_text = ", ".join(
            item["name"] + (
                f" ({item['quantity']})"
                if item["quantity"]
                else " (quantity unrecorded)"
            )
            for item in matching
        ) or "not recorded"

        extra = ""

        if (
            status == "not_enough"
            and gap is not None
        ):
            extra = (
                f"; short by {_fmt(gap)} {unit}"
            )

        groups[group_name].append(
            f"- {label}: "
            f"need {required_text}; "
            f"pantry: {pantry_text}{extra}"
        )

    lines = [
        f"PANTRY CHECK: {recipe_name.title()}",
        f"Quantity checked: {basis}",
    ]

    headings = [
        ("enough", "ENOUGH RECORDED"),
        ("not_enough", "NOT ENOUGH RECORDED"),
        (
            "quantity_unknown",
            "QUANTITY UNKNOWN / CANNOT COMPARE",
        ),
        ("not_listed", "NOT LISTED IN PANTRY"),
        (
            "optional",
            "OPTIONAL INGREDIENTS NOT LISTED",
        ),
    ]

    for key, heading in headings:
        lines.extend([
            "",
            heading,
        ])

        lines.extend(
            groups[key] or ["- None"]
        )

    lines.extend([
        "",
        "IMPORTANT",
        "One cup is 170 mL.",
        "Dry rice conversion is approximate: 133 g per cup.",
        "Other dry ingredients require verified conversions.",
        "For ranges in the approved fried rice recipe, "
        "minimum quantities are checked.",
        "'Not listed' does not prove the ingredient "
        "is absent at home.",
        "'Enough' depends on recorded quantities "
        "being correct.",
        "Salt and other 'to taste' ingredients "
        "cannot have sufficiency calculated.",
        "No recipes, pantry records or shopping lists "
        "were changed.",
    ])

    return "\n".join(lines)
