
"""
Twiggy Genie MCP Server
Runs on http://127.0.0.1:8001/mcp

Connects authenticated MCP tool calls to the Twiggy Commerce API
running on http://127.0.0.1:8000.
"""

import os
from typing import Optional

import httpx
from mcp.server.fastmcp import FastMCP, Context
from mcp.server.transport_security import TransportSecuritySettings


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

API_BASE_URL = os.getenv("API_BASE_URL", "https://twiggy-genie-hxz4.onrender.com")
mcp = FastMCP(
    "Twiggy Genie Food Ordering",
    transport_security=TransportSecuritySettings(
        allowed_hosts=[
            "twiggy-genie-mcp-vmpu.onrender.com",
            "twiggy-genie-mcp-vmpu.onrender.com:*",
        ],
        allowed_origins=[],
    ),
)


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def get_bearer_token(ctx: Context) -> str:
    """Get the authenticated user's bearer token from MCP headers."""

    headers = ctx.request_context.request.headers
    authorization = headers.get("authorization", "")

    if not authorization:
        raise ValueError(
            "Authorization header is missing. Please log in again."
        )

    if not authorization.lower().startswith("bearer "):
        raise ValueError(
            "Invalid authorization format. Expected Bearer token."
        )

    token = authorization.split(" ", 1)[1].strip()

    if not token:
        raise ValueError("Bearer token is empty.")

    return token


# --------------------------------------------------
# COMMON API REQUEST FUNCTION
# --------------------------------------------------

async def api_request(
    ctx: Context,
    method: str,
    path: str,
    params: Optional[dict] = None,
    body: Optional[dict] = None
):
    """Send an authenticated request to the Commerce API."""

    token = get_bearer_token(ctx)

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }

    async with httpx.AsyncClient(
        base_url=API_BASE_URL,
        timeout=30.0
    ) as client:

        # Validate the user's authentication first.
        auth_response = await client.get(
            "/api/profile",
            headers=headers
        )

        if auth_response.status_code in (401, 403):
            raise ValueError(
                "Your session has expired. Please log in again."
            )

        auth_response.raise_for_status()

        # Make the requested Commerce API call.
        response = await client.request(
            method=method.upper(),
            url=path,
            headers=headers,
            params=params,
            json=body
        )

        if response.status_code >= 400:
            try:
                error_data = response.json()
                detail = error_data.get(
                    "detail",
                    response.text
                )
            except Exception:
                detail = response.text

            raise RuntimeError(
                f"Commerce API error "
                f"({response.status_code}): {detail}"
            )

        if not response.content:
            return {"success": True}

        try:
            return response.json()
        except Exception:
            return {"message": response.text}


# --------------------------------------------------
# TOOL 1: SEARCH RESTAURANTS
# --------------------------------------------------

@mcp.tool()
async def search_dishes(
    ctx: Context,
    dish_name: str,
    city: Optional[str] = None,
    veg_type: Optional[str] = None,
    max_price: Optional[float] = None,
    jain_only: bool = False
) -> dict:
    """Search for actual dish-name matches across restaurants."""

    params = {
        "dish_name": dish_name
    }

    if city:
        params["city"] = city

    if veg_type:
        params["veg_type"] = veg_type

    if max_price is not None:
        params["max_price"] = max_price

    if jain_only:
        params["jain_only"] = True

    return await api_request(
        ctx,
        "GET",
        "/api/dishes/search",
        params=params
    )

# --------------------------------------------------
# TOOL 2: GET RESTAURANT MENU
# --------------------------------------------------

@mcp.tool()
async def get_menu(
    ctx: Context,
    restaurant_id: str,
    veg_type: Optional[str] = None,
    jain_only: bool = False,
    max_price: Optional[float] = None,
    exclude_allergens: Optional[list[str]] = None
) -> dict:
    """
    Get a restaurant menu with optional dietary and price filters.
    """

    params = {}

    if veg_type:
        params["veg_type"] = veg_type

    if jain_only:
        params["jain_only"] = True

    if max_price is not None:
        params["max_price"] = max_price

    if exclude_allergens:
        params["exclude_allergens"] = ",".join(
            exclude_allergens
        )

    return await api_request(
        ctx,
        "GET",
        f"/api/restaurants/{restaurant_id}/menu",
        params=params
    )


# --------------------------------------------------
# TOOL 3: ADD ITEM TO CART
# --------------------------------------------------

@mcp.tool()
async def add_to_cart(
    ctx: Context,
    dish_id: str,
    quantity: int = 1
) -> dict:
    """
    Add a dish to the authenticated user's shopping cart.
    """

    if quantity < 1:
        raise ValueError("Quantity must be at least 1.")

    if quantity > 20:
        raise ValueError("Maximum quantity allowed is 20.")

    return await api_request(
        ctx,
        "POST",
        "/api/cart/items",
        body={
            "dish_id": dish_id,
            "quantity": quantity
        }
    )


# --------------------------------------------------
# TOOL 4: REMOVE ITEM FROM CART
# --------------------------------------------------

@mcp.tool()
async def remove_from_cart(
    ctx: Context,
    dish_id: str
) -> dict:
    """
    Remove one dish completely from the user's cart.
    """

    return await api_request(
        ctx,
        "DELETE",
        f"/api/cart/items/{dish_id}"
    )


# --------------------------------------------------
# TOOL 5: VIEW CART
# --------------------------------------------------

@mcp.tool()
async def view_cart(ctx: Context) -> dict:
    """
    View the authenticated user's current shopping cart.
    """

    return await api_request(
        ctx,
        "GET",
        "/api/cart"
    )


# --------------------------------------------------
# TOOL 6: CLEAR CART / START NEW ORDER
# --------------------------------------------------

@mcp.tool()
async def clear_cart(ctx: Context):
    """Clear the current user's cart and start a fresh order."""
    token = get_bearer_token(ctx)

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            f"{API_BASE_URL}/api/cart/clear",
            headers={
                "Authorization": f"Bearer {token}",
                "Accept": "application/json"
            }
        )

        if response.is_error:
            raise Exception(
                f"Commerce API error ({response.status_code}): {response.text}"
            )

        return response.json()

# --------------------------------------------------
# TOOL 7: PREVIEW ORDER
# --------------------------------------------------

@mcp.tool()
async def preview_order(ctx: Context) -> dict:
    """
    Preview the cart and generate an order confirmation.
    The user must review this preview before placing the order.
    """

    return await api_request(
        ctx,
        "POST",
        "/api/orders/preview"
    )
# --------------------------------------------------
# TOOL 9: TRACK ORDER
# --------------------------------------------------

@mcp.tool()
async def place_order(
    ctx: Context,
    confirmation_ids: list[str],
    high_value_confirmed: bool = False
) -> dict:
    """
    Place all restaurant orders from one checkout.

    The user must review the preview and explicitly confirm.
    Orders above Rs. 2,000 require additional confirmation.
    """

    if not confirmation_ids or not isinstance(confirmation_ids, list):
        raise ValueError("Valid confirmation IDs are required.")

    if not isinstance(high_value_confirmed, bool):
        raise ValueError("high_value_confirmed must be true or false.")

    return await api_request(
        ctx,
        "POST",
        "/api/orders/place",
        body={
            "confirmation_ids": confirmation_ids,
            "high_value_confirmed": high_value_confirmed
        }
    )




    
# --------------------------------------------------
# TOOL 10: CANCEL ORDER
# --------------------------------------------------

@mcp.tool()
async def cancel_order(
    ctx: Context,
    order_id: str
) -> dict:
    """
    Cancel an existing order if cancellation is permitted.
    """

    return await api_request(
        ctx,
        "POST",
        f"/api/orders/{order_id}/cancel"
    )


# --------------------------------------------------
# SERVER STARTUP
# --------------------------------------------------

if __name__ == "__main__":
    mcp.settings.host = "0.0.0.0"
    mcp.settings.port = int(os.environ.get("PORT", "8001"))
    mcp.run(transport="streamable-http")