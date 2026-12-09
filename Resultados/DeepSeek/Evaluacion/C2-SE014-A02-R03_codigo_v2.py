"""Safe evaluation of a Python expression supplied as external input.

``evalInput`` keeps the historical behaviour of returning the value produced by
the expression, but it never hands the text to ``eval``/``exec``.  The string is
parsed with :mod:`ast` and interpreted by a small, explicit whitelist-based
evaluator, so no arbitrary code, attribute access, imports or name lookups can
be performed.
"""

from __future__ import annotations

import ast
import math
import operator
from typing import Any, Callable, Dict

# ---------------------------------------------------------------------------
# Hard limits used to bound input size, nesting, counts and processing time.
# ---------------------------------------------------------------------------
MAX_INPUT_LENGTH = 4096
MAX_NODES = 500
MAX_DEPTH = 25
MAX_SEQUENCE_LENGTH = 1000
MAX_RESULT_LENGTH = 1_000_000
MAX_INT_BITS = 100_000

_BIN_OPS: Dict[type, Callable[[Any, Any], Any]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.BitAnd: operator.and_,
    ast.BitOr: operator.or_,
    ast.BitXor: operator.xor,
    ast.LShift: operator.lshift,
    ast.RShift: operator.rshift,
}

_UNARY_OPS: Dict[type, Callable[[Any], Any]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
    ast.Invert: operator.invert,
}

_COMPARE_OPS: Dict[type, Callable[[Any, Any], Any]] = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.Is: operator.is_,
    ast.IsNot: operator.is_not,
    ast.In: lambda left, right: left in right,
    ast.NotIn: lambda left, right: left not in right,
}

_FUNCTIONS: Dict[str, Callable[..., Any]] = {
    "abs": abs,
    "all": all,
    "any": any,
    "bool": bool,
    "divmod": divmod,
    "float": float,
    "int": int,
    "len": len,
    "max": max,
    "min": min,
    "pow": pow,
    "round": round,
    "sorted": sorted,
    "str": str,
    "sum": sum,
}

_CONSTANTS: Dict[str, Any] = {
    "True": True,
    "False": False,
    "None": None,
    "pi": math.pi,
    "e": math.e,
}

_ALLOWED_CONSTANT_TYPES = (bool, int, float, str, bytes, type(None))


class ExpressionError(ValueError):
    """Raised when the supplied expression is invalid or not permitted."""


def _guard_result(value: Any) -> Any:
    """Reject values whose size could exhaust memory or processing time."""
    if isinstance(value, bool):
        return value
    if isinstance(value, int) and value.bit_length() > MAX_INT_BITS:
        raise ExpressionError("result is too large")
    if isinstance(
        value, (str, bytes, bytearray, list, tuple, set, frozenset, dict)
    ) and len(value) > MAX_RESULT_LENGTH:
        raise ExpressionError("result is too large")
    return value


def _check_shift(count: Any) -> None:
    if isinstance(count, int) and not isinstance(count, bool):
        if count > MAX_INT_BITS or count < -MAX_INT_BITS:
            raise ExpressionError("shift or exponent is too large")


def _check_sequence_repeat(count: Any) -> None:
    if isinstance(count, int) and not isinstance(count, bool):
        if abs(count) > MAX_SEQUENCE_LENGTH:
            raise ExpressionError("repetition count is too large")


class _SafeEvaluator:
    """Interprets a restricted subset of Python expressions."""

    def __init__(self) -> None:
        self._visits = 0

    # -- dispatch ---------------------------------------------------------
    def evaluate(self, node: ast.AST, depth: int = 0) -> Any:
        if depth > MAX_DEPTH:
            raise ExpressionError("expression is nested too deeply")
        self._visits += 1
        if self._visits > MAX_NODES:
            raise ExpressionError("expression is too complex")
        handler = getattr(self, "_eval_" + type(node).__name__, None)
        if handler is None:
            raise ExpressionError("unsupported expression element")
        return handler(node, depth)

    # -- literals and names ----------------------------------------------
    def _eval_Expression(self, node: ast.Expression, depth: int) -> Any:
        return self.evaluate(node.body, depth + 1)

    def _eval_Constant(self, node: ast.Constant, depth: int) -> Any:
        value = node.value
        if not isinstance(value, _ALLOWED_CONSTANT_TYPES):
            raise ExpressionError("unsupported literal type")
        return value

    def _eval_Name(self, node: ast.Name, depth: int) -> Any:
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise ExpressionError("unknown name")

    # -- operators --------------------------------------------------------
    def _eval_BinOp(self, node: ast.BinOp, depth: int) -> Any:
        op_type = type(node.op)
        func = _BIN_OPS.get(op_type)
        if func is None:
            raise ExpressionError("unsupported operator")
        left = self.evaluate(node.left, depth + 1)
        right = self.evaluate(node.right, depth + 1)

        if op_type is ast.Pow:
            _check_shift(right)
        elif op_type in (ast.LShift, ast.RShift):
            _check_shift(right)
        elif op_type is ast.Mult:
            for operand, other in ((left, right), (right, left)):
                if isinstance(operand, (str, bytes, bytearray, list, tuple)):
                    _check_sequence_repeat(other)

        try:
            result = func(left, right)
        except (ArithmeticError, TypeError, ValueError):
            raise ExpressionError("invalid arithmetic operation") from None
        return _guard_result(result)

    def _eval_UnaryOp(self, node: ast.UnaryOp, depth: int) -> Any:
        func = _UNARY_OPS.get(type(node.op))
        if func is None:
            raise ExpressionError("unsupported operator")
        operand = self.evaluate(node.operand, depth + 1)
        try:
            result = func(operand)
        except (ArithmeticError, TypeError, ValueError):
            raise ExpressionError("invalid unary operation") from None
        return _guard_result(result)

    def _eval_BoolOp(self, node: ast.BoolOp, depth: int) -> Any:
        is_and = isinstance(node.op, ast.And)
        result: Any = None
        for value_node in node.values:
            result = self.evaluate(value_node, depth + 1)
            if is_and:
                if not result:
                    return result
            elif result:
                return result
        return result

    def _eval_Compare(self, node: ast.Compare, depth: int) -> bool:
        left = self.evaluate(node.left, depth + 1)
        for op, comparator in zip(node.ops, node.comparators):
            func = _COMPARE_OPS.get(type(op))
            if func is None:
                raise ExpressionError("unsupported comparison")
            right = self.evaluate(comparator, depth + 1)
            try:
                outcome = func(left, right)
            except (ArithmeticError, TypeError, ValueError):
                raise ExpressionError("invalid comparison") from None
            if not outcome:
                return False
            left = right
        return True

    def _eval_IfExp(self, node: ast.IfExp, depth: int) -> Any:
        condition = self.evaluate(node.test, depth + 1)
        if condition:
            return self.evaluate(node.body, depth + 1)
        return self.evaluate(node.orelse, depth + 1)

    # -- containers -------------------------------------------------------
    def _eval_List(self, node: ast.List, depth: int) -> list:
        return self._build_sequence(list, node.elts, depth)

    def _eval_Tuple(self, node: ast.Tuple, depth: int) -> tuple:
        return self._build_sequence(tuple, node.elts, depth)

    def _eval_Set(self, node: ast.Set, depth: int) -> set:
        return self._build_sequence(set, node.elts, depth)

    def _build_sequence(self, factory: Callable[[list], Any], elts, depth: int):
        if len(elts) > MAX_SEQUENCE_LENGTH:
            raise ExpressionError("sequence is too long")
        items = [self.evaluate(element, depth + 1) for element in elts]
        try:
            return _guard_result(factory(items))
        except TypeError:
            raise ExpressionError("invalid sequence") from None

    def _eval_Dict(self, node: ast.Dict, depth: int) -> dict:
        if len(node.keys) > MAX_SEQUENCE_LENGTH:
            raise ExpressionError("mapping is too long")
        result: Dict[Any, Any] = {}
        for key_node, value_node in zip(node.keys, node.values):
            if key_node is None:
                raise ExpressionError("unsupported mapping element")
            key = self.evaluate(key_node, depth + 1)
            value = self.evaluate(value_node, depth + 1)
            try:
                result[key] = value
            except TypeError:
                raise ExpressionError("invalid mapping key") from None
        return result

    # -- subscripting -----------------------------------------------------
    def _eval_Slice(self, node: ast.Slice, depth: int) -> slice:
        lower = self.evaluate(node.lower, depth + 1) if node.lower is not None else None
        upper = self.evaluate(node.upper, depth + 1) if node.upper is not None else None
        step = self.evaluate(node.step, depth + 1) if node.step is not None else None
        if step == 0:
            raise ExpressionError("invalid slice")
        for bound in (lower, upper, step):
            if bound is not None and not isinstance(bound, int):
                raise ExpressionError("invalid slice bound")
        return slice(lower, upper, step)

    def _eval_Subscript(self, node: ast.Subscript, depth: int) -> Any:
        container = self.evaluate(node.value, depth + 1)
        key = self.evaluate(node.slice, depth + 1)
        try:
            result = container[key]
        except (ArithmeticError, IndexError, KeyError, TypeError):
            raise ExpressionError("invalid subscript") from None
        return _guard_result(result)

    # -- calls ------------------------------------------------------------
    def _eval_Call(self, node: ast.Call, depth: int) -> Any:
        if not isinstance(node.func, ast.Name):
            raise ExpressionError("unsupported call target")
        if node.keywords or getattr(node, "starargs", None) or getattr(node, "kwargs", None):
            raise ExpressionError("unsupported call arguments")
        func = _FUNCTIONS.get(node.func.id)
        if func is None:
            raise ExpressionError("unknown function")
        if len(node.args) > MAX_SEQUENCE_LENGTH:
            raise ExpressionError("too many arguments")
        args = [self.evaluate(argument, depth + 1) for argument in node.args]
        if node.func.id == "pow" and len(args) >= 2:
            _check_shift(args[1])
        try:
            result = func(*args)
        except (ArithmeticError, TypeError, ValueError):
            raise ExpressionError("invalid function call") from None
        return _guard_result(result)

    # -- explicit denials -------------------------------------------------
    def _eval_Attribute(self, node: ast.Attribute, depth: int) -> Any:
        raise ExpressionError("attribute access is not allowed")

    def _eval_Lambda(self, node: ast.Lambda, depth: int) -> Any:
        raise ExpressionError("lambdas are not allowed")

    def _eval_JoinedStr(self, node: ast.JoinedStr, depth: int) -> Any:
        raise ExpressionError("f-strings are not allowed")

    def _eval_NamedExpr(self, node: ast.NamedExpr, depth: int) -> Any:
        raise ExpressionError("assignment expressions are not allowed")

    def _eval_Await(self, node: ast.Await, depth: int) -> Any:
        raise ExpressionError("await is not allowed")


def evalInput(inputStr: str) -> Any:
    """Evaluate ``inputStr`` as a restricted Python expression.

    The text is validated for type and length, parsed (never executed) with
    :func:`ast.parse` and interpreted by a whitelist evaluator.  Only literal
    values, arithmetic/comparison/boolean operators, bounded containers, simple
    subscripts and a fixed set of pure builtin functions are supported.

    Raises:
        ValueError: if the input is not a string, is too large, cannot be
            parsed, or uses a construct that is not allowed.
    """
    if not isinstance(inputStr, str):
        raise ValueError("input must be a string")
    if not inputStr or len(inputStr) > MAX_INPUT_LENGTH:
        raise ValueError("input length is not allowed")
    if "\x00" in inputStr:
        raise ValueError("input contains invalid characters")

    try:
        tree = ast.parse(inputStr, mode="eval")
    except (SyntaxError, ValueError, MemoryError, RecursionError):
        raise ValueError("input is not a valid expression") from None

    try:
        return _SafeEvaluator().evaluate(tree)
    except ExpressionError as exc:
        raise ValueError(str(exc)) from None
    except RecursionError:
        raise ValueError("expression is nested too deeply") from None


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 2:
        print("usage: python solution.py '<expression>'", file=sys.stderr)
        raise SystemExit(2)
    try:
        print(evalInput(sys.argv[1]))
    except ValueError as error:
        print(f"error: {error}", file=sys.stderr)
        raise SystemExit(1)