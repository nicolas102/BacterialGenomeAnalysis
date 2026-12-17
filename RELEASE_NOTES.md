# BGA v0.1.0 — First public release

**Draft for review · 17 December 2026**

The proposed version is under review. No release date has been assigned. The software DOI is reserved and unpublished.

## What readers can expect

Bacterial Genome Analysis (BGA) presents results in individual HTML reports, a multi-sample dashboard and structured TSV summaries. The proposed first release focuses on making reports easier to inspect, compare and cite.

| Feature | What it offers |
| --- | --- |
| Individual reports | A sample overview, module status, detailed results and references in one offline HTML document. |
| Multi-sample dashboard | Cross-sample tables, linked individual reports and chart exports in SVG and PNG. Links to individual reports depend on the original folder layout. |
| Reading and sharing | Light and dark themes, printable views and TSV exports. Skipped or unavailable results remain distinct from negative observations. |
| Citation | APA, BibTeX, Vancouver and RIS formats with separate attribution for software and external databases. |

## Evidence and limitations

Linux is the documented platform. Native Windows and macOS support have not been established. Older reports may omit version information.

The [validation record](VALIDATION.md) distinguishes checks of the reporting interface from historical study results. The [benchmark inventory](VALIDATION.md#public-benchmark-records) covers four technical records and sixteen biological records. The author confirmed equivalence of the analysis core, program versions and databases. The exact historical commit remains unknown.

Documentation checks do not certify end-to-end performance, scientific accuracy or clinical suitability. Review of the historical comparisons and a decision on the candidate's functional readiness remain open.

## Attribution

BGA is distributed under the [MIT License](LICENSE). See the [project website](https://nicolas102.github.io/BacterialGenomeAnalysis/), [changelog](CHANGELOG.md) and [citation metadata](CITATION.cff).

Until the software DOI is registered, cite the exact source revision used. The reserved software identifier is `10.5281/zenodo.25308095`. Cite the [external database edition](https://doi.org/10.5281/zenodo.21781105) separately if applicable.
