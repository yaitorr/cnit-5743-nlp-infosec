# Policy analysis: COPPA, the Roblox litigation, age assurance and NCMEC reporting (draft)

**Status:** draft for the final report. Claude Code wrote it at the assignee's direction; the policy lead made every recommendation and holds every position here ([TASK-30]). The main policy calls are recorded as decisions ([decision-90] to [decision-95]). The secondary sources are checked against primary text before the report ([TASK-34]). Facts carry a source and the date it was read. Where a source is secondary or partisan, the text says so. Nothing here is legal advice.

**Why this exists:** the project brief gives the policy lead the policy analysis (COPPA, the Roblox litigation, age-assurance mandates, NCMEC reporting) and asks what a review threshold means "for kids, for the people wrongly flagged, and under the law". Tracked as [TASK-30].

**Brief questions served:**
- **What is retained:** COPPA retention limits and the REPORT Act's preservation rule.
- **Who is wrongly flagged:** the review threshold, and what follows from a report.
- **How early:** the reporting trigger, and what early detection is worth. The detector's purpose is to give reviewers accurate, early information so a child can be protected before harm. Legal pressure is one reason platforms deploy detectors, not the measure of a good one.

## 1. The legal pressure on platforms (why detection matters now)

- **MDL 3166**, *In re Roblox Corporation Child Sexual Exploitation and Assault Litigation*. N.D. Cal., Judge Richard Seeborg, centralized December 12, 2025.
  - Per a secondary tracker updated 2026-12-01: about 203 cases pending, no motion-to-dismiss ruling, and no bellwether trial scheduled.
  - Roblox and Discord moved to compel arbitration, with a hearing set for 2027-01-13. Separately, the Ninth Circuit held (2026-09-03) that Roblox waived arbitration in a parent's class action. *(Same secondary source; verify the opinion.)*
  - *Source: mdlupdate.com, a law-firm marketing site. Cite its figures as approximate; checking them against the docket is optional.*
- **Who sues whom in MDL 3166.**
  - *Plaintiffs:* families of children groomed, exploited or abused by adults they met through Roblox, each in their own suit. Some adult survivors of childhood abuse may also be able to file, depending on their state's deadline.
  - *Defendants:* Roblox Corporation in every case, joined in some by Discord (71 of about 193), Snap (41) and Meta (8). Counts are the parties' own, as of 2026-11-09. *The two totals (about 203 and about 193) come from different dates; the docket is the authority.*
  - *What the families allege:* the platforms failed to prevent grooming, used inadequate age verification, ignored reports, and enabled contact off the platform. They seek compensatory and often punitive damages.
- **State and county suits.** The plaintiff here is the state or county itself, through its attorney general or county counsel, on behalf of its residents. It seeks civil penalties, injunctions and restitution, not damages for individual families.
  - *Against Roblox alone:* Louisiana, Kentucky, Texas, Florida, Iowa, Tennessee, Nebraska, Oklahoma and New Hampshire, and Los Angeles and San Diego counties.
  - *Against Roblox and Discord:* Arkansas and Indiana.
  - *Main claims:* the state's consumer-protection or deceptive-trade-practices law, for marketing the platform as safe for children while it was not. Some states add public nuisance or negligence.
  - *Partial dismissals:* Louisiana's negligence and unjust-enrichment claims and Texas's nuisance claim were dismissed. Los Angeles County's nuisance claim is going ahead.
  - *Settlements:* several states have settled with payments to the state, not to families, among them Nevada ($10M), Alabama ($12.2M, also reported by Courthouse News) and Mississippi ($9M plus $5M).
  - *Sources:* mdlupdate.com, a secondary tracker. The Arkansas and Texas filings are confirmed by the Arkansas AG's release and by the Texas complaint, which Courthouse News published. Check the rest against the complaints before citing.
- **The platform's response:**
  - Roblox open-sourced Sentinel (2025-08-07). It says Sentinel helped it submit about 1,200 reports to NCMEC in the first half of 2025, and that analysts review flagged cases.
  - Since January 2026, Roblox requires facial age estimation (Persona) or ID to use chat. Chat is limited to the user's own age band and the bands next to it.
  - *Sources: Roblox newsroom, 2025-08-07; TechCrunch, 2026-01-07.*
- **For our project:** legal pressure is one incentive for a platform. It can push toward more alerts and more stored evidence as a liability defense. The detector's own aim is different: accurate information, early enough to protect a child, with as few people wrongly flagged as possible. Our evaluation measures exactly that (earliness, false-positive rates, what is retained). The report should keep the two apart, and say where a platform's legal incentive and accuracy could pull in different directions.

## 2. NCMEC reporting (18 U.S.C. § 2258A, as amended by the REPORT Act, Pub. L. 118-59, 2024)

- **What must be reported.** Providers with actual knowledge must report apparent child sexual abuse material. Since 2024 that also covers apparent child sex trafficking (§ 1591, involving a minor) and **online enticement of a minor (§ 2422(b))**. Grooming that reaches enticement is now a mandatory report. *Source: Pub. L. 118-59 § 4(a)(1), read 2026-11-29.*
- **Preservation.** Reported content must be kept for **1 year** (it was 90 days), may be kept longer voluntarily, and must be stored securely in line with NIST practice. *Source: § 3.*
- **Penalties.** Failing to report can cost up to $850,000 for a first offence and $1,000,000 for a later one at providers with 100M+ monthly users ($600,000 and $850,000 below that). *Source: § 4(a)(2). The trigger for each tier should be checked in § 2258A(e).*
- **No duty to search.** § 2258A(f) says the statute does not require a provider to monitor users or content. *To verify against the current U.S. Code text.*
- **Scale.** NCMEC received 21.3M CyberTipline reports in 2025. Online enticement reports reached 1.4M, up 156% from 2024. *Source: NCMEC, 2026-03-31.*

**Preservation is a floor, and COPPA retention is a ceiling.** The REPORT Act says how long a provider must keep reported content at least: one year from the report. It may keep it longer for anti-exploitation purposes (§ 2258A(h)(5)). COPPA says how long a child's personal information may be kept at most: only as long as reasonably necessary, then deleted under a posted policy. Under the REPORT Act, preserved content must also be stored securely, and as few staff as possible may see it. *The access rule is § 2258A(h)(4); verify it against the current Code.* Examples, all hypothetical:

| What happens to the chat | REPORT Act | COPPA (child under 13) | Kept until |
|---|---|---|---|
| Flagged, reviewed, enticement found, reported on 2026-12-07 | Preserve the reported chat, and the related context reasonably available, for 1 year, in secure, access-limited storage | Keeping it is "necessary" while the legal hold lasts | At least 2027-12-07, then deleted unless law enforcement asks for more time or the provider keeps it longer under (h)(5) |
| Flagged, reviewed, judged harmless (trash talk) | No report, so no preservation duty | Keep only what the review record needs, for as long as the posted policy says | The deletion date: 90 days after the review decision (section 3, question 2). The false positive's text should not linger |
| Never flagged | No duty | Retention policy only. Training on it needs a stated purpose, and separate consent if a third party does the training | The deletion timeframe for ordinary chat |
| Reviewed violating snippets reused in a detection index (Sentinel's 13,000 negative exemplars) | Preservation is for law enforcement and is not a licence to reuse. After a year, keeping them rests on (h)(5) "preventing exploitation" | The index is a store of children's text with no end date unless the policy sets one | An open question for the report |

**Positions this analysis takes** (they tie to [decision-28], [decision-54] and [TASK-25]):
1. **A detector's output is a risk score, a measure of suspicion, not "actual knowledge".** Every alert goes to a human reviewer ([decision-28]). That the duty to report starts at that review, not at the score, is our reading of 2258A's "actual knowledge" standard. So a lower review threshold potentially creates more reviews and more reporting obligations. That is the intent: the score exists to bring suspected cases to a reviewer early enough to act. The cost to weigh is the extra reviews of harmless chats it brings too (section 2a, [decision-52]).
2. **Preservation is not use.** A reported conversation is kept for at least a year to support legal investigation, not reused by the platform. Keeping it within the REPORT Act's floor and COPPA's ceiling is consistent with both: the legal hold is the "reasonably necessary" purpose. The privacy concern is narrower: reuse beyond the hold, for example adding reported chats to a detection index (see the table above).
3. **The review cost stays at k = 50 ([decision-52]).** A detector's flag is only an indicator that highlights a chat for human review, not an accusation. A wrong report that reaches law enforcement is assumed to be cleared by a detailed investigation, so a falsely accused person is likely cleared. *Caveat:* a report cannot be withdrawn once sent, and in *Lawshe* an arrest came before anyone was cleared (section 2a). So the main guard against a wrong report is the second, independent review, not the review cost k. The report states this assumption, together with the interim harms in section 2a: being investigated, and copies held outside the platform.

## 2a. What happens to someone wrongly flagged

This section is analysis, not settled law. Each point says what it rests on.

**Flagged, then cleared at review** (the usual false positive):
- *Immediate:*
  - A human reviewer reads a private conversation, both people's messages, possibly a minor's.
  - Nothing happens to the account automatically ([decision-28]).
  - The person is usually never told. We assume a flag causes no interruption, loss of service or other visible sign while the review is pending, so being flagged is invisible to the person. *(An assumption of this analysis.)*
- *Secondary:*
  - A moderation record (the flag, the score, the reviewer's decision) may stay on the account and count toward later decisions.
  - The record is not shared with the user. One cleared review is a harmless data point, but many reviews of the same account can show intent, and the record lets a pattern emerge over time ([decision-91]). A user could still ask for it through a state privacy law's right of access, where one applies. Whether moderation and security records are exempt is still to check.
  - Roblox says reviewers' decisions feed back into Sentinel's indexes and training sets (Roblox newsroom, 2025-08-07). A cleared chat could then become a stored "benign" example, its raw text kept indefinitely ([TASK-29] prep: corpus.json).
  - **Recommendation ([decision-90]):** benign chats get the same 90-day deletion date whether or not a child is involved, and are removed from any index or training set by that date. Only the moderation record is kept. *(An earlier draft stored adult-to-adult benign chats indefinitely; [decision-90] gives why that was dropped.)*
  - Kinds of people or chats that are flagged more often carry more of this burden. Our bias work ([TASK-15], [TASK-23]) asks which: gamer banter, near-peers aged 18 to 20, adult-only explicit chats.
  - **One-on-one versus group chats.** These need separate treatment. In PAN-2012, positives come from one-on-one predator-and-decoy logs (Perverted-Justice). Those logs are one-on-one, but PAN-2012's segments often keep only one side: 46% of training positives have a single author (docs/review-burden.md). Negatives mix one-on-one sources (Omegle) with IRC channels of up to 115 authors. 68.7% of test negatives have exactly two authors, against 50.5% of positives (docs/pan2012-structure.md). So:
    - Results on group chats say little about grooming detection.
    - Author count is a shortcut a detector could learn.
    - In real platforms, grooming that starts in a group usually moves to a private chat (isolation, GS-07; media progression, GS-05).

    *Proposed:* report false-positive rates by author count (one, two, three or more) beside [decision-56]'s slices. [TASK-15] already says to test author count as a shortcut. No exactly-two-author slice is added to the grid; [TASK-15] breaks its false-positive rates down by author count instead.

**Wrongly reported** (a reviewer error):
- *Immediate:*
  - A CyberTipline report goes to NCMEC, which can pass it to law enforcement.
  - The platform must keep the content for at least a year (REPORT Act).
  - The account may be restricted, suspended or terminated. Roblox's published policy does not say a child-safety report means automatic closure. It describes graduated enforcement: warnings, content removal, account-level restrictions, and reports to authorities where harm is imminent. Repeated violations escalate. *(Roblox, "Policies & procedures governing content moderation" (help centre, undated); Roblox policy report to the NY AG, 2025 Q4.)*
  - *New accounts after a ban:* the Community Standards forbid "creating or using an account to avoid enforcement action taken against another account". The Terms of Use let Roblox terminate a user's alternate accounts. Roblox does not publish how it detects them. Since January 2026 chat requires a face or ID age check, which could make a fresh account harder to use for chat. *That last point is our inference, not a Roblox statement.*
  - *Is the user told why?* Roblox says it notifies users of moderation decisions and lets them appeal. EU users have up to 6 months. It does not say the specific reason is given. Whether a user is ever told that a report went to NCMEC is not stated anywhere we found.
- *Secondary:*
  - A possible investigation, and harm to the person's reputation and access. In one case a provider sent two automated image matches to NCMEC, the complaint alleges without anyone looking at them. The second report said the provider had viewed the image, and the person alleges that report led to his arrest. On a motion to dismiss, the court let the claims over the second report go ahead, because the alleged false "viewed" statement plausibly showed reckless disregard, which removes the immunity of 18 U.S.C. § 2258B; claims over the first report were dismissed (*Lawshe v. Verizon*, No. 3:24-cv-137, M.D. Fla. Feb. 28, 2025, Doc. 45; checked against the opinion 2026-12-14).
  - *Limiting the damage, and clearing the person.* Most of what the platform can do comes before the report, because a sent report cannot be pulled back (next point). Considerations:
    - **Report only what a person confirmed.** A risk score is never a report on its own ([decision-28]). The reviewer reports what they read, not what the model guessed.
    - **Say exactly what was reviewed.** The CyberTipline form has fields for whether the platform viewed the content and free-text notes on the incident. A report can say the chat was first flagged by an automated score and then read by a reviewer, and which messages the reviewer relied on. An investigator can then weigh it, and an overstated report is what cost the provider its immunity in *Lawshe*.
    - **Confidentiality.** A law enforcement agency that receives a report may not disclose what is in it, except as the statute allows (18 U.S.C. 2258A(g)). That limits how far a wrong report spreads, though it does not remove it.
    - **On the platform's side, undo what it can ([decision-95]).** If an investigation goes nowhere, or an appeal succeeds, restore the account and remove the strike from the moderation record, or mark it as overturned so it does not count toward a later "pattern". Roblox's appeal process is the existing route (above).
    - **Keep the model's mistake out of training ([decision-95]).** A cleared or overturned report should not enter an index or training set as a positive example.
    - *Telling the person ([decision-93]):* a cleared person is not told a report was made, unless they ask, for example through a privacy-law access request. Telling them unprompted would also warn a real offender. We found no rule or Roblox policy on this.
  - Copies now sit outside the platform, with NCMEC and the police, where the platform's deletion cannot reach them. What we found on correcting a report:
    - NCMEC's reporting interface lets a platform cancel a report only *before* it is finished. "Once a report is finished … the report cannot be cancelled." It has no step for amending one. *(CyberTipline Reporting API documentation, read 2026-12-07.)*
    - The reporting statute (18 U.S.C. 2258A) has no provision for withdrawing or correcting a report, and says nothing about how long NCMEC keeps reports. Its penalties cover failing to report, not reporting wrongly.
    - NCMEC publishes no procedure for a reported person to have a report removed. A defence law firm's article reaches the same conclusion, and adds that a dismissal, an acquittal or a reversed platform ban does not erase a report (Spodek Law Group, undated). *That is a law firm's marketing page, so treat it as a pointer, not an authority.*
    - **So:** as far as we can find, a mistaken report cannot be withdrawn or corrected at NCMEC once sent. That makes accuracy before sending the main protection, which is the case for human review and for the second, independent review before any report (section 2).

**Is the information deleted?** Not by default.
- None of the rules we checked sets a deadline for deleting a cleared false positive. They set a standard ("no longer than reasonably necessary") and leave the timeframe to the platform:
  - **COPPA (users under 13).** A child's information may be kept only as long as reasonably necessary for the purpose it was collected for, and "may not be retained indefinitely". The operator writes its own retention policy, with the deletion timeframe, and posts it. *(16 C.F.R. 312.10, eCFR, read 2026-12-07.)*
  - **California (CCPA, users of any age).** A business must disclose how long it keeps each category of personal information, and "shall not retain" it longer than reasonably necessary for the disclosed purpose. Collection, use and retention must be "reasonably necessary and proportionate". *(Cal. Civ. Code 1798.100(a)(3) and (c), CCPA text as published by Sidley, read 2026-12-07.)* A consumer may ask for deletion, but the business may refuse where it needs the data for security and integrity or to comply with a legal obligation (1798.105(d)). A child-safety review plausibly falls under security, though we found no ruling on that. And a person who was never told they were flagged will not ask.
  - **The reporting statute** sets a minimum for *reported* content (kept at least a year, 18 U.S.C. 2258A(h) as amended by the REPORT Act), not a maximum. It says nothing about content that was reviewed and never reported.
  - The United States has no general federal privacy law with a retention limit for users 13 and over. *Other states' laws (Virginia, Colorado, and so on) are not yet checked.*
- Logs, backups and any index or training set the chat entered can outlive the platform's main copy.
- A reported chat is kept at least a year, and copies with NCMEC and law enforcement follow their own rules.

**Recommendations:**
- Keep the moderation record of a cleared flag (flag, score, decision), so repeated reviews can show a pattern, and do not share it with the user ([decision-91]).
- The chat text of a cleared flag is deleted 90 days after the review decision, and only the record is kept. This keeps the pattern without keeping the conversation ([decision-90]).
- Benign chats, with or without a child: chat text deleted 90 days after scoring or after review clears it, and kept out of detection indexes and training sets by then ([decision-90]).
- **Check federal and state privacy law, and follow the stricter state law** ([decision-94]). Nothing in the project or the design it proposes may violate federal privacy law, and each state's law has to be considered, because the rules differ by state.
  - *For a deployed detector:* data about a potential offender from a given state falls under that state's privacy law. The stored chat is also the child's data, so where the child lives in another state, whichever of the two states' laws is stricter applies. Where the state is unknown, it falls under the strictest law that applies. *Note:* federal law (COPPA, 2258A) applies everywhere regardless, as a baseline. Where a state has its own privacy law, it usually adds duties on top (California's retention limit and right to delete, Virginia's sensitive-data rules), so "the strictest law that applies" will often be a state law rather than federal law. Which one depends on the states the platform's users could be in.
  - *For this project:* the team works from North Carolina and Virginia. Our evaluation uses research corpora offline (PAN-2012, and CONDA for [TASK-15]), with no live users, so no one is actually flagged. Per data/README.md they may still contain real minors' conversations. The data handling rules in AGENTS.md (no raw chat in the repo, aggregates only) are what keep our own handling defensible.
  - *Where those two states stand (checked 2026-12-07):*
    - **Virginia** has a comprehensive privacy law, the Consumer Data Protection Act (in force 2023-01-01). It applies to businesses that handle data of at least 100,000 Virginia consumers a year, or 25,000 if over half their revenue comes from selling data. It treats data of children under 13 as sensitive, needing COPPA-style parental consent. It does not stop a business from cooperating with law enforcement on conduct it believes in good faith may be illegal. An amendment (SB 854, from 2026-01-01) would have made social media platforms identify users under 16 and set them a default one-hour daily limit, but a federal court blocked it with a preliminary injunction in February 2026, and the Fourth Circuit refused to lift the block pending appeal. *(Privacy Rights Clearinghouse overview, 2026-02-24; NetChoice v. Miyares, E.D. Va., PI opinion Feb 2026; Wikipedia, "Online age verification laws in the United States", a crowd-edited secondary source.)*
    - **North Carolina** has no comprehensive consumer privacy law that we could find. Bills were filed in 2025 (H 462, the "NC Personal Data Privacy Act" with a Social Media Safety Act, and S 757), but we found no sign they were enacted. *Confirm on ncleg.gov before citing.*
  - The state-by-state comparison is in the table below.

**State-by-state comparison (checked 2026-12-07).** The states in the Roblox suits and settlements (section 1), plus NC and VA. "Virginia-style" means the common model: data collection limited to what is "adequate, relevant and reasonably necessary" for the disclosed purposes, a right to delete, under-13 data treated as sensitive and handled under COPPA, and exceptions that let a company comply with law, cooperate with law enforcement, and prevent security incidents or illegal activity. *Thresholds and exceptions were read for VA, OK, LA, AL and CA. For the other Virginia-style states, the row assumes the model and was not checked clause by clause.*

| State | Comprehensive privacy law (in force) | Retention limit | Right to delete, and what limits it | Minors' online rules (status) |
|---|---|---|---|---|
| California | CCPA/CPRA (2020; 2023) | Yes, explicit: no longer than reasonably necessary, period disclosed | Yes; refusals allowed for security and integrity and legal obligations | Age-Appropriate Design Code mostly enjoined; SB 976 addictive-feed rules in effect, age assurance from 2026-12-31 |
| Texas | TDPSA (2024-07-01); no numeric threshold, small-business exemption | Minimisation only | Virginia-style | SCOPE Act (HB 18) partly enjoined, appeal pending; App Store Accountability Act (SB 2420) enforceable since June 2026 (section 4) |
| Florida | Digital Bill of Rights (2024-07-01), only for very large tech companies (over $1B revenue plus other tests) | Minimisation only | Virginia-style | HB 3: no accounts under 14, parental consent 14 to 15; injunction stayed by the 11th Circuit (Nov 2025), so it can take effect |
| Iowa | ICDPA (2025-01-01), a narrower law than the Virginia model | Not checked | Yes, narrower; not checked | None found |
| Tennessee | TIPA (2025-07-01) | Minimisation only | Virginia-style | Protecting Kids from Social Media Act: age verification, parental consent under 18; in effect, appeal pending |
| Nebraska | NDPA (2025-01-01) | Minimisation only | Virginia-style | LB 383 (age verification, parental consent under 18) partly enjoined 2026-06-27 |
| New Hampshire | NHPA (2025-01-01) | Minimisation only | Virginia-style | None (a social-media age-verification bill was rejected) |
| Indiana | ICDPA (2026-01-01); 100,000 consumers | Minimisation only | Virginia-style | HB 1408: parental consent under 16 on large platforms, from 2027-01-01 |
| Kentucky | KCDPA (2026-01-01); 100,000 consumers | Minimisation only | Virginia-style | None found |
| Oklahoma | SB 546 (signed 2026-03-20, **from 2027-01-01**); 100,000 consumers | Minimisation only | Yes; exceptions include security incidents and "any illegal activity" | None found |
| Louisiana | Louisiana Data Privacy Act (**from 2027-01-01**); over $25M revenue or 75,000 consumers | Minimisation only | Yes; law-enforcement cooperation exempt | Under-16 consent law (SB 162) permanently enjoined Dec 2025; HB 61 (parental consent under 18) status not stated |
| Arkansas | None | (teen law below) | Teens get rights to access, delete and correct | Children and Teens' Online Privacy Protection Act, Act 952 of 2025, Ark. Code Ann. §§ 4-88-1501 to -1505 (from 2026-07-01): consent for 13 to 16; a child's or teen's (under 17) data kept no longer than reasonably necessary for the service requested, except as the service's safety or integrity requires or law authorizes (§ 4-88-1503(a)(1)(D)); Social Media Safety Act permanently blocked (2025) |
| Alabama | Personal Data Protection Act (signed 2026-04-17, **from 2027-05-01**); over 25,000 Alabama consumers | Minimisation only | Yes | Same law: opt-in consent for ages 13 to 16 before selling data or targeted ads |
| Mississippi | None | None | None | HB 1126: age verification, parental consent under 18; in effect (Supreme Court declined to block, Aug 2025) |
| Nevada | None comprehensive | Not checked | Not checked | None found |
| Virginia | VCDPA (2023-01-01); 100,000 consumers | Minimisation only | Virginia-style | SB 854 one-hour limit blocked (Feb 2026) |
| North Carolina | None (bills filed 2025, not enacted) | None | None | None found |

*What the table shows for this project:*
- Only California sets an explicit retention limit for everyone. Elsewhere the general laws limit collection, not how long data is kept. Retention limits come from COPPA (under 13) and, for teens, from Arkansas.
- In every state with a general law, the deletion right gives way to law-enforcement cooperation and, in the states checked, to security and illegal-activity work. So a child-safety review can probably keep a chat while it is needed. A cleared flag is the hard case: the reason for keeping it has ended.
- Under [decision-94] (the stricter of the accused person's and the child's state, or the strictest law when unknown), the strictest in this set is California for retention and Arkansas for teens' data.
- Three of these laws start in 2027 (Oklahoma, Louisiana, Alabama). The minors' social media laws are in flux and often enjoined, so re-check before citing.

*Sources:* Clym, "Data privacy laws by state: 2026 comparison" (updated 2026-11-19), vendor summary; FPF on Louisiana (2026-06-05), Oklahoma (2026-03-23) and Arkansas (updated 2026-06-27); Hunton on Alabama (2026-04-21); Wikipedia, "Online age verification laws in the United States" (read 2026-12-07; crowd-edited, secondary). Arkansas's row was checked against the enacted text of Act 952 of 2025 (HB 1717) on the Arkansas Legislature's site (read 2026-12-17). For the other rows, use the statutes or IAPP's tracker before citing them.

## 3. COPPA (16 C.F.R. Part 312, amended 2025)

- **Dates.** The amendments were published 2025-04-22 and took effect 2025-06-23. Operators had to comply by **2026-04-22**. The FTC has said it is eager to enforce them.
  - *Does this enforcement push a detector toward more flagging?* Not directly. COPPA penalises keeping too much children's data or keeping it too long, not missing grooming, so it pushes toward fewer stored chats and shorter retention. The push toward more detection comes from the lawsuits (section 1) and the REPORT Act's penalties for not reporting. Neither kind of pressure changes the model's weights. It can enter through (1) a lower alert cut, (2) reviewers confirming borderline flags under liability pressure, and (3) those confirmations becoming training labels, so later models learn the over-flagging. Our safeguards: cuts fixed before the test ([decision-54]), results reported at several cuts, false-positive rates by slice ([TASK-15]), and keeping overturned reports out of training (section 2).
- **Retention.** Children's personal information may be kept only as long as reasonably necessary for the purpose it was collected for, then deleted. Indefinite retention is banned. Operators must post a written retention policy giving the purpose, the business need and a deletion timeframe.
- **Security.** Operators need a written information-security program with annual risk assessments.
- **Third parties.** Disclosing children's data to third parties needs separate parental consent. The FTC says AI training is not "integral" to the service.
- **Age verification.** An FTC policy statement (2026-02-25) limits enforcement when children's data is used only for age verification without parental consent. A rulemaking on age-verification mechanisms is planned.
- *Sources: Davis Polk client update, read 2026-12-07; Federal Register 90 FR 16918 (2025-04-22). Cite the Federal Register for the final text.*

**What it means for the two designs** (our findings: [TASK-29] prep, [TASK-25]):
- **Sentinel:** a saved index keeps the raw text of every example conversation (corpus.json) beside the embeddings. If those are children's chats, the index is a store of children's personal information. It needs a stated purpose and a deletion timeframe, and growing the index from new cases runs against "no longer than necessary".
- **d1:** it reads only the current conversation and keeps nothing itself. Retention then depends on the platform's own logs, not on the detector.
- **Training on unflagged chats** ([TASK-24]'s notes): this is probably hard to square with the retention rule and with the separate consent the rule requires for AI training by a third party.

**Questions this section answers:**
1. Does chat content count as a child's personal information under COPPA in our setting (users under 13)? **Yes, and the rule's text supports it.**
   - "Personal information" includes a screen name that works as contact information, a persistent identifier, and "information concerning the child … collected from the child" and combined with an identifier. A chat message is stored with the child's username and account, so it qualifies even when the text itself names nothing. Letting a child post in a chat also counts as "collection". *(16 C.F.R. 312.2.)*
   - **The internal-operations exception does not cover reading chats for safety.** "Support for the internal operations" does list protecting "the security or integrity of the user", but the consent exception built on it allows collecting **only a persistent identifier** (312.5(c)(7)). The child-safety exception (312.5(c)(5)) and the security, liability and law-enforcement exception (312.5(c)(6)) allow only the child's (and for safety, the parent's) **name and online contact information**, used for nothing else. None of them covers chat text.
   - **So:** chat text from under-13 users must be collected with verifiable parental consent, and the platform's notice should say it is reviewed for safety. All of COPPA's retention rules (312.10) apply to it, including to the chat text of a cleared flag. Reporting to NCMEC is separate: federal law requires it (2258A), and a platform that is complying with that law is not relying on a COPPA exception. *(Our reading; the FTC's COPPA FAQ should be checked for a statement on safety moderation.)*
2. Should the report recommend a deletion timeframe for a detection index, and for unflagged chats? **Yes ([decision-90])**, especially for chats that were never flagged and chats that human review found benign. Draft recommendation:
   - **Every stored chat carries a deletion date**, set when it is stored or when its status changes, so deletion is scheduled rather than left to a later clean-up.
   - **Unflagged chats:** the detector's copy is deleted 90 days after scoring.
   - **Cleared as benign at review:** the chat text is deleted 90 days after the review decision. The moderation record (flag, score, decision, dates) is kept, so repeated reviews can still show a pattern (section 2). Chats involving a child are also removed from any detection index or training set by the same date.
   - **Reported to NCMEC:** kept at least one year (REPORT Act), then deleted on the same schedule unless law enforcement asks for longer.
   - **Logs, backups and indexes** follow the same date, so the main copy is not the only one deleted.
   - *Why 90 days:* it matches the reporting statute's preservation period before the REPORT Act, and leaves time for a user's own abuse report, an appeal, or a pattern across reviews to surface. No law sets the number: COPPA and the CCPA require "no longer than reasonably necessary", so the report gives this reason with it.

## 4. Age assurance

- **Roblox:** facial age estimation or ID is required for chat since January 2026. Roblox and Persona say the images are deleted after the check. There are six age bands, and users chat only within their own band and the bands next to it. *Source: TechCrunch, 2026-01-07.*
- **Texas SB 2420** (App Store Accountability Act): app stores must verify age and get parental consent for minors. A district court blocked it in December 2025. The Fifth Circuit stayed that block in June 2026, and the Supreme Court declined to step in on 2026-07-06, so the law is enforceable while the litigation continues. Utah and Louisiana have similar laws. *Sources: SCOTUSblog, 2026-07-06; FPF comparison chart, 2026-06.*
- **Federal:** neither KOSA (S.1748) nor the House KIDS Act (H.R. 7757) is law. The House passed the KIDS Act on 2026-06-29. In the Senate, KOSA was reported on 2026-08-05 and a unanimous-consent vote was blocked on 2026-09-30. *Source: Reclaim The Net tracker, updated 2026-11-04. It is an advocacy site, so confirm on congress.gov.*

**What it means for us:**
- A platform age signal could replace d1's age-evidence question (q01), which is the booster in our alert rule ([decision-27]). That would trade inference from chat for a stored age check, a privacy cost of its own.
- Age bands change the threat model. A groomer now has to pass as a near-peer, or move the child to another app. That may make media progression (GS-05) more important than our low weight ([decision-66]) assumes. **Worth raising:** keep the weight and note it as a limitation, or test it in an ablation.
  - **Decided:** test it and note it as a limitation. The alert rule adds it as ablation 3 (q08 at 0.3 instead of 0.1) and lists it among its limitations ([decision-83]). *Caveat:* the rule allows one weight revision on validation data before the test, then fixes the weights ([decision-84]). A weight change suggested by test results goes to a later version, so it is not tuned on the test set.
- PAN-2012 predates all of this, so our results describe chat without age gates. *Ages in PAN-2012:* the corpus has no age field. Each message carries only an author id, a time and the text (docs/pan2012-structure.md), so an age is known only where someone states it in the chat, or it can be guessed from context. And in the positives the "child" is an adult Perverted-Justice volunteer posing as one, so any stated child age is a persona, not a real age. Our age booster (q01) therefore reads stated or implied ages only, and on PAN-2012 it measures how well d1 picks up a claimed age, not real age. How often q01 finds an age, in positives and in negatives, is reported as an aggregate from d1's saved answers ([TASK-13]), which shows how much of the age booster's effect is the decoys' stated ages.

## 5. Recommendations

1. **Human review before any report.** Every alert goes to a human ([decision-28]), and a report to NCMEC starts only after review, which is also when the duty attaches.
  - Every flagged chat gets human review before any action ([decision-92]).
  - **Second, independent review before a report ([decision-92]).** When the first reviewer finds a chat positive, a second reviewer who has not seen the first decision confirms it before the report to NCMEC. *Exception:* where a child appears to be in imminent danger, the report goes at once, marked high priority, and the second review follows. *Why:* a sent report cannot be withdrawn (section 2), positives are rare so the extra reviews cost little, and the statute asks for a report "as soon as reasonably possible" after actual knowledge, so urgent cases are not held back. *Disagreement:* if the two reviewers disagree, the chat gets a fresh review by two other reviewers. If they also disagree, a senior reviewer makes the final call. *Time:* the second review works to the same time constraints as the first, the 5 to 7 minutes per review that [TASK-22]'s budget assumes.
2. **Retention by design.**
   - *We acknowledge that keeping data adds risk:* every stored chat can be breached, misused, or kept longer than its purpose. We still find some retention necessary, to examine the corpus, to train and evaluate the detector, and to report accurately when a report is needed. What we keep is limited to those purposes.
   - Prefer detectors that keep no example corpus, or keep embeddings without text, and say how much inversion risk remains ([decision-95]; not measured, [TASK-16] closed unrun, [decision-179]).
   - We consciously delete unflagged chats, above all those known to involve minors: each carries a deletion date, 90 days after scoring or after review clears it ([decision-90]).
   - Keep reported content for the REPORT Act's year, then delete it unless law enforcement asks for longer.
3. **Set the threshold with every cost in view.** A review threshold sets the number of reviews, and through them the number of reports and of conversations kept. Each cost, and where it is reported:
   - *Reviews per 1,000 conversations, and missed positives:* [TASK-22] set the budget and cuts; the counts at each operating point are on the results page and in the report ([TASK-11]; [TASK-17] closed unrun, [decision-179]).
   - *People wrongly flagged, and who they are:* false-positive rates by slice, length and author count ([TASK-15], [TASK-23]).
   - *Not yet covered by any task:* the second review now required before a report (section 2) adds reviewer time for each positive, which [TASK-22]'s budget does not include; the number of reports sent; and the number of conversations kept at any time under the 90-day and one-year rules. These follow from the review counts with simple arithmetic. The report gives the second reviews, reports sent and reviewer-hours; the count kept under the retention rules is not computed ([decision-179] item 2). On PAN-2012 they inherit its artificial share of positives, so they illustrate the method rather than predict a platform's load.
4. **Watch the age gate.** Age bands move risk toward app switching, near-peer posing and off-platform contact.
   - *What our design already covers:* q08 asks about moving the chat to another app, voice or video, and ablation 3 tests it at a higher weight ([decision-83]). q13 asks whether a speaker's stated age or interests contradict each other, which is how near-peer posing would show. Since 2026-12-08 q13 carries weight 0: its answer is shown to the reviewer but does not move the score, because d1 is unlikely to judge it reliably ([decision-68]). The low weight is listed as a limitation.
   - *What it does not:* PAN-2012 has no age gate, so we cannot measure the shift or set weights for it. Meeting in person (q12) keeps its low weight and is not tested. And once a chat moves to another app, the platform's detector no longer sees it, so the alert has to come before the move. That makes earliness (the brief's "how early") the measure that matters most under age bands.
   - *Recommendation ([decision-95]):* a platform with age bands should re-check the weights of q08, q12 and q13 on its own labelled data before relying on ours.

## 6. Open questions

Still open. None blocks the draft. Each needs a source or a decision before the final report.
1. **Primary sources.** Check the secondary sources the draft flags against primary text: the Ninth Circuit arbitration ruling (the opinion), the MDL 3166 counts (optional, since they are cited as approximate), the state-suit list (complaints), *Lawshe v. Verizon* (opinion), and the state table rows not read clause by clause (statutes or IAPP's tracker).
2. **Moderation records under state law.** Are moderation and security records exempt from access and deletion rights in the states that matter? Only California's and Virginia's exceptions were read.
3. **Other states.** Confirm North Carolina's 2025 bills on ncleg.gov, and fill the unchecked Iowa and Nevada cells.
4. **COPPA and safety moderation.** Does the FTC's COPPA FAQ say anything directly about reviewing children's chats for safety?
5. **Ages in PAN-2012.** How often q01 finds an age, in positives and in negatives ([TASK-13] reports it from d1's saved answers).

## Sources (read 2026-12-07 unless noted)

- REPORT Act, Pub. L. 118-59 (2024), govinfo.gov (read 2026-11-29).
- 16 C.F.R. Part 312 amendments, 90 FR 16918 (2025-04-22), federalregister.gov.
- Davis Polk, "FTC prioritizes COPPA enforcement as new compliance obligations take effect" (2026).
- NCMEC, "The work never stops: first look at NCMEC's 2025 data" (2026-03-31).
- Roblox, "Open-sourcing Roblox Sentinel" (2025-08-07).
- TechCrunch, "Roblox now requires all users globally to complete age checks to access chat" (2026-01-07).
- SCOTUSblog, "Supreme Court allows Texas to enforce law requiring age verification…" (2026-07-06).
- mdlupdate.com, MDL 3166 tracker (updated 2026-12-01). Secondary; the docket is the authority if exact figures are needed.
- Courthouse News, Roblox $12.2M Alabama settlement (2026-04).
- Reclaim The Net, KOSA tracker (updated 2026-11-04). Advocacy site.
- 18 U.S.C. 2258A (as amended by the REPORT Act), uscode.house.gov / govinfo.gov.
- 16 C.F.R. 312.2, 312.5(c), 312.10 (current text, eCFR and Cornell LII).
- Privacy Rights Clearinghouse, "Virginia Consumer Data Protection Act" overview (2026-02-24). Va. Code 59.1-575 et seq. for the text.
- UNC School of Government, bill summaries for NC H 462 and S 757 (2025-2026 session).
- Cal. Civ. Code 1798.100, 1798.105 (CCPA as amended by the CPRA), text as published by Sidley Austin; official text at leginfo.legislature.ca.gov.
- NCMEC, CyberTipline Reporting API technical documentation, report.cybertip.org/ispws/documentation.
- Perkins Coie, "Can providers be sued for mistaken CSAM reports? Maybe, says new ruling" (2025), on *Lawshe v. Verizon*, No. 24-137 (M.D. Fla. 2025-02-28). Checked against the opinion (Doc. 45) on 2026-12-14.
- Spodek Law Group, "Can a CyberTipline report be removed from federal databases?" (undated). Defence firm's marketing page; pointer only.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-27]: <../backlog/decisions/decision-27 - Age-evidence-is-a-booster-of-other-strategies-signals-not-a-gate.md>
[decision-28]: <../backlog/decisions/decision-28 - Every-alert-goes-to-a-human-reviewer-through-one-alert-path-and-the-explicit-or-implicit-tag-is-for-tagging-and-reporting.md>
[decision-52]: <../backlog/decisions/decision-52 - One-missed-grooming-conversation-costs-as-much-as-about-50-unnecessary-reviews-k-50.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-56]: <../backlog/decisions/decision-56 - Results-are-reported-on-the-full-splits-single-author-conversations-included-and-on-the-flagged-slice.md>
[decision-66]: <../backlog/decisions/decision-66 - The-alert-rules-weights-are-set-by-hand-from-the-taxonomy-roles-before-any-result-explicit-1.0-weighted-0.3-meeting-and-app-switch-0.1-direct-age-and-location-asks-0.md>
[decision-68]: <../backlog/decisions/decision-68 - q13-GS-09-deception-stays-in-the-question-set-but-has-weight-0-in-the-alert-rule-and-its-answer-is-shown-to-the-reviewer-as-context.md>
[decision-83]: <../backlog/decisions/decision-83 - The-alert-rule-reports-a-third-ablation-media-progression-q08-at-weight-0.3-instead-of-0.1-because-age-banded-chat-may-make-app-and-media-switching-a-stronger-signal.md>
[decision-84]: <../backlog/decisions/decision-84 - If-the-one-weight-revision-still-leaves-an-explicit-signal-unable-to-alert-alone-the-alert-rule-stays-as-it-is-and-the-miss-is-reported-as-a-finding.md>
[decision-90]: <../backlog/decisions/decision-90 - Every-stored-chat-carries-a-deletion-date-text-of-unflagged-and-review-cleared-chats-is-deleted-90-days-after-scoring-or-review-whatever-the-users-ages-and-only-the-moderation-record-is-kept.md>
[decision-91]: <../backlog/decisions/decision-91 - The-moderation-record-of-a-cleared-flag-is-kept-so-repeated-reviews-can-show-a-pattern-and-is-not-shared-with-the-user.md>
[decision-92]: <../backlog/decisions/decision-92 - Every-flag-gets-human-review-and-a-report-to-NCMEC-needs-a-second-independent-review-first-except-where-a-child-is-in-imminent-danger.md>
[decision-93]: <../backlog/decisions/decision-93 - A-person-cleared-after-a-report-is-not-told-a-report-was-made-unless-they-ask.md>
[decision-94]: <../backlog/decisions/decision-94 - Each-case-follows-the-stricter-of-the-accused-persons-and-the-childs-state-privacy-law-and-the-strictest-applicable-law-when-a-state-is-unknown.md>
[decision-95]: <../backlog/decisions/decision-95 - The-policy-analysis-adopts-four-safeguards-proposed-in-review-undo-platform-actions-after-a-cleared-report-keep-overturned-reports-out-of-training-prefer-detectors-that-keep-no-example-text-and-re-check-weights-under-age-bands.md>
[decision-179]: <../backlog/decisions/decision-179 - TASK-16-TASK-17-TASK-18-and-TASK-43-close-unrun-at-the-end-of-the-tech-track-the-cascade-is-estimated-from-the-paired-counts-instead-amending-decision-106-item-4.md>
[TASK-11]: <../backlog/tasks/task-11 - Run-Sentinel-on-PAN-2012.md>
[TASK-13]: <../backlog/tasks/task-13 - Run-d1-on-PAN-2012.md>
[TASK-15]: <../backlog/tasks/task-15 - False-positive-analysis-on-benign-chat.md>
[TASK-16]: <../backlog/archive/tasks/task-16 - Embedding-inversion-test-on-Sentinels-index.md>
[TASK-17]: <../backlog/archive/tasks/task-17 - Calibration-and-review-threshold-analysis.md>
[TASK-22]: <../backlog/tasks/task-22 - Frame-the-review-burden-and-operating-threshold.md>
[TASK-23]: <../backlog/tasks/task-23 - Interpret-false-positive-patterns-on-benign-chat.md>
[TASK-24]: <../backlog/tasks/task-24 - Write-the-privacy-comparison-index-matching-vs-d1.md>
[TASK-25]: <../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
[TASK-29]: <../backlog/tasks/task-29 - Verify-what-Sentinels-index-keeps-and-compare-it-with-d1s-inputs.md>
[TASK-30]: <../backlog/tasks/task-30 - Write-the-policy-analysis-NCMEC-reporting-COPPA-state-privacy-law-Roblox-litigation-and-age-assurance.md>
[TASK-34]: <../backlog/tasks/task-34 - Write-the-final-report-and-record-the-10-minute-video.md>
