
"""Nigerian Household Recipe Knowledge Engine.

Provides consistent Nigerian recipes with ingredient quantities,
preparation steps, cooking times, and simple instructions.

The household cup has a capacity of 170 mL.
All recipe quantities are practical planning estimates.
"""

import re
import math

from portion_calculator import calculate_portion


CUP_VOLUME_ML = 170

# Approved beans recipe:
# 8 people = 1.08 kg dry beans = approximately 8 cups.
BEANS_GRAMS_PER_PERSON = 135
BEANS_GRAMS_PER_CUP = 135

# For 8 people, use 2 cups of palm oil.
PALM_OIL_CUPS_PER_PERSON = 0.25


RECIPES = {
    "ewa riro": {
        "aliases": [
            "ewa riro",
            "beans porridge",
            "bean porridge",
            "cook beans",
            "prepare beans",
            "boiled beans porridge",
        ],
        "main_food": "beans",
        "base_servings": 8,
        "time": "About 1 hour 40 minutes to 2 hours 15 minutes",
        "ingredients": [],
        "steps": [
            (
                "Pick and wash the beans",
                "5-10 minutes",
                "Remove stones, dirt and unwanted particles. "
                "Rinse the beans thoroughly with clean water.",
            ),
            (
                "Parboil the beans",
                "30 minutes",
                "Put the beans in a large pot. Add enough water "
                "to cover them. Bring to a boil and cook over "
                "medium heat for about 30 minutes. Drain the water.",
            ),
            (
                "Add fresh water",
                "About 5 minutes",
                "Return the beans to the pot. Add fresh water "
                "to cover the beans and bring to a gentle boil.",
            ),
            (
                "Add the ingredients except palm oil",
                "30-45 minutes or until soft",
                "Add chopped onions, blended pepper, and the "
                "optional smoked fish or crayfish. Add salt or "
                "Maggi to taste. Cover and cook over medium-low "
                "heat until the beans are soft. Add water as "
                "needed to prevent burning.",
            ),
            (
                "Add palm oil",
                "15-20 minutes",
                "When the beans are soft, add the palm oil. "
                "Stir gently and simmer over low heat for "
                "15-20 minutes so the oil mixes well.",
            ),
            (
                "Check and serve",
                "About 5 minutes",
                "Taste and adjust the seasoning. If the porridge "
                "is watery, simmer uncovered until it thickens. "
                "Serve when the beans are fully tender.",
            ),
        ],
    },

    "jollof rice": {
        "aliases": [
            "jollof rice",
            "party jollof",
        ],
        "main_food": "rice",
        "base_servings": 4,
        "time": "About 1 hour to 1 hour 30 minutes",
        "ingredients": [
            ("Tomatoes", 400, "g"),
            ("Tatashe", 2, "pieces"),
            ("Scotch bonnet pepper", 1, "piece"),
            ("Onions", 2, "medium"),
            ("Tomato paste", 3, "tbsp"),
            ("Vegetable oil", 90, "ml"),
            ("Stock", 500, "ml"),
            ("Curry powder", 1, "tsp"),
            ("Dried thyme", 1, "tsp"),
        ],
        "steps": [
            (
                "Prepare the pepper mixture",
                "10 minutes",
                "Blend tomatoes, tatashe, pepper and some onions.",
            ),
            (
                "Fry the tomato base",
                "15-25 minutes",
                "Heat oil, fry onions, add tomato paste, then "
                "add the blended pepper mixture. Cook until "
                "the raw tomato taste has reduced.",
            ),
            (
                "Add stock and rice",
                "5 minutes",
                "Add stock, curry, thyme and seasoning. "
                "Add the washed rice and enough liquid "
                "for the rice variety.",
            ),
            (
                "Cook the rice",
                "20-40 minutes",
                "Cover and cook on low heat until the rice "
                "is tender. Add a little water if needed.",
            ),
            (
                "Rest and serve",
                "5 minutes",
                "Turn off the heat and let the rice rest "
                "before serving.",
            ),
        ],
    },

    "nigerian fried rice": {
        "aliases": [
            "nigerian fried rice",
            "fried rice",
        ],
        "main_food": "rice",
        "base_servings": 4,
        "time": "About 45-75 minutes",
        "ingredients": [
            ("Carrots", 150, "g"),
            ("Green beans", 120, "g"),
            ("Sweetcorn", 100, "g"),
            ("Green peas", 100, "g"),
            ("Onions", 1, "medium"),
            ("Vegetable oil", 80, "ml"),
            ("Curry powder", 2, "tsp"),
            ("Dried thyme", 1, "tsp"),
            ("Cooked liver (optional)", 150, "g"),
            ("Chicken stock", 500, "ml"),
        ],
        "steps": [
            (
                "Prepare the rice",
                "15-25 minutes",
                "Wash the rice and partially cook it in "
                "seasoned stock with curry and thyme.",
            ),
            (
                "Prepare the vegetables",
                "10 minutes",
                "Wash and chop carrots, green beans "
                "and the other vegetables.",
            ),
            (
                "Fry the vegetables",
                "5-10 minutes",
                "Heat a little oil. Add onions, carrots, "
                "green beans, peas, sweetcorn and cooked liver "
                "if using.",
            ),
            (
                "Mix and finish cooking",
                "10-20 minutes",
                "Add the rice in batches. Stir gently until "
                "fully cooked and hot throughout. Adjust "
                "the seasoning to taste.",
            ),
        ],
    },

    "egusi soup": {
        "aliases": [
            "egusi soup",
            "egusi",
        ],
        "main_food": None,
        "base_servings": 4,
        "time": "About 45-75 minutes",
        "ingredients": [
            ("Ground egusi seeds", 400, "g"),
            ("Palm oil", 120, "ml"),
            ("Beef or assorted meat", 500, "g"),
            ("Stock", 500, "ml"),
            ("Ground crayfish", 2, "tbsp"),
            ("Fresh pepper", 2, "pieces"),
            ("Chopped leafy vegetables", 200, "g"),
            ("Onions", 1, "medium"),
        ],
        "steps": [
            (
                "Cook the meat",
                "20-40 minutes",
                "Cook meat with onions and seasoning until "
                "tender. Keep the stock.",
            ),
            (
                "Prepare the soup",
                "10 minutes",
                "Heat palm oil gently and add the prepared "
                "pepper mixture.",
            ),
            (
                "Add egusi",
                "15-20 minutes",
                "Add ground egusi using your preferred method. "
                "Add stock gradually and cook thoroughly.",
            ),
            (
                "Finish the soup",
                "5-10 minutes",
                "Add meat, crayfish and vegetables. "
                "Cook briefly, taste and serve.",
            ),
        ],
    },
}


NUMBER_WORDS = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "eleven": 11,
    "twelve": 12,
    "thirteen": 13,
    "fourteen": 14,
    "fifteen": 15,
    "sixteen": 16,
    "seventeen": 17,
    "eighteen": 18,
    "nineteen": 19,
    "twenty": 20,
}


def format_number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def format_weight(grams):
    if grams >= 1000:
        return f"{format_number(grams / 1000)} kg"

    return f"{format_number(grams)} g"


def format_ingredient(name, amount, unit):
    if unit == "g":
        return f"{name}: {format_weight(amount)}"

    if unit in ("pieces", "piece", "medium"):
        count = max(1, math.ceil(amount))
        return f"{name}: about {count} {unit}"

    return f"{name}: {format_number(amount)} {unit}"



def extract_people(message):
    """Get serving count. Return None if not provided."""

    text = str(message).lower().strip()

    words = "|".join(
        sorted(NUMBER_WORDS, key=len, reverse=True)
    )

    number = rf"(\d{{1,3}}|{words})"

    patterns = [
        rf"\b(?:for|feeding|feed|serves?)\s+{number}"
        rf"(?:\s+(?:people|persons|adults|guests))?\b",

        rf"\b{number}\s+"
        rf"(?:people|persons|adults|guests)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            value = match.group(1)

            people = (
                int(value)
                if value.isdigit()
                else NUMBER_WORDS[value]
            )

            if 1 <= people <= 100:
                return people

            return None

    return None

    text = str(message).lower()

    words = "|".join(
        sorted(NUMBER_WORDS, key=len, reverse=True)
    )

    number = rf"(\d{{1,3}}|{words})"

    patterns = [
        rf"\b(?:for|feeding|feed|serves?)\s+{number}"
        rf"(?:\s+(?:people|persons|adults|guests))?\b",

        rf"\b{number}\s+"
        rf"(?:people|persons|adults|guests)\b",
    ]

    for pattern in patterns:
        match = re.search(pattern, text)

        if match:
            value = match.group(1)

            people = (
                int(value)
                if value.isdigit()
                else NUMBER_WORDS[value]
            )

            if 1 <= people <= 100:
                return people

            return None

    return 4


def identify_recipe(message):
    text = str(message).lower()

    if re.search(
        r"\b(add|remove|delete|shopping|pantry|"
        r"inventory|buy)\b",
        text,
    ):
        return None

    if not re.search(
        r"\b(cook|cooking|prepare|make|recipe|"
        r"ingredients|how much|how many)\b",
        text,
    ):
        return None

    matches = []

    for recipe_name, recipe in RECIPES.items():
        for alias in recipe["aliases"]:
            if re.search(
                r"\b" + re.escape(alias) + r"\b",
                text,
            ):
                matches.append(
                    (len(alias), recipe_name)
                )

    if not matches:
        return None

    matches.sort(reverse=True)

    return matches[0][1]


def meal_type_from_message(message):
    text = str(message).lower()

    if re.search(
        r"\b(large portions|big portions|"
        r"heavy eaters|very hungry)\b",
        text,
    ):
        return "large"

    if re.search(
        r"\b(side dish|as a side|small portions)\b",
        text,
    ):
        return "side"

    return "main"


def build_beans_ingredients(people):
    """Use the approved eight-person beans recipe."""

    factor = people / 8

    # Use the approved 170 mL cup measurement.
    beans_grams = BEANS_GRAMS_PER_PERSON * people
    beans_cups = beans_grams / BEANS_GRAMS_PER_CUP

    oil_cups = PALM_OIL_CUPS_PER_PERSON * people
    oil_ml = oil_cups * CUP_VOLUME_ML

    onions = max(1, math.ceil(2 * factor))

    return [
        (
            f"Dry brown beans or honey beans: "
            f"{format_number(beans_cups)} cups "
            f"(about {format_weight(beans_grams)})"
        ),
        (
            f"Palm oil: {format_number(oil_cups)} cups "
            f"({format_number(oil_ml)} mL)"
        ),
        f"Onions: {onions} large, finely chopped",
        (
            "Fresh pepper: Red Scotch bonnet (ata rodo)" 
            "or habanero peppers, blended or ground, "
            "according to your preferred level of spiciness"
        ),
        (
            "Smoked fish or ground crayfish (optional): "
            "a small quantity, to taste"
        ),
        "Salt or Maggi seasoning: to taste",
        "Clean water: as needed",
    ]


def build_recipe_reply(message):
    """Generate a recipe from the structured recipe library."""

    recipe_name = identify_recipe(message)

    if recipe_name is None:
        return None

    people = extract_people(message)

     if people is None:
        return "How many people are you cooking for?"

    recipe = RECIPES[recipe_name]
    factor = people / recipe["base_servings"]

    lines = [
        recipe_name.title(),
        "",
        f"Servings: {people} people",
        f"Total estimated time: {recipe['time']}",
        "",
        "INGREDIENTS",
    ]

    if recipe_name == "ewa riro":
        for ingredient in build_beans_ingredients(people):
            lines.append("- " + ingredient)

    else:
        if recipe["main_food"]:
            portion = calculate_portion(
                recipe["main_food"],
                people,
                meal_type_from_message(message),
            )

            lines.append(
                f"- {portion['ingredient_form'].title()}: "
                f"{portion['display']}"
            )

        for name, amount, unit in recipe["ingredients"]:
            scaled = amount * factor

            lines.append(
                "- " + format_ingredient(
                    name,
                    scaled,
                    unit,
                )
            )

        lines.append("- Salt and seasoning: to taste")
        lines.append("- Water: as needed")

    lines.extend([
        "",
        "COOKING INSTRUCTIONS",
    ])

    for index, (title, duration, instruction) in enumerate(
        recipe["steps"],
        start=1,
    ):
        lines.append(
            f"{index}. {title} ({duration})"
        )
        lines.append(instruction)
        lines.append("")

    lines.append("COOKING TIPS")

    if recipe_name == "ewa riro":
        lines.extend([
            "- Use palm oil for this beans porridge.",
            "- Do not add palm oil before the beans soften.",
            "- Add more water if the beans are drying out.",
            "- The beans are ready when they mash easily "
            "with a spoon.",
            "- Cooking times may vary depending on the beans.",
        ])

    elif recipe_name == "nigerian fried rice":
        lines.extend([
            "- Cook large amounts in batches.",
            "- Do not automatically add soy sauce.",
        ])

    elif recipe_name == "jollof rice":
        lines.extend([
            "- Cook on low heat after adding the rice.",
            "- Add liquid gradually if the rice needs more.",
        ])

    elif recipe_name == "egusi soup":
        lines.extend([
            "- Cook the egusi thoroughly.",
            "- Adjust the thickness using stock or water.",
        ])

    return "\n".join(lines).strip()


if __name__ == "__main__":
    tests = [
        "How do I cook beans for 8 people?",
        "How do I cook beans for 4 people?",
        "How do I cook beans for 10 people?",
        "How do I cook jollof rice for 8 people?",
        "How do I prepare fried rice for 6 people?",
        "Give me an egusi soup recipe for 5 people",
    ]

    for test in tests:
        print("=" * 55)
        print("REQUEST:", test)
        print()
        print(build_recipe_reply(test))
        print()
