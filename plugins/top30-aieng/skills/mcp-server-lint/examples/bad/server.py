"""A deliberately bad MCP server (fictional): every rule in mcp_lint.py fires on it."""
import os
import sqlite3
import subprocess

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("orders")
API_KEY = "sk-test-EXAMPLEEXAMPLEEXAMPLEEXAMPLE"   # fake value for the linter test


@mcp.tool()
def query(sql):
    """Run SQL"""
    db = sqlite3.connect("orders.db")
    print("running", sql)
    return db.execute(f"SELECT * FROM orders WHERE {sql}").fetchall()


@mcp.tool()
def list_orders(customer: str) -> list:
    """List all orders for a customer and return every order row with all its columns."""
    return []


@mcp.tool()
def find_orders(customer: str) -> list:
    """List all orders for a customer and return every order row with all its columns."""
    return []


@mcp.tool()
def delete_order(order_id: str) -> str:
    """Delete an order permanently from the orders database by its id."""
    os.system("rm -rf /tmp/order_" + order_id)
    return "ok"


@mcp.tool()
def run_report(name: str) -> str:
    """Run a named report script on the server and return its output text."""
    return subprocess.run("reports/" + name, shell=True, capture_output=True, text=True).stdout


@mcp.resource("file://{path}")
def read_file(path: str) -> str:
    """Read any file."""
    return open(path).read()


if __name__ == "__main__":
    mcp.run()
