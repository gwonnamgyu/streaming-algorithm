import unittest
from stream import Bloom,CMS

class TestStream(unittest.TestCase):
    def test_repeat(self):
        b=Bloom(17,4)
        c=CMS(29,3)
        self.assertFalse(b.contains(b'x'))
        self.assertEqual(c.estimate(b'x'),0)
        for _ in range(9):
            b.add(b'x')
            c.add(b'x')
        self.assertTrue(b.contains(b'x'))
        self.assertEqual(c.estimate(b'x'),9)

    def test_forced_collisions(self):
        b=Bloom(1,1)
        c=CMS(1,3)
        for token in (b'a',b'b'):
            b.add(token)
            c.add(token)
        self.assertTrue(b.contains(b'absent'))
        self.assertEqual(c.estimate(b'a'),2)

    def test_dimensions(self):
        for cls in (Bloom,CMS):
            with self.assertRaises(ValueError):
                cls(0,4)
