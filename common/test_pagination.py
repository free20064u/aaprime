from django.test import RequestFactory, SimpleTestCase

from .pagination import PAGE_SIZE, paginate, pagination_query


class PaginationTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_paginate_returns_ten_items_per_page(self):
        page = paginate(self.factory.get("/", {"page": 2}), list(range(25)))

        self.assertEqual(PAGE_SIZE, 10)
        self.assertEqual(page.number, 2)
        self.assertEqual(list(page.object_list), list(range(10, 20)))
        self.assertEqual(page.paginator.count, 25)

    def test_paginate_uses_first_page_for_an_invalid_page_number(self):
        page = paginate(self.factory.get("/", {"page": "invalid"}), list(range(12)))

        self.assertEqual(page.number, 1)

    def test_pagination_query_excludes_page_and_blank_params(self):
        request = self.factory.get("/", {"q": "water", "page": "2", "empty": ""})

        self.assertEqual(pagination_query(request), "q=water")