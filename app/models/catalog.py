from pydantic import BaseModel, ConfigDict, Field, field_validator
from app import catalog_rules as rules

class ClientInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")
    name: str = Field(min_length=1, max_length=180)
    document: str = Field(default="", max_length=40)
    email: str = Field(default="", max_length=180)
    phone: str = Field(default="", max_length=60)
    address: str = Field(default="", max_length=240)
    client_type: str = Field(default="Natural", max_length=60)
    data_consent: bool = False
    consent_date: str = Field(default="", max_length=20)
    consent_channel: str = Field(default="", max_length=60)

    @field_validator("client_type", mode="before")
    @classmethod
    def _type(cls, v):
        return rules.client_type(v)

class ProductInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")
    code: str = Field(default="", max_length=48)
    name: str = Field(min_length=1, max_length=180)
    category: str = Field(default="Producto", max_length=80)
    brand: str = Field(default="", max_length=100)
    model: str = Field(default="", max_length=100)
    reference: str = Field(default="", max_length=100)
    capacity: str = Field(default="", max_length=80)
    unit: str = Field(default="unidad", max_length=30)
    cost: float = Field(default=0, ge=0)
    price: float = Field(default=0, ge=0)
    stock: float = Field(default=0, ge=0)
    min_stock: float = Field(default=0, ge=0)

    @field_validator("unit", mode="before")
    @classmethod
    def _unit(cls, v):
        return rules.product_unit(v)

class ServiceInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="ignore")
    code: str = Field(default="", max_length=48)
    name: str = Field(min_length=1, max_length=180)
    description: str = Field(default="", max_length=1000)
    unit: str = Field(default="tiempo", max_length=30)
    price: float = Field(default=0, ge=0)

    @field_validator("unit", mode="before")
    @classmethod
    def _unit(cls, v):
        return rules.service_unit(v)
