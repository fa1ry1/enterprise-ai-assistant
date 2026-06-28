"""Calculator Tool: Safely evaluate math expressions.

Supports: +, -, *, /, **, %, parentheses, and common math functions.
Uses Python's ast module for safe evaluation (no exec/eval).
"""

import ast
import math
import operator
from typing import Any

# Tool definition for LLM function calling
TOOL_DEFINITION = {
    "type": "function",
    "function": {
        "name": "calculate",
        "description": (
            "Evaluate a mathematical expression. "
            "Use this when the user asks to perform calculations, "
            "math operations, or solve math problems. "
            "Supports: addition (+), subtraction (-), multiplication (*), "
            "division (/), power (**), modulo (%), parentheses, "
            "and functions like sqrt, sin, cos, log, abs."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "expression": {
                    "type": "string",
                    "description": (
                        "The mathematical expression to evaluate, "
                        "e.g., '2 + 3 * 4', 'sqrt(16) + 10', '(5 + 3) / 2'"
                    ),
                }
            },
            "required": ["expression"],
        },
    },
}

# Safe operators mapping
_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.Mod: operator.mod,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
    ast.FloorDiv: operator.floordiv,
}

# Safe functions mapping
_FUNCTIONS = {
    "sqrt": math.sqrt,
    "abs": abs,
    "round": round,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "ln": math.log,
    "exp": math.exp,
    "ceil": math.ceil,
    "floor": math.floor,
    "max": max,
    "min": min,
    "pow": pow,
    "pi": math.pi,
    "e": math.e,
}


def _eval_node(node: ast.AST) -> float:
    """Recursively evaluate an AST node safely."""
    if isinstance(node, ast.Constant):
        if isinstance(node.value, (int, float)):
            return node.value
        raise ValueError(f"Invalid constant: {node.value}")

    elif isinstance(node, ast.BinOp):
        op_type = type(node.op)
        if op_type not in _OPERATORS:
            raise ValueError(f"Unsupported operator: {op_type.__name__}")
        left = _eval_node(node.left)
        right = _eval_node(node.right)
        return _OPERATORS[op_type](left, right)

    elif isinstance(node, ast.UnaryOp):
        op_type = type(node.op)
        if op_type not in _OPERATORS:
            raise ValueError(f"Unsupported unary operator: {op_type.__name__}")
        operand = _eval_node(node.operand)
        return _OPERATORS[op_type](operand)

    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name):
            raise ValueError("Only simple function calls are supported")
        func_name = node.func.id
        if func_name not in _FUNCTIONS:
            raise ValueError(f"Unsupported function: {func_name}")
        args = [_eval_node(arg) for arg in node.args]
        return _FUNCTIONS[func_name](*args)

    elif isinstance(node, ast.Name):
        name = node.id
        if name in _FUNCTIONS:
            return _FUNCTIONS[name]
        raise ValueError(f"Unknown variable: {name}")

    else:
        raise ValueError(f"Unsupported expression type: {type(node).__name__}")


def execute(expression: str) -> dict[str, Any]:
    """Safely evaluate a math expression.

    Args:
        expression: The mathematical expression string.

    Returns:
        Dict with expression, result, or error.
    """
    try:
        # Parse the expression into an AST
        tree = ast.parse(expression.strip(), mode="eval")
        result = _eval_node(tree.body)

        # Format result
        if isinstance(result, float) and result.is_integer():
            result = int(result)

        return {
            "expression": expression,
            "result": result,
            "success": True,
        }
    except ZeroDivisionError:
        return {
            "expression": expression,
            "error": "Division by zero",
            "success": False,
        }
    except Exception as e:
        return {
            "expression": expression,
            "error": str(e),
            "success": False,
        }


def format_result(result: dict[str, Any]) -> str:
    """Format calculator result as a human-readable string."""
    if result.get("success"):
        return f"{result['expression']} = {result['result']}"
    return f"Error calculating '{result['expression']}': {result.get('error', 'unknown error')}"
