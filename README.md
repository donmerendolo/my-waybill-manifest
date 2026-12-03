# my-waybill-manifest

My [Waybill](https://github.com/donmerendolo/waybill) manifest for Dispatcharr (Waybill 1.20.0 or later).

In Waybill's plugin settings, set **Manifest URL** to:

```text
https://raw.githubusercontent.com/donmerendolo/my-waybill-manifest/main/waybill.yaml
```

Plan and Apply then download it on every run. After a push, GitHub can serve the previous version for about 5 minutes.

## Checking a change

`tests/check.py` replays the manifest's matching over the stream names in `tests/streams.txt` and compares the result with `tests/expected.tsv`:

```bash
uv run tests/check.py
```

It lists every name that changed channel and exits with 1 if any did. When the changes are the ones you wanted, accept them:

```bash
uv run tests/check.py --update
```

It reimplements Waybill's matching (the clean chain, the four matcher types, `keep`/`drop`) and ignores priorities, tags and `epgSchedule`. If it disagrees with Waybill's Plan, trust the Plan.
