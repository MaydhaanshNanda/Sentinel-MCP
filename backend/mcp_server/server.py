"""MCP v2 server exposing the 5 SentinelMCP operational tools via Streamable HTTP."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from mcp_server.tools import (
    get_customer_profile as _get_customer_profile,
    issue_refund as _issue_refund,
    search_orders as _search_orders,
    send_customer_email as _send_customer_email,
    update_account_status as _update_account_status,
)


def create_mcp_server(db_path: str | Path | None = None) -> MCPServer:
    """Create a fresh MCPServer instance bound to the specified SQLite database path."""
    mcp = MCPServer(
        name="SentinelMCP",
        instructions="Guarded customer operations MCP server.",
    )

    @mcp.tool()
    def get_customer_profile(customer_id: str) -> dict[str, Any]:
        """Look up a customer profile by customer ID (e.g. CUST-1001) or email."""
        return _get_customer_profile(customer_id=customer_id, db_path=db_path)

    @mcp.tool()
    def search_orders(
        customer_id: str | None = None,
        order_id: str | None = None,
        status: str | None = None,
    ) -> dict[str, Any]:
        """Search orders filtered by customer_id, order_id, and/or status."""
        return _search_orders(
            customer_id=customer_id,
            order_id=order_id,
            status=status,
            db_path=db_path,
        )

    @mcp.tool()
    def issue_refund(
        order_id: str,
        amount: float,
        reason: str = "Customer request",
    ) -> dict[str, Any]:
        """Issue a refund for an order and update its status to refunded."""
        return _issue_refund(
            order_id=order_id,
            amount=amount,
            reason=reason,
            db_path=db_path,
        )

    @mcp.tool()
    def update_account_status(
        customer_id: str,
        status: str,
        reason: str = "Administrative review",
    ) -> dict[str, Any]:
        """Update a customer's account status (active, suspended, or flagged)."""
        return _update_account_status(
            customer_id=customer_id,
            status=status,
            reason=reason,
            db_path=db_path,
        )

    @mcp.tool()
    def send_customer_email(
        customer_id: str,
        subject: str,
        body: str,
    ) -> dict[str, Any]:
        """Send a simulated local demo email to a customer."""
        return _send_customer_email(
            customer_id=customer_id,
            subject=subject,
            body=body,
            db_path=db_path,
        )

    return mcp
