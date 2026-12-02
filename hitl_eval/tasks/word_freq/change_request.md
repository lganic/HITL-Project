# Change request: stopwords

Add an optional keyword argument `stopwords` to `top_words` (default `None`).
It accepts any iterable of strings, such as a list, set, tuple or generator.
Words in `stopwords` are left out of the counts, compared case-insensitively.
Existing behaviour must not change when `stopwords` is not given.
