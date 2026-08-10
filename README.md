# labelaudit-cli

Reads a JSONL classification file and reports labels that fall below a count
threshold, duplicate texts that carry different labels, and lines that fail to
parse. Input records need a `label` string and one of `text`, `id`, or `prompt`.

```
python -m labelaudit train.jsonl --min-count 20
```

Add `--json` for a machine-readable report or `--strict` to exit 3 when rare
labels or conflicts are found. Exit codes: 0 clean, 2 unreadable input or parse
errors, 3 strict findings. Tests run with `python -m unittest discover -s tests`.
