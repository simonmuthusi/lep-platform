from rest_framework.pagination import PageNumberPagination

class StandardResultsPagination(PageNumberPagination):
    # Default number of results returned on each page.
    page_size = 50
    # Query parameter clients can use to choose a page size.
    page_size_query_param = "page_size"
    # Maximum page size clients are allowed to request.
    max_page_size = 200
