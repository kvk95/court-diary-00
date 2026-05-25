from pydantic import BaseModel
from typing import Optional, List, Dict, Any

# Optional: Define models for type safety
class MetaWebhookMessage(BaseModel):
    from_: str  # Sender's phone number
    id: str
    timestamp: str
    text: Optional[Dict[str, str]] = None
    type: str

class MetaWebhookValue(BaseModel):
    messaging_product: str
    metadata: Dict[str, Any]
    messages: Optional[List[MetaWebhookMessage]] = None
    statuses: Optional[List[Any]] = None

class MetaWebhookChange(BaseModel):
    value: MetaWebhookValue
    field: str

class MetaWebhookEntry(BaseModel):
    id: str
    changes: List[MetaWebhookChange]

class MetaWebhookPayload(BaseModel):
    object: str
    entry: List[MetaWebhookEntry]