# References

Papers, reports, web pages and laws behind the project's decisions and its final report. This
directory holds citations and notes only: no PDFs, no data. The citations live in one place, [`references.bib`](references.bib), which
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

## Language and annotation

### Hovy and Yang (2021)

- **Key:** `hovy2021importance`
- **Used for:** the report's nature of the data: what is said versus what is meant (stated and inferred meaning).

### Song et al. (2025)

- **Key:** `song2025subjective`
- **Used for:** the report's bias section: subjectivity of ground-truth labels.

### Weld et al. (2021)

- **Key:** `weld2021conda`
- **Used for:** CONDA, the harmless game chat in the bias analysis, and the report's data-quality discussion: its utterance labels reached a Fleiss' κ of .785 among gamer annotators (.755 for the whole group) in a preliminary round, while its word-level slot labels, slang among them, were assigned automatically from lexicons (p. 2409).

### Ringenberg, Seigfried-Spellar and Rayz (2021)

- **Key:** `ringenberg2021implications`
- **Used for:** the report's data section and dataset gap: sting conversations differ significantly from those with real victims. Only the abstract has been read, so the report claims no more than that finding.

### Morris et al. (2023)

- **Key:** `morris2023embeddings`
- **Used for:** embedding inversion: stored text embeddings can be turned back into much of their text, so an
  index's embeddings saved or leaked without its corpus still expose the chats (privacy; the test against
  Sentinel's index was planned and not run). Cited in the Word report only.

### McGhee et al. (2011)

- **Key:** `mcghee2011learning`
- **Used for:** the stages of a grooming conversation behind the report's "how early".

## Trustworthy AI

### National Institute of Standards and Technology (2023)

- **Key:** `nist2023airmf`
- **Used for:** the trustworthy-computing section's properties (AI RMF 1.0).

### Liu et al. (2023)

- **Key:** `liu2023trustworthy`
- **Used for:** the trustworthy-computing section. The report's draft listed it as ICLR 2024; only the arXiv preprint was found.

### Lyu, Apidianaki and Callison-Burch (2024)

- **Key:** `lyu2024faithful`
- **Used for:** the trustworthy-computing section: faithful explanation.

### Lenat and Marcus (2023)

- **Key:** `lenat2023generative`
- **Used for:** the trustworthy-computing section.

## Platforms, moderation and extremism

### Koneru and Vonck (2025)

- **Key:** `koneru2025sentinel`
- **Used for:** Sentinel's open-sourcing and how it works (the report's application and model behaviors). Cited in [`review-burden.md`](../review-burden.md) as Roblox (2025b).

### Koneru (2025)

- **Key:** `koneru2025moderation`
- **Used for:** Roblox's AI moderation at scale (the report's review-cost section). Cited in the draft as Roblox Corporation (2025a), and in [`review-burden.md`](../review-burden.md) as Roblox (2025a); the post is signed by Naren Koneru.

### Roblox Corporation (2025)

- **Key:** `roblox2025warning`
- **Used for:** Roblox's announcement of its early-warning system. Cited by the video's slide 2. David's typed list had it as Roblox Corporation (2025b); the report's text does not cite it, so the generated list leaves it out. Not checked against the page, which refuses automated requests.

### TechCrunch (2026)

- **Key:** `techcrunch2026age`
- **Used for:** Roblox's global age checks for chat (January 2026). The byline is not checked: the page refuses automated requests.

### Liquid AI (2026)

- **Key:** `liquidai2026d1`
- **Used for:** d1-omni-600M's model card. The pinned revision is in the [top-level README](../../README.md).

### Barrett (2020)

- **Key:** `barrett2020moderates`
- **Used for:** outsourced content moderation and the cost of human review.

### Hamming (2025)

- **Key:** `hamming2025virtual`
- **Used for:** extremist use of Roblox and platform hopping (the dataset-gap section). Cited in the draft and in [`extremism-and-dataset-gap.md`](../extremism-and-dataset-gap.md) as GNET (2025); the post is signed by Tore Hamming.

### Koehler, Fiebig and Jugl (2023)

- **Key:** `koehler2023gaming`
- **Used for:** extreme-right recruitment of children on gaming platforms (the dataset-gap section). The article itself has not been read: only the metadata is checked, and the report's points come from the authors' GNET summary (2022).

### Schlegel (2021)

- **Key:** `schlegel2021extremists`
- **Used for:** extremists' use of gaming and gaming-adjacent platforms (the dataset-gap section).

### Argentino and Lindsay (2026)

- **Key:** `argentino2026remotely`
- **Used for:** 764 and the Com network (the dataset-gap section).

## Law

### 18 U.S.C. § 2256

- **Key:** `usc2256`
- **Used for:** the statutory definition of child sexual abuse material (the privacy section).

### 18 U.S.C. § 2258A

- **Key:** `usc2258a`
- **Used for:** providers' duty to report to NCMEC and to preserve reports (privacy, trustworthy computing, policy).

### 18 U.S.C. § 2258B

- **Key:** `usc2258b`
- **Used for:** providers' limited immunity for reports to NCMEC, lost on reckless disregard, as in
  *Lawshe v. Verizon* (policy). Cited in the Word report only.

### Cal. Civ. Code § 1798.100

- **Key:** `calciv1798100`
- **Used for:** California's retention limit (policy recommendations).

### Arkansas Children and Teens' Online Privacy Protection Act (2025)

- **Key:** `arkansas2025ctoppa`
- **Used for:** Arkansas's retention limit for children and teens under 17, § 4-88-1503(a)(1)(D)
  (policy recommendations; the Arkansas row in `docs/policy-analysis.md`). Cited in the Word report only.

### Children's Online Privacy Protection Rule (16 C.F.R. pt. 312)

- **Key:** `coppa2025rule`
- **Used for:** COPPA: chat text as personal information, consent and retention (privacy, policy).

### REPORT Act (2024)

- **Key:** `reportact2024`
- **Used for:** the extended reporting and preservation duties (policy recommendations).

### Lawshe v. Verizon Communications, Inc. (2025)

- **Key:** `lawshe2025verizon`
- **Used for:** liability for automated reports to NCMEC (the report's "Innocent until proven guilty"). Checked against the opinion (Doc. 45); the details are in [`policy-analysis.md`](../policy-analysis.md).

### In re Roblox Corp. Child Sexual Exploitation and Assault Litigation

- **Key:** `roblox2025mdl`
- **Used for:** the federal multidistrict litigation against Roblox, centralised in the Northern District of California in December 2025 (policy recommendations). Docket 3:25-md-03166-RS.

### Regulation (EU) 2022/2065 (Digital Services Act)

- **Key:** `dsa2022`
- **Used for:** the EU reporting route, Art. 18 (the dataset-gap section).

## Notes on use

- The ChatCoder2 corpus is available from its authors on request only and must not be redistributed;
  PANC needs it, so this project does not assume PANC or VTPAN are available (see
  `docs/pan2012-structure.md`).
- Claims drawn from these papers should cite the section or table, as the findings doc does.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-147]: <../../backlog/decisions/decision-147 - The-report-builds-to-PDF-through-LuaLaTeX-or-to-Word-through-reference.docx-with-one-uv-script-citing-from-the-projects-single-APA-7-bibliography-in-docs-references.md>
[TASK-12]: <../../backlog/tasks/task-12 - Write-the-d1-question-set.md>
[TASK-21]: <../../backlog/tasks/task-21 - Define-the-grooming-strategy-taxonomy.md>
