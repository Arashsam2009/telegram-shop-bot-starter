import json
import tempfile
import unittest
from pathlib import Path

from app.catalog import Catalog, Product, format_toman, load_catalog

SAMPLE = [
    {"id": "notebook", "name": "دفتر یادداشت", "price": 120000, "stock": 5},
    {"id": "pen", "name": "خودکار", "price": 45000, "description": "آبی"},
]


class CatalogTests(unittest.TestCase):
    def _write_catalog(self, data) -> Path:
        tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", encoding="utf-8", delete=False
        )
        json.dump(data, tmp, ensure_ascii=False)
        tmp.close()
        self.addCleanup(Path(tmp.name).unlink, missing_ok=True)
        return Path(tmp.name)

    def test_load_catalog_from_json(self):
        catalog = load_catalog(self._write_catalog(SAMPLE))
        self.assertEqual(len(catalog), 2)
        self.assertEqual(catalog.get("notebook").price, 120000)
        self.assertEqual(catalog.get("pen").description, "آبی")
        self.assertIsNone(catalog.get("missing"))
        self.assertEqual(
            [p.id for p in catalog.list_products()], ["notebook", "pen"]
        )

    def test_sample_catalog_in_repo_loads(self):
        repo_root = Path(__file__).resolve().parents[1]
        catalog = load_catalog(repo_root / "data" / "products.json")
        self.assertGreaterEqual(len(catalog), 3)
        for product in catalog:
            self.assertGreater(product.price, 0)

    def test_duplicate_ids_are_rejected(self):
        with self.assertRaises(ValueError):
            Catalog([Product("a", "الف", 100), Product("a", "ب", 200)])

    def test_invalid_products_are_rejected(self):
        with self.assertRaises(ValueError):
            Product("", "بدون کد", 100)
        with self.assertRaises(ValueError):
            Product("x", "قیمت منفی", -1)
        with self.assertRaises(ValueError):
            Product.from_dict({"id": "x", "name": "بدون قیمت"})

    def test_non_list_catalog_is_rejected(self):
        with self.assertRaises(ValueError):
            load_catalog(self._write_catalog({"id": "x"}))

    def test_format_toman(self):
        self.assertEqual(format_toman(120000), "120,000 تومان")
        self.assertEqual(format_toman(0), "0 تومان")


if __name__ == "__main__":
    unittest.main()
