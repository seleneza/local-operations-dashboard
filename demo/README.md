# Run the fictional demonstration

From the repository root, with Python 3.10 or later:

```sh
python3 src-sanitized/classify_local_sanitized.py --input demo/records.csv --actions demo/actions.csv --config src-sanitized/config.example.json --output-dir demo --as-of 2026-12-12
python3 -m unittest discover -s tests -v
python3 -m http.server 8765 --bind 127.0.0.1 --directory demo
```

Open http://127.0.0.1:8765 in a browser. Stop the server with Ctrl-C.

Expected: four fictional records, three topics and one sample task. Two records form one active thread; one past event is archived; one ambiguous record stays in Needs review. Search, status and month filters affect topics; the assigned task panel stays visible. Manual archive changes stay in browser-local storage. No installation, model calls or external services are needed. The reference date is fixed; the committed timestamp is synthetic; a local rerun records its build time.
