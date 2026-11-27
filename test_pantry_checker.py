
import unittest

from pantry_checker import (
    canonical_name,
    compare_pantry,
    format_pantry_report,
)


class PantryCheckerTests(unittest.TestCase):

    def test_known_aliases(self):
        self.assertEqual(
            canonical_name("Tatashe"),
            canonical_name("Red bell peppers"),
        )

        self.assertEqual(
            canonical_name("Ata rodo"),
            canonical_name("Scotch bonnet peppers"),
        )

    def test_different_oils_are_not_substituted(self):
        self.assertNotEqual(
            canonical_name("Palm oil"),
            canonical_name("Vegetable oil"),
        )

    def test_green_beans_not_dry_beans(self):
        self.assertNotEqual(
            canonical_name("Green beans"),
            canonical_name("Beans"),
        )

    def test_compare_recipe_with_pantry(self):
        ingredients = [
            "Long-grain parboiled rice",
            "Tomato paste",
            "Tatashe",
            "Scotch bonnet peppers",
            "Vegetable oil",
        ]

        pantry = [
            {"name": "Rice", "quantity": "6 cups"},
            {"name": "Tomato paste", "quantity": "1 tin"},
            {"name": "Red bell peppers", "quantity": "3"},
        ]

        result = compare_pantry(
            ingredients,
            pantry,
        )

        self.assertEqual(result["available_count"], 3)
        self.assertEqual(result["missing_count"], 2)

        self.assertEqual(
            [
                item["ingredient"]
                for item in result["missing"]
            ],
            [
                "Scotch bonnet peppers",
                "Vegetable oil",
            ],
        )

        report = format_pantry_report(result)

        self.assertIn("Tatashe", report)
        self.assertIn("Vegetable oil", report)
        self.assertIn(
            "Pantry quantities have not been verified",
            report,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
