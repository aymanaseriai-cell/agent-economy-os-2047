"""Review-only regression for explicit JSON resource limits."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'buyer-gate'))
from check import strict_json, MAX_JSON_NUMBER_CHARS, MAX_JSON_DEPTH

class Limits(unittest.TestCase):
    def test_decimal_boundary(self):
        self.assertEqual(strict_json('0.'+'0'*(MAX_JSON_NUMBER_CHARS-2)), 0)
        with self.assertRaises(ValueError):
            strict_json('0.'+'0'*(MAX_JSON_NUMBER_CHARS-1))
    def test_integer_boundary(self):
        self.assertIsInstance(strict_json('1'*MAX_JSON_NUMBER_CHARS), int)
        with self.assertRaises(ValueError):
            strict_json('1'*(MAX_JSON_NUMBER_CHARS+1))
    def test_array_depth(self):
        n=MAX_JSON_DEPTH-1
        strict_json('['*n+'0'+']'*n)
        with self.assertRaises(ValueError):
            strict_json('['*(n+1)+'0'+']'*(n+1))
    def test_object_depth(self):
        n=MAX_JSON_DEPTH-1
        strict_json('{"x":'*n+'0'+'}'*n)
        with self.assertRaises(ValueError):
            strict_json('{"x":'*(n+1)+'0'+'}'*(n+1))
    def test_large_but_exact_decimal(self):
        self.assertEqual(strict_json('1e309'), strict_json('10e308'))
        self.assertNotEqual(strict_json('1e-400'), strict_json('0.0'))
