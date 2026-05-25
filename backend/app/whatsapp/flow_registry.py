# app/whatsapp/flow_registry.py

from typing import Callable, Awaitable, Union, Dict, Any

# ✅ Updated to accept both plain text and interactive message payloads
FlowHandler = Callable[..., Awaitable[Union[str, Dict[str, Any]]]]

FLOW_REGISTRY: dict[str, FlowHandler] = {}
START_REGISTRY: dict[str, FlowHandler] = {}

def register_flow(name: str, *, start: FlowHandler, handler: FlowHandler):
    FLOW_REGISTRY[name] = handler
    START_REGISTRY[name] = start