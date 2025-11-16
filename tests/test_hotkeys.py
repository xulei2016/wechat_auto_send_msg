import unittest
import importlib.util

spec = importlib.util.spec_from_file_location('hotkeys', 'src/utils/hotkeys.py')
hotkeys = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hotkeys)

class TestHotkeys(unittest.TestCase):
    def test_parse_ctrl_shift_s(self):
        mod, vk = hotkeys.parse_hotkey('Ctrl+Shift+S')
        self.assertTrue(mod & 0x0002)
        self.assertTrue(mod & 0x0004)
        self.assertEqual(vk, ord('S'))

    def test_parse_ctrl_shift_p(self):
        mod, vk = hotkeys.parse_hotkey('Ctrl+Shift+P')
        self.assertTrue(mod & 0x0002)
        self.assertTrue(mod & 0x0004)
        self.assertEqual(vk, ord('P'))

if __name__ == '__main__':
    unittest.main()
