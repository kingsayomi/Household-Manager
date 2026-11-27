
"""Regression tests for approved Nigerian household recipes."""

import unittest

from recipe_engine import (
    identify_recipe,
    build_recipe_reply,
    extract_rice_quantity,
)


class RecipeTests(unittest.TestCase):

    def test_natural_language(self):
        cases = {
            "Teach me how to cook fried rice":
                "nigerian fried rice",
            "I want to prepare egusi soup":
                "egusi soup",
            "How do I make party jollof rice?":
                "jollof rice",
            "Teach me to cook Nigerian white rice":
                "white rice",
            "I need a beans porridge recipe":
                "ewa riro",
        }

        for request, expected in cases.items():
            with self.subTest(request=request):
                self.assertEqual(
                    identify_recipe(request),
                    expected,
                )

    def test_shopping_is_not_recipe(self):
        self.assertIsNone(
            identify_recipe(
                "Add fried rice to my shopping list"
            )
        )

    def test_missing_quantity(self):
        response = build_recipe_reply(
            "How do I cook party jollof rice?"
        )

        self.assertIn(
            "How many people",
            response,
        )

    def test_cup_quantity(self):
        quantity = extract_rice_quantity(
            "I want to cook 6 cups of jollof rice"
        )

        self.assertEqual(quantity["cups"], 6)
        self.assertEqual(
            quantity["requested_by"],
            "cups",
        )

    def test_serving_quantity(self):
        quantity = extract_rice_quantity(
            "Cook jollof rice for 8 people"
        )

        self.assertEqual(quantity["cups"], 8)
        self.assertEqual(quantity["people"], 8)

    def test_party_jollof(self):
        response = build_recipe_reply(
            "Cook 6 cups of party jollof rice"
        )

        for expected in [
            "Nigerian Party Jollof Rice",
            "6 cups",
            "16 tablespoons",
            "4 cups chicken or beef stock",
            "Blend the pepper base",
        ]:
            self.assertIn(
                expected.lower(),
                response.lower(),
            )

        for unwanted in [
            "smoked paprika",
            "garlic",
            "soy sauce",
        ]:
            self.assertNotIn(
                unwanted,
                response.lower(),
            )

    def test_white_rice(self):
        response = build_recipe_reply(
            "Cook 6 cups of white rice"
        )

        self.assertIn(
            "Sieve and drain",
            response,
        )

        self.assertIn(
            "12 cups",
            response,
        )

    def test_fried_rice(self):
        response = build_recipe_reply(
            "Cook 6 cups of Nigerian fried rice"
        )

        self.assertIn(
            "300 mL",
            response,
        )

        self.assertIn(
            "450 g",
            response,
        )

        self.assertIn(
            "COMBINE AND FINISH",
            response,
        )

    def test_egusi(self):
        response = build_recipe_reply(
            "Cook 4 cups of egusi soup"
        )

        self.assertIn(
            "16 tablespoons",
            response,
        )

        self.assertIn(
            "to taste",
            response.lower(),
        )

        self.assertIn(
            "DO NOT STIR",
            response.upper(),
        )

    def test_beans(self):
        response = build_recipe_reply(
            "Cook beans for 8 people"
        )

        self.assertIn(
            "1.08 kg",
            response,
        )

        self.assertIn(
            "Parboil the beans",
            response,
        )

        self.assertIn(
            "Add palm oil",
            response,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
