import unittest

from app import boxes, receipt


class Smoke(unittest.TestCase):
    def test_full_box(self):
        self.assertEqual(boxes(4), 1)

    def test_receipt(self):
        self.assertEqual(receipt(8), "USD 0.08")
