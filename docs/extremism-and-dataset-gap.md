# Grooming and extremist recruitment: shared signals, and the dataset that would fill the gap ([TASK-33])

We measure on sexual grooming, where labelled data exists. This page argues for extending detection to extremist
recruitment, where no labelled data exists. It does four things:

1. It compares the two harms.
2. It designs the dataset that would make testing possible.
3. It says what each detector would need to cover a new harm.
4. It sets out who would be wrongly flagged.

It uses no data and runs no model. It generates no conversation, grooming or extremist, and nothing in it is to
be read as one. The scope follows [decision-85]. The dataset design follows [decision-86], [decision-99] and
[decision-100]. Claude Code wrote this page at the assignee's direction, with changes from review.

## 1. Where the two funnels meet and where they part (AC #1)

### Shared indicators

The brief names three signals the two harms share. Each maps to a strategy in the grooming taxonomy
(docs/grooming-taxonomy.md).

| Indicator | Grooming (taxonomy) | Extremist recruitment | Sources |
|---|---|---|---|
| **Trust-building** | GS-02 Trust: matching the child's interests and sharing personal things so the child shares back (gifts are GS-03 Enticements) | Bonds built through playing together. The children in Koehler et al.'s cases called them "friendships" and "belonging" and feared losing them. In the Discord groups, oaths, questionnaires and a hierarchy added a sense of being chosen. In 764-type networks: a fake romance, plus gifts of game currency (GS-03). | Koehler et al. (2023), as summarised by GNET (2022); GNET (2025); Argentino & Lindsay (2026) |
| **Secrecy** | GS-06 Secrecy: asking the child not to tell, framed as intimacy | Private servers and vetted, invite-only spaces keep the group out of view. Koehler et al.'s recruiters did *not* hide their views: they showed extreme-right symbols openly. In 764-type networks, silence is enforced by threats of doxxing and swatting and by blackmail, which the taxonomy counts as GS-10 Coercion rather than secrecy. | Schlegel (2021); Argentino & Lindsay (2026); GNET (2022) |
| **Moving off-platform** | GS-05 Media progression: asking to continue on another app, a private server, voice or camera | The best-documented step. Roblox or Minecraft first, then Discord, Telegram or Snapchat. Some groups move on again to encrypted or ephemeral apps. | GNET (2025); Baskar (2026); Argentino & Lindsay (2026); GNET (2022) |

The difference in secrecy matters for detection. A grooming detector looks for a request to keep something
secret (GS-06). An extremist recruiter may not need one, because the private server does that job. Media
progression (GS-05) may then be the clearer signal. The alert rule ([TASK-25], docs/alert-rule.md) gives media
progression a low weight and reports an ablation at a higher one because of age-banded chat. Recruitment is a
second reason to watch that ablation.

### Divergent indicators

These four have no counterpart in the grooming taxonomy.

- **Grievance and us-versus-them framing.** Recruiters build on a child's existing grievances, anger,
  loneliness and insecurity, and offer an in-group that applauds them (Schlegel, 2021). Grooming offers a
  special relationship. Recruitment offers a side to belong to.
- **Ironic memes and edgy humour as the entry point.** Extremist content online is "often expressed through
  'humorous' memes" and "politically-incorrect" gaming references, and recruiters must be "entertaining and
  participatory" (Schlegel, 2021). Users may meet extremist ideas slowly, through memes and jokes, before any
  explicit message. Some gaming chats test newcomers' reactions to slurs and invite those who respond well
  into private spaces (Stenzler-Koblentz et al., 2025). This is the signal hardest to tell from ordinary
  game chat (section 4).
- **Gamified violence.** Players build recreations of real attacks and of the Islamic State's caliphate on
  Roblox and Minecraft. One teenager made propaganda from Roblox footage and "pledged allegiance to an in-game
  caliph" (GNET, 2025). Researchers found worlds where players "simulate terrorist violence and mass shootings"
  (Baskar, 2026).
- **Where the two harms merge: 764 and the "Com" networks.** These networks find children through Roblox and
  Minecraft. They combine sextortion, coerced self-harm and child sexual abuse material with terrorist-style
  violence. Victims are made to harm themselves on camera, and the recordings are kept for blackmail
  (Argentino & Lindsay, 2026). In 174 public incident records, cases involving youth clustered around sexual
  exploitation, sextortion and coerced self-harm, often tied to 764 (Landress, 2026, a preprint not yet peer
  reviewed). The brief cites a December 2025 Public Safety Canada brief that found extremist and violent
  groups using Roblox to "identify and victimize new targets for child exploitation". We know it only from
  The Logic's report and have not seen the brief itself. For these cases a grooming detector is already the
  right tool. Its sexualization (GS-04) and coercion (GS-10) questions apply as written.

The divergence also runs the other way. Recruitment outside the 764 overlap has no sexualization (GS-04), and, as
above, may need no request for secrecy (GS-06). Of the three signals that can raise an alert on their own in the
alert rule ([TASK-25]), explicit sexualization, secrecy and coercion, only coercion (GS-10) would remain. A
grooming detector would flag such recruitment only through a threat or an accumulation of weaker signals, so it
should not be expected to catch recruitment early.

### Who starts the contact

PAN-2012's positives are stings: the offender contacts a decoy, and the decoy is more compliant than a real
child would be (Bihani, 2025). In Koehler et al.'s two German cases, the twelve-year-olds sought out older
players who seemed to "know more". The recruiters did not approach them first. Two cases cannot show how
common that is. They do show that a recruitment detector cannot assume, as decoy data does, that the adult
makes every move. Questions written for grooming ask what "a speaker" does, so they work whichever side moves
first. A detector trained only on sting data could still learn the one-way pattern.

## 2. The dataset that would fill the gap (AC #2)

No labelled dataset of extremist recruitment in children's game chat exists. This section designs one at the
level of protocol and oversight ([decision-86]). We build none of it.

### What it must contain

- **Confirmed cases.** Game-chat conversations in which recruitment of a minor was confirmed by an outcome, such
  as a platform enforcement action, not by a keyword match. Cases with abuse material or enticement are
  excluded (below). Every conversation is kept at full length, so earliness can be measured message by message,
  as on PAN-2012. The move to another platform is noted where the platform knows of it.
- **Harmless hard negatives.** Game chat from the same age groups that a detector is likely to confuse with
  recruitment, including religious talk, political argument, ironic edgy humour, history games with period
  symbols, and trash talk.
- **Grooming cases for comparison**, labelled the same way, from the same platform records. Confirmed grooming
  usually amounts to enticement, which is reported and so excluded ([decision-99]). This set therefore holds only
  cases stopped before that point, and the overlap in section 1 can be measured only in part.

### Where it comes from

- **Confirmed cases: platform trust-and-safety records.** A platform shares conversations it has already acted
  on, under a data-sharing agreement and with the approval of an institutional review board (IRB), the ethics
  committee that must approve research involving people. These are real cases, labelled by outcome. Getting
  a platform to agree is the hardest step.
- **Harmless examples: consented data donation.** Teens donate their own game chat, with parental permission
  and the teen's own assent. Donors can see what they gave and withdraw it at any time before analysis.

We rejected two other sources. Law-enforcement case files hold few cases and are slow to access. Public
incident records contain no chat text.

### Consent and oversight

- **Ethics review.** An IRB approves the protocol before any data moves. An outside board, with child-safety,
  civil-liberties and counter-extremism members, reviews it each year and can stop collection.
- **No re-contact.** Confirmed cases come from enforcement records, so nobody is contacted. Their use rests on
  the agreement and the IRB's waiver, and the protocol says so plainly.
- **Children's own speech.** Donated chats may contain children's religious and political views. They are used
  only to measure false flags, never to profile a donor.

### Labels

- **Codes.** Annotators use the grooming taxonomy's strategy codes plus four extremism-only codes, one for each
  divergent indicator in section 1 ([decision-100]). The fourth codes what a chat shows of the 764 networks,
  coerced self-harm or violence, not membership of a network, which a chat cannot show. With one scheme, both
  harms can be measured with the same questions.
- **Two annotators.** Each conversation gets two independent annotators. Where they disagree, a third
  annotator settles it, and agreement is reported per code.
- **Annotator welfare.** Annotators work limited hours, have support available, and can opt out of a case.
  The material includes violence and self-harm.

### Material that cannot be kept

**Any case in which apparent child sexual abuse material or online enticement of a minor is found, at any
stage, is reported and excluded, text included ([decision-99]).** Under 18 U.S.C. § 2258A a platform that
knows of apparent child sexual abuse material must report it, and since the REPORT Act child sex trafficking
and online enticement of a minor too. Removing an image means someone has seen it, so a case cannot be kept
with its images removed: finding them makes it a reported case. Reported content is preserved for law
enforcement, not reused (docs/policy-analysis.md, section 2), so no reported case becomes research data, even
after the legal hold. The dataset therefore holds only cases a platform acted on in which no such material or
enticement was found. The 764 overlap, where most cases are reportable, is studied with the grooming detectors
and the published research in section 1, not with this dataset.

If annotators find such material later, they stop, the case is withdrawn, and the platform reports it. The
researchers' copy of the whole case is destroyed inside the enclave, and the destruction is logged.

### Retention and access

- **Its own retention rule.** A research dataset is not a platform's moderation store, so the policy
  analysis's two rules do not carry over: 90 days for unflagged and cleared chats, and at least a year for
  reported content. The dataset is kept for the life of the IRB approval, reviewed each year, and destroyed
  when the approval ends. Donated chats are deleted on withdrawal.
- **Access.** Only inside a secure enclave, with no copies out and every access logged. Researchers export
  aggregate results only, under the same rule as this repository's results.
- **Never released.** No public release, and no embeddings or indexes leave the enclave. This repository
  already keeps those out, because embeddings and indexes can rebuild the text.

## 3. Adapting each detector to a new harm (AC #4)

- **Sentinel** can only recognise what its index holds. To cover recruitment, it needs an index of confirmed
  recruitment conversations. Those are the cases that are scarcest, and the most sensitive to keep. Every
  stored example is a copy of a child's conversation that must be retained for as long as the detector runs.
- **d1** needs only new questions to *run*. To know whether they work, it needs labelled cases, and needs them
  again whenever the questions change. Unlike Sentinel, it does not hold them in the deployed system: they stay
  in the enclave under the dataset's retention rule, and the deployed detector carries only its questions.
- **What the extremism questions would need to cover.** They would cover the four divergent indicators in
  section 1. Each needs its own "answer no if" criteria, because each has a common innocent form: a heated
  political argument, an edgy joke, a history game, a battle-royale "massacre". The shared indicators reuse the
  grooming questions on trust, secrecy and moving elsewhere as a separate recruitment variant, leaving the
  frozen version 4 grooming set ([decision-107]) unchanged.
  We do not write the questions here. Without labelled data, nothing could check them.

## 4. Bias stakes: who would be wrongly flagged (AC #3)

- **Religious and political speech.** A child talking about their faith, or arguing about politics, uses the
  vocabulary an extremism detector looks for. A detector tuned on that vocabulary may flag children from
  religious or political minorities most. This is our concern, not a measured finding; the hard negatives in
  section 2 are there to measure it.
- **Ironic and edgy humour.** Schlegel (2021) notes that violent gaming references may have "no connection to
  offline hate", and that it is "challenging to identify when a comment is referring to violence in a gaming
  context". A false extremism flag on a joke carries a heavier label than a false grooming flag on trash talk.
- **Children as both target and speaker.** In recruitment, the child may repeat the ideology back, as Koehler
  et al.'s twelve-year-olds did. A detector that flags the speaker flags the child who is being recruited.
  Every flag must therefore go to a human reviewer ([decision-28]), and the review must ask who is at risk,
  not only who said it.
- **Reporting routes differ.** In the US, § 2258A requires a provider with actual knowledge to report
  specific offences to NCMEC: apparent child sexual abuse material and, since the REPORT Act, child sex
  trafficking and online enticement. A 764-type case falls under it where it involves such material or
  enticement. Coerced self-harm with no sexual element, and extremist recruitment as such, do not. We found
  no general federal duty to report them.

  In the EU, Article 18 of the Digital Services Act applies to providers of hosting services, which a game's
  chat likely is, since it stores what users post. A provider that becomes aware of information giving rise to
  a suspicion of a criminal offence involving a threat to someone's life or safety must promptly inform the
  police or judicial authorities of the Member State where the offence happens or where the suspect or the
  victim is. If it cannot tell which state that is, it informs the authorities of the state where it is
  established or has its legal representative, or Europol, or both (Art. 18(2)). A 764-type case of coerced
  self-harm can fall under it. The Terrorist Content Online Regulation adds a narrower duty: a hosting provider
  that becomes aware of terrorist content involving an imminent threat to life must inform the authorities of
  the Member States concerned (Art. 14(5)). That regulation covers only content disseminated to the public,
  made available to a potentially unlimited number of people (Art. 2(3)). Its recital 14 places private
  messaging outside its scope, and counts a group as public only where people join automatically, without a
  human deciding who gets in. So it would not reach a vetted, invite-only server, though it may reach an open
  server or game channel.

  A wrong flag can therefore reach police by different routes depending on the jurisdiction. Which route
  applies when a case spans the US and the EU is an open question for the report: the policy analysis's
  stricter-law rule ([decision-94]) covers state privacy law, not reporting.
- **What this means for thresholds.** The review-burden figures ([decision-54]) were set for grooming. An
  extremism detector would need its own false-positive rates, measured on the harmless hard negatives in
  section 2, before any threshold is chosen. An open question for the report: until those rates exist, should
  an extremism signal raise an alert only together with a grooming signal? That is the 764 overlap, where the
  harm to the child is clearest.

## Limitations

- Most of section 1 rests on reporting and grey literature (journalism, GNET, RAN, CTC Sentinel), plus one
  peer-reviewed study of two cases and one preprint. None of it is chat data.
- The comparison covers the brief's three shared indicators, not all ten grooming strategies ([decision-85]).
- The EU and Canadian sources describe their own jurisdictions. US law is the policy analysis's baseline.

## Sources (read 2026-12-08)

- Argentino, M.-A., & Lindsay, A. (2026, June). Remotely coerced violence: 764, the Com network and the
  hybridization of threats. *CTC Sentinel, 19*(6).
  https://ctc.westpoint.edu/remotely-coerced-violence-764-the-com-network-and-the-hybridization-of-threats/
- Baskar, P. (2026, February 11). How hate groups and terrorists use gaming platforms to recruit young children.
  *The New York Times* (republished by GV Wire).
  https://gvwire.com/2026/02/11/how-hate-groups-and-terrorists-use-gaming-platforms-to-recruit-young-children
- Bihani, G. (2025). *On the reasoning capabilities of language models for detecting grooming and coercive
  discourse* [Doctoral dissertation, Purdue University]. (Not re-read for this page; cited as in the brief.)
- Global Network on Extremism and Technology (GNET). (2022, October 24). Extreme-right radicalisation of children
  via online gaming platforms. https://gnet-research.org/2022/10/24/extreme-right-radicalisation-of-children-via-online-gaming-platforms/
  (summary of Koehler et al., 2023, by its authors; the journal article itself could not be fetched).
- GNET. (2025, September 22). Virtual worlds, real threats: Violent extremist exploitation of Roblox and wider
  gaming ecosystems. https://gnet-research.org/2025/09/22/virtual-worlds-real-threats-violent-extremist-exploitation-of-roblox-and-wider-gaming-ecosystems/
- Koehler, D., Fiebig, V., & Jugl, I. (2023). From gaming to hating: Extreme-right ideological indoctrination and
  mobilization for violence of children on online gaming platforms. *Political Psychology, 44*(2), 419–434.
  https://doi.org/10.1111/pops.12855
- Landress, H. N. (2026). *Documenting youth-facing online harm in nihilistic violent extremism* [Preprint]. SSRN.
  https://doi.org/10.2139/ssrn.6819878 (could not be fetched; cited as in the brief).
- Schlegel, L. (2021). *Extremists' use of gaming (adjacent) platforms: Insights regarding primary and
  secondary prevention measures*. Radicalisation Awareness Network, European Commission.
  https://home-affairs.ec.europa.eu/system/files/2021-08/ran_extremists_use_gaming_platforms_082021_en.pdf
- Stenzler-Koblentz, L., Azani, E., & Rinaudo, C. (2025, December 22). Gaming to grooming. International
  Institute for Counter-Terrorism. https://ict.org.il/gaming-to-grooming/
- The Logic. Report on a Public Safety Canada brief about extremist and violent groups on Roblox.
  https://thelogic.co/?p=2133224 (secondhand: the brief itself was not seen).
- Regulation (EU) 2022/2065 (Digital Services Act), Art. 18 and recital 14 (OJ L 277, 27.10.2022).
  Regulation (EU) 2021/784 (Terrorist Content Online), Arts. 2(3) and 14(5) and recital 14 (OJ L 172,
  17.5.2021). Both read on EUR-Lex on 2026-12-09. 18 U.S.C. § 2258A, through the policy analysis's sources.

<!-- Backlog links, generated by scripts/link_backlog_refs.py: rerun it, do not edit. -->

[decision-28]: <../backlog/decisions/decision-28 - Every-alert-goes-to-a-human-reviewer-through-one-alert-path-and-the-explicit-or-implicit-tag-is-for-tagging-and-reporting.md>
[decision-54]: <../backlog/decisions/decision-54 - Evaluate-false-positive-rates-of-2.5-5-preferred-and-10-fixed-on-held-out-data-with-1-for-comparison-only.md>
[decision-85]: <../backlog/decisions/decision-85 - TASK-33-compares-the-briefs-three-shared-indicators-and-four-divergent-ones-adds-a-section-on-adapting-detectors-to-new-harms-and-describes-d1s-extremism-questions-without-writing-them.md>
[decision-86]: <../backlog/decisions/decision-86 - The-extremism-dataset-design-takes-confirmed-cases-from-platform-safety-records-and-harmless-examples-from-consented-donation-with-taxonomy-based-labels-and-IRB-oversight.md>
[decision-94]: <../backlog/decisions/decision-94 - Each-case-follows-the-stricter-of-the-accused-persons-and-the-childs-state-privacy-law-and-the-strictest-applicable-law-when-a-state-is-unknown.md>
[decision-99]: <../backlog/decisions/decision-99 - Any-case-in-which-apparent-abuse-material-or-enticement-of-a-minor-is-found-at-any-stage-is-reported-and-excluded-from-the-extremism-research-dataset-text-included.md>
[decision-100]: <../backlog/decisions/decision-100 - The-extremism-dataset-is-kept-for-the-life-of-its-IRB-approval-an-outside-board-can-stop-collection-a-third-annotator-settles-ties-and-donors-can-withdraw-before-analysis.md>
[decision-107]: <../backlog/decisions/decision-107 - Each-d1-questions-yes-and-no-criteria-go-in-d1s-criteria-field-so-d1-reads-every-question-whole-and-question-set-version-4-replaces-version-3-as-the-frozen-set.md>
[TASK-25]: <../backlog/tasks/task-25 - Define-how-strategy-signals-combine-into-a-conversation-level-alert.md>
[TASK-33]: <../backlog/tasks/task-33 - Compare-grooming-with-extremist-recruitment-and-design-the-dataset-that-would-fill-the-gap.md>
