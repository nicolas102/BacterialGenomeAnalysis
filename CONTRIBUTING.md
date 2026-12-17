# Contributing to BGA

Start with the [issue forms](https://github.com/nicolas102/BacterialGenomeAnalysis/issues/new/choose) to describe a problem or propose an improvement. Search existing discussions first. For confidential matters, follow [SECURITY.md](SECURITY.md) or the [code of conduct](CODE_OF_CONDUCT.md).

## Preparing a change

1. Create a branch from the current main branch and keep the change focused.
2. Describe the behavior before and after the change. Use fictional names and values in examples. Remove identifying paths and metadata from screenshots.
3. Update affected documentation and add an entry under Unreleased in [CHANGELOG.md](CHANGELOG.md). Distinguish observations from unverified claims in [VALIDATION.md](VALIDATION.md).
4. Open a pull request with the checks performed and any remaining uncertainty. A maintainer reviews the change before merging.

## Documentation checks

From the repository root, use Node.js 22 and Python 3.11 with PyYAML for these checks.

```sh
node tools/check_docs.cjs
python tools/sync_citation.py --check
```

Edit [CITATION.cff](CITATION.cff) first for bibliographic changes. Regenerate the embedded copy with `python tools/sync_citation.py` and review its diff. Keep software and dataset identifiers separate.

For interface changes, check narrow and wide layouts, keyboard navigation, copy controls and offline presentation. Include only sanitized screenshots. Never commit private manuscripts, raw research records, access tokens or generated reports containing real identifiers.
