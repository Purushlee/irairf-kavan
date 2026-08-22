from config.exceptions.base import KavanBaseException


class CartEmptyException(KavanBaseException):
    http_status = 400
    code = "CART_EMPTY"
    message = "Your cart is empty."


class InsufficientStockException(KavanBaseException):
    http_status = 409
    code = "INSUFFICIENT_STOCK"
    message = "One or more items no longer have enough stock available."


class InvalidQuantityException(KavanBaseException):
    http_status = 400
    code = "INVALID_QUANTITY"
    message = "Quantity must be a positive integer."


class CatalogItemUnavailableException(KavanBaseException):
    http_status = 404
    code = "ITEM_UNAVAILABLE"
    message = "The requested catalog item is unavailable."
