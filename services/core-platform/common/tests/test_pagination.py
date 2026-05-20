"""Tests del StandardPagination."""

from __future__ import annotations

from django.test import SimpleTestCase
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from common.pagination import StandardPagination


class StandardPaginationTests(SimpleTestCase):
    def setUp(self):
        self.pag = StandardPagination()
        self.factory = APIRequestFactory()

    def _req(self, url: str) -> Request:
        return Request(self.factory.get(url))

    def test_defaults(self):
        self.assertEqual(self.pag.page_size, 20)
        self.assertEqual(self.pag.page_size_query_param, "page_size")
        self.assertEqual(self.pag.max_page_size, 200)

    def test_respeta_page_size_query_param(self):
        request = self._req("/?page_size=5")
        size = self.pag.get_page_size(request)
        self.assertEqual(size, 5)

    def test_aplica_max_page_size(self):
        request = self._req("/?page_size=999")
        self.assertEqual(self.pag.get_page_size(request), 200)
