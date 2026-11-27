
"""Nigerian Household Recipe Knowledge Engine.

Approved Nigerian recipes and portion calculations.

One household cup = 170 mL.
All serving and weight estimates are approximate.
"""

import math
import re

from portion_calculator import calculate_portion


CUP_VOLUME_ML = 170

# Approved beans recipe:
# 8 people = 1.08 kg dry beans = approximately 8 cups.
BEANS_GRAMS_PER_PERSON = 135
BEANS_GRAMS_PER_CUP = 135
PALM_OIL_CUPS_PER_PERSON = 0.25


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
            "nigerian party jollof rice",
            "party jollof rice",
            "party jollof",
            "jollof rice",
            "jollof",
        ],
        "main_food": "rice",
        "base_servings": 3,
        "base_cups": 3,
        "time": "About 1 hour to 1 hour 30 minutes",
    },

    
    "white rice": {
        "aliases": [
            "nigerian white rice",
            "plain white rice",
            "boiled white rice",
            "white rice",
            "cook rice",
        ],
        "main_food": "rice",
        "base_servings": 3,
        "base_cups": 3,
        "time": "Cooking time depends on the rice variety",
        "ingredients": [
            ("Long-grain parboiled white rice", 3, "cups"),
            ("Water, for boiling", 6, "cups"),
            ("Salt", 2, "teaspoons"),
            ("Vegetable oil", 2, "tablespoons"),
            ("Small onion, sliced (optional)", 1, "small"),
        ],
        "steps": [
            (
                "Wash the rice",
                "Until washed",
                "Wash the long-grain parboiled white rice "
                "in warm water 2 to 3 times until the water "
                "runs mostly clear. Drain well.",
            ),
            (
                "Boil the water",
                "Until boiling",
                "Bring the water to a boil in a large pot. "
                "Add salt, vegetable oil, and the sliced "
                "small onion if using.",
            ),
            (
                "Cook the rice",
                "Until partly tender",
                "Add the washed rice and stir once. "
                "Cook on medium-high heat, uncovered, "
                "until the grains are soft with a slight "
                "bite in the centre.",
            ),
            (
                "Sieve and drain",
                "Until drained",
                "Pour the rice into a sieve to remove "
                "excess starch. Drain very well.",
            ),
            (
                "Steam to finish",
                "Until fully cooked",
                "Return the rice to the empty pot, "
                "cover tightly with foil and the lid, "
                "and steam on the lowest heat so the "
                "grains finish cooking and dry out slightly.",
            ),
            (
                "Fluff and serve",
                "When ready",
                "Fluff gently with a fork and serve hot.",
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
        label = (
            "piece" if count == 1 else "pieces"
        ) if unit in ("pieces", "piece") else "medium"
        return f"{name}: about {count} {label}"

    return f"{name}: {format_number(amount)} {unit}"


def parse_number(value):
    value = str(value).lower().strip()

    if value.isdigit():
        return int(value)

    return NUMBER_WORDS.get(value)


def extract_people(message):
    """Read a serving count without assuming four people."""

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
            people = parse_number(match.group(1))
            if people is not None and 1 <= people <= 100:
                return people
            return None

    return None


def extract_rice_quantity(message):
    """Read cups of rice or number of people."""

    text = str(message).lower().strip()
    words = "|".join(
        sorted(NUMBER_WORDS, key=len, reverse=True)
    )
    number = rf"(\d{{1,3}}|{words})"

    cup_match = re.search(
        rf"\b{number}\s+cups?\b",
        text,
    )

    if cup_match:
        cups = parse_number(cup_match.group(1))

        if cups is not None and 1 <= cups <= 100:
            return {
                "cups": cups,
                "people": None,
                "requested_by": "cups",
            }
        return None

    people = extract_people(text)

    if people is not None:
        return {
            "cups": people,
            "people": people,
            "requested_by": "people",
        }

    return None



def identify_recipe(message):
    """Recognise cooking requests without intercepting household actions."""

    text = " ".join(str(message).lower().split())

    if not text:
        return None

    # Shopping and pantry actions belong to the household
    # management system, not the cooking recipe engine.
    household_action = re.search(
        r"\b(?:add|remove|delete|buy|purchase|"
        r"put on|take off)\b",
        text,
    )

    household_context = re.search(
        r"\b(?:shopping|shopping list|pantry|"
        r"inventory|grocery|groceries)\b",
        text,
    )

    if household_action and household_context:
        return None

    # Recognise different ways people ask for recipes.
    cooking_intent = re.search(
        r"\b(?:cook|cooking|prepare|preparing|"
        r"make|making|recipe|recipes|ingredients|"
        r"teach|learn|guide|instructions|"
        r"how much|how many|want|need)\b",
        text,
    )

    if cooking_intent is None:
        return None

    matches = []

    for recipe_name, recipe in RECIPES.items():
        for alias in recipe["aliases"]:
            if re.search(
                r"\b" + re.escape(alias.lower()) + r"\b",
                text,
            ):
                matches.append(
                    (len(alias), recipe_name)
                )

    if not matches:
        return None

    # Prefer the longest matching dish name.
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
    """Preserve the approved beans quantities."""

    factor = people / 8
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
            "Fresh pepper: Red Scotch bonnet (ata rodo) "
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


def build_party_jollof(cups, people=None):
    """Use the user's final approved Party Jollof recipe.

    The original recipe is for 3 cups of rice.
    Ingredient quantities scale, but the method
    and ingredient choices do not change.
    """

    factor = cups / 3

    def qty(value):
        return format_number(value * factor)

    def item(name, value, unit, note=""):
        amount = value * factor

        if unit == "cup":
            unit = "cup" if amount == 1 else "cups"
        elif unit == "tablespoon":
            unit = (
                "tablespoon" if amount == 1
                else "tablespoons"
            )
        elif unit == "teaspoon":
            unit = (
                "teaspoon" if amount == 1
                else "teaspoons"
            )
        elif unit == "piece":
            unit = "piece" if amount == 1 else "pieces"

        ending = f", {note}" if note else ""
        return f"- {name}: {format_number(amount)} {unit}{ending}"

    if people is None:
        servings = (
            f"About {format_number(cups)} adults "
            "(planning estimate: 1 cup per adult)"
        )
    else:
        servings = f"{people} people"

    ingredients = [
        item(
            "Long-grain parboiled rice",
            3, "cup"
        ),
        item(
            "Medium ripe tomatoes",
            5, "medium",
            "roughly chopped"
        ),
        item(
            "Red bell peppers (tatashe)",
            3, "piece",
            "deseeded"
        ),
        item(
            "Scotch bonnet peppers (ata rodo)",
            2, "piece",
            "adjust to taste"
        ),
        item(
            "Large onions",
            2, "large",
            "half blended and half sliced"
        ),
        item(
            "Tomato paste",
            4, "tablespoon"
        ),
        item(
            "Vegetable or palm oil",
            8, "tablespoon"
        ),
        item(
            "Chicken or beef stock",
            2, "cup"
        ),
        item(
            "Curry powder",
            2, "teaspoon"
        ),
        item(
            "Dried thyme",
            1, "teaspoon"
        ),
        item(
            "Bay leaves",
            3, "piece"
        ),
        item(
            "Seasoning cubes (Maggi or Knorr)",
            2, "piece",
            "crushed"
        ),
        item(
            "Salt",
            1, "teaspoon",
            "or to taste"
        ),
        item(
            "Butter",
            1, "tablespoon",
            "optional, for finishing"
        ),
        item(
            "Green beans",
            1, "cup",
            "trimmed and chopped small"
        ),
        item(
            "Sweet corn kernels",
            1, "cup",
            "canned and drained, or frozen"
        ),
        item(
            "Medium carrots",
            2, "medium",
            "diced small"
        ),
        item(
            "Green peas",
            8, "tablespoon"
        ),
    ]

    # Keep the preparation order from the submitted recipe.
    # Quantity references are scaled from the original 3 cups.
    steps = [
        (
            "1. Prepare the rice",
            f"Rinse {qty(3)} cups long-grain parboiled rice "
            "in warm water until the water runs mostly clear, "
            "then drain well. Parboiled rice holds its shape best."
        ),
        (
            "2. Blend the pepper base",
            f"Blend {qty(5)} medium ripe tomatoes, roughly chopped, "
            f"{qty(3)} red bell peppers (tatashe), deseeded, "
            f"{qty(2)} scotch bonnet peppers (ata rodo), "
            f"adjust to taste, and {qty(1)} large onion(s) "
            "until smooth. Pour into a pot and boil on medium "
            "heat until the liquid reduces by about half "
            "and thickens."
        ),
        (
            "3. Fry the sauce",
            "In a large heavy-bottomed pot, heat "
            f"{qty(8)} tablespoons vegetable or palm oil. "
            "Fry the sliced onion for 2 minutes, then add "
            f"{qty(4)} tablespoons tomato paste and fry "
            "for 5 minutes, stirring so it doesn't burn. "
            "Pour in the reduced pepper mix and fry for "
            "15 to 20 minutes until the oil floats on top "
            "and the sauce darkens."
        ),
        (
            "4. Season",
            f"Stir in {qty(2)} teaspoons curry powder, "
            f"{qty(1)} teaspoons dried thyme, "
            f"{qty(3)} bay leaves, "
            f"{qty(2)} seasoning cubes (Maggi or Knorr), "
            f"crushed, and {qty(1)} teaspoons salt, "
            "or to taste. Cook for 2 more minutes."
        ),
        (
            "5. Add stock and rice",
            f"Pour in {qty(2)} cups chicken or beef stock "
            "and bring to a boil. Taste and adjust salt. "
            "Add the washed rice and stir well so it's "
            "fully coated. Top up with a little hot water "
            "if needed so the liquid just covers the rice."
        ),
        (
            "6. Steam the rice",
            "Cover the pot with foil, then the lid, to seal "
            "in steam. Cook on the lowest heat for about "
            "20 minutes, until the rice is about half cooked. "
            "Stir once gently from the bottom, then re-cover."
        ),
        (
            "7. Add the vegetables",
            f"Scatter {qty(1)} cups green beans, trimmed "
            "and chopped small, "
            f"{qty(1)} cups sweet corn kernels "
            "(canned, drained, or frozen), "
            f"{qty(2)} medium carrots, diced small, "
            f"and {qty(8)} tablespoons green peas "
            "over the rice and fold them in lightly. "
            "Re-cover with the foil and lid and steam "
            "for another 10 to 15 minutes, until the rice "
            "is soft and the vegetables are tender but "
            "still bright."
        ),
        (
            "8. Finish and rest",
            f"Stir in {qty(1)} tablespoons butter "
            "(optional, for finishing) if using. "
            "For the classic smoky bottom, leave it "
            "on low heat a few extra minutes without stirring. "
            "Rest covered for 5 minutes, then fluff gently "
            "and serve."
        ),
    ]

    lines = [
        "Nigerian Party Jollof Rice",
        "",
        "Smoky, spicy, tomato-based rice cooked until "
        "each grain is perfectly separate, finished "
        "with colourful vegetables.",
        "",
        f"Rice quantity: {format_number(cups)} cups",
        f"Estimated servings: {servings}",
        "Cup size: 170 mL",
        "Cooking time: Approximately 1 hour to "
        "1 hour 30 minutes; larger batches may take longer.",
        "",
        "INGREDIENTS",
        *ingredients,
        "",
        "STEPS",
    ]

    for title, instruction in steps:
        lines.extend([
            "",
            title,
            instruction,
        ])

    lines.extend([
        "",
        "NOTES",
        "Serve with fried plantain, grilled chicken, "
        "moi moi, or coleslaw. Seasoning cubes are "
        "already salty, so taste before adding more salt. "
        "For extra smokiness, let the bottom layer toast "
        "slightly before turning off the heat. "
        "If the rice is still hard when the liquid is gone, "
        "add a splash of hot water, re-cover, and steam "
        "a few more minutes. If you prefer softer carrots "
        "and green beans, boil them for 2 to 3 minutes "
        "before adding.",
    ])

    return "\n".join(lines).strip()


def build_white_rice(cups, people=None):
    """Generate the approved Nigerian White Rice recipe."""

    import math

    factor = cups / 3

    def quantity(value, singular, plural):
        amount = value * factor
        number = f"{amount:.2f}".rstrip("0").rstrip(".")
        unit = singular if amount == 1 else plural
        return f"{number} {unit}"

    onions = max(1, math.ceil(factor))

    if people is None:
        servings = (
            f"About {cups} adults "
            "(estimated at 1 cup per adult)"
        )
    else:
        servings = f"{people} people"

    lines = [
        "Nigerian White Rice",
        "",
        "Soft, fluffy, separate grains, perfect "
        "with stew, fried plantain, or sauce.",
        "",
        f"Rice quantity: {cups} cups",
        f"Estimated servings: {servings}",
        "Cup measurement: 170 mL",
        "",
        "INGREDIENTS",
        "- Long-grain parboiled white rice: "
        + quantity(3, "cup", "cups"),
        "- Water, for boiling: "
        + quantity(6, "cup", "cups"),
        "- Salt: "
        + quantity(2, "teaspoon", "teaspoons"),
        "- Vegetable oil: "
        + quantity(2, "tablespoon", "tablespoons"),
        f"- Small onion, sliced (optional): about {onions}",
        "",
        "STEPS",
        "",
        "1. Wash the rice",
        "Wash the rice in warm water 2 to 3 times "
        "until the water runs mostly clear. Drain well.",
        "",
        "2. Boil the water",
        "Bring the measured water to a boil in a large pot. "
        "Add the measured salt, vegetable oil, and "
        "optional sliced onion.",
        "",
        "3. Cook the rice",
        "Add the washed rice and stir once. "
        "Cook on medium-high heat, uncovered, "
        "until the grains are soft with a slight "
        "bite in the centre.",
        "",
        "4. Sieve and drain",
        "Pour the rice into a sieve to remove "
        "excess starch. Drain very well.",
        "",
        "5. Steam to finish",
        "Return the rice to the empty pot, "
        "cover tightly with foil and the lid, "
        "and steam on the lowest heat so the grains "
        "finish cooking and dry out slightly.",
        "",
        "6. Fluff and serve",
        "Fluff gently with a fork and serve hot.",
        "",
        "NOTES",
        "If the rice is still hard after draining, "
        "sprinkle a little hot water over it, "
        "re-cover, and steam a few more minutes. "
        "Serve with stew, fried plantain, "
        "grilled chicken, or vegetable sauce.",
    ]

    return "\n".join(lines).strip()



def build_fried_rice(cups, people=None):
    """Generate the user's approved Nigerian Fried Rice recipe.

    Original quantities are based on 4 cups of rice.
    One household cup measures 170 mL.
    """

    if not isinstance(cups, (int, float)) or not 1 <= cups <= 100:
        raise ValueError("Rice quantity must be 1 to 100 cups.")

    factor = cups / 4

    def qty(value):
        return format_number(value * factor)

    def measure(value, singular, plural):
        scaled = value * factor
        unit = singular if scaled == 1 else plural
        return f"{format_number(scaled)} {unit}"

    def amount_range(low, high, unit):
        return (
            f"{qty(low)} to {qty(high)} {unit}"
        )

    if people is None:
        servings = (
            f"About {format_number(cups)} adults "
            "(estimated at 1 cup per adult)"
        )
    else:
        servings = f"{people} people"

    lines = [
        "NIGERIAN FRIED RICE",
        "",
        f"Rice quantity: {format_number(cups)} cups",
        f"Estimated servings: {servings}",
        "Cup measurement: 170 mL",
        "",
        "INGREDIENTS",
        "",
        "RICE & BASE",
        "- Long-grain parboiled rice: "
        + measure(4, "cup", "cups"),
        "- Chicken or beef stock: "
        + amount_range(2, 3, "cups")
        + " (saved from boiling the meat)",
        "- Curry powder: "
        + measure(2, "tablespoon", "tablespoons"),
        "- Thyme: "
        + measure(1, "teaspoon", "teaspoons"),
        "- Seasoning cubes (Knorr/Maggi): "
        + amount_range(2, 3, "cubes"),
        "- Salt: to taste",
        "- Vegetable oil: "
        + f"{qty(200)} mL "
        + "(divided for frying and stir-frying)",
        "",
        "VEGETABLES",
        "- Carrots: "
        + measure(2, "cup", "cups")
        + " (finely diced into small cubes)",
        "- Green beans: "
        + measure(2, "cup", "cups")
        + " (chopped into small pieces)",
        "- Cabbage (optional): "
        + measure(5, "cup", "cups")
        + " (finely shredded)",
        "- Green bell peppers: "
        + measure(1, "cup", "cups")
        + " (diced)",
        "- Green peas: "
        + measure(0.5, "cup", "cups")
        + " (fresh or thawed)",
        "- Sweet corn: "
        + amount_range(0.5, 1, "cups"),
        "- Onions: "
        + measure(1, "cup", "cups")
        + " (chopped)",
        "- Spring onions / Scallions: "
        + (
            "a handful (chopped, for finishing)"
            if factor == 1
            else f"about {format_number(factor)} handfuls "
                 "(chopped, for finishing)"
        ),
        "",
        "PROTEIN & MEAT",
        "- Chicken or Turkey: "
        + amount_range(1.5, 2, "kg")
        + " (parboiled, fried, and stock reserved)",
        "- Cow liver: "
        + f"{qty(300)} g "
        + "(boiled separately with spices, diced, and fried)",
        "",
        "STEP-BY-STEP INSTRUCTIONS",
        "",
        "1. PREPARE THE MEAT AND STOCK",
        "",
        "- Season your chicken or turkey with onions, "
        "curry powder, thyme, seasoning cubes, and salt.",
        "- Parboil and cook until tender, then fry or "
        "grill the meat until golden brown.",
        "- Strain and reserve the rich meat stock.",
        "- Boil the cow liver separately with a little "
        "salt and pepper until cooked, dice it into "
        "small cubes, and lightly fry it.",
        "",
        "2. PARBOIL THE RICE",
        "",
        "- Wash the long-grain parboiled rice thoroughly "
        "to remove excess starch.",
        "- Put the rice in a pot, add the reserved meat "
        "stock, curry powder, thyme, seasoning cubes, "
        "and a little water if needed.",
        "- Cook on medium heat until the rice is about "
        "70% to 80% done (firm to the bite, not fully soft).",
        "- Take the rice off the heat and let it cool "
        "down on a wide tray so the grains stay separate.",
        "",
        "3. SAUTE AND STIR-FRY THE VEGETABLES",
        "",
        "- Heat a little vegetable oil or butter "
        "in a large wok or heavy pot.",
        "- Saute the chopped onions, followed by the "
        "firmer vegetables like carrots and green beans, "
        "stirring on high heat for 2 to 3 minutes "
        "to keep them crunchy.",
        "- Add the green peas, sweet corn, diced fried "
        "liver, a pinch of curry, and a small seasoning cube.",
        "- Add the green bell peppers last and stir-fry "
        "for another 2 minutes.",
        "",
        "4. COMBINE AND FINISH",
        "",
        "- Add the pre-cooked, cooled rice into the wok "
        "or large pot with the vegetable mixture "
        "in manageable batches.",
        "- Stir-fry everything continuously on high heat "
        "for 5 to 7 minutes so the flavours blend "
        "and the rice gets lightly toasted "
        "without getting mushy.",
        "- Stir in the fresh spring onions "
        "right at the end.",
        "- Serve hot alongside your fried chicken, "
        "turkey, or coleslaw.",
    ]

    return "\n".join(lines).strip()


def build_egusi_soup(cups):
    """Build the user's approved Nigerian Egusi Soup recipe.

    Original recipe: 2 cups of ground egusi.
    Household cup: 170 mL.
    Salt and seasoning cubes: to taste.
    """

    if not isinstance(cups, (int, float)) or not 1 <= cups <= 100:
        raise ValueError("Egusi quantity must be 1 to 100 cups.")

    factor = cups / 2

    def qty(amount):
        return format_number(amount * factor)

    def measure(amount, singular, plural):
        scaled = amount * factor
        unit = singular if scaled == 1 else plural
        return f"{format_number(scaled)} {unit}"

    lines = [
        "NIGERIAN EGUSI SOUP",
        "",
        "Rich, nutty melon seed soup cooked in palm oil "
        "with assorted meat, dry fish and leafy greens.",
        "",
        f"Ground egusi quantity: {format_number(cups)} cups",
        "Cup measurement: 170 mL",
        "",
        "INGREDIENTS",
        "- Ground egusi (melon seeds): "
        + measure(2, "cup", "cups"),
        "- Assorted meat (beef, tripe), washed and "
        "cut into pieces: "
        + measure(3, "cup", "cups"),
        "- Medium dry fish, washed and broken into chunks: "
        + qty(1),
        "- Palm oil: "
        + measure(8, "tablespoon", "tablespoons"),
        "- Beef or chicken stock: "
        + measure(4, "cup", "cups"),
        "- Red bell peppers (tatashe), deseeded: "
        + qty(2),
        "- Scotch bonnet peppers (ata rodo), "
        "adjust to taste: "
        + qty(2),
        "- Large onions, half blended and half chopped: "
        + qty(2),
        "- Ground crayfish: "
        + measure(4, "tablespoon", "tablespoons"),
        "- Locust beans (iru): "
        + measure(2, "tablespoon", "tablespoons"),
        "- Seasoning cubes (Maggi or Knorr): to taste",
        "- Salt: to taste",
        "- Chopped spinach or ugu (pumpkin) leaves: "
        + measure(4, "cup", "cups"),
        "",
        "STEPS",
        "",
        "1. COOK THE MEAT",
        "Put "
        + measure(3, "cup", "cups")
        + " assorted meat (beef, tripe), washed and cut "
        "into pieces, in a pot with "
        + measure(2, "cup", "cups")
        + " beef or chicken stock, "
        + qty(1)
        + " large chopped onion(s), seasoning cubes "
        "(Maggi or Knorr) and salt, both to taste. "
        "Cover and cook on medium heat until the meat "
        "is tender. Keep the meat and its stock.",
        "",
        "2. PREPARE THE PEPPER BASE",
        "Blend "
        + qty(2)
        + " red bell peppers (tatashe), deseeded, "
        + qty(2)
        + " scotch bonnet peppers (ata rodo), "
        "adjust to taste, and "
        + qty(1)
        + " large onion(s) until smooth. "
        "Pour into a small pot and boil on medium heat "
        "until the liquid reduces by about half.",
        "",
        "3. FRY THE PEPPER BASE",
        "In a large pot, heat "
        + measure(8, "tablespoon", "tablespoons")
        + " palm oil on medium heat for 2 minutes. "
        "Pour in the reduced pepper mix and fry for "
        "10 minutes, stirring often, until the oil "
        "floats on top and the sauce darkens.",
        "",
        "4. ADD THE EGUSI",
        "Sprinkle "
        + measure(2, "cup", "cups")
        + " ground egusi (melon seeds) over the sauce "
        "in small lumps. Do not stir yet. "
        "Cover and cook on low heat for 10 minutes "
        "so the egusi sets into soft curds, "
        "then stir gently once.",
        "",
        "5. SIMMER THE SOUP",
        "Add the cooked meat with its stock, "
        "the remaining "
        + measure(2, "cup", "cups")
        + " beef or chicken stock, "
        + qty(1)
        + " medium dry fish, washed and broken "
        "into chunks, "
        + measure(4, "tablespoon", "tablespoons")
        + " ground crayfish, and "
        + measure(2, "tablespoon", "tablespoons")
        + " locust beans (iru). "
        "Add more seasoning cubes (Maggi or Knorr) "
        "and salt only as needed, according to taste. "
        "Stir gently, cover, and simmer on low heat "
        "until the soup thickens and the oil rises "
        "to the top. Add a little hot water "
        "if it gets too thick.",
        "",
        "6. ADD THE VEGETABLES",
        "Add "
        + measure(4, "cup", "cups")
        + " chopped spinach or ugu (pumpkin) leaves "
        "and stir in. Cook uncovered for 5 minutes "
        "so the leaves stay green and tender.",
        "",
        "7. TASTE AND SERVE",
        "Taste and adjust salt or pepper. "
        "Turn off the heat, let it rest "
        "for 5 minutes, and serve hot.",
        "",
        "NOTES",
        "Serve with pounded yam, eba, fufu, or amala. "
        "Seasoning cubes, crayfish, and dry fish "
        "are all salty, so taste before adding "
        "more salt. For smoother egusi curds, "
        "avoid stirring until the egusi has set. "
        "If you prefer a thinner soup, add "
        "a little hot water at any point while "
        "simmering. Bitterleaf (washed well) "
        "can replace spinach or ugu.",
    ]

    return "\n".join(lines).strip()


def build_recipe_reply_unformatted(message):
    """Return the approved recipe or ask for a quantity."""

    recipe_name = identify_recipe(message)

    if recipe_name is None:
        return None

    # Party jollof must use the structured recipe.
    # Never send it to Groq for recipe generation.
    if recipe_name == "jollof rice":
        quantity = extract_rice_quantity(message)

        if quantity is None:
            return (
                "How many people are you cooking for, "
                "or how many cups of rice do you want to cook?"
            )

        return build_party_jollof(
            cups=quantity["cups"],
            people=quantity["people"],
        )

    
    # Nigerian White Rice: accept cups or people.
    if recipe_name == "white rice":
        quantity = extract_rice_quantity(message)

        if quantity is None:
            return (
                "How many people are you cooking for, "
                "or how many cups of rice do you want to cook?"
            )

        return build_white_rice(
            cups=quantity["cups"],
            people=quantity["people"],
        )
    
    # Nigerian Fried Rice: accept cups or people.
    if recipe_name == "nigerian fried rice":
        quantity = extract_rice_quantity(message)

        if quantity is None:
            return (
                "How many people are you cooking for, "
                "or how many cups of rice do you want to cook?"
            )

        return build_fried_rice(
            cups=quantity["cups"],
            people=quantity["people"],
        )

    
    # Nigerian Egusi Soup: use the approved recipe.
    if recipe_name == "egusi soup":
        quantity = extract_rice_quantity(message)

        if (
            quantity is None
            or quantity["requested_by"] != "cups"
        ):
            return (
                "How many cups of ground egusi "
                "do you want to cook? "
                "The original recipe uses 2 cups."
            )

        return build_egusi_soup(
            cups=quantity["cups"]
        )



    # Other approved recipes retain their existing logic.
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
            lines.append(
                "- " + format_ingredient(
                    name,
                    amount * factor,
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
        "How do I cook party jollof rice?",
        "How do I cook party jollof rice for 6 people?",
        "Cook 6 cups of party jollof rice",
        "How do I prepare fried rice for 6 people?",
        "Give me an egusi soup recipe for 5 people",
    ]

    for test in tests:
        print("=" * 55)
        print("REQUEST:", test)
        print()
        print(build_recipe_reply(test))
        print()


import re


def format_recipe_oil(text):
    """Convert only cooking-oil quantities to mL."""

    if text is None:
        return None

    oil_names = (
        r"(?:vegetable oil or palm oil|"
        r"palm oil or vegetable oil|"
        r"vegetable or palm oil|"
        r"palm or vegetable oil|"
        r"vegetable oil|palm oil)"
    )

    spoon = r"(\d+(?:\.\d+)?)\s*(?:tablespoons?|tbsp\.?)"

    def to_ml(value):
        return f"{float(value) * 15:g} mL"

    def convert_line(line):
        # Example: Palm oil: 16 tablespoons
        pattern_after = (
            rf"({oil_names})(\s*:\s*){spoon}"
        )

        line = re.sub(
            pattern_after,
            lambda m: (
                f"{m.group(1)}{m.group(2)}"
                f"{to_ml(m.group(3))}"
            ),
            line,
            flags=re.IGNORECASE,
        )

        # Example: Heat 16 tablespoons palm oil
        pattern_before = (
            rf"{spoon}(\s+)({oil_names})"
        )

        line = re.sub(
            pattern_before,
            lambda m: (
                f"{to_ml(m.group(1))}"
                f"{m.group(2)}{m.group(3)}"
            ),
            line,
            flags=re.IGNORECASE,
        )

        return line

    return "\n".join(
        convert_line(line)
        for line in text.split("\n")
    )



def build_recipe_reply(message):
    """Return approved recipes with oil displayed in mL."""

    recipe = build_recipe_reply_unformatted(message)

    if recipe is None:
        return None

    return format_recipe_oil(recipe)
