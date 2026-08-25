"""Python MCP server containing tools that the AI agent can discover and call."""

from __future__ import annotations

import ast
import operator
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from mcp.server.mcpserver import MCPServer


mcp = MCPServer("Student Helper MCP")

STUDENTS = {
    "ali": {"name": "Ali", "course": "Agentic AI", "attendance": "92%", "status": "Active"},
    "sara": {"name": "Sara", "course": "Python", "attendance": "88%", "status": "Active"},
    "ahmed": {"name": "Ahmed", "course": "MCP Development", "attendance": "95%", "status": "Active"},
}

BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
UNARY_OPERATORS = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def evaluate(node: ast.AST) -> int | float:
    """Evaluate only numeric arithmetic AST nodes—never arbitrary Python code."""
    if isinstance(node, ast.Expression):
        return evaluate(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPERATORS:
        left, right = evaluate(node.left), evaluate(node.right)
        if isinstance(node.op, ast.Pow) and abs(right) > 10:
            raise ValueError("Exponent is too large")
        return BINARY_OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPERATORS:
        return UNARY_OPERATORS[type(node.op)](evaluate(node.operand))
    raise ValueError("Only basic arithmetic is allowed")


@mcp.tool()
def calculate(expression: str) -> str:
    """Safely calculate basic arithmetic, for example (25 * 4) + 10."""
    if len(expression) > 100:
        return "Error: expression is too long."
    try:
        result = evaluate(ast.parse(expression, mode="eval"))
        return f"Result: {result}"
    except (SyntaxError, ValueError, ZeroDivisionError, OverflowError) as error:
        return f"Calculation error: {error}"


@mcp.tool()
def get_current_time(timezone: str = "Asia/Karachi") -> str:
    """Get the current date and time for an IANA timezone such as Asia/Karachi."""
    try:
        current = datetime.now(ZoneInfo(timezone))
        return current.strftime("%A, %d %B %Y, %I:%M:%S %p (%Z)")
    except (ZoneInfoNotFoundError, ValueError):
        return f"Unknown timezone: {timezone}"


@mcp.tool()
def find_student(name: str) -> dict[str, str] | str:
    """Find a demo student's course, attendance, and enrollment status by name."""
    student = STUDENTS.get(name.strip().lower())
    return student or f"No student named '{name}' was found in the demo records."


if __name__ == "__main__":
    mcp.run(transport="stdio")
