from django.conf import settings
from django.test import SimpleTestCase

class DebugSettingTests(SimpleTestCase):
    def test_debug_is_a_bool(self):
        self.assertIsInstance(settings.DEBUG, bool)
