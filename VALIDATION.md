# Validation and limitations

**Scope:** BGA 0.1.0 in development. Review date: 2026-12-16. Baseline: [b486c212babf](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/b486c212babfe543b76fec54da17e4490920607e). The citation work is a local candidate based on that snapshot.

## Evidence from the baseline review

| Area | Observation | Scope |
| --- | --- | --- |
| Python syntax | 20 tracked Python files parsed without syntax errors. | Static checks only. |
| Documentation | 44 local references checked across the two HTML pages. No unresolved local targets or duplicate IDs found. | Baseline pages only. |
| Individual reports | 268 existing status and detail rows matched across three local HTML comparisons. | Presentation fidelity only. No sample files are included here. |
| Offline interface | Edge checks covered widths of 320, 390, 1024 and 1440 pixels. Both report types displayed without external scripts. | Browser-specific checks of existing results. |
| Multi-sample reports | The sample fixture displayed 21 status cells. Table controls and SVG, PNG, TSV and print exports were exercised. | One three-sample example. |
| Public site | GitHub Pages published the baseline successfully. | Site deployment only. |

## Citation review

- The software and external dataset are distinct works. Only the dataset has a DOI in the current metadata.
- The ORCID matches the creator identifier on the [Zenodo dataset record](https://zenodo.org/records/21781105). The author supplied the current affiliation.
- The citation file passed the [official CFF 1.2.0 schema](https://github.com/citation-file-format/citation-file-format/blob/1.2.0/schema.json) check. The local consistency check confirmed version 0.1.0 across the package, report metadata, citation file, site and documentation.
- Edge displayed the four citation formats for both works at 320, 390 and 1440 pixels in the homepage, guide, staged guide and two fictional offline reports. Checks covered clipboard text with a simulated clipboard, blocked clipboard access, the BibTeX and RIS downloads and the software CFF download. Downloaded CFF content matched the source.
- The local Pages build used the baseline revision for testing. The deployed site uses the revision associated with its Pages build. Browser clipboard permissions depend on the user's environment.

## What remains unverified

- The three existing execution-status tests were identified, but no passing result for this candidate was established in this review.
- No end-to-end platform certification, performance benchmark, external reproducibility assessment or biological accuracy study was performed.
- Rendering in other browsers, screen-reader behavior, and import into specific reference managers have not been independently certified.
- Data availability, tool versions and run duration depend on the original records. Missing information must not be interpreted as a negative biological result.

## Interpreting these checks

These observations support a review of the documentation and reporting interface. They do not establish scientific validity or readiness for clinical or diagnostic use. Record the exact release identifier, review date, scope, reviewer and unresolved issues with any future validation evidence.
