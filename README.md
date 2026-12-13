# Local Operations Triage

## Operational purpose and my role

**Giving leaders a clearer view of priorities and follow-up.**

I translated a fragmented message flow into requirements for topic histories, review queues, follow-up actions and archives, and iterated on the dashboard with AI-assisted implementation. Local classification rules support this workflow without recurring model calls in the demonstrated processing path.

![Fictional demonstration](screenshots/english-overview.png)

## Live demonstration

[Open the interactive demo](https://seleneza.github.io/local-operations-dashboard/demo/) · [All case studies](https://github.com/seleneza)

Runs with fictional data; no live accounts or operational systems are connected.

**A working, fictional demonstration of an operations dashboard: turn scattered messages into reviewable topics, follow-ups and archives, using local rules rather than recurring AI inference.**

![Fictional dashboard with topic timeline and monthly archive](screenshots/english-overview.png)

## Business problem and my role

Managers need a clear view of what requires attention across messages and ongoing discussions. Individual messages are poor substitutes for a chronological topic history and an explicit next action.

## Try it

Python 3.10+ and a browser. No third-party Python packages or API keys.

```sh
python3 src-sanitized/classify_local_sanitized.py --input demo/records.csv --actions demo/actions.csv --config src-sanitized/config.example.json --output-dir demo --as-of 2026-12-12
python3 -m unittest discover -s tests -v
python3 -m http.server 8765 --bind 127.0.0.1 --directory demo
```

Open **http://127.0.0.1:8765**. The included snapshot can also be opened directly from `demo/index.html` where browser policy allows it.

## Architecture

```mermaid
flowchart LR
    A[Fictional CSV records] --> B[Site and category rules]
    B --> C[Thread or similarity grouping]
    C --> D[Reference-date and status rules]
    D --> E[Local JavaScript snapshot]
    E --> F[Browser dashboard]
    G[Fictional assigned actions] --> E
    F --> H[Human review and local archive controls]
```

| Component | What to inspect |
| --- | --- |
| [Classifier](src-sanitized/classify_local_sanitized.py) | CSV ingestion, keyword rules, native thread IDs, token similarity and date extraction |
| [Input data](demo/records.csv) | Four fictional messages, including an ambiguous request |
| [Dashboard](demo/index.html) | Tasks first, active topics, timeline details and monthly archives |
| [Browser logic](demo/app.js) | Search and filters, escaped text, local archive/restore |
| [Tests](tests/test_classifier.py) | Grouping, archive dates, ambiguous input and negated completion |

## Demonstrated result

At the fixed reference date **2026-12-12**, four records produce **three topics and one separately supplied action**. Two messages share a timeline, a past event is archived and ambiguous content stays available for review. These counts describe a tiny test fixture, not production accuracy or scale. Tasks are supplied in a separate CSV; the classifier does not infer assignments from messages.

## What this does—and its limits

- Python standard-library processing; no model inference or network requests in this demo.
- Original operational context included a local collector and SQLite. Those private components are excluded here; this repository tests the sanitized CSV derivative.
- Keyword and similarity rules can misclassify or merge unrelated items. Human review remains necessary.
- A conservative negation guard keeps “not completed yet” open. It does not understand language generally and may leave mixed-status messages open.
- Past event dates trigger archiving, which does not prove that every associated task is complete.
- Archive overrides belong to one browser profile; they are not shared workflow state.
- ChatGPT was used during development. **Cost savings and time savings have not been measured.** Local processing does not imply that an cloud-synchronised source project never synchronises data.

## Privacy and provenance

All included records, people and venues are fictional. No employer name, private messages, contact directory, database, credentials or original operating paths are included. This is an adapted demonstration, not a production export. See [source changes](src-sanitized/README.md).

## Upstream data collection

[Local Information Hub](https://github.com/seleneza/local-information-hub) demonstrates the separate collection and consolidation layer. Its `records.csv` output has been tested with this dashboard classifier. Its `bundle.json` also preserves cross-source candidate links for review; those links are not automatically treated as approved dashboard topics. This is a verified fictional file interface, not a claim of a deployed live connection.
