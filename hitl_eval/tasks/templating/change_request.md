# Change request: default values

Add a `default` filter that takes an argument: `{{ nickname|default:"friend" }}`.

- If the variable is missing, `None` or an empty string, the placeholder uses
  the argument (a double-quoted string, which may contain spaces) instead of
  raising.
- This includes dotted names where any part of the path is missing:
  `{{ user.nick|default:"x" }}` works even when `user` isn't in the context.
- Filters after it still apply: `{{ x|default:"anon"|upper }}` gives `ANON`.
- The default text is HTML-escaped like any other value.
- Without `default`, a missing variable must still raise `KeyError` as before.
