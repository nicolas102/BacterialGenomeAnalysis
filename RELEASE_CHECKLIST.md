# BGA 0.1.0 release checklist

**Published 17 December 2026** · [GitHub](https://github.com/nicolas102/BacterialGenomeAnalysis/releases/tag/v0.1.0) · [Zenodo](https://doi.org/10.5281/zenodo.25308095)

The first public development release is intended for research. Publication does not certify scientific accuracy, independent reproducibility or clinical suitability.

The selected code baseline is [de8022e](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/de8022e0042e8a8413cc325cf2fa06fd628ccf5d). The candidate adds release documentation only. The checks below apply to the public baseline.

## Evidence on file

- [x] [MIT license](LICENSE), [citation metadata](CITATION.cff) and [contribution guidelines](CONTRIBUTING.md) are present.
- [x] [Release notes](RELEASE_NOTES.md) and [changelog](CHANGELOG.md) identify the released version.
- [x] [Documentation and citation checks](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/runs/50126083321) and [Pages deployment](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/runs/50126083475) passed for the documentation snapshot above.
- [x] [Historical evidence and source identifiers](VALIDATION.md#public-benchmark-records) are documented with their limitations.
- [x] [Internal agreement on the manuscript revisions](VALIDATION.md#internal-manuscript-review) is recorded.
- [x] The [Zenodo record](ZENODO.md) distinguishes the registered software DOI from the published dataset DOI.

## Limitations submitted for acceptance

| Evidence gap | Effect on the proposed release |
| --- | --- |
| [Independent functional review](INDEPENDENT_REVIEW.md) is pending. | Disclose that there is no independent assessment. No external endorsement or certification is claimed. |
| Passing results for the three execution-status tests have not been documented for a final candidate. | Functional readiness remains undecided. Documentation checks alone cannot establish it. |
| The historical commit and the exact provenance of the local hybrid files remain unresolved. | Present the benchmarks as historical observations. Preserve the author's equivalence statement and the file provenance caveat together. |
| The team agreed with the manuscript revisions. Separate assessment of the comparisons and journal peer review remain undocumented. | Attribute study results to the authors and avoid claims of independent scientific validation. |
| Linux is the documented platform. Older reports may omit version information. | Avoid claims of native Windows or macOS support or attribution of undated reports to this release. |

## Review status

- [x] Select the code baseline and identify the documentation-only revision proposed for publication.
- [ ] Record the available functional test results, including the status of the three execution-status tests.
- [ ] Document the disposition of the historical commit and local file provenance questions in [VALIDATION.md](VALIDATION.md) and the study supplement. Retain explicit limitations where evidence is unavailable.
- [ ] Record any separate author assessment of the historical comparisons and its scope.
- [x] Disclose the pending independent review and its implications in the [release notes](RELEASE_NOTES.md#evidence-and-limitations).
- [ ] Record unresolved issues, their impact and the maintainer's decision below. Keep manuscript acceptance, functional readiness and journal peer review distinct.

## Release decision

**Statement accepted by the maintainer**

> I approve publication of BGA 0.1.0 as a development release for research at the revision identified below. I accept the documented limitations for this scope and acknowledge that independent functional review is pending. The historical benchmarks describe the authors' study. This decision makes no claim of clinical suitability or independent validation.

Nicolás Forero Pineda agreed to this wording and the documented limitations on 17 December 2026. The maintainer subsequently authorized publication of the selected revision.

| Field | Current record |
| --- | --- |
| Release tag | `v0.1.0` |
| Code baseline (full SHA) | `de8022e0042e8a8413cc325cf2fa06fd628ccf5d` |
| Published commit | [6f3c3f1](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/6f3c3f164aa8145edc5a0b0d2203d5fe80f72f16) |
| Package tree (Git tree ID of bga_pipeline) | `c1c87a49e46cdd0b316ee0a4f51bac7964f3b898` |
| Evidence submitted | [Validation record](VALIDATION.md), documentation checks above and [release notes](RELEASE_NOTES.md) |
| Functional readiness and supporting evidence | Pending assessment |
| Limitations | All five limitations above accepted for the stated research scope |
| Publication decision | Approved and published on GitHub and Zenodo |
| Outstanding limitation | Independent functional review remains pending. |
| Maintainer and review date | Nicolás Forero Pineda · 17 December 2026 |

## Publication record

The [archive record](ZENODO.md) identifies the ZIP and checksum. The public tag preserves its original pre-publication wording. The current documentation cites the registered DOI.

- [ ] Confirm the approved version, date and limitations agree across the README, changelog, release notes, citation metadata and project website.
- [x] Record the final revision and public release URL. [Documentation checks](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/runs/50127298237) and [Pages deployment](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/runs/50127298030) passed for the tagged commit.
- [ ] Confirm the intended Zenodo record and check for duplicate archiving. Record the archive filename, checksum and matching revision.
- [x] Verify that the software DOI resolves to the published record before removing the reservation notice. Confirm that software and dataset citations remain separate.
