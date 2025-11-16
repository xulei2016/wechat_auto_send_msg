import unittest
import importlib.util

spec = importlib.util.spec_from_file_location('validators', 'src/utils/validators.py')
validators = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validators)

class TestValidators(unittest.TestCase):
    def test_valid_url(self):
        self.assertTrue(validators.is_valid_wework_url('https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=abc'))

    def test_invalid_url(self):
        self.assertFalse(validators.is_valid_wework_url('http://example.com'))
        self.assertFalse(validators.is_valid_wework_url(''))

if __name__ == '__main__':
    unittest.main()
