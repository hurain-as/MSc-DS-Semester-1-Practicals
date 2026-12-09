import re
import math


class Stack:
    def __init__(self):
        self.items = []

    def push(self, item):
        self.items.append(item)

    def pop(self):
        if not self.is_empty():
            return self.items.pop()

        return None

    def peek(self):
        if not self.is_empty():
            return self.items[-1]

        return None

    def is_empty(self):
        return len(self.items) == 0

    def __len__(self):
        return len(self.items)

    def __bool__(self):
        return not self.is_empty()

    def __iter__(self):
        return iter(self.items)

    def clear(self):
        self.items.clear()

    def discard_oldest(self):
        """Drop the bottom entry while preserving the remaining LIFO order."""
        if self.items:
            del self.items[0]

    def display(self):
        print(self.items)

_TOKEN_PATTERN = re.compile(
    r"\s*(?:(\d+(?:\.\d*)?|\.\d+)|([A-Za-z_][A-Za-z0-9_]*)|(.))"
)
_PRECEDENCE = {"+": 1, "-": 1, "*": 2, "/": 2, "u+": 3, "u-": 3, "^": 4}
_RIGHT_ASSOCIATIVE = {"^", "u+", "u-"}


def _tokenize(expression):
    tokens = []
    position = 0
    while position < len(expression):
        if expression[position:].isspace():
            break
        match = _TOKEN_PATTERN.match(expression, position)
        if match is None:
            raise ValueError(f"Invalid input at position {position + 1}.")
        number, identifier, other = match.groups()
        if number is not None:
            tokens.append(number)
        elif identifier is not None:
            tokens.append(identifier)
        elif other in "+-*/^()":
            tokens.append(other)
        elif other.isspace():
            pass
        else:
            raise ValueError(f"Unsupported character: {other!r}.")
        position = match.end()
    if not tokens:
        raise ValueError("Expression cannot be empty.")
    return tokens


def infix_to_postfix(expression, trace=None):
    if not isinstance(expression, str):
        raise ValueError("Expression must be text.")
    tokens = _tokenize(expression)
    stack = Stack()
    postfix = []
    expects_operand = True

    for token in tokens:
        if re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)|[A-Za-z_][A-Za-z0-9_]*", token):
            if not expects_operand:
                raise ValueError("Missing operator between operands.")
            postfix.append(token)
            expects_operand = False
            if trace is not None:
                trace(token, "append operand", list(stack.items), list(postfix))
        elif token == "(":
            if not expects_operand:
                raise ValueError("Missing operator before '('.")
            stack.push(token)
            expects_operand = True
            if trace is not None:
                trace(token, "push opening parenthesis", list(stack.items), list(postfix))
        elif token == ")":
            if expects_operand:
                raise ValueError("Unexpected ')' or missing operand.")
            while not stack.is_empty() and stack.peek() != "(":
                operator = stack.pop()
                postfix.append(operator)
                if trace is not None:
                    trace(token, f"pop {operator}", list(stack.items), list(postfix))
            if stack.is_empty():
                raise ValueError("Mismatched parentheses: missing '('.")
            stack.pop()
            expects_operand = False
            if trace is not None:
                trace(token, "discard matching parentheses", list(stack.items), list(postfix))
        else:
            operator = token
            if expects_operand:
                if operator not in "+-":
                    raise ValueError(f"Unexpected operator: {operator!r}.")
                operator = "u" + operator
                stack.push(operator)
                if trace is not None:
                    trace(token, f"push unary {operator}", list(stack.items), list(postfix))
                continue
            while (
                not stack.is_empty()
                and stack.peek() != "("
                and (
                    _PRECEDENCE[stack.peek()] > _PRECEDENCE[operator]
                    or (
                        _PRECEDENCE[stack.peek()] == _PRECEDENCE[operator]
                        and operator not in _RIGHT_ASSOCIATIVE
                    )
                )
            ):
                popped = stack.pop()
                postfix.append(popped)
                if trace is not None:
                    trace(token, f"pop {popped} by precedence", list(stack.items), list(postfix))
            stack.push(operator)
            expects_operand = True
            if trace is not None:
                trace(token, f"push operator {operator}", list(stack.items), list(postfix))
    if expects_operand:
        raise ValueError("Expression ends where an operand is required.")
    while not stack.is_empty():
        operator = stack.pop()
        if operator == "(":
            raise ValueError("Mismatched parentheses: missing ')'.")
        postfix.append(operator)
        if trace is not None:
            trace(operator, f"drain operator {operator}", list(stack.items), list(postfix))
    return " ".join(postfix)


def evaluate_postfix(postfix_expression, variables=None, trace=None):
    """Evaluate a numeric postfix expression using an explicit operand stack."""
    if not isinstance(postfix_expression, str):
        raise ValueError("Postfix expression must be text.")

    tokens = postfix_expression.split()
    if not tokens:
        raise ValueError("Postfix expression cannot be empty.")

    values = {} if variables is None else variables
    stack = Stack()
    binary_operators = {
        "+": lambda left, right: left + right,
        "-": lambda left, right: left - right,
        "*": lambda left, right: left * right,
        "/": lambda left, right: left / right,
        "^": lambda left, right: left ** right,
    }

    for token in tokens:
        if token in binary_operators:
            if len(stack.items) < 2:
                raise ValueError(f"Operator {token!r} does not have two operands.")
            right = stack.pop()
            left = stack.pop()
            try:
                result = binary_operators[token](left, right)
            except (OverflowError, ZeroDivisionError, ValueError) as error:
                raise ValueError(f"Cannot evaluate operation {left} {token} {right}.") from error
            if isinstance(result, complex) or not math.isfinite(result):
                raise ValueError(f"Operation {left} {token} {right} has no finite real result.")
            stack.push(result)
            action = f"apply {token}"
        elif token in {"u+", "u-"}:
            if stack.is_empty():
                raise ValueError(f"Unary operator {token!r} does not have an operand.")
            value = stack.pop()
            result = value if token == "u+" else -value
            stack.push(result)
            action = f"apply {token}"
        else:
            try:
                value = float(token)
            except ValueError:
                if token not in values:
                    raise ValueError(f"No numeric value was provided for variable {token!r}.")
                try:
                    value = float(values[token])
                except (TypeError, ValueError) as error:
                    raise ValueError(f"Variable {token!r} must have a numeric value.") from error
            if not math.isfinite(value):
                raise ValueError(f"Operand {token!r} must be finite.")
            stack.push(value)
            action = f"push {token}"

        if trace is not None:
            trace(token, action, list(stack.items))

    if len(stack.items) != 1:
        raise ValueError("Postfix expression must leave exactly one result.")
    return stack.pop()


def evaluate_expression(expression, variables=None, trace=None):
    """Convert and evaluate an infix expression using the project's stack algorithms."""
    postfix_expression = infix_to_postfix(expression)
    return evaluate_postfix(postfix_expression, variables=variables, trace=trace)


# -------------------------------------------------
# STACK EXECUTION
# -------------------------------------------------

if __name__ == "__main__":

    print("\n========================================")
    print("          PHASE 1 - STACK")
    print("========================================")

    stack = Stack()

    print("\n1. PUSH OPERATION")

    stack.push("CA-2016-152156")
    stack.push("CA-2016-138688")
    stack.push("US-2015-108966")

    print("Stack after push:")
    stack.display()

    print("\n2. PEEK OPERATION")
    print("Top element:", stack.peek())

    print("\n3. POP OPERATION")
    print("Popped element:", stack.pop())

    print("Stack after pop:")
    stack.display()

    print("\n4. LIFO PRINCIPLE")
    print("Last inserted element is removed first.")

    print("\nStack execution completed.")
    
