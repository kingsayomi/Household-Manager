
"""Simple Nigerian household food portion calculator.

Uses familiar Nigerian cooking measurements.

Rice and beans: cups (one cup = 170 mL)
Spaghetti: 500 g packets
Yam: whole tubers and kilograms
Plantain: whole pieces and kilograms

All quantities are household planning estimates.
"""

import re
import math
from decimal import Decimal, ROUND_HALF_UP


# ----------------------------------
# HOUSEHOLD SETTINGS
# ----------------------------------

CUP_VOLUME_ML = 170

# Estimated weight of one 170 mL cup.
RICE_GRAMS_PER_CUP = 133
BEANS_GRAMS_PER_CUP = 140

SPAGHETTI_PACKET_GRAMS = 500

# Example weight for a medium whole yam tuber.
YAM_GRAMS_PER_TUBER = 2000

# Estimated edible weight of one medium plantain.
PLANTAIN_GRAMS_PER_PIECE = 200


# ----------------------------------
# FOOD PORTIONS
# ----------------------------------

FOODS = {
    "rice": {
        "side": 0.5,
        "main": 1,
        "large": 1.25,
        "unit": "cups",
        "cup_g": RICE_GRAMS_PER_CUP,
        "form": "uncooked rice",
    },

    "beans": {
        "side": 0.5,
        "main": 1,
        "large": 1.25,
        "unit": "cups",
        "cup_g": BEANS_GRAMS_PER_CUP,
        "form": "dry beans",
    },

    "spaghetti": {
        "side": 125,
        "main": 250,
        "large": 300,
        "unit": "grams",
        "form": "dry spaghetti",
    },

    "yam": {
        "side": 350,
        "main": 700,
        "large": 850,
        "unit": "grams",
        "form": "whole raw yam",
    },

    "plantain": {
        "side": 0.75,
        "main": 1.25,
        "large": 1.5,
        "unit": "pieces",
        "form": "raw plantain",
    },
}


# ----------------------------------
# FOOD NAMES
# ----------------------------------

ALIASES = {
    "jollof rice": "rice",
    "fried rice": "rice",
    "nigerian fried rice": "rice",
    "white rice": "rice",
    "coconut rice": "rice",
    "rice and stew": "rice",

    "beans porridge": "beans",
    "bean porridge": "beans",
    "ewa riro": "beans",
    "ewa agoyin": "beans",
    "boiled beans": "beans",
    "honey beans": "beans",
    "brown beans": "beans",

    "pasta": "spaghetti",
    "jollof spaghetti": "spaghetti",
    "spaghetti jollof": "spaghetti",

    "yam porridge": "yam",
    "boiled yam": "yam",
    "fried yam": "yam",
    "roasted yam": "yam",

    "fried plantain": "plantain",
    "boiled plantain": "plantain",
    "dodo": "plantain",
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


# ----------------------------------
# HELPER FUNCTIONS
# ----------------------------------

def format_number(value):
    return f"{value:.2f}".rstrip("0").rstrip(".")


def format_weight(grams):
    if grams >= 1000:
        return f"{format_number(grams / 1000)} kg"

    return f"{format_number(grams)} g"


def format_cups(value):
    """Round to the nearest quarter cup."""

    quarters = int(
        (Decimal(str(value)) * 4).quantize(
            Decimal("1"),
            rounding=ROUND_HALF_UP,
        )
    )

    whole, remainder = divmod(quarters, 4)

    fractions = {
        0: "",
        1: "¼",
        2: "½",
        3: "¾",
    }

    fraction = fractions[remainder]

    if whole:
        return f"{whole}{fraction}"

    return fraction or "0"


def whole_items(value):
    """Round up to whole market items."""

    return math.ceil(value)


def item_word(count, singular, plural):
    return singular if count == 1 else plural


# ----------------------------------
# MAIN CALCULATOR
# ----------------------------------

def calculate_portion(
    food,
    people,
    meal_type="main",
    custom_grams_per_person=None,
):
    food = str(food).strip().lower()
    food = ALIASES.get(food, food)

    meal_type = str(meal_type).strip().lower()

    if food not in FOODS:
        raise ValueError(
            f"Unsupported food: {food}"
        )

    if meal_type not in ("side", "main", "large"):
        raise ValueError(
            "Meal type must be side, main or large"
        )

    if (
        isinstance(people, bool)
        or not isinstance(people, int)
        or not 1 <= people <= 1000
    ):
        raise ValueError(
            "Number of people must be between 1 and 1000"
        )

    if custom_grams_per_person is not None:
        if (
            isinstance(custom_grams_per_person, bool)
            or not isinstance(
                custom_grams_per_person, (int, float)
            )
            or not math.isfinite(custom_grams_per_person)
            or not 0 < custom_grams_per_person <= 5000
        ):
            raise ValueError(
                "Invalid custom food portion"
            )

    item = FOODS[food]
    portion = item[meal_type]

    explanation = ""

    # RICE AND BEANS

    if food in ("rice", "beans"):

        if custom_grams_per_person is not None:
            grams = custom_grams_per_person * people
            cups = grams / item["cup_g"]
        else:
            cups = portion * people
            grams = cups * item["cup_g"]

        measurement = f"{format_cups(cups)} cups"

        display = (
            f"{measurement} "
            f"(about {format_weight(grams)})"
        )

        explanation = (
            "Use level cups. One cup is 170 mL. "
            "The weight is approximate."
        )

    # SPAGHETTI

    elif food == "spaghetti":

        grams_per_person = (
            custom_grams_per_person
            if custom_grams_per_person is not None
            else portion
        )

        grams = grams_per_person * people

        packets = grams / SPAGHETTI_PACKET_GRAMS

        # Recommend buying complete packets.
        buy_packets = whole_items(packets)

        measurement = (
            f"{buy_packets} "
            f"{item_word(buy_packets, 'packet', 'packets')}"
        )

        display = (
            f"{measurement} of 500 g spaghetti "
            f"(use {format_weight(grams)} in total)"
        )

        explanation = (
            "You can keep any unused spaghetti "
            "from the last packet."
        )

    # YAM

    elif food == "yam":

        grams_per_person = (
            custom_grams_per_person
            if custom_grams_per_person is not None
            else portion
        )

        grams = grams_per_person * people

        tubers = whole_items(
            grams / YAM_GRAMS_PER_TUBER
        )

        measurement = (
            f"{tubers} "
            f"{item_word(tubers, 'tuber', 'tubers')}"
        )

        display = (
            f"About {measurement} of yam "
            f"(aim for {format_weight(grams)} altogether)"
        )

        explanation = (
            "Yam tubers are not all the same size. "
            "Choose enough whole tubers to reach "
            "the recommended weight."
        )

    # PLANTAIN

    elif food == "plantain":

        if custom_grams_per_person is not None:
            grams = custom_grams_per_person * people

            pieces = (
                grams / PLANTAIN_GRAMS_PER_PIECE
            )

        else:
            pieces = portion * people

            grams = (
                pieces * PLANTAIN_GRAMS_PER_PIECE
            )

        count = whole_items(pieces)

        measurement = (
            f"{count} "
            f"{item_word(count, 'plantain', 'plantains')}"
        )

        display = (
            f"{measurement} "
            f"(about {format_weight(grams)} of edible plantain)"
        )

        explanation = (
            "Choose medium-sized plantains. "
            "Use more if they are small."
        )

    else:
        raise ValueError(
            f"No calculation rule available for {food}"
        )

    return {
        "food": food,
        "people": people,
        "meal_type": meal_type,
        "total_grams": round(grams, 2),
        "total_kg": round(grams / 1000, 3),
        "ingredient_form": item["form"],
        "measurement": measurement,
        "display": display,
        "explanation": explanation,
        "note": (
            "Household planning estimate. "
            "Quantities depend on appetite, "
            "food variety and item size."
        ),
    }


# ----------------------------------
# UNDERSTAND USER REQUESTS
# ----------------------------------

def detect_recipe_portion(message):

    message = str(message).lower().strip()

    # Do not mistake shopping requests for recipes.
    if re.search(
        r"\b(add|remove|delete|shopping list|"
        r"pantry|inventory|buy)\b",
        message,
    ):
        return None

    words = "|".join(
        sorted(NUMBER_WORDS, key=len, reverse=True)
    )

    number_pattern = rf"(\d{{1,4}}|{words})"

    patterns = [
        rf"\b(?:for|feed|feeding|serves?)\s+"
        rf"{number_pattern}"
        rf"(?:\s+(?:people|persons|adults|guests))?\b",

        rf"\b{number_pattern}\s+"
        rf"(?:people|persons|adults|guests)\b",
    ]

    people = None

    for pattern in patterns:
        match = re.search(pattern, message)

        if match:
            value = match.group(1)

            people = (
                int(value)
                if value.isdigit()
                else NUMBER_WORDS[value]
            )

            break

    if people is None:
        people = 4

    if not 1 <= people <= 1000:
        return None

    if re.search(
        r"\b(large portions|big portions|"
        r"very hungry|heavy eaters)\b",
        message,
    ):
        meal_type = "large"

    elif re.search(
        r"\b(side dish|as a side|small portions)\b",
        message,
    ):
        meal_type = "side"

    else:
        meal_type = "main"

    food_names = sorted(
        set(FOODS) | set(ALIASES),
        key=len,
        reverse=True,
    )

    for name in food_names:
        if re.search(
            r"\b" + re.escape(name) + r"\b",
            message,
        ):
            return calculate_portion(
                name,
                people,
                meal_type,
            )

    return None


# ----------------------------------
# TEST CALCULATIONS
# ----------------------------------

if __name__ == "__main__":

    tests = [
        ("yam", 4),
        ("yam", 8),
        ("yam", 10),
        ("rice", 8),
        ("beans", 8),
        ("spaghetti", 8),
        ("plantain", 8),
    ]

    print("HOUSEHOLD FOOD CALCULATOR")
    print("=" * 45)

    for food, people in tests:
        result = calculate_portion(
            food,
            people,
        )

        print(
            f"{food.title()} for {people} people: "
            f"{result['display']}"
        )

        print(
            f"Advice: {result['explanation']}"
        )

        print()

    print("All calculations completed.")
