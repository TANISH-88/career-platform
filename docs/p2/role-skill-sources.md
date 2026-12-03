# P2 Role-Skill Source Research

**Status:** Source research and implementation record for catalog `2026.1`; the role mappings and skill anchors are now published as a versioned catalog with explicit curation and attribution.

Catalog `2026.1` imports O*NET 31.0 only. It includes all 16 roles, 49 skills, 50 source records, and 192 role-skill requirements. ESCO 1.2.1 was reviewed during architecture research but is not imported in this release; the catalog does not claim unverified ESCO concept mappings.

For each role, the release selects six highest unsuppressed Essential Skills by O*NET Importance (`IM`) and six distinct hot/in-demand software examples where available. O*NET `IM` values are the raw weights for Essential Skills. Curated software examples use a raw weight of `1.0`, recorded as `curated_equal_technology_example_v1`; all raw weights are normalized per role to sum to `1.0`. This is a transparent initial weighting policy, not a claim that the source ranks software examples by importance.

The current ML service defines 16 display labels in `ROLE_MAPPING`. This document preserves all 16 as user-selectable roles. The published `role_id` values below are stable application keys; they are not derived from the ML class index.

## Source releases, licenses, and use

| Source | Release used for this proposal | Role in P2 | License and implementation requirements |
|---|---|---|---|
| [O*NET Database](https://www.onetcenter.org/database.html) | 31.0, August 2026; the current release shown by the [release archive](https://www.onetcenter.org/db_releases.html) when researched on 2026-11-30 | Primary source for U.S. occupation descriptions, `essential_skills.csv` Importance (`IM`) ratings, `software_skills.csv` hot/in-demand workplace examples, and job/technology terms. The role table uses the [31.0 CSV archive](https://www.onetcenter.org/dl_files/database/db_31_0_csv.zip) and links each occupation profile. | The downloadable [O*NET 31.0 database](https://www.onetcenter.org/license_db.html) is CC BY 4.0. Attribute the O*NET 31.0 Database and U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), link the license, identify modifications, and use O*NET as an adjective. O*NET is a USDOL/ETA trademark. |
| [ESCO classification](https://esco.ec.europa.eu/en/use-esco) | 1.2.1, published December 2025 ([release notes](https://esco.ec.europa.eu/en/about-esco/escopedia/escopedia/esco-v121)) | Secondary crosswalk for multilingual terms, concept URIs, and occupation-to-skill relationships. ESCO URIs are stable identifiers and should be stored as external references. | EU-owned ESCO content is generally CC BY 4.0 unless otherwise indicated ([copyright notice](https://esco.ec.europa.eu/en/copyright-notice-esco-skills-competences)). The ESCO API software itself is licensed EUPL 1.2 ([API license page](https://esco.ec.europa.eu/en/use-esco/use-esco-services-api)); that is not the classification-data license. Check per-concept/upstream exceptions before importing, retain attribution and release, and do not import entries whose applicable terms are unclear. |

ESCO's skills pillar includes material based on O*NET and other upstream sources, and the copyright notice identifies third-party exceptions. Store license and attribution at the imported source-record level; do not assume that one blanket license covers every item. The application may use downloaded classification files to avoid runtime dependence on the ESCO API; the API software license does not become the license for the downloaded data.

For O*NET-derived content, use the license page's recommended attribution structure: identify the exact database release (31.0), credit USDOL/ETA, link CC BY 4.0, disclose modifications, and include the O*NET trademark notice. For modified data, state that USDOL/ETA did not approve, endorse, or test the modifications. Apply ESCO's attribution and modification requirements separately to the applicable EU-owned content and preserve any upstream exceptions.

### Required source-record fields

For every imported occupation, skill, alias, and role-skill relationship, record:

- Source name, exact release, stable external concept/code, and canonical source URL/URI.
- Source label and relationship type (for example O*NET skill rating or ESCO essential/optional relation).
- Applicable license identifier and attribution text; any modifications or internal curation.
- Internal `role_id`/`skill_id` and match type (`direct` or `proxy`).
- Import timestamp and catalog version.

Keep O*NET's supplied rating separate from the normalized application weight. Preserve original values and the documented transformation so a catalog release can be reproduced.

## Coverage of the 16 roles

Every current role is supported. A `proxy` means O*NET does not provide an exact occupation with that product label; P2 still offers the role, but the UI and source record must disclose the proxy.

The table reports each occupation's four highest O*NET Essential Skills importance values (`IM`, on O*NET's rating scale) and examples from that occupation's O*NET software-skills rows flagged hot or in demand. Ratings and product examples are source evidence, not P2 weights or a complete skill catalog. Some Essential Skills are cognitive or communication competencies; these are real, observable skills and belong in the `professional` family, not in personality estimates. Technology examples belong in technical families after canonicalization and review.

| ML display label | Proposed stable `role_id` | O*NET profile and match | Highest Essential Skills by importance (`IM`) | O*NET hot/in-demand software examples |
|---|---|---|---|
| AI ML Specialist | `ai-ml-specialist` | [Data Scientists, 15-2051.00](https://www.onetonline.org/link/summary/15-2051.00) — curated proxy; the profile explicitly covers machine learning, data mining, model validation, and visualization. | Mathematics 4.38; Critical Thinking 4.25; Reading Comprehension 3.88; Speaking 3.62. | Amazon Web Services; Apache Hadoop; Apache Spark. |
| API Specialist | `api-specialist` | [Software Developers, 15-1252.00](https://www.onetonline.org/link/summary/15-1252.00) — curated software-development proxy; API-specific terms require a reviewed specialization/crosswalk. | Critical Thinking 3.88; Reading Comprehension 3.50; Active Learning 3.50; Active Listening 3.38. | Amazon Web Services; Apache Kafka; Atlassian JIRA. |
| Application Support Engineer | `application-support-engineer` | [Computer Systems Analysts, 15-1211.00](https://www.onetonline.org/link/summary/15-1211.00) — close proxy; the O*NET profile includes Applications Analyst titles, system troubleshooting, integration, and user assistance. | Speaking 4.00; Reading Comprehension 3.88; Active Listening 3.75; Critical Thinking 3.75. | Atlassian JIRA; Microsoft Excel; Microsoft Office. |
| Business Analyst | `business-analyst` | [Management Analysts, 13-1111.00](https://www.onetonline.org/link/summary/13-1111.00) — curated business/process-analysis proxy; not a claim that every business analyst role has the same scope. | Reading Comprehension 4.12; Active Listening 4.12; Critical Thinking 4.12; Writing 4.00. | Atlassian JIRA; Microsoft Excel; Microsoft Office. |
| Customer Service Executive | `customer-service-executive` | [Customer Service Representatives, 43-4051.00](https://www.onetonline.org/link/summary/43-4051.00) — curated title/market proxy. | Active Listening 4.00; Speaking 3.88; Reading Comprehension 3.38; Critical Thinking 3.25. | Microsoft Excel; Microsoft Office; Microsoft Outlook. |
| Cyber Security Specialist | `cyber-security-specialist` | [Information Security Engineers, 15-1299.05](https://www.onetonline.org/link/summary/15-1299.05) — engineering-oriented proxy; the profile covers security controls, vulnerability assessment, monitoring, and incident response. | Reading Comprehension 4.12; Critical Thinking 4.00; Active Listening 3.88; Writing 3.62. | Amazon Web Services; Bash; IBM Terraform. |
| Database Administrator | `database-administrator` | [Database Administrators, 15-1242.00](https://www.onetonline.org/link/summary/15-1242.00) — direct occupational match. | Critical Thinking 3.88; Reading Comprehension 3.75; Active Listening 3.75; Active Learning 3.50. | Amazon Redshift; Amazon Web Services; Apache Airflow. |
| Graphics Designer | `graphics-designer` | [Graphic Designers, 27-1024.00](https://www.onetonline.org/link/summary/27-1024.00) — direct occupational match with normalized singular/plural display. | Active Listening 3.75; Speaking 3.38; Writing 3.25; Critical Thinking 3.25. | Adobe After Effects; Adobe Creative Cloud; Adobe Illustrator. |
| Hardware Engineer | `hardware-engineer` | [Computer Hardware Engineers, 17-2061.00](https://www.onetonline.org/link/summary/17-2061.00) — close occupational proxy. | Reading Comprehension 4.00; Critical Thinking 4.00; Active Listening 3.88; Writing 3.88. | C; C++; Linux. |
| Helpdesk Engineer | `helpdesk-engineer` | [Computer User Support Specialists, 15-1232.00](https://www.onetonline.org/link/summary/15-1232.00) — curated title proxy for end-user/helpdesk support. | Reading Comprehension 4.00; Active Listening 4.00; Speaking 4.00; Critical Thinking 3.75. | Apple iOS; Apple macOS; Linux. |
| Information Security Specialist | `information-security-specialist` | [Information Security Analysts, 15-1212.00](https://www.onetonline.org/link/summary/15-1212.00) — close match; O*NET lists Information Security Specialist among reported titles. | Reading Comprehension 4.00; Critical Thinking 3.88; Active Listening 3.75; Speaking 3.62. | Amazon Web Services; Linux; Microsoft Azure. |
| Networking Engineer | `networking-engineer` | [Computer Network Architects, 15-1241.00](https://www.onetonline.org/link/summary/15-1241.00) — curated design/engineering proxy. | Critical Thinking 4.12; Reading Comprehension 4.00; Active Listening 3.75; Writing 3.62. | Amazon Web Services; Ansible; Border Gateway Protocol (BGP). |
| Project Manager | `project-manager` | [Project Management Specialists, 13-1082.00](https://www.onetonline.org/link/summary/13-1082.00) — close occupational match. | Active Listening 3.75; Critical Thinking 3.75; Writing 3.62; Monitoring 3.62. | Atlassian JIRA; Microsoft Excel; Microsoft Office. |
| Software Developer | `software-developer` | [Software Developers, 15-1252.00](https://www.onetonline.org/link/summary/15-1252.00) — direct occupational match. | Critical Thinking 3.88; Reading Comprehension 3.50; Active Learning 3.50; Active Listening 3.38. | Amazon Web Services; Apache Kafka; Atlassian JIRA. |
| Software Tester | `software-tester` | [Software Quality Assurance Analysts and Testers, 15-1253.00](https://www.onetonline.org/link/summary/15-1253.00) — direct functional match. | Reading Comprehension 4.00; Active Listening 3.88; Speaking 3.88; Critical Thinking 3.88. | Amazon Web Services; Atlassian JIRA; C#. |
| Technical Writer | `technical-writer` | [Technical Writers, 27-3042.00](https://www.onetonline.org/link/summary/27-3042.00) — direct occupational match. | Writing 4.88; Reading Comprehension 4.12; Active Listening 3.75; Speaking 3.75. | Atlassian Confluence; Atlassian JIRA; Extensible Markup Language (XML). |

### Overlapping labels and role separation

- `Cyber Security Specialist` and `Information Security Specialist` overlap in ordinary usage. The proposal distinguishes the first as engineering/implementation-oriented (15-1299.05) and the second as analysis/risk-monitoring-oriented (15-1212.00). Keep both available, disclose their overlap, and require review of the final skills/weights before publication.
- `Application Support Engineer` and `Helpdesk Engineer` also overlap. The former uses systems/application analysis and integration; the latter uses end-user support. Do not count the same source relationship twice within a role.
- `API Specialist` and `AI ML Specialist` are specializations rather than exact O*NET occupation titles. The API Specialist's O*NET essential-skill and software examples currently inherit the Software Developers profile; validate API-specific skills against ESCO concepts and expert review before publishing.

## Skill/personality boundary

Use O*NET's **Skills**, **Knowledge**, and relevant **Software Skills/technology** data, plus ESCO skill/competence concepts and occupation relationships. Do not import O*NET **Work Styles**, interests, abilities, or personality-like items as catalog skills. ESCO terms must also be screened for observable skill/knowledge meaning before inclusion.

In particular, none of the existing ML personality/values inputs (Openness, `Conscientousness` as currently spelled in the model inputs, Extraversion, Agreeableness, `Emotional_Range`, Conversation, Openness to Change, Hedonism, Self-enhancement, and Self-transcendence) may be represented as skill IDs, used as role-skill weights, or converted into existing/learning states. Existing model features such as “Programming Skills,” “Project Management,” and “Communication skills” are not automatically user-confirmed catalog skills either; a user must create progress through the P2 skill workflow.

## 2026.2 draft: role-specific technical skills

The versioned [2026.2 catalog draft](./catalog-draft/skill_catalog_2026_2.json) is a proposed supplement to 2026.1 and is intentionally stored outside `backend/fastapi/app/catalog/`, the runtime seed directory. It preserves all 16 role IDs and every existing skill ID, then adds `Machine Learning`, `SQL`, `REST API Development`, and `API Testing` with deterministic stable IDs and role-specific aliases. The draft keeps 12 requirements for each role and proposes focused changes for AI/ML Specialist, API Specialist, Application Support Engineer, Database Administrator, Software Developer, and Software Tester.

The proposed sources are:

| Draft skill | Evidence and mapping | License/data boundary |
|---|---|---|
| Python | Existing O*NET 31.0 Software Skills workplace-example source (`2.E.7.e`); proposed as a requirement for AI/ML, API, database administration, and software development. | Retains the existing O*NET 31.0 CC BY 4.0 attribution. Added aliases such as “Python 3” are internal curation and require review. |
| Machine Learning | [O*NET Data Scientists profile, 15-2051.00](https://www.onetonline.org/link/details/15-2051.00) explicitly describes machine learning in data-science work. | Occupation-code source is contextual evidence for an internally curated skill, not a standalone O*NET-rated skill. |
| SQL | [O*NET Database Administrators](https://www.onetonline.org/link/summary/15-1242.00), [Data Scientists](https://www.onetonline.org/link/details/15-2051.00), [Software Developers](https://www.onetonline.org/link/details/15-1252.00), and [Computer Systems Analysts](https://www.onetonline.org/link/summary/15-1211.00) profiles supply occupational context for the role associations. | The label and cross-role mapping are internally curated. No job-posting prevalence values are imported. |
| REST API Development | [O*NET Software Developers profile, 15-1252.00](https://www.onetonline.org/link/details/15-1252.00) supplies the broader software-development occupational context. | REST-specific wording and association are internal specialization curation, not an O*NET rating. O*NET Online demand pages identify Lightcast as the job-postings source; those demand labels/counts are excluded from this draft. |
| API Testing | [O*NET Software Quality Assurance Analysts and Testers profile, 15-1253.00](https://www.onetonline.org/link/details/15-1253.00) supplies testing occupation context. | The API-specific skill and aliases are internally curated, not an O*NET rating. |

O*NET's [31.0 Software Skills data dictionary](https://www.onetcenter.org/dictionary/31.0/csv/software_skills.html) describes its workplace examples, element IDs, and hot/in-demand fields. O*NET's [release archive](https://www.onetcenter.org/db_releases.html) identifies 31.0 as the August 2026 production release; the downloadable database uses [CC BY 4.0](https://www.onetcenter.org/license_db.html). The draft contains the required O*NET attribution and modification notices. O*NET OnLine's profile/demand pages may combine database content with Lightcast job-postings information; the draft does not claim that Lightcast data is CC BY, and it does not copy Lightcast-derived percentages, counts, or labels.

Every new domain requirement has raw weight `1.0` under `curated_role_domain_skill_v1`; that value is an internal equal-weight proposal and not an O*NET importance score. Reviewers should confirm these weights and the selected role associations rather than infer them from employer demand. ESCO is still not imported; no ESCO concept URI or license claim is made for 2026.2.

### Human-review gate

Catalog `2026.2` has `status: draft`, `curation.status: pending_human_review`, and no reviewer identity/date. The seed loader rejects non-published catalogs, and its non-recursive runtime catalog scan does not include this file. Before changing the draft to a publishable release, a human reviewer must:

- Confirm each new stable skill ID, canonical label, family, definition, alias, and token-normalization behavior.
- Confirm each role-specific skill association and ensure the curated 12-skill role lists are relevant and non-duplicative.
- Approve or revise each equal-weight proposal and preserve source `IM` values only for actual O*NET rated Essential Skills.
- Verify O*NET release/version, source codes, occupation context, CC BY attribution, modification notes, and the explicit exclusion of Lightcast job-posting content.
- Record reviewer name/date and rationale in the release metadata; then publish as a new immutable catalog version in a separate reviewed change.

Until that review is recorded, `2026.2` is not served, seeded, or treated as the final P2 catalog. The current published release remains `2026.1`.
