import unittest
from src.preprocess import normalize, candidates, references

class PreprocessingTests(unittest.TestCase):
    def test_legal_meaning(self):
        self.assertEqual(normalize('إِلْغَاء الحُكْمـ'), 'الغاء الحكم')
        self.assertIn('لا', candidates('لا يجوز فسخ العقد'))
        self.assertNotEqual(normalize('حجة'), normalize('حجه'))
    def test_boundaries(self):
        self.assertNotIn('علي', candidates('على العقد'))
        self.assertNotIn('عقد العمل', candidates('عقد في العمل'))
        self.assertNotIn('عقد العمل', candidates('عقد، العمل'))
        self.assertIn('عقد العمل', candidates('عقد العمل'))
    def test_reference_phrases(self):
        self.assertEqual(references('إلغاء القرار - تعويض .'), ['الغاء القرار','تعويض'])

if __name__=='__main__':
    unittest.main()
