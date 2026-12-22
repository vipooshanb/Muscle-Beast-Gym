from pydantic import BaseModel, Field


class Keys(BaseModel):
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=100)


class SubscriptionIn(BaseModel):
    """What the browser's pushManager.subscribe() gives, as JSON."""

    endpoint: str = Field(max_length=500, pattern=r"^https://")
    keys: Keys


class EndpointIn(BaseModel):
    endpoint: str = Field(max_length=500)


class KeyOut(BaseModel):
    public_key: str | None  # empty: this server sends no notifications
