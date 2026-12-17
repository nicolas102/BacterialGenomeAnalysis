# Validation and limitations

**BGA 0.1.0 in development** · Documentation review, 17 December 2026

The review started from [c35692e](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/c35692e). Its [Pages deployment](https://github.com/nicolas102/BacterialGenomeAnalysis/actions/runs/49920246430) succeeded. The new documentation workflow checks the revision shown in each workflow run. Its scope excludes scientific accuracy and end-to-end execution.

## Local documentation checks · 17 December 2026

| Check | Result | Scope |
| --- | --- | --- |
| Documentation checker | Passed | 78 local references in HTML and Markdown, including HTML fragment targets. External URLs and Markdown heading anchors were not tested. |
| Presentation assets | Passed | JavaScript syntax in the site and dashboard directories. All four templates include the citation panel. |
| Citation metadata | Passed | CFF validation with cffconvert 2.0.0 and synchronization with the embedded copy via the citation checker. |
| GitHub configuration | Parsed | PyYAML 6.0.2 read two issue forms and two workflows. The new workflow still needs its first GitHub Actions run. |

These local checks used Node.js 22 and Python 3.10 on Windows. They did not execute the analysis pipeline.

## Historical benchmark records

The authors' unpublished study materials include two summary tables. The counts below describe rows, which may include overlapping samples. Both tables record elapsed time, peak memory and a process exit status.

| Summary | Rows reviewed | Rows with exit status 0 |
| --- | ---: | ---: |
| Biological benchmark | 16 | 16 |
| Technical benchmark | 4 | 4 |

A zero exit status describes the recorded process. It cannot establish whether every module completed, whether results agree with a reference, or whether the current revision reproduces those results. The exact source revision for these tables remains unconfirmed. The manuscript, figures and source records are outside this repository.

Before attributing results to a release, record the source revision, evaluation date, environment, review criteria, evidence location and unresolved discrepancies. Keep confidential records outside public issues.

## Evidence from the baseline review

The following observations refer to [b486c212babf](https://github.com/nicolas102/BacterialGenomeAnalysis/commit/b486c212babfe543b76fec54da17e4490920607e). They have not all been repeated on the current revision.

| Area | Observation | Scope |
| --- | --- | --- |
| Python syntax | 20 tracked Python files parsed without syntax errors. | Static checks only. |
| Documentation | 44 local references checked across the two HTML pages. No unresolved local targets or duplicate IDs found. | Baseline pages only. |
| Individual reports | 268 existing status and detail rows matched across three local HTML comparisons. | Presentation fidelity only. No sample files are included here. |
| Offline interface | Edge checks covered widths of 320, 390, 1024 and 1440 pixels. Both report types displayed without external scripts. | Browser-specific checks of existing results. |
| Multi-sample reports | The sample fixture displayed 21 status cells. Table controls and SVG, PNG, TSV and print exports were exercised. | One three-sample example. |
| Public site | GitHub Pages published the baseline successfully. | Site deployment only. |

## Citation review

- The software DOI `10.5281/zenodo.25308095` is reserved and unpublished. It appears in the citation message. The published dataset DOI `10.5281/zenodo.21781105` belongs to the data reference alone.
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
