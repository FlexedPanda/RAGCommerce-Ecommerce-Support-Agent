from pydantic import BaseModel, Field
from typing import Optional


class Product(BaseModel):
    name: str = Field(description="The name of the product")
    description: str = Field(description="A description of the product")
    price: float = Field(description="The price of the product")
    image_url: str = Field(description="The image of the product")
    link: str = Field(description="The link to the product")


class OrderItem(BaseModel):
    product: Product = Field(description="The product in the order")
    quantity: int = Field(description="The quantity of the product in the order")


class Order(BaseModel):
    order_id: str = Field(description="The id of the order")
    customer_name: str = Field(description="The name of the customer")
    customer_email: str = Field(description="The email of the customer")
    customer_phone: str = Field(description="The phone number of the customer")
    order_date: str = Field(description="The date of the order")
    order_status: str = Field(description="The status of the order")
    order_items: list[OrderItem] = Field(description="The items in the order")


class Products(BaseModel):
    products: list[Product]


class FetchKnowledge(BaseModel):
    queries: list[str] = Field(description="The queries to search for")


class SearchProducts(BaseModel):
    query: str = Field(description="The query to search for")
    product_id: Optional[int] | None = Field(description="The id of the product to search for")


class CreateOrderItem(BaseModel):
    product_id: int = Field(description="The id of the product")
    quantity: int = Field(description="The quantity of the product")


class CreateOrder(BaseModel):
    customer_name: str = Field(description="The name of the customer")
    customer_email: str = Field(description="The email of the customer")
    customer_phone: str = Field(description="The phone number of the customer")
    items: list[CreateOrderItem] = Field(description="The items in the order")


class TrackOrder(BaseModel):
    order_id: str = Field(description="The id of the order to track")


class UpdateOrder(BaseModel):
    order_id: str = Field(description="The id of the order to update")
    customer_email: Optional[str] = Field(description="The email of the customer")
    customer_phone: Optional[str] = Field(description="The phone number of the customer")


class CancelOrder(BaseModel):
    order_id: str = Field(description="The id of the order to cancel")


class WebSearch(BaseModel):
    query: str = Field(description="The query to search for")
    num_results: Optional[int] = Field(description="The number of results to return")
