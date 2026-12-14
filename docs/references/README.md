# References

Papers and repositories behind the project's decisions. This directory holds citations and notes
only: no PDFs, no data. The citations live in one place, [`references.bib`](references.bib), which
the final report also cites from ([decision-147]); this file holds what each source is for, under
its key.

To add a paper, add its BibTeX entry to `references.bib`, adapted as the comment at its top says,
then add a section here with its key, where to obtain it if that is not its DOI, and what we used it
for, so each decision can be traced to a source. A test fails while a key is in one file and not the
other, or while the report cites a key that `references.bib` lacks.

Other documents in `docs/` keep their citations readable as written, "Vogt et al. (2021)", since
GitHub does not render `@key`. Each source they cite still gets an entry here and in
`references.bib`, so every source can be found in one place.

## Datasets and competitions

### Inches and Crestani (2012)

- **Key:** `inches2012overview`
- **Data:** PAN-2012 on Zenodo, DOI 10.5281/zenodo.3713280 (provenance and checksums in `data/README.md`).
- **Used for:** how the corpus was built (Perverted-Justice positives, Omegle and IRC negatives, 25-minute
  segmentation, 150-message cap); problem 1 (predator authors) as the label and problem 2 (suspicious
  lines) as a participant-submitted, single-expert label that cannot define positives (sections 2.1, 4.2).

### Villatoro-Tello et al. (2012)

- **Key:** `villatorotello2012twostep`
- **Used for:** origin of VTPAN (the pre-filtering in section 3.2, Tables 1 and 5); an independent use of
  "conversation is suspicious if at least one predator appears in it"; the count cross-check in
  `docs/pan2012-structure.md`.

## Early detection

### Vogt, Leser and Akbik (2021)

- **Key:** `vogt2021early`
- **Code:** `https://gitlab.com/early-sexual-predator-detection/eSPD-datasets` (MIT-licensed processing
  code; PAN-2012 and ChatCoder2 data are not included).
- **Used for:** defining early detection and latency-weighted F1 (section 3.2); why PAN-2012 segments are
  a weak basis for earliness; PANC construction; that some segments over 150 messages were not filtered;
  VTPAN described in section 2.2.2.

### An et al. (2025)

- **Key:** `an2025revisiting`
- **Code:** `https://github.com/jinmyeongAN/SCoRL` (from the paper's footnote).
- **Used for:** the latency-weighted F1 equations (1)-(3) as applied to turns; the PANC statistics and the
  10:1 downsampled test set; hard negatives (cybersex between adults) as the main false-positive risk.
  Also cited in [TASK-12] for treating age and location questions as context only in the d1 question set.
  What the paper supports (section 3.1): its turn-level risk label is 0 for the luring-communication-theory
  stages PI (exchange of personal information) and Others, and 1 for G (grooming) and A (approach), because
  PI "reflects conversational patterns that can occur in regular dialogues". That is a labeling choice, not a
  measured rate: in the passages read it gives no counts of age or location questions in benign chat and does
  not name age or location as PI. Its Appendix B (Figures 7 and 8) shows a consensual adult cybersex chat as
  a hard negative.

## Grooming strategies

### Ringenberg et al. (2022)

- **Key:** `ringenberg2022scoping`
- **Where to obtain:** the first author's publications page, `https://tringenb.me/publications/`, or through a
  university library. The PDF is not committed.
- **Used for:** the primary source for the grooming-strategy taxonomy (`docs/grooming-taxonomy.md`, [TASK-21])
  and the strategies the d1 question set targets ([TASK-12]).
  - Section 5 lists the post-Internet strategies: enticements, risk assessment, trust, sexualization, fantasy,
    secrecy, isolation, authority, meeting, media progression, deception, substance use as a tool, coercion
    and repetition (5.1-5.7.5).
  - Section 5.2 (risk assessment): offenders sought reassurance about the age gap and asked about the child's
    location and environment, and risk assessment started early, often within the first 20% of a
    conversation (Black et al., 2015) or the first 2 hours (Williams et al., 2013).
  - Section 5.7.4 (deception): lying about age, gender and appearance.
  - Section 6: authority is not present in the online grooming literature, and little overt coercion was
    found online.
  - Sections 6 and 8: internet sting datasets may not represent real grooming, so compare with caution.
  - Strategy definitions used in the taxonomy (read 2026-12-05): enticements 5.1, trust 5.3, sexualization
    5.4 (direct versus gradual), fantasy 5.5, secrecy 5.6, isolation 5.7, authority 5.7.1, meeting 5.7.2,
    media progression 5.7.3 (moving to other platforms or mediums), repetition 5.7.5; substance use and
    coercion are unnumbered paragraphs after 5.7.5. Section 6: substance use absent online; coercion rare
    online (guilt and peer pressure). Section 8: repetition, time on a strategy and its position in a chat as
    possible detection features.

### Bihani (2025)

- **Key:** `bihani2025reasoning`
- **Where to obtain:** Purdue's thesis repository, through the DOI in its entry. The team's local copy is
  not committed here.
- **Used for:** a secondary source that regroups the strategy literature into six categories (section 2.1.3,
  pp. 29-33): rapport building and deceptive trust development, compliance testing, sexual desensitization,
  secrecy and isolation, coercion and pressure, and meeting initiation. It files exchange of personal
  information (age, sex, location) under rapport building, and its PAN-2012 annotation protocol labels
  grooming only when an age discrepancy is stated or can be inferred (annotators diverged most on age
  disclosures; dynamic labeling on p. 67).

## Notes on use

- The ChatCoder2 corpus is available from its authors on request only and must not be redistributed;
  PANC needs it, so this project does not assume PANC or VTPAN are available (see
  `docs/pan2012-structure.md`).
- Claims drawn from these papers should cite the section or table, as the findings doc does.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-147]: <../../backlog/decisions/decision-147 - The-report-builds-to-PDF-through-LuaLaTeX-or-to-Word-through-reference.docx-with-one-uv-script-citing-from-the-projects-single-APA-7-bibliography-in-docs-references.md>
[TASK-12]: <../../backlog/tasks/task-12 - Write-the-d1-question-set.md>
[TASK-21]: <../../backlog/tasks/task-21 - Define-the-grooming-strategy-taxonomy.md>
