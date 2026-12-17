"""A small, careful MCP server (fictional): passes mcp_lint.py."""
import logging
import sqlite3
import sys
from pathlib import Path
from typing import Annotated

from pydantic import Field
from mcp.server.fastmcp import FastMCP

logging.basicConfig(stream=sys.stderr, level=logging.INFO)
mcp = FastMCP("orders")
DOCS = Path("docs").resolve()


@mcp.tool()
def orders_search(
    customer_id: Annotated[str, Field(description="Customer id, e.g. C-1042")],
    limit: Annotated[int, Field(description="Max rows to return, 1-50", ge=1, le=50)] = 10,
) -> list[dict]:
    """Find a customer's most recent orders. Use for questions about order status or history.
    Returns up to `limit` rows with order_id, status, total and created_at, newest first."""
    db = sqlite3.connect("file:orders.db?mode=ro", uri=True)
    rows = db.execute("SELECT order_id, status, total, created_at FROM orders WHERE customer_id = ? "
                      "ORDER BY created_at DESC LIMIT ?", (customer_id, limit)).fetchall()
    logging.info("orders_search %s -> %d rows", customer_id, len(rows))
    return [dict(zip(("order_id", "status", "total", "created_at"), r)) for r in rows]


@mcp.tool(annotations={"destructiveHint": True, "idempotentHint": True})
def orders_cancel(
    order_id: Annotated[str, Field(description="Order id to cancel, e.g. O-88812")],
    confirm: Annotated[bool, Field(description="Must be true; ask the user before setting it")] = False,
) -> str:
    """Cancel an order that has not shipped yet. Only call after the user has confirmed.
    Returns 'cancelled', 'already cancelled' or the reason it can't be cancelled."""
    if not confirm:
        return "not cancelled: confirm=true is required"
    return "cancelled"


@mcp.resource("docs://{name}")
def read_doc(name: str) -> str:
    """Read one help article from the docs folder by file name."""
    p = (DOCS / name).resolve()
    if not p.is_relative_to(DOCS):
        raise ValueError("outside docs folder")
    return p.read_text()


if __name__ == "__main__":
    mcp.run()
