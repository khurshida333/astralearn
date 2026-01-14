"""
Custom pagination classes for API responses
"""
from rest_framework.pagination import PageNumberPagination, CursorPagination
from rest_framework.response import Response
from django.conf import settings
from collections import OrderedDict


class StandardResultsSetPagination(PageNumberPagination):
    """
    Standard pagination with page numbers
    """
    page_size = getattr(settings, 'PAGE_SIZE', 20)
    page_size_query_param = 'page_size'
    max_page_size = 100
    
    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('success', True),
            ('pagination', OrderedDict([
                ('count', self.page.paginator.count),
                ('next', self.get_next_link()),
                ('previous', self.get_previous_link()),
                ('page', self.page.number),
                ('pages', self.page.paginator.num_pages),
                ('page_size', self.page_size),
            ])),
            ('data', data),
        ]))


class LargeResultsSetPagination(PageNumberPagination):
    """
    Pagination for large result sets
    """
    page_size = 100
    page_size_query_param = 'page_size'
    max_page_size = 500


class SmallResultsSetPagination(PageNumberPagination):
    """
    Pagination for small result sets (e.g., dropdowns)
    """
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 50


class CursorBasedPagination(CursorPagination):
    """
    Cursor-based pagination for infinite scroll
    """
    page_size = 50
    max_page_size = 200
    ordering = '-created_at'
    cursor_query_param = 'cursor'
    
    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('success', True),
            ('pagination', OrderedDict([
                ('next', self.get_next_link()),
                ('previous', self.get_previous_link()),
                ('count', len(data)),
            ])),
            ('data', data),
        ]))


class NoPagination(PageNumberPagination):
    """
    No pagination - return all results (use with caution)
    """
    page_size = None
    page_size_query_param = None
    
    def paginate_queryset(self, queryset, request, view=None):
        return queryset
    
    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('success', True),
            ('count', len(data)),
            ('data', data),
        ]))


class TimeBasedPagination(CursorPagination):
    """
    Time-based pagination for time-series data
    """
    page_size = 100
    ordering = '-timestamp'
    cursor_query_param = 'after'
    
    def get_paginated_response(self, data):
        return Response(OrderedDict([
            ('success', True),
            ('pagination', OrderedDict([
                ('next', self.get_next_link()),
                ('previous', self.get_previous_link()),
                ('has_more', bool(self.get_next_link())),
            ])),
            ('data', data),
        ]))