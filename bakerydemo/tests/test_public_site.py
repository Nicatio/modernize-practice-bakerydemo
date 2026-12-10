import re

from django.core import mail
from django.urls import reverse

from wagtail.models import Page

from bakerydemo.base.models import FormPage, HomePage
from bakerydemo.blog.models import BlogIndexPage, BlogPage
from bakerydemo.breads.models import BreadPage, BreadsIndexPage
from bakerydemo.locations.models import LocationPage

from .base_case import SiteTestCase
from .traceability import covers, test_id


def live_pages():
    return Page.objects.live().exclude(depth=1).specific()


class PageServingTests(SiteTestCase):
    @test_id("T-OPS-001-FUNC-001")
    @covers("F-OPS-001")
    def test_site_has_expected_page_inventory(self):
        counts = {}
        for page in live_pages():
            counts[type(page).__name__] = counts.get(type(page).__name__, 0) + 1
        self.assertEqual(counts, {
            'HomePage': 1, 'StandardPage': 1, 'GalleryPage': 1, 'FormPage': 1,
            'BreadsIndexPage': 1, 'BreadPage': 11,
            'LocationsIndexPage': 1, 'LocationPage': 6,
            'BlogIndexPage': 1, 'BlogPage': 6,
        })

    @test_id("T-PAGE-001-FUNC-004")
    @covers("F-HOME-001", "F-HOME-003", "F-PAGE-001", "F-PAGE-002", "F-BREAD-001", "F-BREAD-003", "F-BLOG-001", "F-BLOG-004", "F-LOCATION-001", "F-LOCATION-002", "F-GALLERY-001", "F-FORM-001")
    def test_every_live_page_renders(self):
        for page in live_pages():
            with self.subTest(url=page.url, type=type(page).__name__):
                response = self.client.get(page.url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, page.title.replace('&', '&amp;'), status_code=200, html=False)

    @test_id("T-NAV-001-FUNC-008")
    @covers("F-NAV-001", "F-PAGE-001", "F-BREAD-001", "F-BLOG-001", "F-LOCATION-001", "F-GALLERY-001", "F-FORM-001")
    def test_known_urls(self):
        for url in ['/', '/about/', '/breads/', '/breads/bagel/', '/blog/', '/blog/wild-yeast/',
                    '/locations/', '/locations/london/', '/gallery/', '/contact-us/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    @test_id("T-NAV-007-FUNC-001")
    @covers("F-NAV-007")
    def test_unknown_url_is_404(self):
        self.assertEqual(self.client.get('/nonexistent/').status_code, 404)

    @test_id("T-HOME-001-FUNC-001")
    @covers("F-HOME-001")
    def test_home_page(self):
        response = self.client.get('/')
        self.assertContains(response, 'Welcome to the Wagtail Bakery!')
        self.assertIsInstance(response.context['page'], HomePage)

    @test_id("T-NAV-001-FUNC-001")
    @covers("F-NAV-001")
    def test_main_menu_links_to_top_sections(self):
        html = self.client.get('/').content.decode()
        for href in ['/breads/', '/locations/', '/blog/', '/gallery/', '/about/', '/contact-us/']:
            with self.subTest(href=href):
                self.assertIn('href="%s"' % href, html)

    @test_id("T-NAV-002-FUNC-001")
    @covers("F-NAV-002")
    def test_main_menu_shows_child_pages_in_a_dropdown(self):
        # The example data has no sub-menu, so mark two bread pages "show in menus".
        Page.objects.filter(slug__in=['arepa', 'bagel']).update(show_in_menus=True)
        html = self.client.get('/').content.decode()
        self.assertIn('has-submenu', html)
        submenu = re.search(r'<ul class="dropdown-menu"[^>]*>(.*?)</ul>', html, re.S)
        self.assertIsNotNone(submenu, 'no dropdown list rendered')
        self.assertEqual(re.findall(r'href="([^"]+)"', submenu.group(1)), ['/breads/arepa/', '/breads/bagel/'])
        # the parent link stays clickable and the caret toggles the list (Bootstrap data attribute)
        self.assertIn('href="/breads/" class="allow-toggle"', html)
        self.assertRegex(html, r'class="caret-custom dropdown-toggle" data-(bs-)?toggle="dropdown"')

    @test_id("T-NAV-003-FUNC-001")
    @covers("F-NAV-003", "F-NAV-004")
    def test_inner_page_has_breadcrumbs_and_footer(self):
        response = self.client.get('/breads/bagel/')
        self.assertContains(response, 'href="/breads/"')
        self.assertContains(response, 'Bagel')
        self.assertContains(response, 'footer')

    @test_id("T-NAV-008-FUNC-001")
    @covers("F-NAV-008", "F-PAGE-003")
    def test_sitemap_lists_every_live_page(self):
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)
        locs = re.findall(r'<loc>([^<]+)</loc>', response.content.decode())
        self.assertEqual(len(locs), live_pages().count())
        for page in live_pages():
            self.assertTrue(any(loc.endswith(page.url) for loc in locs), page.url)

    @test_id("T-NAV-005-FUNC-001")
    @covers("F-NAV-005")
    def test_header_search_form(self):
        response = self.client.get('/')
        self.assertContains(response, 'action="/search"')
        self.assertContains(response, 'name="q"')


class BreadsTests(SiteTestCase):
    @test_id("T-BREAD-001-FUNC-001")
    @covers("F-BREAD-001")
    def test_index_lists_all_breads_on_one_page(self):
        index = BreadsIndexPage.objects.get()
        response = self.client.get(index.url)
        self.assertEqual(list(response.context['breads']), list(index.get_breads()))
        self.assertEqual(response.context['breads'].paginator.count, 11)
        for bread in BreadPage.objects.live():
            self.assertContains(response, bread.url)

    @test_id("T-BREAD-002-FUNC-008")
    @covers("F-BREAD-002")
    def test_pagination_edge_cases_still_render(self):
        for query in ['?page=2', '?page=99', '?page=abc', '?page=0']:
            with self.subTest(query=query):
                self.assertEqual(self.client.get('/breads/' + query).status_code, 200)

    @test_id("T-BREAD-003-FUNC-001")
    @covers("F-BREAD-003")
    def test_bread_detail_shows_origin_type_and_ingredients(self):
        bread = BreadPage.objects.get(slug='bagel')
        response = self.client.get(bread.url)
        self.assertEqual(response.context['page'].pk, bread.pk)
        if bread.origin:
            self.assertContains(response, bread.origin.title)
        if bread.bread_type:
            self.assertContains(response, bread.bread_type.title)
        for ingredient in bread.ingredients.all():
            self.assertContains(response, ingredient.name)


class BlogTests(SiteTestCase):
    def setUp(self):
        self.index = BlogIndexPage.objects.get()

    @test_id("T-BLOG-001-FUNC-001")
    @covers("F-BLOG-001")
    def test_posts_listed_newest_first(self):
        response = self.client.get(self.index.url)
        expected = list(BlogPage.objects.live().order_by('-date_published'))
        self.assertEqual(list(response.context['posts']), expected)
        self.assertEqual(len(expected), 6)

    @test_id("T-BLOG-004-FUNC-001")
    @covers("F-BLOG-004", "F-BLOG-002")
    def test_post_shows_tags(self):
        post = BlogPage.objects.get(slug='wild-yeast')
        response = self.client.get(post.url)
        for tag in post.get_tags:
            self.assertContains(response, tag.name)

    @test_id("T-BLOG-003-FUNC-001")
    @covers("F-BLOG-003")
    def test_tag_archive_filters_posts(self):
        response = self.client.get(self.index.url + 'tags/baking/')
        self.assertEqual(response.status_code, 200)
        posts = list(response.context['posts'])
        self.assertTrue(posts)
        self.assertLess(len(posts), 6)
        for post in posts:
            self.assertIn('baking', [t.slug for t in post.get_tags])
        for post in set(BlogPage.objects.live()) - set(posts):
            self.assertNotIn('baking', [t.slug for t in post.get_tags])

    @test_id("T-BLOG-003-FUNC-004")
    @covers("F-BLOG-003", "F-NAV-006")
    def test_unknown_or_empty_tag_redirects_to_index(self):
        for path in ['tags/', 'tags/no-such-tag/']:
            with self.subTest(path=path):
                response = self.client.get(self.index.url + path)
                self.assertRedirects(response, self.index.url, fetch_redirect_response=False)


class LocationTests(SiteTestCase):
    @test_id("T-LOCATION-002-FUNC-001")
    @covers("F-LOCATION-002", "F-LOCATION-003")
    def test_location_detail_context_and_hours(self):
        location = LocationPage.objects.get(slug='london')
        response = self.client.get(location.url)
        self.assertEqual(response.status_code, 200)
        lat, long_ = location.lat_long.split(',')
        self.assertEqual(response.context['lat'], lat)
        self.assertEqual(response.context['long'], long_)
        self.assertContains(response, location.address.split('\n')[0].strip()[:20])
        self.assertTrue(location.operating_hours.exists())

    @test_id("T-LOCATION-001-FUNC-004")
    @covers("F-LOCATION-001", "F-LOCATION-002")
    def test_every_location_renders(self):
        for location in LocationPage.objects.live():
            with self.subTest(location=location.slug):
                self.assertEqual(self.client.get(location.url).status_code, 200)


class GalleryTests(SiteTestCase):
    @test_id("T-GALLERY-001-FUNC-001")
    @covers("F-GALLERY-001")
    def test_gallery_shows_images_of_its_collection(self):
        from bakerydemo.base.models import GalleryPage
        from wagtail.images.models import Image
        gallery = GalleryPage.objects.get()
        response = self.client.get(gallery.url)
        self.assertEqual(response.status_code, 200)
        count = Image.objects.filter(collection=gallery.collection).count()
        self.assertGreater(count, 0)
        self.assertGreaterEqual(response.content.decode().count('<img'), count)


class SearchTests(SiteTestCase):
    @test_id("T-SEARCH-001-FUNC-001")
    @covers("F-SEARCH-001")
    def test_search_finds_content_and_echoes_query(self):
        response = self.client.get('/search/', {'q': 'bread'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['search_query'], 'bread')
        results = list(response.context['search_results'])
        self.assertGreater(len(results), 0)
        for page in results:
            self.assertTrue(page.live)
        self.assertContains(response, 'bread')

    @test_id("T-SEARCH-001-FUNC-010")
    @covers("F-SEARCH-001")
    def test_search_is_limited_to_content_types(self):
        results = list(self.client.get('/search/', {'q': 'bread'}).context['search_results'])
        allowed = {BlogPage, BreadPage, LocationPage}
        self.assertTrue({type(p.specific) for p in results} <= allowed)

    @test_id("T-SEARCH-003-FUNC-001")
    @covers("F-SEARCH-003")
    def test_search_without_query_or_hits(self):
        self.assertEqual(len(self.client.get('/search/').context['search_results']), 0)
        self.assertEqual(len(self.client.get('/search/', {'q': 'zzzzqqqq'}).context['search_results']), 0)

    @test_id("T-SEARCH-002-FUNC-007")
    @covers("F-SEARCH-002")
    def test_search_pagination_edge_cases(self):
        for page in ['1', '2', '99', 'abc']:
            with self.subTest(page=page):
                response = self.client.get('/search/', {'q': 'bread', 'page': page})
                self.assertEqual(response.status_code, 200)

    @test_id("T-SEARCH-004-FUNC-001")
    @covers("F-SEARCH-004")
    def test_search_records_query_hit(self):
        from wagtail.contrib.search_promotions.models import Query
        self.client.get('/search/', {'q': 'sourdough-test'})
        self.assertEqual(Query.get('sourdough-test').daily_hits.count(), 1)


class ContactFormTests(SiteTestCase):
    VALID = {'subject': 'Hello', 'your_name': 'Kim', 'your_email': 'kim@example.com',
             'purpose': 'Comment', 'body': 'Great bread'}

    @test_id("T-FORM-001-FUNC-001")
    @covers("F-FORM-001")
    def test_form_renders_all_fields(self):
        response = self.client.get('/contact-us/')
        for name in self.VALID:
            self.assertContains(response, 'name="%s"' % name)

    @test_id("T-FORM-002-FUNC-001")
    @covers("F-FORM-002")
    def test_valid_submission_stores_and_shows_thanks(self):
        from wagtail.contrib.forms.models import FormSubmission
        page = FormPage.objects.get()
        before = FormSubmission.objects.filter(page=page).count()
        response = self.client.post(page.url, self.VALID)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(FormSubmission.objects.filter(page=page).count(), before + 1)
        self.assertTemplateUsed(response, 'base/form_page_landing.html')

    @test_id("T-FORM-003-FUNC-001")
    @covers("F-FORM-003")
    def test_invalid_submission_is_rejected_with_errors(self):
        from wagtail.contrib.forms.models import FormSubmission
        page = FormPage.objects.get()
        before = FormSubmission.objects.filter(page=page).count()
        response = self.client.post(page.url, dict(self.VALID, your_email='not-an-email', subject=''))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateNotUsed(response, 'base/form_page_landing.html')
        self.assertEqual(FormSubmission.objects.filter(page=page).count(), before)
        self.assertTrue(response.context['form'].errors)
        self.assertEqual(len(mail.outbox), 0)
