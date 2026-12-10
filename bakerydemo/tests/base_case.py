"""Shared fixture loading for the behaviour-pinning tests.

These tests describe what visitors and editors can do on the site. They must
pass on the 2022 original and stay green, with unchanged expectations, on every
later version (see CLAUDE.md "verification rules").
"""
import atexit
import os
import shutil
import tempfile

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase, override_settings

from wagtail.core.models import Page, Site

_MEDIA = tempfile.mkdtemp(prefix='bakerydemo-test-media-')
atexit.register(shutil.rmtree, _MEDIA, ignore_errors=True)
_FIXTURES = os.path.join(settings.PROJECT_DIR, 'base', 'fixtures')


@override_settings(MEDIA_ROOT=_MEDIA, DEFAULT_FILE_STORAGE='django.core.files.storage.FileSystemStorage')
class SiteTestCase(TestCase):
    """Loads the example site (same steps as `load_initial_data`) once per class."""

    @classmethod
    def setUpTestData(cls):
        shutil.copytree(os.path.join(_FIXTURES, 'media'), _MEDIA, dirs_exist_ok=True)
        Site.objects.filter(hostname='localhost').delete()
        Page.objects.filter(title='Welcome to your new Wagtail site!').delete()
        call_command('loaddata', os.path.join(_FIXTURES, 'bakerydemo.json'), verbosity=0)
        call_command('update_index', verbosity=0)
