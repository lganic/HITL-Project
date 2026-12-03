# Change request: custom separator

Add a keyword argument `separator` to `slugify` (default `"-"`) and use it to
join words in place of the hyphen. `max_length` must count the separator's real
length. An empty separator raises `ValueError`. Existing behaviour must not
change when `separator` is not given.
