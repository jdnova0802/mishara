# Build and technology — max research instrument

**Logged:** 25 December 2026.  
**Edition:** max breadth and depth. Sections 1–26 are the operating instrument. Sections 27–36 are the discovery layer: protocol, specialty maps, catalog atlas, sector overlays, classification systems, playbooks, prompt compiler, and glossary.  
**Status:** standalone. Use this when a prompt would otherwise say “look at engineering” or “find something in tech.”  
**Clock status below was checked against primary pages on that date.** Re-open the cited page before you treat a date as still live. A delayed rule, a revoked directive, and a guidance letter are different objects.

This document is the max breadth and depth pass for one section:

```
BUILD AND TECHNOLOGY
Chief technology officer / engineering
Software engineering
Quality assurance and test
Release engineering / DevOps / site reliability
Platform and internal developer tools
Data, analytics, and business intelligence
Machine learning and artificial intelligence (where present)
Security (product and corporate)
Information technology, identity, endpoints, and service desk
Technical writing and documentation
Research (where there is a laboratory)
Hardware and manufacturing (where the product is physical)
Quality and functional safety (where the product is safety-critical)
```

The job is to find a specific public object a common product ignores, and to write a prompt that can only return that kind of object. A prompt that names a department returns a department. A prompt that names a binary, a clock, a catalog, and a stranger returns a gem or a kill.

---

## 1. How to use this in one pass

1. Pick the firm, the product, and the jurisdiction. Write those three before anything else.
2. Pick one function from the list. Read that function’s section. Copy the objects, catalogs, and clocks.
3. Walk the adjacent trees in section 4. The gem is usually on the seam: engineering × recordkeeping, release × incident clock, model × public audit, hardware × certification database.
4. Fill the prompt block in section 3. If any required field is blank, the prompt is still vague. Fill it or stop.
5. Score the answer with section 5. A gem has a named object, a public place a stranger can look, a binary, a clock or a reason there is no clock, a payer, and a check of who already occupies the seat.
6. Kill with the tests in section 6 before you write the find up.
7. If the answer is still a department, a tool list, or a near-gem, continue at section 27 and run the max discovery layer.

Do the physical-product rows only when the product is physical or safety-critical. When you do them, hunt the classification, the certificate, the public database, and the report clock. Factory unit cost and supplier logistics are a different search.

---

## 2. What this section actually is

Build and technology is the part of a firm that turns a decision into a running system, keeps that system able to act, and leaves a record of what the system did.

Each function has a different scientific object. Mixing the objects is how prompts go vague.

| Function | Object of study | The question that function can answer |
|---|---|---|
| CTO / engineering leadership | Bets, architecture authority, and the irreversible technical decision | Who may commit the firm’s technology, and on what record? |
| Software engineering | Source, change, dependency, and the built artifact | What changed, from which source, into which artifact? |
| Quality assurance and test | The claim that a build met a stated property | Which property was tested, on which build, and what failed? |
| Release / DevOps / SRE | The production write, the rollback, the incident | Did this version reach production, stay up, and get reported when it failed? |
| Platform / internal tools | The paved path other engineers must use | Which door does a change have to pass, and who can bypass it? |
| Data / analytics / BI | The dataset, the metric definition, the lineage | Which number was computed from which source, under which definition? |
| ML / AI | The model, the evaluation, the decision the model influences | Which model version produced which output, and was that use classified? |
| Security | Vulnerability, identity of an attacker, incident, disclosure | Was a weakness known, exploited, patched, or reported, and by when? |
| IT / identity / endpoints / service desk | The account, the device, the ticket, the access grant | Who could act, on which system, from which device, at which time? |
| Technical writing | The instruction a user or operator is entitled to rely on | What did the firm tell a stranger the system would do? |
| Research laboratory | Protocol, raw data, result, publication duty | Was the study registered, and were the results posted by the due date? |
| Hardware / manufacturing | The physical unit, the certification, the lot | Is this unit authorized to be sold, and which lot is in the field? |
| Quality / functional safety | Hazard, safety integrity, the stop condition | Which hazard was classified, and which control must fail closed? |

A gem in this section is a **public binary the common product ignores**.

- **Public:** a stranger can open it without being the firm, the vendor, or the regulator’s case file. A filing that only the firm and the agency hold is a different shape. Hunting that file as if the value were other people’s blindness fails the absence-of-information test in section 6.
- **Binary:** the object answers yes or no, present or absent, in-scope or out-of-scope, on time or late, cleared or not cleared. A maturity score, a culture essay, and a “best practices” list are not binaries.
- **Ignored by the common product:** the common product for this section is a dashboard, a ticket queue, a CI pipeline, a model card, a SOC 2 report held under NDA, or a status page. Those products report activity. The gem is the classification or the clock those products do not compute.

Bind Room 2 was found by walking adjacent family trees — law, money chain, brokers, firms, ownership, finance, classification clocks — until a public binary appeared. Use the same walk here. The binary in this section is usually a clearance, a catalog entry, a posted audit, a due date, or a grant that is either in a public database or absent from it.

---

## 3. Prompt grammar — paste this, then fill every field

A prompt is specific when it names all eight fields. If a field does not apply, write “none, because …” and say why. A blank field is an invitation for a vague answer.

```
FIRM:
PRODUCT OR SYSTEM:
JURISDICTION AND WHO IS OBLIGATED:
FUNCTION (one from the Build and technology list):
OBJECT (the artifact, record, grant, model, lot, or incident):
PUBLIC PLACE a stranger can open:
BINARY the answer must return (yes/no, present/absent, late/on time, in/out of scope):
CLOCK (start event, duration, due rule) OR “no clock, because”:
ADJACENT TREE to walk (law / money / broker / ownership / finance / classification):
COMMON PRODUCT that already covers the obvious version:
OCCUPANCY CHECK: who already gets paid to produce or check this object?
KILL IF: the answer needs a nonpublic file, a culture claim, or a tool category with no binary.
RETURN: named hits only, each with URL, date checked, binary result, and kill or keep.
```

### Vague prompt → specific prompt

| Vague | Why it fails | Specific replacement |
|---|---|---|
| Tell me about this company’s engineering. | No object, no binary, no place. | For [firm]’s [product] sold in the EU, list actively exploited vulnerabilities reported since 11 September 2026 under CRA Article 14, with the awareness date if public, the 24-hour early warning, the 72-hour notification, and whether ENISA’s Single Reporting Platform shows a filing. Return only hits with a URL. |
| How good is their DevOps? | “Good” is not a binary. | For [firm], pull the public status-page incident history for the last 12 months and match each major outage to any Form 8-K Item 1.05 filed within four business days of a materiality determination. Return the outage date, the 8-K date, and the gap. |
| Do they use AI responsibly? | Responsibility is not a catalog entry. | For [employer] hiring in New York City, open the employment page and return whether a Local Law 144 bias-audit summary is posted, the audit date, whether that date is within one year, and the selection rates and impact ratios by sex, race/ethnicity, and intersection. |
| Is their hardware certified? | Certified under which rule, in which database? | For [device], read the FCC ID from the label or manual, search https://www.fcc.gov/oet/ea/fccid, and return grant date, grantee, equipment class, and whether the marketed radio matches that grant. If the device has no FCC ID, say whether Supplier’s Declaration of Conformity applies. |
| Review their security posture. | Posture is not checkable. | For [vendor] and CVE-[id], return whether the CVE is in the CISA KEV catalog, the catalog due date, whether BOD 26-04’s four variables are published for it, and whether any public advisory says the flaw was exploited in this vendor’s product. A KEV listing alone is not CRA awareness. |
| What models do they run? | Inventory without a classification. | For [bank] over $30 billion in assets, separate models inside SR 26-2 (17 April 2026) from generative and agentic AI, which that letter places outside its scope. Return the public statement, the model use, and which regime the prompt is actually asking about. |
| Summarize their documentation. | Summary has no test. | For [product], quote the user-facing claim about a safety, security, or eligibility limit, then return the public certificate, recall, or advisory that confirms or contradicts that claim, with both URLs. |
| Find AI opportunities in QA. | Opportunity with no binary. | Name one release gate: the build is shippable only if [property] is true. Return the public duty, if any, that makes that property mandatory for [product class], and name the products that already sell the gate. |

### Answer contract

Tell the model, in the prompt, to refuse these answer shapes:

- A list of tools (Jira, Datadog, Jenkins, Snowflake) with no object the tool is supposed to prove.
- A maturity level.
- A recommendation to “implement best practices.”
- A market-size number.
- A hit that cannot be opened by URL.
- A hit whose only evidence is that a competitor is silent.

Require this shape for every hit:

```
Object:
Public URL:
Date checked:
Binary result:
Clock and start event:
Who is obligated:
Who already occupies the seat:
Stranger can verify: yes / no
Keep or kill, and the test that decided it:
```

---

## 4. Adjacent family trees

Walk these for every function. The common product stays inside the function. The gem sits on the tree the function’s dashboard does not show.

| Tree | What to ask | Example binary in this section |
|---|---|---|
| Law | Which duty names this object, and who is the obligated person? | CRA Article 14 applies to the manufacturer of a product with digital elements. The CSIRT and ENISA receive the report. |
| Money chain | Who pays, who is paid to attest, who is paid to check? | A NYC employer using an automated employment decision tool must have an independent bias audit. The vendor is not the responsible party for that audit. |
| Brokers and attestors | Which lab, auditor, notified body, TCB, or QSA already signs? | An FCC Telecommunication Certification Body uploads the grant to the FCC equipment-authorization database. |
| Firms | Which legal entity is the manufacturer, the deployer, the covered entity, the broker-dealer? | NYDFS Part 500 binds the covered entity. A vendor incident can still start that entity’s 72-hour notice. |
| Ownership | Who controls the repository, the signing key, the cloud account, the model weights? | SLSA provenance is useful when a stranger can verify the signature and the log entry. A badge on a marketing page is not that check. |
| Finance | Which filing, retention rule, or supervisory letter attaches to the record? | Broker-dealer electronic records under 17 CFR 240.17a-4(f) need either WORM or a complete time-stamped audit trail that can recreate a modified or deleted record. |
| Classification clocks | What event starts the clock, and what classification must happen first? | SEC Item 1.05 runs four business days from the materiality determination, and that determination must be made without unreasonable delay after discovery. DORA’s four-hour clock runs from classification of the incident as major. |

Search order that finds outliers:

1. Name the irreversible act: ship, grant access, bind a model decision, disclose, recall, patch, delete a record.
2. Name the classification that must happen before or after that act.
3. Name the public catalog that shows the classification, or the public silence where the catalog should show it.
4. Name the clock.
5. Name the common product that tracks the act and skips the classification.
6. Only then ask whether a seat is empty.

---

## 5. What counts as a gem

Keep a hit only when all of these are true:

1. The object is named at the level of a record, grant, CVE, lot, model version, audit date, or filing. “Their platform” is not an object.
2. A stranger can open the catalog, the docket, the grant, the posted audit, the status history, or the statute. If the only copy sits inside the firm, mark stranger-verify as no and apply section 6.
3. The result is binary.
4. The clock is stated, or the document says why the duty is a standing classification with no event clock.
5. The adjacent tree is named. A hit that never leaves the engineering wiki is usually the common product.
6. Occupancy is checked. An empty-looking duty with a vendor already selling the classify-and-clock workflow is occupied.
7. The date checked is written down. Several instruments in section 7 changed during 2026.

A near-gem is a real binary whose seat is already occupied, whose duty is not yet in force, or whose public catalog does not exist. Log near-gems. Do not promote them.

---

## 6. Kill tests

Apply these before a write-up. They are the standing filters for this kind of hunt.

**Absence of information.** Ask: does the buyer benefit because someone else cannot see something, or because everyone can verify something? If the value is the blind spot, kill it. A stranger-verifiable clearance, grant, posted audit, or public catalog entry is the second shape.

**Statute already assigns the seat.** If a named officer, agency, CSIRT, or certification body already must perform the check, a product that repeats that check is not an open seat. Read the assignment in the statute or the directive, not in a vendor blog.

**Object per hit.** For each hit write three lines: who attests, what act depends on the attestation, who already gets paid to check. If any line is “the firm’s own dashboard,” the hit is the common product.

**Not yet in force.** A future application date is a calendar watch. It is not a live mouth. EU AI Act high-risk logging, Colorado’s rewritten automated-decision law, CRA’s main product obligations, and CIRCIA sit in this bucket as of 25 December 2026. See section 7.

**Revoked or superseded instrument.** A prompt that cites BOD 22-01, BOD 19-02, SR 11-7, or the old QSR software-validation clause is hunting a dead object. Use the successor named in section 7.

**Guidance is not a filing duty.** SR 26-2 says non-compliance with the guidance alone does not produce supervisory criticism. A hunt that treats a guidance letter as a public binary will invent a clock the letter does not set.

**Confidential filing.** Some duties are real and the filing is closed to strangers. CPSC Section 15(b) reports are confidential unless a listed exception applies. GDPR and NYDFS incident notices go to the authority. A gem cannot be “publish the confidential report.” The public objects nearby are different: a later recall, an 8-K, the HHS breach portal for breaches of 500 or more, an FCC grant, a KEV entry.

**Factory-cost search.** Unit cost, yield, freight, and supplier scorecards do not produce the public binary this hunt wants. If the product is physical, use the certification, classification, lot, recall, and safety-case objects in sections 18 and 19.

---

## 7. Clock and status board — checked 25 December 2026

Use this board so a prompt does not cite a dead or future instrument as if it were today’s binary. Re-check the source URL on the day of the hunt.

### Live

| Instrument | Who | Binary and clock | Stranger can see | Source |
|---|---|---|---|---|
| EU CRA Article 14, applying from 11 September 2026 | Manufacturer of a product with digital elements made available in the EU, including products already on the market. Open-source stewards’ Article 24(3) reporting applies from 11 December 2027. | Actively exploited vulnerability or severe incident affecting product security. Early warning within 24 hours of awareness, full notification within 72 hours, final report within 14 days after a corrective measure is available for an actively exploited vulnerability, and within one month of the 72-hour notice for a severe incident. Report once through ENISA’s Single Reporting Platform. | The duty and the platform are public. Individual notifications are routed to the CSIRT and ENISA. Do not assume the content of a notification is a public catalog. | https://digital-strategy.ec.europa.eu/en/policies/cra-reporting |
| CRA “actively exploited” definition, Article 3(42) | Same manufacturers | Reliable evidence that a malicious actor exploited the vulnerability in a system without the system owner’s permission. | The definition is public. A CISA KEV listing is evidence the CVE was exploited somewhere. Commission guidance, as reported against the Article 3(42) text, does not treat a KEV listing alone as exploitation in the manufacturer’s own product. | Regulation (EU) 2024/2847; Commission reporting page above |
| SEC Form 8-K Item 1.05 | Public companies subject to the rule | Material cybersecurity incident. File within four business days after the registrant determines the incident is material. The materiality determination must be made without unreasonable delay after discovery. | Yes. EDGAR. | https://www.sec.gov/about/forms/form8-K.pdf |
| DORA major ICT-incident reports, Delegated Regulation (EU) 2025/301 Article 5 | Financial entities in DORA scope | Initial notification within 4 hours of classification as major and no later than 24 hours from awareness. Intermediate report within 72 hours of the initial notification. Final report within one month of the latest intermediate report. Weekend relief to noon the next working day does not apply to initial and intermediate reports from credit institutions, CCPs, trading-venue operators, and entities identified as essential or important under NIS2. | The clocks are public. The reports go to the competent authority. | https://eur-lex.europa.eu/eli/reg_del/2025/301/oj |
| NIS2 Article 23 | Essential and important entities under national transposition | Early warning within 24 hours of awareness, incident notification within 72 hours, final report within one month. Financial entities follow DORA as the sector rule. | Clocks are public. Reports go to the CSIRT or competent authority. | Directive (EU) 2022/2555 Article 23 |
| GDPR Article 33 | Controller | Notify the supervisory authority without undue delay and, where feasible, not later than 72 hours after becoming aware, unless the breach is unlikely to result in a risk. A proposal to move to 96 hours and a high-risk threshold was not law as of mid-December 2026. | The duty is public. The notice goes to the authority. Some national authorities publish statistics, not the firm’s filing. | https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679 |
| NYDFS 23 NYCRR 500.17 | Covered entity | Notify the superintendent as promptly as possible and no later than 72 hours after determining that a cybersecurity incident has occurred at the covered entity, an affiliate, or a third-party service provider. Ransomware deployment in a material part of the information systems is inside the incident definition. | The regulation is public. The notice goes to DFS. | https://www.dfs.ny.gov/system/files/documents/2026/10/NYCRR-part-500-Cybersecurity-Regulation.pdf |
| NYDFS 500.12 and 500.13(a), final phase in force 1 November 2025 | Covered entity | MFA for any individual accessing any information system, with a narrower MFA set for the small-business limited exemption. Written policy for a complete asset inventory including owner, location, classification or sensitivity, support expiration, and recovery time objective. | The requirement is public. The inventory itself is not a public catalog. | Same Part 500 text; DFS bulletin 3 November 2025 |
| HIPAA Breach Notification, 45 CFR 164.408 | Covered entity | Breach of unsecured PHI affecting 500 or more: notify HHS without unreasonable delay and no later than 60 calendar days from discovery. Fewer than 500: notify within 60 days after the end of the calendar year. | Breaches of 500 or more are posted on the HHS public portal. | https://www.hhs.gov/hipaa/for-professionals/breach-notification/breach-reporting/index.html and https://ocrportal.hhs.gov/ocr/breach/breach_report_hip.jsf |
| CISA BOD 26-04, issued 10 June 2026 | Federal civilian executive branch agencies. Contractors only where the contract says so. Agencies must review contracts. | Remediation timelines set by four variables: publicly exposed, in KEV, automatable, technical impact partial or total. Days are calendar days. The clock starts when CISA adds the CVE to KEV or the agency enumerates it, whichever is first. Highest tier includes forensic triage, which is a separate evidence act from installing a patch. “Fix on system upgrade” means the agency need not prioritize the item and may wait for the next upgrade. Phase III, including Table 1 timelines, is 180 days from issuance, which falls on 7 December 2026. | KEV catalog and due dates are public: https://www.cisa.gov/known-exploited-vulnerabilities-catalog. Agency remediation status is not a public firm-level catalog. | https://www.cisa.gov/news-events/directives/bod-26-04-prioritizing-security-updates-based-risk |
| CISA KEV catalog | CISA publishes; federal agencies remediate on the catalog due date | Each entry carries its own due date. Read that entry. Do not reuse a 14-day default. | Yes. | https://www.cisa.gov/known-exploited-vulnerabilities-catalog |
| FDA QMSR, 21 CFR Part 820, effective 2 February 2026 | Medical device manufacturers | ISO 13485:2016 incorporated by reference. Production and quality-system software validation sits in ISO 13485 clauses 4.1.6, 7.5.6, and 7.6. FDA final guidance on computer software assurance issued 3 February 2026. | The rule and guidance are public. The firm’s validation file is not. Clearances and recalls are public; see below. | https://www.fda.gov/medical-devices/quality-management-system-regulation-qmsr/quality-management-system-regulation-frequently-asked-questions |
| FDA MDR, 21 CFR Part 803 | Device manufacturer | 30 calendar days after becoming aware of information that reasonably suggests a marketed device may have caused or contributed to a death or serious injury, or malfunctioned in a way that would be likely to cause or contribute to death or serious injury if it recurred. 5 work days when the event requires remedial action to prevent an unreasonable risk of substantial harm, or when FDA has made a written request. | MAUDE adverse-event reports are public with a lag and with redactions. The manufacturer’s awareness date is often not independently visible. | https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-803 |
| FDA device clearance, classification, recall | FDA publishes | 510(k) clearance, product-code classification, recall class I / II / III. | Yes. openFDA and FDA databases. | https://open.fda.gov/apis/device/510k/ · https://api.fda.gov/device/enforcement.json |
| NYC Local Law 144, Admin. Code § 20-871 | Employer or employment agency using an automated employment decision tool in New York City | Bias audit conducted no more than one year prior to use. Summary of the most recent audit and the tool’s distribution date made publicly available on the employer’s website before use. Notice to each NYC-resident candidate or employee no less than ten business days before use. The statute sets no passing impact ratio. DCWP’s FAQ states that the law requires no specific action based on the audit result. | Yes. The summary is required on the employer’s or employment agency’s website. Enforcement weakness is documented; the publication duty is still the binary. | https://codelibrary.amlegal.com/codes/newyorkcity/latest/NYCadmin/0-0-0-135843 |
| SEC Rule 17a-4(f) | Broker-dealer keeping required records electronically | Either non-rewriteable non-erasable storage, or a complete time-stamped audit trail of modifications and deletions that permits recreation of the original record. | The rule is public. The firm’s audit trail is produced to the SEC, an SRO, or a state regulator, not posted as a catalog. | https://www.ecfr.gov/current/title-17/section-240.17a-4 |
| PCI DSS v4.0.1 requirements 6.4.3 and 11.6.1, mandatory since 31 March 2025 | Entity with payment pages in PCI scope | Every payment-page script authorized, integrity-assured, and inventoried with a written justification. Change- and tamper-detection on security-impacting HTTP headers and payment-page script contents, evaluated at least weekly or at a frequency from the entity’s targeted risk analysis. | The standard’s requirements are public in PCI SSC documents. The merchant’s inventory and scan output are not a public catalog. A public payment page can still be inspected by a stranger for script behavior. | PCI SSC guidance, March 2025, Requirements 6.4.3 and 11.6.1 |
| NERC CIP-007-7.1 R2 and CIP-010-4 R1 | Responsible entity for high- and medium-impact BES Cyber Systems | Evaluate cyber-security patches at least every 35 calendar days; within 35 calendar days of that evaluation, apply the patch, create a dated mitigation plan, or revise one. Baseline configuration required; changes that deviate from baseline authorized and documented; baseline updated within 30 calendar days of completing the change. CIP-010-4 effective 1 October 2022; NERC lists an inactive date of 30 June 2028, so re-check before relying on it after that date. | Standards are public. Compliance evidence is not a public catalog. | CIP-007-7.1 and CIP-010-4 on nerc.com |
| FCC equipment authorization | RF device requiring certification before marketing or import into the United States | FCC ID grant: grantee code plus product code. SDoC devices are not filed and will not appear in the database. | Yes. https://www.fcc.gov/oet/ea/fccid and the advanced search at https://apps.fcc.gov/oetcf/eas/reports/GenericSearch.cfm | FCC OET |
| ClinicalTrials.gov results, FDAAA 801 / 42 CFR 11.44 | Responsible party for an applicable clinical trial | Results information generally due no later than 1 year after the primary completion date. | Yes. The registration and the posted results, or their absence after the due date, are public. | https://clinicaltrials.gov/policy/fdaaa-801-final-rule |
| CPSC Section 15(b), 15 U.S.C. 2064(b) and 16 CFR 1115.14 | Manufacturer, importer, distributor, retailer of a consumer product | Report immediately, read as within 24 hours of obtaining information that reasonably supports a reportable conclusion. If genuinely uncertain, a reasonably expeditious investigation, generally not beyond 10 days. Knowledge is imputed. | Section 15 reports are not published on SaferProducts.gov and stay confidential unless a statutory exception applies. Public objects nearby are recalls, complaints that CPSC publishes under its rules, and commission actions. A 20 October 2026 gap hunt already treated this mouth as old and occupied. Use it as a clock, not as a new seat. | https://www.cpsc.gov/Business--Manufacturing/Recall-Guidance/Duty-To-Report-Questions |
| Sigstore Rekor public log | Anyone verifying a signed artifact | An entry is in the transparency log or it is not. As of 16 November 2026 the public instance accepts hashedrekord, dsse, intoto v0.0.1 and v0.0.2, rekord, and helm. | Yes. https://rekor.sigstore.dev/ | Sigstore public instance |

### Not yet a live duty — watch, do not hunt as current law

| Instrument | Status on 25 December 2026 | Date to re-check | Source |
|---|---|---|---|
| EU AI Act high-risk obligations, including Article 12 logging and Article 19 retention | Omnibus application dates: 2 December 2027 for Annex III high-risk systems; 2 August 2028 for high-risk AI in Annex I products. Article 12 text still requires automatic lifetime logs. For Annex III point 1(a), minimum log fields include start and end of each use, the reference database checked, the input that matched, and the natural persons who verified the result. Retention at least six months under Articles 19 and 26, unless other law sets a longer period. Prohibitions and AI literacy applied from 2 February 2025. GPAI obligations applied from 2 August 2025. | 2 December 2027, and sooner if a firm claims current Article 12 compliance | Consolidated AI Act text of 27 July 2026; Commission AI Act timeline page updated 27 November 2026 |
| CRA main product obligations | Apply from 11 December 2027. Reporting in the row above is already live. | 11 December 2027 | Commission notice of 11 September 2026 |
| Colorado automated decision-making law, SB 26-189 | Effective 1 January 2027. The earlier high-risk duty-of-care, impact-assessment, and risk-management frame was rewritten. The live shape from 1 January 2027 is developer disclosure to deployers and consumer rights around consequential automated decisions, including meaningful human review after an adverse outcome. Until that date, do not prompt as if the June 2026 or February 2026 dates were in force. | 1 January 2027 | Colorado SB 26-189, signed 14 May 2026 |
| CIRCIA, 6 U.S.C. 681b | Final rule RIN 1670-AA04 received at OIRA on 1 October 2026. CISA’s page still says organizations are not required to submit CIRCIA reports until the final rule takes effect. Proposed clocks were 72 hours for a covered incident and 24 hours for a ransom payment. | Federal Register publication and the effective date in the final rule | https://www.cisa.gov/topics/cyber-threats-and-advisories/information-sharing/cyber-incident-reporting-critical-infrastructure-act-2022-circia and https://www.reginfo.gov/public/do/eoDetails?rrid=1550967 |
| GDPR Digital Omnibus breach-notice change | Not law as of 14 December 2026. Current clock remains 72 hours. | Official Journal publication | Council mandate 21 October 2026; proposal COM(2025) 837 |

### Superseded — do not cite as current

| Old citation | What replaced it | Date |
|---|---|---|
| CISA BOD 22-01 and the flat two-week KEV clock | BOD 26-04. BOD 22-01 page is marked revoked. | 10 June 2026 |
| CISA BOD 19-02 and the 15-day critical / 30-day high internet-facing clocks, including CVSS as the federal prioritization currency | BOD 26-04 | 10 June 2026 |
| SR 11-7 and OCC Bulletin 2011-12; SR 21-8 | SR 26-2, OCC Bulletin 2026-13. Most relevant to banking organizations over $30 billion in assets. Generative AI and agentic AI are outside the scope of the guidance. The letter is guidance, not an enforceable standard by itself. | 17 April 2026 |
| FDA QSR software-validation clause at former 21 CFR 820.70, and Section 6 of the 2002 General Principles of Software Validation as the production-software method | QMSR / ISO 13485, plus FDA computer software assurance guidance of 3 February 2026 | 2–3 February 2026 |
| OMB M-22-18 and M-23-16 government-wide Common Form attestation before an agency may use software | OMB M-26-05, 23 January 2026. Agencies may still ask for the CISA form or an SBOM. The form’s OMB approval runs through 31 March 2027. The FAR case that would have written the attestation into contracts was withdrawn 6 March 2026. | 23 January 2026 |

### SR 26-2 — exact scope line to put in a prompt

The Federal Reserve letter SR 26-2, 17 April 2026, states that generative AI and agentic AI models are novel and rapidly evolving and are not within the scope of the guidance. The principles apply to traditional statistical and quantitative models and to non-generative, non-agentic AI models. A prompt that says “model risk under SR 11-7” is citing a replaced letter. A prompt that says “SR 26-2 covers the bank’s generative agent” is citing the successor for a model class the successor excludes. Source: https://www.federalreserve.gov/supervisionreg/srletters/SR2602.pdf

---

## 8. Chief technology officer / engineering leadership

### Object

The CTO function allocates technical authority: which bets are funded, which architecture is allowed, which risk is accepted, and who can make an irreversible technical commitment. The scientific object is the decision right and the record of its use.

### Internal structure worth naming in a prompt

- Technology strategy and the portfolio of bets
- Architecture authority and exception process
- Engineering operating model: who owns production, who owns the roadmap
- Technical due diligence in acquisition and partnership
- Build, buy, or partner
- Technology risk accepted by the executive, as distinct from risk owned by security or safety
- External technical representation: customers, regulators, acquirers, standards bodies

### Adjacent trees

Law: officer certifications, books-and-records duties, product-liability representations.  
Money: R&D capitalization versus expense, cloud commitments, acquisition of a technical asset.  
Ownership: who controls source, keys, data, and model weights after a deal.  
Classification: which systems are in scope of DORA, NIS2, NYDFS, SOX IT controls, or a safety case.

### Public binaries

- Named executive officers and their roles in a proxy or annual report, where the firm is public.
- Item 1.05 8-K, which is a firm-level incident disclosure, not a CTO biography.
- A public architecture decision that a stranger can test against a later outage, recall, or advisory. The test is consistency, not taste.
- In an acquisition, the public description of what technology was bought, checked against repositories, patents, FCC grants, FDA listings, or package registries the target actually controls.

### Clocks

The CTO does not own a separate incident clock. The firm’s clocks still land here when the executive is the person who must determine materiality, classify a major ICT incident, or decide that a vulnerability is actively exploited. Prompt for the determination event, not for “leadership response.”

### Occupied common product

Fractional-CTO narratives, maturity models, and “engineering culture” reviews. None of those returns a binary a stranger can check.

### Gem seams

- Materiality determination date versus discovery date on a public cyber incident.
- A public claim of control over a system the firm does not own: repository, signing identity, cloud tenant, model host.
- An acquisition in which the public technical asset list and the target’s actual public grants diverge.

### Prompt

```
For [public company], list every Form 8-K Item 1.05 filed from [start] to [end].
For each, return the filing date, the incident discovery facts stated in the filing,
and any earlier status-page or regulator notice.
Binary: filed within four business days of the stated materiality determination, or the filing does not state the determination date.
Do not score culture, headcount, or stack popularity.
```

---

## 9. Software engineering

### Object

Software engineering produces a change: source, review, dependency, build, and artifact. The scientific object is identity of the artifact — which source, which dependencies, which builder, which hash.

### Internal structure

- Languages, services, and the dependency graph
- Code review and protected branches
- Build reproducibility
- API and schema compatibility
- Secure development practice: threat modeling, secret handling, dependency pinning
- Open-source consumption and license obligations
- Technical debt only where it is tied to a named failing property

### Adjacent trees

Finance: broker-dealer records that must be recreatable after modification or deletion, under 17 CFR 240.17a-4(f).  
Law: CRA reporting once a vulnerability in the product is known to be actively exploited; copyright and license duties on distributed code.  
Ownership: who can merge, who holds the signing key, whether the published package matches the repository.  
Classification: product with digital elements; safety-related software; model-driven feature versus ordinary code. SR 26-2’s exclusion of generative and agentic AI matters when the “software change” is a model or an agent.

### Public binaries

- Package registry version, hash, and publish time: npm, PyPI, Maven, crates, container registries.
- Git tag versus published artifact. A stranger can compare them when both are public.
- SLSA provenance and Sigstore signatures, verifiable against Rekor when the producer published them.
- CVE and GitHub advisory entries that name the affected version range.
- Open-source license files in the distributed artifact.

### Clocks

Engineering clocks are usually inherited:

- CRA 24 / 72 / 14-day reporting after awareness of active exploitation in the product.
- KEV due date, where a federal customer’s contract pulls BOD 26-04 through.
- NERC 35-day patch evaluation, where the software runs on a BES Cyber System.
- PCI script authorization and integrity, where the software is a payment page.

### Occupied common product

“We use GitHub and code review.” Source hosting is not provenance. A private repository with no published hash gives a stranger nothing to verify.

### Gem seams

- Published version whose changelog omits a security fix that the advisory names.
- Artifact with no signature, in a product class where a customer contract or a federal buyer now asks for provenance.
- Broker-dealer system that can edit a required record and cannot show the 17a-4(f) audit trail. The trail is produced to regulators; the public hunt can still ask whether the firm’s disclosed systems are the ones the rule covers.
- Dependency that is in KEV, shipped in a public image, and still present after the catalog due date. Presence in a public image is stranger-checkable. The firm’s internal patch ticket is not.

### Prompt

```
For [public package or container] version [x], return the registry digest, the source tag,
any SLSA or Sigstore attestation, and whether that attestation verifies against Rekor.
Then list CVEs that name this version as affected, and mark each CVE present or absent in CISA KEV,
with the KEV due date.
Binary per CVE: affected version still published, yes or no.
```

---

## 10. Quality assurance and test

### Object

QA tests a stated property of a stated build. The scientific object is the test claim: property, build identity, method, result, and the failure that was allowed to ship.

### Internal structure

- Unit, integration, contract, end-to-end, performance, accessibility, localization
- Test data and the ban on using production personal data where law forbids it
- Flaky-test control
- Release gate: which failures block shipment
- Independent test versus developer test
- Regulated verification: IQ/OQ/PQ, computer software assurance, safety-case evidence
- Exploratory test, which produces findings and does not by itself produce a release binary

### Adjacent trees

Law: FDA computer software assurance for production and quality-system software; IEC 62304 where medical-device software lifecycle evidence is required; PCI evidence of script integrity.  
Classification: a failed safety test versus a failed cosmetic test. Only some failures create a report clock.  
Money: who pays for the independent lab, and whether the lab is independent. NYC Local Law 144 defines independence for a bias audit and keeps no approved-auditor list.  
Safety: a test that is part of the safety case, versus a test that is only a velocity metric.

### Public binaries

- A published accessibility conformance report, checked against the product a stranger can actually open.
- A posted bias-audit summary, checked for date, categories, selection or scoring rates, and impact ratios.
- FDA 510(k) summary, checked against the device’s public claims. The clearance is public. The internal test protocol usually is not.
- A recall reason that names a defect the firm’s public test claims said could not occur.

### Clocks

QA rarely owns the legal clock. QA owns the evidence the clock later depends on.

- Bias audit age: more than one year means the NYC tool may not be used.
- MDR awareness can start from complaint or engineering data, including quality-control and test data that reasonably suggests a reportable malfunction.
- CPSC Section 15 knowledge can start from quality-control and engineering data. The 24-hour report is confidential.

### Occupied common product

Coverage percentages, “shift left,” and test-automation platforms. Coverage without the property, the build, and the ship decision is not a binary.

### Gem seams

- A release gate that is required by a safety or payment rule, and a public incident showing the gate did not hold.
- A bias audit older than one year still linked from a hiring page.
- A device claim in marketing that the public 510(k) summary does not support.
- Computer-software-assurance evidence for a device manufacturer after 2 February 2026, where the firm still describes validation only in the retired QSR vocabulary. Vocabulary drift is a prompt lead. The validation file itself is not public; the clearance, the recall, and the inspection observation that FDA later publishes are the public checks.

### Prompt

```
For [NYC employer], open the careers site and return every automated employment decision tool named,
the bias-audit summary URL, the audit date, and whether the audit date is within one year of today.
Return selection or scoring rates and impact ratios exactly as posted.
Binary: summary present and audit date within one year, or not.
Do not infer legality from the impact ratio. The law does not set a passing ratio.
```

---

## 11. Release engineering / DevOps / site reliability

### Object

Release engineering moves a built artifact into production and can move it back. SRE keeps a stated service level and runs the incident. The scientific object is the production write: which version, which environment, which time, which rollback, which customer-visible failure.

### Internal structure

- CI/CD, progressive delivery, feature flags, rollback
- Environment promotion: development, staging, production
- Change windows and emergency change
- SLI, SLO, error budget
- On-call, incident command, post-incident review
- Capacity and dependency failure
- Status communication

The industry name “DORA metrics” means deployment frequency, lead time, change-fail rate, and time to restore. The legal name DORA means Regulation (EU) 2022/2554. A prompt must say which one. They are different objects.

### Adjacent trees

Law: incident classification and reporting — Item 1.05, DORA, NIS2, NYDFS 72 hours, GDPR 72 hours, HIPAA 60 days, CRA severe incident.  
Finance: an outage that becomes a material event for investors.  
Classification: major versus non-major ICT incident; material versus non-material cyber incident; significant NIS2 incident. The classification starts a different clock from the outage itself.  
Brokers: status-page vendors, cloud providers, and the question of whose incident it is when the provider fails.

### Public binaries

- Public status page history: incident start, severity label, resolution.
- Cloud provider status history for the same window.
- Form 8-K Item 1.05 on EDGAR.
- HHS breach portal, when the outage or intrusion is a breach of unsecured PHI affecting 500 or more.
- Public post-incident report, when the firm publishes one. Check it against the status page and the 8-K.

### Clocks

| Event | Clock | Start |
|---|---|---|
| Public-company material cyber incident | 4 business days | Materiality determination, which must follow discovery without unreasonable delay |
| DORA major ICT incident | 4 hours, and no later than 24 hours from awareness; then 72 hours; then 1 month | Classification as major, with the 24-hour outer bound from awareness |
| NIS2 significant incident | 24 hours, then 72 hours, then 1 month | Awareness |
| NYDFS cybersecurity incident | 72 hours | Determination that the incident occurred |
| GDPR personal-data breach | 72 hours | Awareness, unless unlikely to result in a risk |
| HIPAA breach of 500 or more | 60 calendar days | Discovery |
| CRA severe incident | 24 hours, 72 hours, 1 month | Awareness |

The gem is often the gap between the customer-visible start and the classification start. A prompt that asks only “did they have downtime” misses the clock.

### Occupied common product

CI vendors, observability suites, and status-page products. They show that a deploy happened. They do not classify the incident under the statute that applies to this firm.

### Gem seams

- Status-page major incident, no Item 1.05, in a public company, where the filing later appears and the dates can be compared.
- Provider outage that the firm’s status page attributes to itself, or the reverse.
- DORA-scope firm whose public incident timing can be compared with the classification rule, even though the regulatory report itself is not public. The public comparison is status history versus any customer or market notice. Do not invent a filing you cannot see.
- Error-budget policy that says releases stop, contradicted by a public deploy during a declared incident.

### Prompt

```
For [firm], build a table of customer-visible incidents from the public status page for [window].
Columns: start time, service, firm’s severity, provider incident if the firm names one, resolution time.
Then search EDGAR for Item 1.05 filings by this firm in the same window.
Return matches and gaps.
State which incident clock applies: public company Item 1.05, DORA, NYDFS, HIPAA, CRA, or none of these.
Do not use the phrase DORA metrics unless you mean deployment frequency and restore time.
```

---

## 12. Platform and internal developer tools

### Object

Platform engineering builds the path other engineers are expected to use: repository templates, CI runners, artifact registries, secrets, golden images, service catalogs, paved deploy paths. The scientific object is the door. A change that cannot reach production except through the door is a different system from a change that can bypass it.

### Internal structure

- Source-control administration and required checks
- Build system and runner isolation
- Artifact registry, promotion, and retention
- Secrets management and workload identity
- Golden paths, templates, and service catalog
- Developer environment and ephemeral environments
- Internal policy-as-code
- Adoption measurement: who still deploys around the platform

### Adjacent trees

Ownership: the platform team’s control over production credentials.  
Security: the platform is where signing, scanning, and provenance are either mandatory or optional.  
Law: a required check can be the firm’s way of meeting a change-management duty. The duty still belongs to the regulated entity.  
Money: internal platform cost versus the cloud bill. Cost is a finance question. The hunt question is whether the door is mandatory.

### Public binaries

Internal platforms are mostly invisible to strangers. The public edges are:

- Published actions, builders, and reusable workflows, and whether they are still maintained. OpenSSF stated in December 2026 that `slsa-github-generator` and `slsa-verifier` had carried a “no longer actively maintained” notice since August 2026.
- Public container base images and their signatures.
- A public security.txt, vulnerability-disclosure policy, or trust page that names the build system. Treat the page as a claim and test it against a published artifact.

### Clocks

Platform clocks are the clocks of the artifacts the platform emits: KEV due dates on base images, CRA awareness once a platform component shipped to customers is exploited, PCI weekly tamper detection where the platform serves payment pages.

### Occupied common product

“Internal developer portal” as a category. The category does not say whether production can be changed without the portal.

### Gem seams

- Customer-facing artifact built by a deprecated public workflow, still described as current provenance.
- Payment-page scripts loaded from a platform CDN, checked against PCI 6.4.3 authorization and integrity. A stranger can see which scripts the browser receives.
- Base image with a KEV entry and a public tag that has not moved past the catalog due date.

### Prompt

```
For [public artifact], identify the builder identity in any published provenance.
Return whether the provenance verifies, which workflow produced it, and whether that workflow is currently maintained.
Binary: provenance present and verifies, or absent.
Then list scripts a browser loads on [payment URL] and mark each script first-party or third-party.
Do not ask whether the company “has a platform team.”
```

---

## 13. Data, analytics, and business intelligence

### Object

Data work defines a measure, draws it from sources, and publishes a number. The scientific object is lineage plus definition: which source, which filter, which time window, which owner, which number a decision used.

### Internal structure

- Operational stores versus analytical stores
- Metric definitions and the semantic layer
- Data quality: completeness, freshness, uniqueness, validity
- Lineage and impact analysis
- Access control and retention
- Experimentation and causal claims
- Regulatory reporting datasets, which are a different object from an executive dashboard

### Adjacent trees

Law: retention and recreation of required records; personal-data purpose limitation; HIPAA if the dataset is PHI; broker-dealer recordkeeping if the dataset is a required record.  
Finance: a reported KPI that later appears in an earnings release. The public number and the definition can be compared across filings.  
Classification: personal data, PHI, cardholder data, confidential supervisory information, model input.  
Money: who is paid for the dataset, and whether a decision depends on it.

### Public binaries

- A metric in a public filing, with the definition the filing gives.
- A dataset the firm published, with a checksum, a license, and a date.
- ClinicalTrials.gov results tables, where the research function posted them.
- HHS breach counts, which are public for large breaches and can be compared with a firm’s later statements.

Most warehouse tables are not public. A prompt that asks to “audit their Snowflake” is asking for a nonpublic file.

### Clocks

- Record-retention periods under the rule that covers the record. 17a-4 retention is measured in years and depends on the record type; read the current rule for the specific record before stating a duration.
- Breach-discovery clocks in section 7, when the incident is a data incident.
- FDAAA results deadline, when the dataset is trial results.

### Occupied common product

BI dashboards and “single source of truth” programs. A dashboard number with no definition and no source is not a binary.

### Gem seams

- Two public filings that use the same metric name and different definitions.
- A public dataset whose license or checksum does not match the documentation.
- A trial whose primary completion date is more than one year past and whose ClinicalTrials.gov record has no results.
- A required record class, named in a public rule, that the firm’s public system description says is editable with no audit trail. The trail itself is not public; the contradiction between the rule and the firm’s own public description is the lead.

### Prompt

```
For [firm], extract the definition of [metric] from the latest annual report and from the prior-year annual report.
Binary: the definition is the same, or it changed. Quote both definitions and the filing URLs.
If a public dataset is claimed, return the download URL, date, license, and checksum if published.
Do not request internal warehouse access.
```

---

## 14. Machine learning and artificial intelligence

### Object

The ML function produces a model version, an evaluation, and an output that can influence a decision. The scientific object is the classified use: which system, which version, which decision, which person affected, which log.

### Internal structure

- Problem framing and the decision the model is allowed to influence
- Data provenance, consent, and leakage
- Training, evaluation, and the held-out test
- Model registry and version identity
- Deployment, monitoring, drift, and rollback
- Human review and override
- Generative systems, retrieval, and agents that can call tools
- Vendor models, where the firm deploys a model it did not train

Separate three legal objects that prompts often collapse:

1. A statistical or quantitative model inside SR 26-2, for the banks that guidance addresses.
2. Generative and agentic AI, which SR 26-2 places outside its scope, while saying the bank’s risk management and governance should still guide the determination, development, and use of those tools.
3. A high-risk AI system under the EU AI Act, whose logging duty in Article 12 applies from 2 December 2027 or 2 August 2028, depending on the classification path.

### Adjacent trees

Law: NYC Local Law 144 now; Colorado from 1 January 2027; EU AI Act prohibitions and GPAI duties already applicable; high-risk logging later.  
Money: who pays for the bias audit; who pays for the model; who bears the adverse decision.  
Classification: automated employment decision tool; consequential decision; high-risk Annex III use; GPAI model with systemic risk.  
Brokers: independent auditor; notified body later, once the high-risk conformity path applies.

### Public binaries

- NYC bias-audit summary: posted or not, date, rates, impact ratios, unknown-category count, data source.
- Candidate notice: the law requires notice at least 10 business days before use. A public job posting is one permitted notice path. Check the posting.
- EU GPAI obligations that have applied since 2 August 2025, including public documentation duties that the Act assigns to providers. Read the current consolidated article before stating which document must be public.
- Model cards and evaluation reports the firm chose to publish. These are claims. They become binaries when a required field is present or absent, or when a public eval can be rerun.
- SR 26-2 itself, as the current supervisory text. The bank’s model inventory is not public.

### Clocks

- NYC audit: no more than one year old at the time of use.
- NYC notice: at least 10 business days before use.
- EU AI Act Article 12: watch date, not a current high-risk logging duty, as of 25 December 2026.
- Colorado: watch date 1 January 2027.
- CRA clocks apply when the AI system is part of a product with digital elements and an actively exploited vulnerability or severe incident meets Article 14. The AI label does not create a separate CRA clock.

### Occupied common product

Responsible-AI principles, model cards with no version, and governance committees. The NYC posting is the public binary those products often skip. A December 2025 New York State Comptroller audit found DCWP’s enforcement process weak and identified potential non-compliance the agency’s own review missed. Weak enforcement does not remove the posting duty. It does mean a missing post is a compliance fact, not proof of a lawsuit.

### Gem seams

- Hiring page that describes automated screening and shows no bias-audit summary.
- Summary posted, audit date older than one year.
- Summary that omits intersectional categories the rule requires.
- Bank materials that still cite SR 11-7 after 17 April 2026, or that treat generative agents as inside SR 26-2.
- A firm claiming current EU AI Act Article 12 compliance for an Annex III system before 2 December 2027. The claim may be voluntary. The prompt should separate voluntary practice from the application date.
- An agent that can make an irreversible external write — payment, filing, account change — where the public question is whether a stranger can see the allow or deny. That is a control question. It is not answered by a model card.

### Prompt

```
Classify the system before evaluating it.
Return exactly one primary class: NYC AEDT; EU GPAI; EU high-risk Annex III; EU high-risk Annex I product;
bank model inside SR 26-2; generative or agentic system outside SR 26-2; none of these.
Then return only the public binaries for that class, with URLs and dates.
If the class is EU high-risk, state the application date and do not describe Article 12 as currently enforceable.
If the class is NYC AEDT, return the posted audit summary fields and the audit age in days.
```

---

## 15. Security — product and corporate

### Object

Product security protects the thing the firm sells. Corporate security protects the firm’s own identity, endpoints, and data. The scientific object is a weakness or an incident with a state: unknown, known, exploited, reported, mitigated, overdue.

### Internal structure

- Vulnerability discovery, triage, and disclosure
- Product security response and advisories
- Application security in the development path
- Threat detection and incident response
- Identity attacks and fraud, at the seam with IT
- Third-party and supplier incidents
- Security governance and the officer who signs

Keep product and corporate separate in the prompt. A laptop incident and a vulnerability in a shipped library start different duties.

### Adjacent trees

Law: CRA, Item 1.05, DORA, NIS2, NYDFS, GDPR, HIPAA, CIRCIA when it takes effect, BOD 26-04 for federal civilian systems.  
Catalogs: CVE, NVD, CISA KEV, CISA Vulnrichment, vendor advisories, GitHub Advisory Database.  
Money: bug bounty, cyber insurance notice, ransom payment. CIRCIA’s ransom-payment report is not live until the final rule takes effect.  
Classification: actively exploited versus merely listed; material versus not material; major ICT incident versus ordinary incident.

### Public binaries

- CVE record and affected version range.
- KEV membership and the due date on that entry.
- Vulnrichment fields CISA publishes for automatability and technical impact.
- Vendor advisory: published or not, and the fixed version.
- Item 1.05 filing.
- HHS public breach listing.
- Rekor or advisory signature, when the fix is a published artifact.
- CISA attestation form: optional after M-26-05, not a government-wide condition of sale. A prompt that treats the Common Form as mandatory in 2026 is stale.

### Clocks

Use section 7. Three distinctions prevent false hits:

1. KEV due date binds federal civilian agencies under BOD 26-04. It binds a private firm only when a contract, a customer, or another rule pulls it in. It is still a public benchmark.
2. CRA’s 24-hour clock starts at the manufacturer’s awareness of active exploitation in its product. KEV membership is a reason to investigate.
3. Item 1.05’s four business days start at the materiality determination, and the determination itself must be made without unreasonable delay after discovery. Those are two clocks.

Forensic triage under BOD 26-04 is a separate required act on the highest tier. Patching the asset does not complete the triage. CISA’s implementation guidance gives target times as best practice; the directive requires that an adequate triage be performed.

### Occupied common product

Vulnerability scanners, SIEM dashboards, and SOC 2 reports. A SOC 2 report is usually under NDA. It is not a public binary. Scanner output is not a KEV classification.

### Gem seams

- Public image still shipping a version the vendor advisory marked affected, after the fixed version exists.
- KEV entry whose due date has passed, on a product a federal agency uses, where the public question is the catalog date rather than the agency’s internal ticket.
- Public company with a disclosed breach and no Item 1.05, or an Item 1.05 whose stated timing can be compared with discovery facts in the same filing.
- HIPAA breach on the HHS portal, compared with the firm’s own notice date.
- Private firm citing BOD 22-01’s two-week clock in a 2026 security page. The citation is stale. The current federal instrument is BOD 26-04.

### Prompt

```
For [product] and [CVE], return:
CVE URL, affected versions, fixed version, vendor advisory URL and date,
KEV membership, KEV date added, KEV due date,
Vulnrichment automatability and technical impact if published,
and whether any public source shows exploitation in this product.
Separate three binaries: listed in KEV; fixed version published; exploitation in this product publicly evidenced.
Do not treat KEV membership as CRA awareness.
Do not cite BOD 22-01.
```

---

## 16. Information technology, identity, endpoints, and service desk

### Object

IT decides who can act. The scientific object is the access grant: identity, authenticator, device, entitlement, time, and the ticket that created or removed it.

### Internal structure

- Identity provider, joiner-mover-leaver, privileged access
- MFA and authenticator strength
- Endpoint inventory, configuration, and encryption
- SaaS administration and third-party access
- Service desk: request, incident, change, problem
- Asset inventory and support-expiration dates
- Backup and the restore test

### Adjacent trees

Law: NYDFS MFA and asset-inventory rules; HIPAA access controls and breach notice; GDPR security of processing; DORA ICT asset expectations for financial entities.  
Finance: privileged access to systems that move money or keep required records.  
Classification: privileged account, remote access, third-party application, service account that prohibits interactive login. NYDFS uses these classes in the small-business MFA exemption.  
Security: an identity incident is often the start of the incident clocks in section 15.

### Public binaries

IT internals are mostly nonpublic. Public edges:

- A breach notice that names credential theft, missing MFA, or a vendor remote-access path.
- HHS portal entries whose breach type is hacking or unauthorized access.
- A public status incident caused by an expired certificate or an identity-provider failure.
- For a NYDFS covered entity, the regulation’s required inventory fields are public as a rule. The inventory is not.

### Clocks

- NYDFS incident notice: 72 hours after determination, including an incident at a third-party service provider.
- HIPAA: 60 days from discovery for breaches of 500 or more.
- GDPR: 72 hours from awareness.
- Asset support-expiration is a field NYDFS requires the inventory to track. It is a classification field, and the inventory update frequency must be in the covered entity’s own policy.

### Occupied common product

ITSM suites and identity providers. Ticket volume is not an access binary. “We use MFA” is a claim. The public check is usually an incident record, not the identity console.

### Gem seams

- Breach notice that says MFA was absent on the path the regulation required MFA to cover, for a covered entity after 1 November 2025.
- Third-party service-provider incident that the covered entity’s public notice dates later than 72 hours after the provider’s public notice. The DFS filing itself may be nonpublic; the firm’s own public statements can still be compared.
- Service-desk change that reached production with no release record. This seam belongs with section 11 once the change is identified.

### Prompt

```
For [firm], list public breach or incident notices from [window] that mention credentials, MFA, VPN,
remote access, help-desk social engineering, or a third-party IT provider.
For each, return the notice URL, the discovery or notice date, and the access path described.
State whether the firm is a NYDFS covered entity, a HIPAA covered entity, a GDPR controller, or none of these,
and which clock would apply.
Do not ask for a screenshot of the identity console.
```

---

## 17. Technical writing and documentation

### Object

Documentation is the statement a user, operator, integrator, or regulator is invited to rely on. The scientific object is the claim: what the document says the system does, under which conditions, for which version.

### Internal structure

- User instructions and safety warnings
- API reference and changelog
- Runbooks and operator procedures
- Release notes
- Regulatory labeling and instructions for use, where the product is regulated
- Known limitations and the version they apply to
- Translation and the controlling language

### Adjacent trees

Law: instructions for use can be part of the regulated device; a security advisory is a technical document with a clock; a privacy notice is a legal document maintained by writers.  
Safety: a warning that is missing, stale, or contradicted by a recall.  
Classification: supported version versus end-of-support version. NYDFS inventory rules require support expiration to be tracked internally. Public end-of-support notices are the stranger-visible edge.  
Money: documentation that a customer contract incorporates.

### Public binaries

- Changelog entry present for a released version, or absent.
- Advisory that names the fixed version.
- Instructions for use whose revision matches the marketed device.
- End-of-support date that has passed while the download is still offered.
- A documented limitation that a public incident shows was the failure mode.

### Clocks

Documentation clocks are inherited from the duty the document serves: advisory publication when a fixed version ships, recall communication, breach notice content, trial-result posting. The writing function owns whether the public text matches the current artifact.

### Occupied common product

Docs sites and “docs as code.” Publication is not accuracy. The binary is match or mismatch against a grant, a recall, an advisory, or a released version.

### Gem seams

- Changelog silent on a security fix the advisory describes.
- Instructions that claim a radio configuration the FCC grant does not cover.
- API reference for a version the registry no longer serves, or the reverse.
- Safety warning present in one language and absent in the controlling market’s language, where the product is physical and the label is public.

### Prompt

```
Pick one claim from [product] documentation, version [x]: a limit, a supported configuration, a fixed version, or a warning.
Return the documentation URL and the quote.
Then return one public artifact that can confirm or contradict it: registry version, advisory, FCC grant, FDA listing, or recall.
Binary: the claim matches the artifact, or it does not.
Quote both sides.
```

---

## 18. Research — where there is a laboratory

### Object

A laboratory produces a protocol, raw data, and a result. The scientific object is the study record: what was planned, what was done, what was found, and whether a public registration or result is due.

### Internal structure

- Hypothesis and protocol
- Ethics review and consent, where humans or animals are involved
- Instrument calibration and data integrity
- Analysis plan and the result
- Lab notebook and the ability to reconstruct the result
- Publication, preprint, and trial registration
- Research software, which inherits the software and security objects above

### Adjacent trees

Law: FDAAA 801 for applicable clinical trials; human-subjects rules; device and drug submission duties when the research supports a marketing application.  
Catalogs: ClinicalTrials.gov, PubMed, preprint servers, FDA submission databases, NIH RePORTER for funded projects.  
Classification: applicable clinical trial versus other research; primary completion date versus study completion date.  
Money: sponsor, funder, and the responsible party who must submit results.

### Public binaries

- Trial registered or not, before the duty’s trigger.
- Results posted or not, after the one-year deadline from the primary completion date.
- Protocol and statistical analysis plan posted, where 42 CFR Part 11 requires them for the trial.
- Publication that matches or contradicts the posted primary outcome.
- Grant record on NIH RePORTER, where the work was NIH-funded.

Laboratory notebooks are not public. A prompt that asks for raw lab data from a private firm is asking for a nonpublic file. The gem is the public registration, the missing result, the mismatched outcome, or the submission record.

### Clocks

- Results generally due no later than one year after the primary completion date. 42 CFR 11.44.
- Delayed submission is allowed in the circumstances the rule states, including certain trials of products not yet approved, with certification. Read the current rule before calling a missing result late.
- Secondary outcomes and additional adverse events have their own timing in 11.44(d).

### Occupied common product

Electronic lab notebooks and “research excellence” narratives. Registration and results posting are the public binaries.

### Gem seams

- Applicable trial past the results deadline with no results posted and no visible delay certification.
- Posted primary outcome that differs from the later paper’s primary claim.
- Device study whose intervention does not match the public 510(k) or PMA record.
- Research code published with no version, no data statement, and a result that cannot be tied to an artifact. This is a lead for a methods check, and only a gem if a public binary can be scored.

### Prompt

```
For [sponsor or NCT number], open the ClinicalTrials.gov record.
Return registration date, primary completion date, results posted date, and today’s date.
Binary: results required and posted; results required and missing; results not required under FDAAA 801.
If missing, compute days past the primary completion date and quote whether a delay certification is shown.
Then compare the posted primary outcome with [paper URL] if a paper exists.
```

---

## 19. Hardware and manufacturing — where the product is physical

### Object

Hardware work produces a unit that can be sold, imported, installed, and recalled. The scientific object is identity and authorization: model, revision, lot or serial, certification, and field status.

Hunt classification and public authorization. Leave unit cost, yield, and freight to a different search.

### Internal structure

- Requirements, design, and design history
- Components, firmware, and the hardware-software boundary
- Prototype, verification, and certification test
- Production process control and lot traceability
- Labeling, FCC ID, and instructions
- Distribution, installation, and field change
- Complaint handling and recall execution

### Adjacent trees

Law: FCC equipment authorization before marketing or import; FDA device listing and clearance or approval; CPSC duties for consumer products; sector rules for radio, medical, automotive, aviation, and industrial equipment.  
Brokers: TCB for FCC certification; test lab; FDA third-party reviewer only where that program applies. The 510(k) third-party review program leaves the final determination with FDA.  
Catalogs: FCC ID database; FDA establishment, listing, 510(k), PMA, and recall databases; CPSC recalls.  
Classification: certification versus SDoC; device class I / II / III; recall class I / II / III. These two “class” systems are different. A prompt must say which class it means.

### Public binaries

- FCC ID present on the device or in the manual, and the matching grant.
- No FCC ID, with SDoC as the applicable path. SDoC devices are absent from the FCC ID database by design.
- FDA listing and clearance or approval for a medical device.
- Recall present in the FDA enforcement database or on CPSC recalls.
- Label claim versus grant frequency, power, or equipment class.

### Clocks

- FDA MDR: 30 calendar days, or 5 work days when the remedial-action or FDA-request condition is met.
- CPSC Section 15(b): 24 hours after reportable information, with a limited investigation window. The report is confidential. Public recall is a later and different object.
- CRA clocks, when the hardware is a product with digital elements and Article 14 is triggered.
- Firmware on that hardware inherits the software and security clocks.

### Occupied common product

PLM, MES, and supplier portals. They manage factory work. They are not the public grant. A 20 October 2026 pass already found the FDA 510(k) third-party review seat assigned to FDA’s final determination. Do not reopen that seat as if the reviewer were the missing public check. The public check is the clearance record.

### Gem seams

- Marketed radio with no FCC ID and no SDoC path that fits the device.
- FCC ID whose grant equipment class or frequency range does not match the product page.
- Medical device marketed under a name that does not appear in the 510(k) or listing database.
- Recall class on the FDA enforcement record that the firm’s public notice does not state.
- Consumer product with a public recall whose hazard matches a complaint pattern the firm’s documentation never warns about.

### Prompt

```
For [physical product], state whether it is an RF device, a medical device, a consumer product, or more than one.
If RF: return the FCC ID, the grant URL, grant date, equipment class, and frequency range,
and compare them with the product page. If no FCC ID, state whether absence is consistent with SDoC.
If medical: return FDA listing, 510(k) or PMA identifier, and any enforcement recall, with URLs.
Say which classification system each “class” belongs to.
Do not estimate factory cost, yield, or supplier price.
```

---

## 20. Quality and functional safety — where the product is safety-critical

### Object

Functional safety is the discipline that keeps a failure from becoming harm. The scientific object is the hazard, the safety function, the integrity required of that function, and the evidence that the function fails closed.

### Internal structure

- Hazard analysis and risk classification
- Safety requirements and the safety case
- Independence of the safety path from the control path
- Diagnostic coverage, proof test, and safe state
- Software and hardware integrity levels: SIL, ASIL, DAL, and the sector standard that actually applies
- Change control on anything that can affect the safety function
- Field monitoring and the decision to stop, warn, or recall

Name the standard that applies to this product. IEC 61508 is the generic electrical/electronic/programmable frame. Sector standards sit on top of it: ISO 26262 for road vehicles, IEC 62304 for medical-device software, DO-178C for airborne software, IEC 61511 for process-industry safety instrumented systems. A prompt that says “make it safe” names none of them.

### Adjacent trees

Law: the sector rule that makes the safety case mandatory; MDR and CPSC clocks when harm or a defect appears.  
Classification: severity, exposure, controllability, or the sector’s own scheme. The integrity level is a classification, and the classification selects the required evidence.  
Brokers: accredited test labs, notified bodies, designated engineering representatives, where the sector uses them.  
Finance and insurance: a safety incident that becomes a recall, a grounding, or a material disclosure.

### Public binaries

- Recall or airworthiness directive or safety notice, where the sector publishes one.
- FDA enforcement classification of a device recall.
- NHTSA recall database, for road vehicles.
- A public safety case is rare. The public binary is usually the certificate, the recall, the directive, or the contradiction between a safety claim and a recall.

### Clocks

- MDR 30-day and 5-work-day clocks.
- CPSC 24-hour report, confidential.
- Sector reporting clocks, which must be read from the rule that covers this product. Do not import an MDR clock onto an aircraft part or an automotive recall.
- CRA, when the safety-critical product is also a product with digital elements and an actively exploited vulnerability affects security. Security and safety can be triggered by the same flaw and still be different duties.

### Occupied common product

Quality-management slogans and ISO certificate logos. A certificate on a website is a claim. The binary is the certificate’s issuer, number, scope, and expiry, checked in the certification body’s public directory when that directory exists. If no public directory exists, say stranger-verify is no.

### Gem seams

- Safety claim in documentation contradicted by a public recall or directive.
- Integrity level stated in marketing with no named standard.
- Change to firmware on a safety-related device, shipped without a public advisory, followed by a recall whose reason is that firmware.
- Fail-open behavior described in a public incident: the safety function was bypassed so the system could keep running. The hunt question is whether the standard that applies requires a safe state, and whether the public record shows the safe state was entered.

### Prompt

```
For [safety-critical product], name the sector and the standard that applies.
Return the public certificate or clearance, the issuer, the scope, and the URL where a stranger can check it.
Then list public recalls, directives, or safety notices for this model in [window].
Binary: public safety record matches the marketed claim, or it does not.
Name the harm-report clock that applies to this sector.
Do not substitute a generic ISO 9001 certificate for a functional-safety standard.
```

---

## 21. Cross-function seams

Gems concentrate where two functions share one object and neither dashboard owns the classification.

| Seam | Shared object | Binary to ask |
|---|---|---|
| Engineering × finance | Required electronic record | Can a modified or deleted broker-dealer record be recreated from a time-stamped audit trail, or is the store WORM? 17 CFR 240.17a-4(f). |
| Release × security × legal | Incident | What was the discovery time, the classification time, and the public notice time? |
| Release × DORA naming | The word “DORA” | Is the prompt about EU incident reporting or about deployment metrics? |
| QA × ML × employment law | Automated employment decision | Is a bias-audit summary posted, and is the audit date within one year? |
| ML × banking supervision | Model inventory | Is this model inside SR 26-2, or generative/agentic and outside it? Is the firm over $30 billion in assets? |
| Platform × payments | Payment-page script | Is each script authorized, integrity-checked, and inventoried, and is tamper detection running at least weekly or at the frequency in the entity’s targeted risk analysis? |
| Security × federal catalog | CVE on an asset | What due date is printed on the KEV entry, and which of the four BOD 26-04 variables are known? |
| Security × CRA | Vulnerability in a shipped product | Is there reliable evidence of exploitation in this product, or only a KEV listing? |
| IT × NYDFS | Access path | After 1 November 2025, does the covered entity’s public incident description show an access path the MFA rule covers? |
| Docs × hardware | Label and grant | Does the FCC ID on the device match the grant, and does the grant match the marketed radio? |
| Research × FDA | Trial result | Is the result posted within one year of the primary completion date? |
| Safety × release | Firmware change | Did a safety-related change ship, and did a later public recall name that change? |
| Writing × security | Advisory and changelog | Does the public fix note name the same version the advisory names? |
| CTO × ownership | Control of the technical asset | After the deal or the launch, which legal entity controls the repository, the key, and the registry? |
| Data × public filing | Metric definition | Did the definition change between two public filings? |

When a hunt stalls inside one function, move one row down this table and rewrite the prompt around the shared object.

---

## 22. Occupied common products — recognize them and keep walking

These are real products. They are the usual answer to a vague prompt. They become interesting only when the prompt asks for the binary they do not emit.

| Common product | What it shows | Binary it usually skips |
|---|---|---|
| Source host and code review | A change was proposed and merged | The published artifact matches that change |
| CI/CD | A pipeline ran | The release was classified, signed, and reported if it failed in the field |
| Observability and status pages | Something broke | The legal incident class and the notice clock |
| Vulnerability scanner | A version matched a signature | KEV status, exploit evidence in this product, CRA awareness |
| SOC 2 report | An auditor’s opinion, usually under NDA | A stranger-verifiable grant, advisory, or filing |
| Model card | A voluntary description | A required posted audit, a version identity, a use classification |
| Data catalog | Tables exist | The metric definition used in a public filing |
| ITSM | Tickets moved | The access grant and the MFA class |
| QMS software | Records were filed internally | The public clearance, recall, or certificate |
| FCC or FDA “we are compliant” sentence | A claim | The database row |

A hit that ends at the left or middle column is the common product. Rewrite the prompt toward the right column.

---

## 23. Worked prompt set

Paste one block. Fill the brackets. Keep the return contract from section 3.

### A. Shipped software and a known flaw

```
Firm: [ ]
Product: [package, image, or device firmware]
Jurisdiction: [EU CRA manufacturer? US public company? federal supplier?]
Function: software engineering and security
Object: [CVE] in [version]
Public place: NVD or CVE record, vendor advisory, CISA KEV, package registry
Binary: affected version still distributed, yes/no; KEV, yes/no; public evidence of exploitation in this product, yes/no
Clock: KEV due date if listed; CRA 24/72/14 only if awareness of exploitation in this product is publicly evidenced
Adjacent tree: classification clocks
Common product: scanner finding
Occupancy: vendor PSIRT, CISA KEV, and any federal customer duty
Return named hits only.
```

### B. Public-company outage

```
Firm: [ ]
Function: release engineering / SRE
Object: customer-visible incidents in [window]
Public place: status page, provider status page, SEC EDGAR Item 1.05
Binary: Item 1.05 filed or not filed; filing date versus incident dates stated
Clock: four business days from materiality determination; determination without unreasonable delay after discovery
Adjacent tree: finance and law
Common product: uptime percentage
Return a table. Do not infer materiality yourself; quote what the firm filed.
```

### C. Hiring model in New York City

```
Firm: [employer]
Function: machine learning and QA
Object: automated employment decision tool
Public place: careers site bias-audit summary and job posting
Binary: summary posted; audit date within one year; required rate fields present
Clock: audit age; 10 business days’ notice
Adjacent tree: money chain — employer responsible, auditor independent, vendor not the responsible party
Common product: responsible-AI statement
Return the posted numbers. Do not invent a passing score.
```

### D. Bank model classification

```
Firm: [bank]
Function: ML and model risk
Object: [named model or AI system]
Public place: SR 26-2 PDF; the bank’s public filings and model descriptions
Binary: total assets over $30 billion, yes/no; model is generative or agentic, yes/no
Clock: none in the guidance letter; say so
Adjacent tree: finance
Common product: “SR 11-7 compliance”
Kill if the answer cites SR 11-7 as current, or places generative AI inside SR 26-2.
```

### E. Radio device

```
Product: [ ]
Function: hardware
Object: FCC authorization
Public place: FCC ID search
Binary: grant found and matches the marketed radio; grant found and does not match; no FCC ID and SDoC applies; no FCC ID and certification appears required
Clock: authorization before marketing or import
Adjacent tree: broker — the TCB that granted certification
Common product: a compliance logo on the box
Do not discuss factory cost.
```

### F. Clinical or device research

```
Sponsor: [ ]
Object: [NCT]
Function: research
Public place: ClinicalTrials.gov
Binary: results posted by one year after primary completion, or missing, or not required
Clock: 42 CFR 11.44
Adjacent tree: law and the FDA submission record
Common product: a paper abstract
Return dates and URLs.
```

### G. Payment page

```
Merchant: [ ]
Function: release, platform, and security
Object: scripts on [payment URL]
Public place: the payment page as a browser receives it; PCI DSS 6.4.3 and 11.6.1 text
Binary: each script identifiable as first-party or third-party; unexpected script present or absent
Clock: tamper detection at least weekly is the requirement; a stranger usually cannot see the merchant’s scan log
Adjacent tree: money chain — merchant, processor, script vendor
Common product: PCI badge
State which part a stranger can check and which part stays inside the assessment.
```

### H. Medical device harm signal

```
Manufacturer: [ ]
Device: [ ]
Function: QA, hardware, functional safety
Public place: openFDA 510(k), classification, enforcement, MAUDE
Binary: cleared or approved identifier present; recall present; recall class
Clock: MDR 30 calendar days or 5 work days, from awareness
Adjacent tree: classification — say whether “class” means device class or recall class
Common product: quality-manual description
Do not treat MAUDE as a complete count of harm. It is a public report set with limits.
```

---

## 24. Prompt failures that keep producing vague work

- Asking for the function instead of the object. “Review security” returns a program. “Score this CVE” returns a binary.
- Asking for quality instead of a property. “Is the code good” has no test. “Does version 4.2.1 still appear in the registry after the advisory named 4.2.2 as fixed” has a test.
- Citing a superseded instrument. BOD 22-01, SR 11-7, M-22-18, and the old QSR clause send the search at a dead clock.
- Citing a future duty as current. Article 12 logging, Colorado’s January 2027 law, CRA’s December 2027 product obligations, and CIRCIA are watches until their own application or effective dates.
- Colliding two names. DORA the regulation and DORA the metrics. Device class and recall class. Product security and corporate security. Model inside SR 26-2 and generative AI outside it.
- Asking for a nonpublic file and calling the silence a finding. The inventory, the validation packet, the SOC 2 report, the DFS notice, and the Section 15 filing are usually closed. Hunt the public edge.
- Accepting a tool list as an answer. Send the answer contract back.
- Skipping occupancy. A real clock with a named agency and a crowded vendor lane is a map entry, not an open seat.
- Searching factory cost when the product is physical. The public gem is the grant, the listing, the lot notice, or the recall.
- Letting the model “infer materiality,” “score maturity,” or “estimate TAM.” Those moves erase the binary.

---

## 25. Source list

Primary pages used for the status board. Open them again on the day of a hunt.

- CRA reporting: https://digital-strategy.ec.europa.eu/en/policies/cra-reporting
- CRA application notice, 11 September 2026: https://commission.europa.eu/news-and-media/news/safer-and-more-secure-digital-products-2026-09-11_en
- Form 8-K: https://www.sec.gov/about/forms/form8-K.pdf
- SEC cyber disclosure small-entity guide: https://www.sec.gov/resources-small-businesses/small-business-compliance-guides/cybersecurity-risk-management-strategy-governance-incident-disclosure
- DORA incident RTS, Delegated Regulation (EU) 2025/301: https://eur-lex.europa.eu/eli/reg_del/2025/301/oj
- GDPR: https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32016R0679
- NYDFS Part 500: https://www.dfs.ny.gov/system/files/documents/2026/10/NYCRR-part-500-Cybersecurity-Regulation.pdf
- HIPAA breach reporting: https://www.hhs.gov/hipaa/for-professionals/breach-notification/breach-reporting/index.html
- HHS breach portal: https://ocrportal.hhs.gov/ocr/breach/breach_report_hip.jsf
- BOD 26-04: https://www.cisa.gov/news-events/directives/bod-26-04-prioritizing-security-updates-based-risk
- BOD 26-04 implementation guidance: https://www.cisa.gov/news-events/directives/bod-26-04-implementation-guidance-prioritizing-security-updates-based-risk
- BOD 22-01 revoked: https://www.cisa.gov/news-events/directives/bod-22-01-reducing-significant-risk-known-exploited-vulnerabilities-revoked
- KEV catalog: https://www.cisa.gov/known-exploited-vulnerabilities-catalog
- SR 26-2: https://www.federalreserve.gov/supervisionreg/srletters/SR2602.pdf
- OCC Bulletin 2026-13: https://www.occ.gov/news-issuances/bulletins/2026/bulletin-2026-13.html
- FDA QMSR FAQ: https://www.fda.gov/medical-devices/quality-management-system-regulation-qmsr/quality-management-system-regulation-frequently-asked-questions
- FDA computer software assurance guidance, 3 February 2026: https://www.fda.gov/media/188844/download
- 21 CFR Part 803: https://www.ecfr.gov/current/title-21/chapter-I/subchapter-H/part-803
- openFDA 510(k): https://open.fda.gov/apis/device/510k/
- openFDA device enforcement: https://open.fda.gov/apis/device/enforcement/
- 17 CFR 240.17a-4: https://www.ecfr.gov/current/title-17/section-240.17a-4
- CPSC duty to report: https://www.cpsc.gov/Business--Manufacturing/Recall-Guidance/Duty-To-Report-Questions
- 16 CFR 1115.14: https://www.ecfr.gov/current/title-16/chapter-II/subchapter-B/part-1115/subpart-A/section-1115.14
- FCC ID search: https://www.fcc.gov/oet/ea/fccid
- ClinicalTrials.gov FDAAA 801: https://www.clinicaltrials.gov/policy/fdaaa-801-final-rule
- 42 CFR 11.44: https://www.ecfr.gov/current/title-42/section-11.44
- EU AI Act consolidated text, 27 July 2026: https://eur-lex.europa.eu/eli/reg/2024/1689/2026-07-27/eng
- EU AI Act timeline: https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai
- CIRCIA: https://www.cisa.gov/topics/cyber-threats-and-advisories/information-sharing/cyber-incident-reporting-critical-infrastructure-act-2022-circia
- CIRCIA OIRA review, RIN 1670-AA04: https://www.reginfo.gov/public/do/eoDetails?rrid=1550967
- CISA secure software attestation form, including the M-26-05 note: https://www.cisa.gov/resources-tools/resources/secure-software-development-attestation-form
- Rekor: https://rekor.sigstore.dev/
- NERC CIP standards: https://www.nerc.com/standards/reliability-standards
- EUDAMED overview: https://health.ec.europa.eu/medical-devices-eudamed/overview_en
- EUDAMED public site: https://webgate.ec.europa.eu/eudamed/landing-page
- AccessGUDID: https://accessgudid.nlm.nih.gov/
- 49 CFR 573.6: https://www.ecfr.gov/current/title-49/subtitle-B/chapter-V/part-573/section-573.6
- 49 CFR 573.15: https://www.ecfr.gov/current/title-49/subtitle-B/chapter-V/part-573/section-573.15
- NHTSA recalls: https://www.nhtsa.gov/recalls
- FAA Dynamic Regulatory System: https://drs.faa.gov/
- NIST CMVP validated modules: https://csrc.nist.gov/projects/cryptographic-module-validation-program/validated-modules
- CMVP FAQ: https://csrc.nist.gov/Projects/cryptographic-module-validation-program/faqs
- FedRAMP Marketplace: https://www.fedramp.gov/marketplace/products/
- NIAP Product Compliant List: https://www.niap-ccevs.org/products
- Common Criteria Portal: https://www.commoncriteriaportal.org/products/
- Form SD: https://www.sec.gov/forms/formsd.pdf
- DFARS 252.204-7012: https://www.acquisition.gov/dfars/252.204-7012-safeguarding-covered-defense-information-and-cyber-incident-reporting.
- DC3 contractor incident reporting: https://www.dc3.mil/Missions/DIB-Cybersecurity/DIB-Support-and-Resources/
- CMMC page, Phase II suspension 13 July 2026: https://dodcio.defense.gov/CMMC/
- 16 CFR 318.4: https://www.ecfr.gov/current/title-16/section-318.4
- FTC health breach notices: https://search.ftc.gov/system/files/ftc_gov/pdf/Health%20Breach%20Notices%20Received%20by%20the%20FTC.pdf
- ENISA CRA SRP FAQ: https://www.enisa.europa.eu/topics/product-security/vulnerability-services/eu-incident-response-and-cyber-crisis-management/single-reporting-platform-srp/frequently-asked-questions
- Regulation (EU) 2026/1744: https://eur-lex.europa.eu/eli/reg/2026/1744/oj/eng

PCI DSS requirements 6.4.3 and 11.6.1 are in PCI DSS v4.0.1. The Council’s March 2025 guidance describes authorization, integrity, inventory, and tamper detection. Read the current PCI SSC document before quoting a requirement number in a filing or a customer claim.

NYC Local Law 144: Administrative Code § 20-870 definitions and § 20-871 requirements. The code text read on 25 December 2026 requires a bias audit conducted no more than one year prior to use, public posting of the audit summary and the distribution date before use, and notice no less than ten business days before use: https://codelibrary.amlegal.com/codes/newyorkcity/latest/NYCadmin/0-0-0-135843. DCWP FAQ: https://www.nyc.gov/site/dca/businesses/faq-automated-employment-decision-tools.page. The New York State Comptroller audit of DCWP enforcement was issued 2 December 2025: https://www.osc.ny.gov/state-agencies/audits/2025/12/02/enforcement-local-law-144-automated-employment-decision-tools.

---

## 26. Recheck rule

Before a find is written up, re-open every instrument the find cites and write the date checked. This board was true on 25 December 2026 for the pages listed above. CIRCIA was still in OIRA review. Colorado’s rewritten law was not yet effective. EU AI Act high-risk logging was not yet applicable. BOD 22-01 was already revoked. SR 11-7 was already replaced. A prompt that freezes those facts will go stale, and a stale prompt is a vague prompt with a date on it.

---

# Max discovery layer

Sections 27–36 are the max edition. Use them after the operating instrument, when the first prompt returned a department, a tool list, or a near-gem. The aim is the same: a public binary the common product ignores, written as a prompt that cannot stay vague.

---

## 27. Discovery protocol

Run this in order. Stop when a step fails, and fix that step before writing a longer prompt.

1. **Name the irreversible act.** Ship, grant access, change production, publish a model decision, disclose, recall, patch, delete a required record, place a device on the market.
2. **Name the classification that must happen before or after that act.** Material, major, actively exploited, safety-related, high-risk, certified, listed, recalled, validated, archived.
3. **Name the public catalog.** If no catalog exists, the public edge is a filing, a label, a grant, a recall, or a posted summary. Write which one.
4. **Name the clock and its start event.** Awareness, discovery, determination, classification, primary completion, catalog addition. Two clocks on one incident are normal. Say which one the prompt is scoring.
5. **Name the common product** that tracks the act and skips the classification.
6. **Walk one adjacent tree.** Law, money, broker, firm, ownership, finance, or classification clock.
7. **Check occupancy.** Who attests, what act depends on it, who already gets paid to check.
8. **Write the prompt with the eight fields in section 3.** Require the answer contract. Refuse tool lists, maturity scores, and inferred materiality.
9. **Score the hit.** Keep, near-gem, or kill. A near-gem is logged with the reason: not yet in force, seat occupied, catalog not public, or stranger cannot verify.
10. **Recheck the cited page the same day.** Write the date.

A discovery session that skips steps 1–4 produces a survey. A survey is not a gem.

### What “max” changes in the prompt

The operating prompt asks for one object. The max prompt also asks for:

- the exact catalog URL the stranger opened
- the identifier the catalog uses: FCC ID, CVE, KEV due date, NCT number, DI, VIN, AD number, CMVP certificate, FedRAMP ID, NIAP certificate, Form SD accession
- the classification system, so two meanings of “class” cannot collapse
- the start event of the clock, quoted from the rule
- the public edge when the filing itself is confidential
- the occupancy line

---

## 28. Specialty maps

These maps are the breadth layer. Pick one specialty, then one object inside it. A prompt that says “software engineering” is still wide. A prompt that says “published container digest versus Rekor entry” is narrow enough to score.

### 28.1 CTO and engineering leadership

| Specialty | Object | Public edge |
|---|---|---|
| Portfolio of technical bets | Named system the firm says it operates | Annual report, product page, status page |
| Architecture authority | Who may approve an exception | Rarely public. Hunt the later incident or recall that the exception allowed. |
| Technical diligence | Asset list in a deal | Patents, repositories, FCC grants, FDA listings, package registries |
| Officer accountability | Named executive and the disclosure | Proxy, 10-K, Item 1.05 |
| Build / buy / partner | Which legal entity controls the artifact | Registry publisher, grant holder, certificate holder |
| External representation | Claim made to customers or regulators | The claim, checked against a catalog row |

Hard problem: authority without a record. The gem is a public commitment the firm can no longer reconcile with a catalog.

### 28.2 Software engineering

| Specialty | Object | Public edge |
|---|---|---|
| Source identity | Commit, tag, protected branch | Public repository, when one exists |
| Dependency graph | Direct and transitive components | Lockfile in a public repo; SBOM when published |
| Build | Builder identity, inputs, outputs | SLSA provenance, Sigstore, Rekor |
| Artifact | Version, digest, publish time | Package registry, container registry |
| API compatibility | Versioned contract | Public API docs and changelog |
| License | Distributed license text | License file in the artifact |
| Release note | What the firm says changed | Changelog versus advisory |
| End of support | Last supported version | Vendor support page |

Hard problems worth naming in a prompt: reproducibility, dependency confusion, typosquatting, unsigned artifacts, and a changelog that omits a security fix. Each one has a binary if the artifact is public.

Identifiers to require: package name, version, digest, CVE, advisory URL, source tag.

### 28.3 Quality assurance and test

| Specialty | Object | Public edge |
|---|---|---|
| Property under test | Named requirement | Spec, standard, or posted audit criterion |
| Build identity | Which build was tested | Version on the release note |
| Gate | Which failure blocks shipment | Public incident that shipped anyway |
| Independence | Who tested, and whether they were independent | NYC bias-audit independence rules; lab accreditation directories where they exist |
| Regulated verification | Computer software assurance, IQ/OQ/PQ | Clearance summary, inspection observation FDA later publishes |
| Accessibility | Conformance claim | The product a stranger can open, against the claimed WCAG level |
| Flake and coverage | Internal metrics | Not public. Do not hunt them. |

Hard problem: a test that passed on a different build from the build that shipped. The public edge is the version.

### 28.4 Release, DevOps, and SRE

| Specialty | Object | Public edge |
|---|---|---|
| Production write | Version, environment, time | Changelog, registry, status page |
| Progressive delivery | Canary, flag, rollback | Public incident timeline |
| SLI / SLO | Stated service level | Status history against the stated level |
| Incident command | Start, severity, resolution | Status page |
| Change classification | Emergency versus standard | Rarely public. The incident record is the edge. |
| Dependency failure | Provider outage | Provider status page |
| Customer notice | What users were told | Status page, email archive if published, 8-K |

Hard problem: the customer-visible start and the legal classification start are different timestamps. Score both.

Name collision to forbid in the prompt: DORA the EU regulation, and DORA the deployment metrics.

### 28.5 Platform and internal developer tools

| Specialty | Object | Public edge |
|---|---|---|
| Paved path | Required check before production | Public workflow, if published |
| Runner isolation | Who can change the build | Provenance builder identity |
| Artifact promotion | Which registry stage is production | Public tag |
| Secrets and workload identity | Which identity signed | Certificate or key identity in the attestation |
| Golden image | Base image version | Public image digest and its CVEs |
| Service catalog | Which service owns the artifact | Rarely public |
| Bypass | Deploy path that skips the platform | Public incident attributed to an unmanaged change |

Hard problem: the platform is internal. Hunt the artifact the platform emitted.

### 28.6 Data, analytics, and BI

| Specialty | Object | Public edge |
|---|---|---|
| Metric definition | Numerator, denominator, window | Two public filings |
| Lineage | Source system | Public methodology note |
| Freshness | As-of date | Filing date versus data date |
| Access class | Personal, PHI, cardholder, confidential | The rule that classifies it |
| Experiment | Claimed causal result | Pre-registration, if the firm published one |
| Regulatory dataset | Number in a required report | The report, when it is public |
| Retention | How long a required record must remain recreatable | The retention rule, not the warehouse |

Hard problem: the same metric name with two definitions. Quote both.

### 28.7 Machine learning and AI

| Specialty | Object | Public edge |
|---|---|---|
| Use classification | Employment, credit, education, biometric, infrastructure | The statute’s use list |
| Model version | Registry identity | Public model card, if versioned |
| Evaluation | Dataset, metric, date | Published eval, if a stranger can rerun it |
| Training data | Categories, not the raw set | NYC audit data-source field; later EU disclosures |
| Human review | Who verified the result | Later Article 12 field for Annex III point 1(a); not yet a current high-risk duty |
| Vendor model | Deployer versus provider | Contract claim versus the public audit duty, which sits on the employer in NYC |
| Generative system | Output that a person relies on | Public claim versus a later correction |
| Agentic system | Irreversible tool call | Public allow/deny record, if one exists |
| Bank model | Statistical model versus generative/agentic | SR 26-2 scope line |

Hard problem: collapsing four regimes. NYC Local Law 144 is live. SR 26-2 excludes generative and agentic AI. EU high-risk logging applies from 2 December 2027 or 2 August 2028. The EU high-risk database is not a catalog a stranger can search today; treat registration as a watch until the Commission database is operational and the application date has arrived.

### 28.8 Security

| Specialty | Object | Public edge |
|---|---|---|
| Vulnerability identity | CVE | NVD, vendor advisory |
| Exploitation | Evidence in this product | Advisory, incident notice, not KEV alone |
| Catalog priority | KEV entry and due date | CISA KEV |
| Enrichment | Automatable, technical impact | CISA Vulnrichment |
| Fix | Fixed version | Advisory and registry |
| Disclosure | Who was told, and when | security.txt, advisory, 8-K |
| Incident | Discovery, classification, notice | Status page, 8-K, HHS portal, FTC health-breach list |
| Cryptography | Validated module | CMVP certificate, active / historical / revoked |
| Evaluated product | Common Criteria certificate | NIAP PCL, Common Criteria Portal |
| Cloud authorization | FedRAMP designation | FedRAMP Marketplace |
| Defense contractor incident | Covered defense information | DIBNet report is not public. The public edge is a later customer, regulator, or 8-K notice. |
| Product with digital elements | CRA Article 14 event | Duty is public. The notification goes to the CSIRT and ENISA. |

Hard problems: KEV is not CRA awareness. BOD 22-01 is revoked. A FIPS 140-2 certificate left the active list on 22 September 2026. “Compliant” is not “validated”; CMVP says to ask for the certificate number.

### 28.9 IT, identity, endpoints, service desk

| Specialty | Object | Public edge |
|---|---|---|
| Identity | Account and authenticator | Breach notice naming the path |
| Privilege | Admin path | Same |
| Device | Endpoint inventory field | NYDFS rule is public; the inventory is not |
| SaaS admin | Third-party access | Breach notice naming the vendor |
| Ticket | Request that became a production change | Status page or advisory |
| Certificate expiry | Service identity | Public outage |
| Leaver | Access removed | Rarely public until an incident |

Hard problem: “we use MFA” is a claim. The public binary is usually an incident record.

### 28.10 Technical writing

| Specialty | Object | Public edge |
|---|---|---|
| User claim | Limit, warning, supported configuration | Grant, recall, advisory |
| API reference | Versioned behavior | Live endpoint or changelog |
| Operator runbook | Instruction for a safety or security stop | Public incident showing the stop was or was not used |
| Label | Marketed configuration | FCC grant, UDI, instructions for use |
| Translation | Controlling language | The market’s required language |
| End-of-support notice | Date support ends | Download still offered after that date |

Hard problem: the document and the artifact drifted. Quote both.

### 28.11 Research laboratory

| Specialty | Object | Public edge |
|---|---|---|
| Registration | Trial identifier | ClinicalTrials.gov |
| Primary completion | Date results clock starts | Same record |
| Results | Posted outcome tables | Same record |
| Protocol | Planned outcome | Posted protocol, where required |
| Publication | Paper’s primary claim | Compare with the posted outcome |
| Funding | Grant | NIH RePORTER, when NIH-funded |
| Device study | Intervention identity | FDA clearance or listing |

Hard problem: a missing result is a binary only after the rule’s deadline and any allowed delay. Read 42 CFR 11.44 before calling it late.

### 28.12 Hardware and manufacturing

| Specialty | Object | Public edge |
|---|---|---|
| Radio authorization | FCC ID | FCC grant database |
| SDoC device | No FCC ID by design | Absence is not automatically a violation |
| Device identity | UDI / DI | AccessGUDID |
| EU device record | Actor, UDI, certificate | EUDAMED public site, where the module is public |
| Vehicle safety | Recall campaign | NHTSA |
| Aircraft | Airworthiness directive | FAA DRS |
| Consumer product | Recall | CPSC recalls; Section 15 filing stays confidential |
| Conflict minerals | Form SD | EDGAR and the company website |
| Lot | Field population | Recall population description |
| Firmware on hardware | Version | Advisory, AD, or recall remedy |

Hard problem: two class systems. FDA device class and FDA recall class are different. Say which one.

Factory cost, yield, and freight stay outside this hunt.

### 28.13 Quality and functional safety

| Specialty | Object | Public edge |
|---|---|---|
| Hazard | Named harm | Recall, AD, safety notice |
| Safety function | What must happen on failure | Public description versus incident |
| Integrity level | SIL, ASIL, DAL, or the sector’s scheme | Claim versus certificate |
| Safe state | Fail closed or fail open | Public incident narrative |
| Proof test | Interval | Rarely public. The directive or recall is the edge. |
| Change | Safety-related firmware | Advisory or recall reason |
| Sector standard | IEC 61508, ISO 26262, IEC 62304, DO-178C, IEC 61511 | Name the one that applies |

Hard problem: an ISO 9001 logo is not a functional-safety certificate.

---

## 29. Public catalog atlas

Open the catalog. Record the identifier. A hit without an identifier is still vague.

| Catalog | What a stranger can check | Identifier | URL |
|---|---|---|---|
| SEC EDGAR | 8-K Item 1.05, Form SD, annual reports | CIK, accession number | https://www.sec.gov/edgar/search/ |
| CISA KEV | Exploited-vulnerability entries and due dates | CVE, date added, due date | https://www.cisa.gov/known-exploited-vulnerabilities-catalog |
| NVD | CVE records | CVE ID | https://nvd.nist.gov/ |
| HHS breach portal | HIPAA breaches of 500 or more, last 24 months under investigation | Entity name, date | https://ocrportal.hhs.gov/ocr/breach/breach_report_hip.jsf |
| FTC health breach notices | Breaches of 500 or more under the Health Breach Notification Rule | Entity, discovery date | FTC notice PDF linked in section 25 |
| FCC equipment authorization | Certification grants | FCC ID | https://www.fcc.gov/oet/ea/fccid |
| openFDA 510(k) | Device clearances | K number | https://open.fda.gov/apis/device/510k/ |
| openFDA device enforcement | Recalls and hazard class | Recall number | https://api.fda.gov/device/enforcement.json |
| AccessGUDID | Device identifier records | DI | https://accessgudid.nlm.nih.gov/ |
| EUDAMED | EU device actors, UDIs, certificates, where publicly shown | SRN, UDI | https://webgate.ec.europa.eu/eudamed/landing-page |
| MAUDE | Device adverse-event reports, with lag and redaction | Report number | FDA MAUDE search |
| ClinicalTrials.gov | Registration and results | NCT number | https://clinicaltrials.gov/ |
| NHTSA recalls | Vehicle, tire, car-seat, equipment recalls | Campaign number, VIN | https://www.nhtsa.gov/recalls |
| FAA DRS | Airworthiness directives | AD number | https://drs.faa.gov/ |
| NIST CMVP | Validated cryptographic modules | Certificate number | https://csrc.nist.gov/projects/cryptographic-module-validation-program/validated-modules |
| FedRAMP Marketplace | Cloud offerings and certification status | FedRAMP ID | https://www.fedramp.gov/marketplace/products/ |
| NIAP PCL | US Common Criteria compliant products | Certificate / PCL entry | https://www.niap-ccevs.org/products |
| Common Criteria Portal | International certified products | Certificate | https://www.commoncriteriaportal.org/products/ |
| CPSC recalls | Consumer product recalls | Recall number | https://www.cpsc.gov/Recalls |
| NYC employer site | Local Law 144 audit summary | Employer URL, audit date | The employer’s own website |
| Rekor | Signature and attestation log entries | Log index, UUID | https://rekor.sigstore.dev/ |
| Package registries | Published versions and digests | Name and version | npm, PyPI, Maven, and the relevant registry |
| NIH RePORTER | NIH-funded projects | Project number | https://reporter.nih.gov/ |

Catalogs that are not stranger catalogs, even though the duty is real: DIBNet incident reports, NYDFS incident notices, GDPR authority notices, CRA Single Reporting Platform notifications, CPSC Section 15 reports, SOC 2 reports under NDA, the firm’s asset inventory, the firm’s model inventory.

EUDAMED note, checked against the Commission overview: actor registration, UDI/device registration, notified bodies and certificates, and market surveillance became mandatory on 28 May 2026. Legacy devices placed on the market before that date had a registration transition ending 28 November 2026. Certificates issued before the mandatory date have a transition ending 28 May 2027. Clinical investigations and vigilance modules were not yet the mandatory public catalogs. Market surveillance is a competent-authority module. Use the public EUDAMED site, and say which module the prompt is asking about.

FedRAMP note, from the Marketplace page in December 2026: “Authorization” is being replaced by “Certification,” and impact levels by Classes A–D, with old impact-level names shown in parentheses through 31 December 2026. A prompt in 2027 should use the class name and re-check the Marketplace.

CMVP note: FIPS 140-2 modules remained on the active list through 21 September 2026. From 22 September 2026, only FIPS 140-3 validations remain active. A 140-2 certificate may still be historical. Historical is not the same status as revoked.

---

## 30. Sector overlays

The function stays the same. The catalog and the clock change with the sector. Name the sector in the prompt.

| Sector | Functions that light up | Catalog | Clock or binary to name |
|---|---|---|---|
| Public company, any sector | Security, SRE, CTO | EDGAR Item 1.05 | Four business days from materiality determination |
| EU product with digital elements | Security, software, hardware, release | CRA duty; SRP is not a public hit list | 24 / 72 hours from awareness; products already on the market are in scope; awareness before 11 September 2026 is not retrospectively reportable |
| EU financial entity | SRE, security, IT | DORA clocks | 4 hours from classification as major, outer bound 24 hours from awareness |
| NYDFS covered entity | IT, security, identity | Part 500 text | 72 hours from determination; MFA and inventory rules in force |
| HIPAA covered entity | Security, IT, data | HHS portal | 60 days from discovery for breaches of 500 or more |
| Health app outside HIPAA | Security, software, data | FTC health-breach notices | 60 calendar days from discovery; FTC notice for 500 or more is contemporaneous with individual notice |
| Broker-dealer | Software, data, platform | 17a-4(f) rule text | Audit trail or WORM; production to regulators |
| Bank over $30 billion | ML, data, model risk | SR 26-2 | Guidance, no filing clock; generative and agentic AI outside scope |
| NYC employer | ML, QA, writing | Employer website | Audit no more than one year old; notice ten business days |
| Medical device, US | QA, hardware, safety, research | 510(k), GUDID, enforcement, MAUDE, ClinicalTrials.gov | MDR 30 calendar days or 5 work days; QMSR since 2 February 2026 |
| Medical device, EU | Hardware, QA, safety | EUDAMED public site | Registration duties from 28 May 2026, with the transitions in section 29 |
| Road vehicle | Hardware, safety, software | NHTSA recalls | Defect report not more than 5 working days after the safety determination; VIN lookup for large manufacturers, updated at least every 7 days |
| Aircraft | Hardware, safety, software | FAA DRS | Each AD carries its own compliance time. Read that AD. |
| Consumer product | Hardware, QA, safety | CPSC recalls | Section 15 report within 24 hours, confidential |
| Payment page | Release, platform, security | The page itself; PCI text | Script authorization, integrity, inventory; tamper detection weekly or at the TRA frequency |
| Federal civilian supplier | Security, platform, release | KEV; contract may pull BOD 26-04 | Due date on the KEV entry |
| Defense contractor | Security, IT | DFARS 7012 text | 72 hours from discovery to DIBNet; report is not public. CMMC Phase II third-party assessments suspended 13 July 2026; Phase I self-assessment remains. |
| Federal cloud buyer | Platform, security, IT | FedRAMP Marketplace | Certified or not; class or legacy impact level |
| Crypto module claim | Security, hardware | CMVP | Certificate active, historical, or revoked |
| Evaluated IT product | Security | NIAP or CC portal | Certificate current or archived |
| Grid operator | Release, security | NERC CIP text | 35-day patch evaluation; 30-day baseline update |
| Clinical research | Research, writing, QA | ClinicalTrials.gov | Results generally one year after primary completion |

---

## 31. Classification systems

A prompt that says “class” without the system will mix objects. Name the system.

| System | Classes | What the class decides |
|---|---|---|
| FDA device class | I, II, III | Premarket path and controls |
| FDA recall class | I, II, III | Health-hazard level of a recall. Class I is the most serious. |
| EU MDR device class | I, IIa, IIb, III | Conformity path. Do not reuse US class numbers. |
| NHTSA | Safety defect or noncompliance | Whether a Part 573 report is due |
| FAA | AD applicability to make and model | Whether the directive binds that aircraft |
| CISA KEV | In catalog or not | Federal remediation attention. Not, by itself, CRA awareness. |
| BOD 26-04 | Four variables: exposure, KEV, automatable, technical impact | Federal remediation timeline |
| CRA | Actively exploited vulnerability, or severe incident | Whether Article 14 reporting applies |
| SEC | Material cyber incident, or not | Whether Item 1.05 applies |
| DORA | Major ICT incident, or not | Whether the 4-hour clock applies |
| NIS2 | Significant incident, or not | Whether Article 23 reporting applies |
| NYDFS | Cybersecurity incident, as defined in Part 500 | Whether the 72-hour notice applies |
| HIPAA | Breach of unsecured PHI, and whether 500 or more | Portal posting and the 60-day clock |
| NYC | Automated employment decision tool, or not | Whether the audit and notice duties apply |
| EU AI Act | Prohibited, GPAI, high-risk Annex III, high-risk Annex I, other | Which duties apply, and on which date |
| SR 26-2 | In-scope model, or generative/agentic outside scope | Which supervisory text the prompt may cite |
| FCC | Certification or SDoC | Whether an FCC ID must exist |
| CMVP | Active, historical, revoked | Whether the certificate may still be cited as active |
| NIAP | Certified, in evaluation, archived | Whether the PCL entry is current |
| FedRAMP | Certification status and class | Whether the Marketplace row supports the claim |
| PCI | In scope of payment-page requirements, or not | Whether 6.4.3 and 11.6.1 apply |
| NERC | High, medium, or low impact BES Cyber System | Which CIP requirements apply |
| Functional safety | SIL, ASIL, DAL, or sector equivalent | Which evidence the integrity level requires |

When two systems both use I / II / III, write the system name beside every class.

---

## 32. Discovery playbooks

Each playbook is a hunt pattern. Fill the brackets. Stop at the first kill.

### Playbook A — Catalog absence

Look up the identifier the product must have.  
Binary: row present, or row absent.  
Absence is a lead only if the rule requires the row. An SDoC radio has no FCC ID by design. A legacy EU device may still have been inside a transition; check the transition date before calling absence a miss.  
Prompt close: “Return the catalog URL, the identifier searched, and present or absent.”

### Playbook B — Classification mismatch

Take a public claim and the catalog’s class.  
Examples: marketing says Class II device, database says another class; recall notice omits the FDA recall class; security page says FIPS validated and CMVP shows historical or revoked.  
Binary: claim matches the catalog, or it does not.

### Playbook C — Clock gap

Collect three timestamps: event visible to customers, classification or determination, public or regulator notice.  
Binary: the notice interval fits the rule, or the public record does not show the start event.  
Do not infer materiality. Quote the filing.

### Playbook D — Version mismatch

Compare registry version, changelog, advisory fixed version, and deployed public endpoint if one is visible.  
Binary: the fixed version is the version now published, or the affected version is still published.

### Playbook E — Claim versus grant

Quote the product page. Open the grant, certificate, or listing.  
Binary: frequency, model, version, or scope matches, or it does not.

### Playbook F — Name collision

Force the prompt to define the collided term before answering.  
DORA, class, validated, certified, authorized, high-risk, model, incident.  
If the answer uses the word without the system name, send it back.

### Playbook G — Dead instrument

Search the firm’s public security or AI page for BOD 22-01, SR 11-7, M-22-18 Common Form as a current government-wide mandate, QSR 820.70, or FedRAMP “authorization / Moderate” after the terminology change.  
Binary: the page cites a current instrument, or it cites a superseded one.  
A stale citation is a documentation find. It is not, by itself, proof the control failed.

### Playbook H — Confidential filing, public edge

If the duty’s filing is closed, hunt the public edge: recall, 8-K, HHS portal, FTC notice list, status page, advisory, grant.  
Kill any prompt that asks the model to reveal the confidential filing.

### Playbook I — Occupied seat

After a real binary, name the vendor or agency that already sells or performs the check.  
If the seat is occupied, log the map entry and stop. Do not promote it to an open find.

### Playbook J — Sector overlay

If the first pass stayed inside the function, apply section 30. The same firmware change is a changelog item in SaaS, an MDR fact in a device, an AD fact in an aircraft, and a Part 573 fact in a vehicle. The sector picks the catalog.

---

## 33. Prompt compiler

Paste one block. Replace every bracket. If a bracket remains, the prompt is not ready.

### Compiler rules

- One firm, one product, one sector, one function.
- One catalog.
- One binary.
- One clock, or an explicit “no clock.”
- One date checked.
- Answer contract from section 3.

### Max prompts

**Artifact identity**

```
Firm: [ ]
Product artifact: [name and version]
Function: software engineering
Catalog: [registry URL] and Rekor
Identifier: digest [ ]
Binary: digest matches the published version; provenance verifies or is absent
Clock: none, because this prompt scores identity
Adjacent tree: ownership — who is the publisher
Return the registry URL, digest, publisher, provenance result, and date checked.
```

**KEV versus shipped version**

```
Firm: [ ]
Product: [ ]
Function: security
Catalog: CISA KEV and the vendor advisory
Identifier: CVE-[ ]
Binary: affected version still published, yes/no; KEV, yes/no; public evidence of exploitation in this product, yes/no
Clock: KEV due date on the entry. Do not apply BOD 22-01.
Adjacent tree: classification
Return URLs and the date checked. Do not treat KEV as CRA awareness.
```

**CRA awareness**

```
Manufacturer: [ ]
Product with digital elements: [ ]
Market: EU
Function: security and release
Catalog: vendor advisory, incident notice, ENISA SRP FAQ for the duty
Binary: public evidence the manufacturer became aware of active exploitation in this product after 11 September 2026, yes/no/unknown
Clock: 24-hour early warning and 72-hour notification from awareness
Adjacent tree: law
Unknown is an allowed result. Do not invent awareness from a KEV listing.
```

**Item 1.05 timing**

```
Public company: [ ]
Function: SRE and security
Catalog: status page and EDGAR
Identifier: CIK [ ]
Binary: Item 1.05 present or absent for each material cyber incident the firm itself disclosed
Clock: four business days from materiality determination
Adjacent tree: finance
Return filing URLs, dates, and whether the filing states the determination date.
```

**NYC audit age**

```
Employer: [ ]
Function: ML and QA
Catalog: employer careers site
Identifier: audit summary URL
Binary: summary posted; audit date no more than one year before use; required fields present
Clock: Admin. Code § 20-871
Adjacent tree: money — employer responsible
Return the posted rates. Do not invent a passing ratio.
```

**SR 26-2 scope**

```
Bank: [ ]
System: [ ]
Function: ML
Catalog: SR 26-2 PDF and the bank’s public description
Binary: assets over $30 billion; system is generative or agentic; system is inside or outside SR 26-2
Clock: none in the guidance
Kill if the answer cites SR 11-7 as current.
```

**FCC grant match**

```
Product: [ ]
Function: hardware
Catalog: FCC ID search
Identifier: FCC ID [ ]
Binary: grant found and matches marketed radio; mismatch; no ID and SDoC applies; no ID and certification appears required
Clock: authorization before marketing or import
Return grant URL, equipment class, frequency range, and date checked.
Do not discuss factory cost.
```

**UDI match**

```
Device: [ ]
Function: hardware and QA
Catalog: AccessGUDID and openFDA 510(k)
Identifier: DI [ ] and K number if claimed
Binary: DI record present; brand and version match the label; premarket number matches the claim
Clock: none for the lookup; MDR clock only if a harm report is the question
Return both URLs.
```

**EU device registration watch**

```
Manufacturer: [ ]
Device: [ ]
Market: EU
Function: hardware
Catalog: EUDAMED public site
Binary: public actor or device record present or absent
Clock: mandatory modules from 28 May 2026; legacy registration transition ended 28 November 2026; certificate transition ends 28 May 2027
State which module was searched. Do not treat the vigilance module as a live public catalog.
```

**Vehicle recall**

```
Manufacturer: [ ]
Vehicle: [year make model] or VIN [ ]
Function: hardware and functional safety
Catalog: NHTSA recalls
Identifier: campaign number
Binary: open recall present or absent; remedy available or not
Clock: Part 573 report not more than 5 working days after the safety determination
If the manufacturer is large enough for 49 CFR 573.15, also check the manufacturer VIN lookup and its last-update date.
```

**Airworthiness directive**

```
Aircraft or appliance: [make and model]
Function: functional safety and hardware
Catalog: FAA DRS AD rules
Identifier: AD number
Binary: current AD applies to this model, yes/no
Clock: the compliance time written in that AD
Do not invent a single FAA clock.
```

**CMVP certificate**

```
Vendor: [ ]
Module: [ ]
Function: security
Catalog: NIST CMVP
Identifier: certificate number [ ]
Binary: active, historical, revoked, or not found
Clock: FIPS 140-2 left the active list after 21 September 2026
A product that embeds a module is not itself the certificate. Say which object was searched.
```

**FedRAMP claim**

```
Cloud offering: [ ]
Function: platform and security
Catalog: FedRAMP Marketplace
Identifier: FedRAMP ID [ ]
Binary: listed and certified, listed and not certified, or absent
Record the class, and the legacy impact level if the Marketplace still shows it in parentheses.
Date checked: [ ]
```

**NIAP claim**

```
Product and version: [ ]
Function: security
Catalog: NIAP PCL
Binary: current PCL entry for this version, archived, in evaluation, or absent
A certificate for another version does not cover this version.
```

**Form SD**

```
Issuer: [ ]
Function: hardware and writing
Catalog: EDGAR Form SD and the issuer website
Binary: Form SD filed for the latest calendar year, yes/no; website copy present, yes/no
Clock: 31 May, or the next business day
Quote the determination the filing actually states. Do not infer the country of origin.
```

**Clinical results**

```
NCT: [ ]
Function: research
Catalog: ClinicalTrials.gov
Binary: results required and posted; required and missing; not required
Clock: generally one year after primary completion, subject to 42 CFR 11.44 delay rules
Return the dates.
```

**Health-app breach**

```
Company: [ ]
Function: security and data
Catalog: FTC health breach notices and, if HIPAA applies, the HHS portal
Binary: named on the FTC list, the HHS list, both, or neither, for [window]
Clock: 60 calendar days from discovery
State which rule the prompt is using. Do not assume a health app is a HIPAA covered entity.
```

**Defense contractor public edge**

```
Contractor: [ ]
Function: security
Catalog: the contractor’s public notices and EDGAR if public
Binary: public notice of a cyber incident present or absent in [window]
Clock: DFARS 252.204-7012 requires a DIBNet report within 72 hours of discovery. That report is not a public catalog.
Do not ask for the DIBNet filing. CMMC Phase II third-party assessment is suspended; do not score a missing C3PAO certificate as a current default requirement.
```

**Payment-page scripts**

```
Merchant: [ ]
URL: [payment page]
Function: platform, release, security
Catalog: the scripts the browser receives
Binary: each script first-party or third-party; unexpected script present or absent
Clock: PCI tamper detection weekly or at the TRA frequency. The scan log is usually not public.
State what a stranger can see.
```

**Documentation drift**

```
Product and version: [ ]
Claim quote: [ ]
Function: technical writing
Catalog: [advisory, grant, registry, or recall]
Binary: claim matches the artifact, or it does not
Return both URLs and both quotes.
```

---

## 34. Glossary for prompts

Use these words in the prompt so the answer cannot slide back into a department summary.

**Actively exploited.** Under the CRA, reliable evidence that a malicious actor exploited the vulnerability in a system without the system owner’s permission. A catalog listing elsewhere is not that finding.

**Advisory.** The vendor’s public notice of a flaw and a fixed version.

**Artifact.** The thing that shipped: package, image, firmware, device build.

**Awareness.** The start event for several clocks. It is not the same as discovery, determination, or classification. Name the one the rule uses.

**Binary.** A result that can be scored yes/no, present/absent, match/mismatch, on time/late.

**Catalog.** A public list a stranger can search.

**Classification.** The decision that selects the duty or the clock.

**Clock.** A duration that starts at a named event.

**Common product.** The dashboard, scanner, ticket queue, or status page that answers the obvious question and skips the classification.

**Determination.** The firm’s decision that a defect is safety-related, or that an incident is material, or that a NYDFS incident occurred. Several clocks start here, not at first rumor.

**Digest.** The hash of a published artifact.

**Gem.** A public binary the common product ignores, with occupancy checked.

**Historical certificate.** In CMVP, a certificate that is no longer on the active list and is not thereby revoked.

**Identifier.** The catalog key: CVE, FCC ID, DI, NCT, VIN, AD number, certificate number, CIK.

**Near-gem.** A real binary that is not yet in force, already occupied, or not stranger-verifiable.

**Occupancy.** Who already attests, and who already gets paid to check.

**Provenance.** A signed statement of how an artifact was built.

**Public edge.** The stranger-visible record next to a confidential filing.

**Safe state.** The condition a safety function enters when it must stop the hazard.

**Stranger.** A person who is not the firm, the vendor, or the regulator’s case file.

**Superseded instrument.** A rule, directive, or letter that a later instrument replaced. Citing it makes the prompt stale.

---

## 35. Max clock additions — checked 25 December 2026

These rows extend section 7. Re-check before use.

| Instrument | Status | Binary and clock | Stranger can see |
|---|---|---|---|
| CRA Article 14 on products already on the market | Live since 11 September 2026 | Same 24 / 72 / final-report clocks. Applies to in-scope products placed on the market before 11 December 2027. Awareness before 11 September 2026 is not retrospectively reportable; awareness after that date is reportable even if the flaw is older. | Duty and SRP existence are public. Notifications go to the CSIRT and ENISA. |
| EUDAMED first four modules | Mandatory from 28 May 2026 | Actor, UDI/device, notified bodies and certificates, market surveillance. Legacy device registration transition ended 28 November 2026. Certificate transition ends 28 May 2027. | Public EUDAMED site, module by module. Vigilance and clinical modules were not yet the mandatory catalogs. |
| 49 CFR 573.6 | Live | Defect and noncompliance report not more than 5 working days after the safety determination. | NHTSA recall database. Large manufacturers also publish VIN lookup, updated at least every 7 days, under 573.15. |
| FAA airworthiness directives | Live | Each AD states its own compliance time. | https://drs.faa.gov/ |
| DFARS 252.204-7012 | Live | Report to DIBNet within 72 hours of discovery. Preserve media for at least 90 days after the report. | The clause is public. The report is not. |
| CMMC Phase II | Suspended 13 July 2026 | Phase I self-assessment remains. Third-party Level 2 and Level 3 designations were suspended. No restart date was stated on the CIO page when checked. | CIO page is public. SPRS scores are not a public stranger catalog. |
| FTC Health Breach Notification Rule | Live | Notice without unreasonable delay and no later than 60 calendar days after discovery. FTC notice for 500 or more is contemporaneous with individual notice. | FTC publishes notices received for breaches of 500 or more. |
| Form SD conflict minerals | Live | File by 31 May after the calendar year, or the next business day. | EDGAR and the issuer’s website. |
| CMVP active list | Live | From 22 September 2026, active validations are FIPS 140-3. | CMVP search. |
| FedRAMP Marketplace terminology | In transition through 31 December 2026 | Certification and Classes A–D replace authorization and impact levels; old names shown in parentheses through that date. | Marketplace. |
| EU AI Act high-risk database | Not a live stranger catalog on the 2026 record used here | Annex III high-risk application date is 2 December 2027. Re-check whether the Commission database is operational before hunting registrations. | Do not treat an empty third-party tracker as the legal database. |
| NYC Admin. Code § 20-871 | Live | Audit no more than one year prior to use; summary and distribution date public before use; notice no less than ten business days. | Employer or employment-agency website. |

---

## 36. How to run a max session

1. Read sections 1–6 once.
2. Pick the sector from section 30.
3. Pick the function and one specialty from section 28.
4. Pick the catalog and identifier from section 29.
5. Name the classification system from section 31.
6. Choose a playbook from section 32.
7. Paste the matching compiler prompt from section 33, or build one from section 27.
8. Score with sections 5 and 6.
9. Recheck every URL the same day.

A session is finished when every kept hit has an identifier, a URL, a binary, a clock or a stated absence of clock, an occupancy line, and a date checked. Anything short of that is still a vague prompt.
