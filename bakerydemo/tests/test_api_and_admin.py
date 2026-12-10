from django.contrib.auth import get_user_model

from .base_case import SiteTestCase
from .traceability import covers, test_id


class ApiTests(SiteTestCase):
    @test_id("T-API-001-FUNC-001")
    @covers("F-API-001")
    def test_pages_endpoint(self):
        data = self.client.get('/api/v2/pages/').json()
        self.assertEqual(data['meta']['total_count'], 30)
        item = data['items'][0]
        self.assertEqual(set(item), {'id', 'meta', 'title'})
        self.assertEqual(set(item['meta']),
                         {'type', 'detail_url', 'html_url', 'slug', 'first_published_at', 'locale'})

    @test_id("T-API-001-FUNC-002")
    @covers("F-API-001")
    def test_type_filter_and_detail(self):
        data = self.client.get('/api/v2/pages/', {'type': 'breads.BreadPage'}).json()
        self.assertEqual(data['meta']['total_count'], 11)
        detail = self.client.get('/api/v2/pages/%d/' % data['items'][0]['id']).json()
        self.assertEqual(detail['meta']['type'], 'breads.BreadPage')
        self.assertEqual(detail['title'], data['items'][0]['title'])

    @test_id("T-API-001-FUNC-010")
    @covers("F-API-001")
    def test_limit_cap(self):
        response = self.client.get('/api/v2/pages/', {'limit': 100})
        self.assertEqual(response.status_code, 400)

    @test_id("T-API-002-FUNC-001")
    @covers("F-API-002")
    def test_images_and_documents(self):
        self.assertEqual(self.client.get('/api/v2/images/').json()['meta']['total_count'], 37)
        self.assertEqual(self.client.get('/api/v2/documents/').json()['meta']['total_count'], 0)


class AdminTests(SiteTestCase):
    """Editor-facing features: log in, browse, edit, and the custom menus."""

    def setUp(self):
        user = get_user_model().objects.get(is_superuser=True)
        self.client.force_login(user)

    @test_id("T-ADMIN-001-FUNC-001")
    @covers("F-ADMIN-001")
    def test_login_page_is_public(self):
        self.client.logout()
        self.assertEqual(self.client.get('/admin/login/').status_code, 200)
        self.assertEqual(self.client.get('/admin/').status_code, 302)

    @test_id("T-ADMIN-002-FUNC-001")
    @covers("F-ADMIN-002")
    def test_dashboard_and_page_explorer(self):
        self.assertEqual(self.client.get('/admin/').status_code, 200)
        self.assertEqual(self.client.get('/admin/pages/').status_code, 200)

    @test_id("T-ADMIN-002-FUNC-002")
    @covers("F-ADMIN-002")
    def test_edit_form_opens_for_every_page_type(self):
        from wagtail.models import Page
        seen = set()
        for page in Page.objects.exclude(depth=1).specific():
            if type(page) in seen:
                continue
            seen.add(type(page))
            with self.subTest(type=type(page).__name__):
                self.assertEqual(self.client.get('/admin/pages/%d/edit/' % page.pk).status_code, 200)
        self.assertEqual(len(seen), 10)

    @test_id("T-ADMIN-005-FUNC-001")
    @covers("F-ADMIN-005")
    def test_custom_menus_present(self):
        html = self.client.get('/admin/').content.decode()
        self.assertIn('Bread Categories', html)
        self.assertIn('Bakery Misc', html)

    @test_id("T-ADMIN-005-FUNC-002")
    @covers("F-ADMIN-005")
    def test_registered_list_screens(self):
        for url in ['/admin/breads/breadingredient/', '/admin/breads/breadtype/', '/admin/breads/country/',
                    '/admin/base/people/', '/admin/base/footertext/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    @test_id("T-ADMIN-007-FUNC-003")
    @covers("F-ADMIN-007", "F-ADMIN-008")
    def test_images_and_search_promotions_screens(self):
        for url in ['/admin/images/', '/admin/documents/', '/admin/redirects/', '/admin/sites/',
                    '/admin/forms/', '/admin/snippets/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)
