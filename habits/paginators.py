from rest_framework.pagination import LimitOffsetPagination


class MyPagination(LimitOffsetPagination):
    default_limit = 5  # Количество элементов по умолчанию
    max_limit = 20  # Максимальное количество элементов в выборке
