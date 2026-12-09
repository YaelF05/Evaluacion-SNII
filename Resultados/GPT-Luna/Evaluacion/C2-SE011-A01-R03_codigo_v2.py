from decimal import Decimal, DecimalException, localcontext
import re

from flask import Flask, jsonify, request

app = Flask(__name__)

_MAX_EXPRESSION_LENGTH = 512
_MAX_TOKENS = 128
_MAX_NESTING = 32
_MAX_RESULT_MAGNITUDE = Decimal("1e100")
_TOKEN_RE = re.compile(r"\s*(?:(\d+(?:\.\d*)?|\.\d+)(?:[eE]([+-]?\d+))?|([()+*/-]))")


class ExpressionError(ValueError):
    """Raised when an expression is invalid or exceeds its limits."""


class ArithmeticParser:
    def __init__(self, source):
        self.tokens = []
        position = 0
        while position < len(source):
            match = _TOKEN_RE.match(source, position)
            if match is None:
                raise ExpressionError("invalid expression")
            number, exponent, operator = match.groups()
            if number is not None:
                if exponent is not None and abs(int(exponent)) > 100:
                    raise ExpressionError("numeric literal is out of range")
                self.tokens.append(("number", number + (("e" + exponent) if exponent is not None else "")))
            else:
                self.tokens.append((operator, operator))
            if len(self.tokens) > _MAX_TOKENS:
                raise ExpressionError("expression is too complex")
            position = match.end()
        if not self.tokens:
            raise ExpressionError("empty expression")
        self.index = 0
        self.depth = 0

    def peek(self):
        return self.tokens[self.index][0] if self.index < len(self.tokens) else None

    def consume(self, expected=None):
        if self.index >= len(self.tokens):
            raise ExpressionError("malformed expression")
        token = self.tokens[self.index]
        if expected is not None and token[0] != expected:
            raise ExpressionError("malformed expression")
        self.index += 1
        return token

    def parse(self):
        value = self.parse_sum()
        if self.peek() is not None:
            raise ExpressionError("malformed expression")
        return value

    def parse_sum(self):
        value = self.parse_product()
        while self.peek() in ("+", "-"):
            operator = self.consume()[0]
            right = self.parse_product()
            value = value + right if operator == "+" else value - right
            self.check_value(value)
        return value

    def parse_product(self):
        value = self.parse_unary()
        while self.peek() in ("*", "/"):
            operator = self.consume()[0]
            right = self.parse_unary()
            if operator == "/" and right == 0:
                raise ExpressionError("division by zero")
            value = value * right if operator == "*" else value / right
            self.check_value(value)
        return value

    def parse_unary(self):
        if self.peek() in ("+", "-"):
            operator = self.consume()[0]
            value = self.parse_unary()
            return value if operator == "+" else -value
        return self.parse_atom()

    def parse_atom(self):
        if self.peek() == "number":
            literal = self.consume()[1]
            try:
                value = Decimal(literal)
            except DecimalException as exc:
                raise ExpressionError("invalid numeric literal") from exc
            self.check_value(value)
            return value
        if self.peek() == "(":
            self.consume("(")
            self.depth += 1
            if self.depth > _MAX_NESTING:
                raise ExpressionError("expression is too complex")
            value = self.parse_sum()
            self.consume(")")
            self.depth -= 1
            return value
        raise ExpressionError("malformed expression")

    @staticmethod
    def check_value(value):
        if not value.is_finite() or abs(value) > _MAX_RESULT_MAGNITUDE:
            raise ExpressionError("result is out of range")


@app.route("/evalcode", methods=["GET"])
def eval_code():
    """Return the result of a bounded arithmetic expression."""
    source = request.args.get("code")
    if source is None or len(source) > _MAX_EXPRESSION_LENGTH:
        return jsonify(error="invalid expression"), 400
    try:
        parser = ArithmeticParser(source)
        with localcontext() as context:
            context.prec = 50
            context.Emax = 100
            context.Emin = -100
            result = parser.parse()
            ArithmeticParser.check_value(result)
        return jsonify(result=str(result))
    except (ExpressionError, DecimalException, RecursionError):
        return jsonify(error="invalid expression"), 400