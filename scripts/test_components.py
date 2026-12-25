import unittest

from components import rewrite

PAGES = {"README.md": "overview.md", "docs/design.md": "design.md"}
GITHUB = "https://github.com/marshalyard/pointsman/blob/main/"


def run(text, source):
    return rewrite(text, source, PAGES, "pointsman")


class Rewrite(unittest.TestCase):
    def test_a_link_to_another_page_in_the_book_points_at_that_page(self):
        self.assertEqual(run("[d](docs/design.md)", "README.md"), "[d](design.md)")
        self.assertEqual(run("[r](../README.md#later)", "docs/design.md"), "[r](overview.md#later)")

    def test_a_link_to_any_other_file_points_at_github(self):
        self.assertEqual(run("[e](pointsman.example.yaml)", "README.md"), f"[e]({GITHUB}pointsman.example.yaml)")
        self.assertEqual(run("[c](../src/config.rs)", "docs/design.md"), f"[c]({GITHUB}src/config.rs)")

    def test_full_addresses_and_anchors_are_left_alone(self):
        text = "[a](https://example.com/x.md) [b](#reload) [c](mailto:a@example.com)"
        self.assertEqual(run(text, "README.md"), text)


if __name__ == "__main__":
    unittest.main()
