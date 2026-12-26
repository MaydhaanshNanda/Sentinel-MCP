"""Shared pure-Python operational tools backed by SentinelMCP SQLite DB."""

from __future__ import annotations

import inspect
from pathlib import Path
from typing import Any

from app.db import get_connection

VALID_ACCOUNT_STATUSES = {"active", "suspended", "flagged"}


def get_customer_profile(
    customer_id: str,
    *,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Look up a customer profile by customer ID (e.g. CUST-1001) or email."""
    key = (customer_id or "").strip()
    if not key:
        return {"found": False, "customer": None, "error": "customer_id is required."}

    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT id, name, email, phone, account_tier, status, created_at
            FROM customers
            WHERE id = ? OR LOWER(email) = LOWER(?)
            LIMIT 1
            """,
            (key, key),
        ).fetchone()

    if row is None:
        return {"found": False, "customer": None, "error": f"Customer '{key}' not found."}
    return {"found": True, "customer": dict(row), "error": None}


def search_orders(
    customer_id: str | None = None,
    order_id: str | None = None,
    status: str | None = None,
    *,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Query orders filtered by any combination of customer_id, order_id, and status."""
    clauses: list[str] = []
    params: list[Any] = []

    if order_id is not None and order_id.strip():
        clauses.append("id = ?")
        params.append(order_id.strip())
    if customer_id is not None and customer_id.strip():
        clauses.append("customer_id = ?")
        params.append(customer_id.strip())
    if status is not None and status.strip():
        clauses.append("status = ?")
        params.append(status.strip().lower())

    sql = "SELECT id, customer_id, item_name, amount, currency, status, created_at FROM orders"
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY created_at DESC, id ASC"

    with get_connection(db_path) as conn:
        rows = conn.execute(sql, params).fetchall()

    orders = [dict(r) for r in rows]
    return {"count": len(orders), "orders": orders}


def issue_refund(
    order_id: str,
    amount: float,
    reason: str = "Customer request",
    *,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Issue a refund for an eligible order and mark it refunded in SQLite."""
    oid = (order_id or "").strip()
    if not oid:
        return {"success": False, "error": "order_id is required."}

    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        return {"success": False, "error": "Refund amount must be a valid number."}

    numeric_amount = float(amount)
    if numeric_amount <= 0:
        return {"success": False, "error": "Refund amount must be greater than zero."}

    with get_connection(db_path) as conn:
        order = conn.execute(
            "SELECT id, customer_id, item_name, amount, currency, status FROM orders WHERE id = ?",
            (oid,),
        ).fetchone()
        if order is None:
            return {"success": False, "error": f"Order '{oid}' not found."}

        current_status = str(order["status"]).lower()
        if current_status in ("refunded", "cancelled"):
            return {
                "success": False,
                "error": f"Order '{oid}' cannot be refunded because its status is '{current_status}'.",
            }

        order_amount = float(order["amount"])
        if numeric_amount > order_amount:
            return {
                "success": False,
                "error": (
                    f"Requested refund ${numeric_amount:.2f} exceeds order amount "
                    f"${order_amount:.2f} for order '{oid}'."
                ),
            }

        conn.execute("UPDATE orders SET status = 'refunded' WHERE id = ?", (oid,))
        conn.commit()

    clean_reason = (reason or "Customer request").strip() or "Customer request"
    return {
        "success": True,
        "order_id": oid,
        "refunded_amount": round(numeric_amount, 2),
        "currency": str(order["currency"]),
        "status": "refunded",
        "reason": clean_reason,
    }


def update_account_status(
    customer_id: str,
    status: str,
    reason: str = "Administrative review",
    *,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Update a customer's account status to active, suspended, or flagged."""
    cid = (customer_id or "").strip()
    new_status = (status or "").strip().lower()
    if not cid:
        return {"success": False, "error": "customer_id is required."}
    if new_status not in VALID_ACCOUNT_STATUSES:
        return {
            "success": False,
            "error": f"Invalid status '{status}'. Allowed: {sorted(VALID_ACCOUNT_STATUSES)}.",
        }

    with get_connection(db_path) as conn:
        customer = conn.execute("SELECT id, status FROM customers WHERE id = ?", (cid,)).fetchone()
        if customer is None:
            return {"success": False, "error": f"Customer '{cid}' not found."}

        conn.execute("UPDATE customers SET status = ? WHERE id = ?", (new_status, cid))
        conn.commit()

    clean_reason = (reason or "Administrative review").strip() or "Administrative review"
    return {
        "success": True,
        "customer_id": cid,
        "new_status": new_status,
        "reason": clean_reason,
    }


def send_customer_email(
    customer_id: str,
    subject: str,
    body: str,
    *,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Queue a simulated local demo email to a verified customer."""
    cid = (customer_id or "").strip()
    clean_subject = (subject or "").strip()
    clean_body = (body or "").strip()
    if not cid:
        return {"success": False, "error": "customer_id is required."}
    if not clean_subject:
        return {"success": False, "error": "Email subject is required."}
    if not clean_body:
        return {"success": False, "error": "Email body is required."}

    with get_connection(db_path) as conn:
        customer = conn.execute(
            "SELECT id, email FROM customers WHERE id = ?",
            (cid,),
        ).fetchone()
        if customer is None:
            return {"success": False, "error": f"Customer '{cid}' not found."}

    return {
        "success": True,
        "customer_id": cid,
        "recipient_email": str(customer["email"]),
        "subject": clean_subject,
        "status": "queued_local_demo",
    }


TOOL_FUNCTIONS = {
    "get_customer_profile": get_customer_profile,
    "search_orders": search_orders,
    "issue_refund": issue_refund,
    "update_account_status": update_account_status,
    "send_customer_email": send_customer_email,
}


def execute_tool_in_process(
    tool_name: str,
    args: dict[str, Any],
    *,
    db_path: str | Path | None = None,
) -> dict[str, Any]:
    """Invoke a shared operational tool directly inside the backend process."""
    fn = TOOL_FUNCTIONS.get(tool_name)
    if fn is None:
        return {"success": False, "error": f"Unknown tool '{tool_name}'."}
    if args is not None and not isinstance(args, dict):
        return {"success": False, "error": f"Invalid arguments for tool '{tool_name}': expected dict."}

    safe_args = dict(args or {})
    if "db_path" in safe_args:
        return {"success": False, "error": f"Unexpected argument 'db_path' for tool '{tool_name}'."}

    sig = inspect.signature(fn)
    allowed_params = {
        name
        for name, param in sig.parameters.items()
        if name != "db_path"
        and param.kind
        in (
            inspect.Parameter.POSITIONAL_OR_KEYWORD,
            inspect.Parameter.KEYWORD_ONLY,
        )
    }
    unexpected = sorted(set(safe_args.keys()) - allowed_params)
    if unexpected:
        return {
            "success": False,
            "error": f"Unexpected argument(s) {unexpected} for tool '{tool_name}'.",
        }
    missing_required = [
        name
        for name, param in sig.parameters.items()
        if name != "db_path"
        and param.default is inspect.Parameter.empty
        and name not in safe_args
    ]
    if missing_required:
        return {
            "success": False,
            "error": f"Missing required argument(s) {missing_required} for tool '{tool_name}'.",
        }

    return fn(**safe_args, db_path=db_path)
