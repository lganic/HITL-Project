"""Split a template into ("text", str) and ("expr", str) tokens."""

OPEN, CLOSE = "{{", "}}"


def tokenize(template):
    tokens, position = [], 0
    while True:
        start = template.find(OPEN, position)
        if start == -1:
            if position < len(template):
                tokens.append(("text", template[position:]))
            return tokens
        if start > position:
            tokens.append(("text", template[position:start]))
        end = template.find(CLOSE, start + len(OPEN))
        if end == -1:
            raise ValueError(f"unterminated placeholder at offset {start}")
        expression = template[start + len(OPEN):end].strip()
        if not expression:
            raise ValueError(f"empty placeholder at offset {start}")
        tokens.append(("expr", expression))
        position = end + len(CLOSE)
