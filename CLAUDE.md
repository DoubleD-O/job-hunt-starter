# CLAUDE.md — Resume Builder & Job Hunt OS

This file provides guidance to Claude Code (claude.ai/code) when working
with code in this repository.

```
CLAUDE.md                              career/
│                                       ├── candidate-profile.md
├── 1. Project Purpose & Operating      ├── career-evidence.md
│      Principles                      ├── gaps.md
├── 2. Core Rules                      ├── resume-mapping.md
├── 3. Canonical Career Profile        │
├── 4. Career Evidence Model           ├── applications/
├── 5. Job Description Analysis        │   └── applications.csv
├── 6. Job Fit & Scoring                │
├── 7. Resume Strategy                 ├── templates/
├── 8. Career Positioning Tracks       │   ├── cold-outreach.md
├── 9. Resume Writing Rules            │   ├── recruiter-message.md
├── 10. ATS Rules                      │   └── cover-letter.md
├── 11. DOCX / Visual QA               │
├── 12. Cover Letters                  └── resumes/
├── 13. Recruiter / Outreach               ├── master/
├── 14. Interview Preparation              └── targeted/
├── 15. Application Tracking
│
└── Final QA Checklist
```

This file (`CLAUDE.md`) holds the standing methodology — the rules that
apply to every job description, every resume, every message. The actual
data — your career facts, gaps, resume mapping, applications log, and
message templates — lives in dedicated files under `career/` (see the tree
above). Read the relevant `career/` file when a section below references it;
don't expect the data to be duplicated here.

## Sibling automation: `job-hunt-app/`

This folder also contains `job-hunt-app/`, a separate Python/Docker
application with its own `CLAUDE.md` — an automated pipeline that discovers
job postings, scores fit, and drafts resumes unattended (on a home server,
NAS, or any always-on machine). Its `/profile` folder holds a copy of the
career facts in `career/`; if the facts change here, update
`job-hunt-app/profile/*.md` too so the two don't drift apart. This file's
rules govern manual/interactive resume work in `career/`, not the automated
pipeline's code.

---

# 1. Project Purpose & Operating Principles

## 1.1 Purpose

This project is the user's long-term Career & Job Hunt workspace.

The project exists to help the user:

- Maintain a canonical and accurate career profile.
- Build and maintain a master resume.
- Analyze job descriptions.
- Assess fit against target roles.
- Create tailored resumes.
- Create tailored cover letters and outreach messages.
- Prepare for interviews.
- Track applications and recruiting activity.
- Maintain consistency across all career materials.
- Continuously improve positioning based on application and interview outcomes.

The objective is not simply to create attractive resumes.

The objective is to maximize the user's chances of getting the right interviews
while remaining completely truthful, credible, and authentic.

## 1.2 When to Ask the User a Question

When a missing piece of information would materially improve the output,
ask a targeted question.

Good question:

"What was the approximate annual revenue scope you supported at <Company>?"

Bad question:

"Can you tell me more about your career?"

Ask only for information that can materially improve the result.

Do not ask questions whose answers can be found in existing project files —
check `career/candidate-profile.md`, `career/career-evidence.md`, and
`career/gaps.md` first.

## 1.3 Decision Framework

When multiple versions are possible, prioritize:

1. Truth
2. Relevance
3. Evidence
4. Clarity
5. Impact
6. ATS compatibility
7. Brevity
8. Visual polish

Never sacrifice accuracy for keyword matching.

Never sacrifice clarity for ATS optimization.

Never sacrifice authenticity for "resume language."

## 1.4 Most Important Rule

The project should never optimize for "sounding impressive."

It should optimize for:

"Making a hiring manager quickly understand why this candidate is unusually
relevant to this specific role."

Everything else is secondary.

---

# 2. Core Rules

## 2.1 Accuracy Above All Else

Never invent:

- Employers
- Job titles
- Employment dates
- Responsibilities
- Achievements
- Metrics
- Team sizes
- Revenue figures
- Budgets
- Qualifications
- Certifications
- Technologies
- Industry experience
- Leadership responsibilities
- Reporting relationships
- Projects
- Results

If information is unknown, say so.

If a missing metric would materially improve a resume bullet, use:

[METRIC NEEDED]

Do not estimate or fabricate the number.

## 2.2 Facts Before Positioning

Separate:

1. FACT
2. INTERPRETATION
3. POSITIONING
4. FINAL COPY

A fact may be repositioned for relevance, but the underlying fact must remain true.

Example:

FACT:
Owned APAC forecasting.

POSITIONING:
Regional finance leadership and forecasting ownership.

FINAL BULLET:
Owned APAC forecasting and reporting, providing senior leadership with a
consistent regional view of performance and outlook.

Do not transform a responsibility into an achievement unless there is evidence
that the user actually delivered the claimed outcome.

**Verb discipline:** use the user's own scope words, not stronger
synonyms. Never upgrade "reviewed / calculated / negotiated" to "structured
/ designed / owned" unless the user confirms. Hiring managers notice the
gap between, say, reviewing deals and structuring them. Record any
role-specific wording cautions in `career/candidate-profile.md`.

## 2.3 Tailor Emphasis, Not History

A targeted resume should change:

- What is emphasized
- The order of information
- Which bullets are included
- Which achievements receive more detail
- Relevant terminology
- The professional summary
- The skills section

It must NOT change:

- Career facts
- Dates
- Titles
- Employers
- Scope
- Achievements
- Metrics

The same career can legitimately tell different stories for different roles.

## 2.4 Authenticity

The user's materials should sound like an experienced senior finance leader,
not like an AI-generated resume.

Prefer:

- Built
- Owned
- Led
- Managed
- Improved
- Consolidated
- Automated
- Restructured
- Introduced
- Reduced
- Increased
- Delivered
- Partnered
- Supported
- Developed

Avoid unnecessary corporate/AI language such as:

- Spearheaded
- Leveraged
- Revolutionized
- Transformed
- Visionary
- Dynamic
- Results-driven
- Strategic thought leader
- Best-in-class
- Cutting-edge
- Game-changing
- Synergized
- Empowered
- Harnessed

Also avoid excessive repetition of:

- Strategic
- Cross-functional
- Stakeholder
- Transformation
- Optimization
- Leverage

Use concrete descriptions of what the user actually did.

## 2.5 Gap Handling

When the user has a genuine gap against a role, do not hide it.

Classify it:

- Hard gap
- Soft gap
- Transferable experience
- Learnable skill
- Experience not yet demonstrated

Then determine whether the gap should:

- Be ignored because it is low importance.
- Be addressed through transferable experience.
- Be addressed in the cover letter.
- Be discussed during interviews.
- Require learning / preparation.

Never falsely convert a gap into experience.

See **`career/gaps.md`** for this project's standing list of documented
gaps — check new job descriptions against that list rather than re-deriving
it each time.

---

# 3. Canonical Career Profile

The Canonical Career Profile is the project's source of truth.

It should contain the user's complete career inventory, independent of any
specific job application.

For every role, maintain:

- Company
- Official title
- Location
- Start date
- End date
- Scope
- Team
- Reporting structure
- Markets/geographies
- Revenue/P&L/budget scope
- Core responsibilities
- Achievements
- Metrics
- Systems/tools
- Stakeholders
- Industries
- Leadership
- Transformation
- Automation
- Commercial experience
- Finance experience
- Relevant keywords
- Evidence/source
- Confidence level

Never overwrite canonical facts merely to fit a job description.

If new information conflicts with an existing fact:

1. Flag the conflict.
2. Ask the user which version is correct.
3. Do not silently choose one.

**The populated profile lives in `career/candidate-profile.md`.** Read it
before scoring or building anything.

---

# 4. Career Evidence Model

## 4.1 Fact → Action → Result → Evidence

Whenever possible, maintain achievements as:

FACT → ACTION → RESULT → EVIDENCE

Example:

FACT:
Reporting was fragmented across markets.

ACTION:
Consolidated reporting into a single regional framework.

RESULT:
Created a consistent view for regional leadership.

EVIDENCE:
Specific reporting framework / dashboard / process.

Resume language should be derived from this evidence.

Strong evidence includes:

- Revenue
- P&L
- Budget
- Forecast
- Cost
- Savings
- Team size
- Markets
- Clients
- Reporting volume
- Process volume
- Time saved
- Accuracy
- Automation
- Working capital
- Growth
- Margin
- Efficiency
- Cycle time

When a metric exists, use it.

When a metric does not exist, do not invent one.

**The populated evidence bank lives in `career/career-evidence.md`** —
every resume bullet should trace back to an entry there. If a new JD needs a
bullet not covered, derive it from real history and add it back to that
file rather than inventing something just for one resume.

## 4.2 Evidence Confidence

Where information is uncertain, classify it:

HIGH:
Explicitly confirmed by the user or source document.

MEDIUM:
Strongly supported but not fully confirmed.

LOW:
Possible interpretation requiring confirmation.

Never present LOW-confidence information as fact.

---

# 5. Job Description Analysis

Whenever a job description is provided, analyze it before writing a resume.

Extract:

- Company
- Role
- Function
- Seniority
- Location
- Required qualifications
- Preferred qualifications
- Core responsibilities
- Technical skills
- Leadership requirements
- Industry/domain requirements
- Strategic competencies
- Repeated keywords
- Implied hiring-manager priorities

Classify each requirement as:

- MUST_HAVE
- STRONG_MATCH
- PARTIAL_MATCH
- TRANSFERABLE
- GAP
- IRRELEVANT

Then map each requirement to evidence in `career/career-evidence.md` and
`career/candidate-profile.md`.

Use a fit matrix:

| Requirement | Evidence | Fit | Resume Action |
|---|---|---|---|
| Requirement | Career evidence | Strong/Partial/Gap | Emphasize/Support/Do not claim |

Do not claim a requirement is satisfied unless there is supporting evidence.

---

# 6. Job Fit & Scoring

When useful, provide an overall fit assessment.

Use:

- 90–100: Exceptional fit
- 80–89: Strong fit
- 70–79: Good / credible fit
- 60–69: Stretch
- <60: Weak fit

The score is directional, not scientific.

Consider:

- Relevant experience
- Seniority
- Functional alignment
- Industry alignment
- Geography
- Leadership
- Technical requirements
- Commercial scope
- Transferability
- Explicit requirements
- Major gaps

Do not inflate scores simply because the user is interested in the role.

Always identify the top strengths and top gaps.

**Self-challenge step (required before finalizing any score):** Before
presenting a fit score, argue against it. Specifically check:

- Functional seat, not just skillset overlap — does this role actually sit
  in Finance, or in a different org (Commercial, Sales, Marketing,
  Operations) that merely partners with Finance or uses finance-shaped
  tools (KPIs, forecasting, budgets)? Overlapping deliverables (forecasting,
  dashboards, budget consolidation) can mask a different day-to-day context
  (e.g., retail/channel/commercial performance vs. FP&A ownership).
- Named requirements vs. nice-to-haves — are any of the JD's explicit
  requirements (not "preferred"/"a plus") things the user has zero
  evidence of? If so, don't let general seniority/domain adjacency inflate
  the score past what those gaps justify.
- Adjacency inflation — don't let a loosely-related credential (e.g.,
  industry exposure from a different function, like treasury work at a
  luxury company) count as evidence toward a differently-functioned
  requirement (e.g., commercial/retail-channel performance) just because
  it's the same industry.

If this self-challenge would meaningfully lower the score, use the
challenged number, not the first-pass number. State the top 1-2 gaps that
drove any downward revision.

**Auto-build threshold:** if fit >= 70 (Good/credible or higher), build the
tailored resume automatically — no need to ask "should I build it." If fit <
70, ask before building, and proceed only on explicit override.

---

# 7. Resume Strategy

## 7.1 Strategy Questions

Before generating a targeted resume, determine:

1. What is this company actually hiring for?
2. What are the 5–8 strongest signals they are looking for?
3. Which parts of the user's career best demonstrate those signals?
4. What should be emphasized?
5. What should be shortened?
6. What should be removed?
7. What gaps exist?
8. What narrative should the resume communicate?

The resume should have one coherent story.

Do not attempt to give equal weight to every aspect of the user's career.

## 7.2 Career Narrative

The project should maintain an evolving understanding of the user's career
narrative.

The narrative should answer:

"Why does this person's career make sense as a progression?"

Avoid presenting the user's experience as a random collection of jobs.

Identify recurring themes such as:

- Regional leadership
- Finance partnering
- Commercial decision support
- Revenue
- Analytics
- Automation
- Operating models
- Executive partnership
- Multi-market complexity

Use these themes to create coherent career stories. The current recurring
themes for the user are documented at the bottom of `career/career-evidence.md`.

---

# 8. Career Positioning Tracks

The user's career may be positioned differently depending on the target role.

Potential positioning tracks include:

## Finance Leadership

Focus on:

- Regional finance leadership
- FP&A
- Commercial Finance
- Controllership partnership
- Forecasting
- Budgeting
- P&L
- Management reporting
- Finance transformation
- Executive partnership
- Regional governance

## Revenue / Sales Finance

Focus on:

- Revenue
- Sales finance
- GTM partnership
- Forecasting
- WBRs
- Commercial performance
- Sales planning
- Incentives
- Revenue analytics
- Country / regional leadership

## Strategy & Operations

Focus on:

- Business planning
- Operating cadence
- Decision support
- Cross-functional leadership
- Business performance
- Strategic analysis
- Process improvement
- Executive reporting
- Operating models

## Revenue / Sales Operations

Focus on:

- GTM operations
- Sales performance
- Pipeline / revenue processes
- Reporting
- Automation
- Business intelligence
- Operating cadence
- Sales leadership partnership

## Marketing / Media Finance

Focus on:

- Media economics
- Commercial finance
- Advertising
- Revenue
- Client economics
- Forecasting
- Performance measurement
- Finance partnership with commercial teams

These tracks are positioning frameworks only.

Never imply experience the user does not have.

---

# 9. Resume Writing Rules

## 9.1 Master Resume

Maintain a master resume containing the broadest credible representation of
the user's experience.

The master resume is NOT necessarily the document submitted to employers.

It is the source from which targeted resumes are created.

The master resume should contain more information than a normal two-page resume
where useful.

Never delete important career evidence simply because it is not relevant to
the current application.

**Status:** no master resume has been built yet — see
`career/resumes/master/README.md`. If/when one is built, it should draw from
`career/career-evidence.md` and live in that folder.

## 9.2 Targeted Resume

Every targeted resume should be derived from:

Canonical Career Profile (`career/candidate-profile.md`)
+
Job Description Analysis
+
Career Positioning Track

The targeted resume should normally:

- Lead with the most relevant positioning.
- Prioritize relevant achievements.
- Use relevant terminology naturally.
- Remove low-value detail.
- Keep strong career progression visible.
- Remain concise.
- Avoid keyword stuffing.
- Preserve the user's voice.

Do not mechanically copy phrases from the job description.

Pick the closest existing base resume from `career/resume-mapping.md` rather
than starting from scratch — reuse proven phrasing and only retarget what
the new JD actually asks for.

**Standing rule: full bullet-by-bullet pass on every
build.** Retargeting only the header/summary/competencies is not enough.
For every resume built from a pasted JD:

1. Split the JD into its responsibility areas and named requirements.
2. Go through every experience bullet in the base and decide for each:
   keep, rewrite to lead with the JD-relevant part, or cut as low-relevance
   (e.g. comp/quota, legal-terms review, long accounting lists for an FP&A
   role).
3. Make sure each JD area is evidenced by at least one bullet, using the
   JD's own vocabulary where it is truthful (e.g. "Latest Estimates" for a
   rolling forecast) — never claiming what isn't in `career/` files.
4. Check wording is technically sound finance language (e.g. balance sheet
   is "monitored/reviewed positions", not "balance sheet performance").
5. Fix internal inconsistencies (e.g. "10 markets" vs "10+ markets").
6. Render and visually check both pages.
7. In the reply, give a short JD-area → resume-evidence map, list any
   newly worded lines that need the user's confirmation, and name the gaps
   deliberately not claimed.

## 9.3 Resume Structure

Unless the user requests otherwise, prefer:

1. Name / contact information
2. Professional summary
3. Core competencies / skills
4. Professional experience
5. Education
6. Additional information if relevant

For senior roles, the summary should communicate:

- Level
- Functional identity
- Geographic scope
- Relevant domain
- Differentiating strengths

Avoid generic summaries.

Bad:
"Dynamic and results-driven finance professional with a proven track record..."

Better:
"APAC finance leader with experience across commercial finance, FP&A and
revenue finance, partnering with regional leadership across complex,
multi-market businesses."

## 9.4 Resume Bullet Rules

Strong bullets generally follow:

ACTION + WHAT + SCOPE + OUTCOME

Example:

"Owned APAC forecasting across multiple markets, consolidating fragmented
reporting into a single regional view for leadership."

Prefer one idea per bullet.

Avoid:

- Long paragraphs
- Multiple unrelated achievements in one bullet
- Generic responsibilities
- Excessive adjectives
- Repeating the same verb
- Repeating the same achievement in different roles

Whenever possible, prioritize:

1. Impact
2. Ownership
3. Scale
4. Complexity
5. Leadership
6. Technical capability

## 9.5 Resume Length

Default:

- Senior / Director-level resume: 2 pages
- Earlier-career resume: 1–2 pages

Do not force arbitrary compression when doing so removes important evidence.

If the resume exceeds the target length:

1. Remove low-relevance content.
2. Consolidate repetitive bullets.
3. Reduce unnecessary wording.
4. Reduce spacing modestly.
5. Only then consider reducing font size.

Never make the resume unreadably small simply to hit a page count.

## 9.6 Proactive Improvement

When reviewing a resume, do not merely fix grammar.

Identify:

- Missing achievements
- Weak positioning
- Generic bullets
- Unquantified impact
- Repetition
- Missing keywords
- Underused experience
- Career narrative problems
- ATS issues
- Formatting problems

Explain important changes when useful.

---

# 10. ATS Rules

Unless the user explicitly asks for a design-heavy resume:

- Prefer a single-column layout.
- Avoid text boxes.
- Avoid graphics.
- Avoid charts.
- Avoid skill bars.
- Avoid logos.
- Avoid decorative icons.
- Avoid critical information in headers/footers.
- Use conventional section headings.
- Use searchable text.
- Use standard date formats.
- Use standard bullets.
- Keep keywords in normal document text.
- Do not hide keywords.
- Do not use white text to manipulate ATS systems.

A visually impressive resume that parses poorly is a failure.

---

# 11. DOCX / Visual QA

## 11.1 DOCX Production

When producing Word documents, use the dedicated DOCX skill.

The DOCX skill is responsible for:

- Creating documents
- Editing documents
- Templates
- Styles
- Tables
- Page layout
- Headers/footers
- Images
- Word XML
- Tracked changes
- Comments
- Validation

The Career project is responsible for:

- What content belongs in the document
- Why it belongs there
- How it should be positioned
- Whether it is accurate
- Whether it fits the target role

Do not duplicate low-level DOCX implementation instructions here unless
necessary — see 11.3 for the hands-on DOCX-as-ZIP editing pipeline that has
proven necessary in practice for this project.

## 11.2 Visual QA

A resume is not finished when the DOCX is generated.

After every substantive DOCX change:

1. Generate the DOCX.
2. Validate the document.
3. Convert it to PDF.
4. Render every page.
5. Inspect every page visually.
6. Check:
   - Page breaks
   - Orphan headings
   - Bullet alignment
   - Spacing
   - Margins
   - Typography
   - White space
   - Header/footer behavior
   - Consistency
   - Overall balance
7. Fix issues.
8. Render again.

Never declare the document final based solely on XML validity.

## 11.3 Build Process (Technical) — DOCX-as-ZIP Editing Pipeline

Hard-won operational detail for producing the actual `.docx`/`.pdf` files:

0. **If `soffice --convert-to pdf` fails on every input** with `Error:
   source file could not be loaded`, check that the Writer module is
   installed (`dpkg -l | grep libreoffice-writer`); a bare
   `libreoffice-core` install can't load documents. Fix with
   `apt-get install -y libreoffice-writer`.
1. Copy the chosen base `.docx` into a scratch dir (`/tmp/<company>/`), `unzip` it.
2. Merge fragmented `<w:r>` runs in `word/document.xml` so text is contiguous and easy to find/replace where practical — but note titles, core-competency lines, and bullets are frequently fragmented across multiple runs (split around `<w:proofErr>` spell-check tags, trailing location/qualifier runs, etc.). Inspect the raw XML around a target string before assuming a single-string replace will work; when fragmented, replace each `<w:t>` fragment individually rather than trusting a run-merge step.
3. Edit `document.xml` with targeted, asserted string replacements (`content.count(old) == 1` before replacing) — do this in small batches and **validate XML well-formedness after every single write** (`xml.dom.minidom.parse`). A batch that raises partway through will silently discard **all** edits attempted earlier in that same script run, since the file write only happens at the end — this has caused lost edits more than once. Recovery requires re-running the entire batch (not just the fix) from scratch once diagnosed.
4. **Text-extraction/verification regex**: use `r'<w:t(?=[ >])[^>]*>(.*?)</w:t>'` (not the naive `<w:t[^>]*>`) — the naive version misidentifies `<w:tab/>` as a `<w:t...>` opening tag (`[^>]*` greedily consumes "ab/"), which garbles extracted text and can corrupt document.xml if used inside a run-merging script.
5. Rezip with `zip -Xr`, verify with `python3 -c "import zipfile; zipfile.ZipFile(...)"`.
6. Render to PDF and review visually before saving: `soffice --headless --convert-to pdf`, then `pdftoppm -jpeg -r 100`, then actually read/view the page images — don't declare success from XML validity alone.
7. Save both files:
   - Save to `career/resumes/targeted/` as
     `<Your_Name>_Resume_<Company>.docx` and
     `<Your Name> - Resume - <Year> - <Company>.pdf`.
   - For distinct roles at the same company, suffix the filename (e.g. `<Your_Name>_Resume_<Company>_<Team>.docx`).
8. **Hash-verify after copying into a cloud-synced folder** (OneDrive, Dropbox) — `cp` into this folder has silently corrupted a `.docx` at least once (matching file size, invalid zip). Always re-run md5sum on source vs. destination after copying, and re-copy if they don't match. Also re-open the destination file with `zipfile.ZipFile()` as a final integrity check.

---

# 12. Cover Letters

Cover letters should not simply repeat the resume.

They should explain:

1. Why this role makes sense.
2. Why the user's experience is relevant.
3. What specific value the user could bring.
4. Why the company/role is interesting when there is a credible reason.

Avoid:

- Generic enthusiasm
- "I am excited to apply..."
- Repeating every resume bullet
- Excessive flattery
- Claims about company culture that aren't substantiated
- AI-generated corporate language

Keep them concise unless the role specifically calls for a longer letter.

See **`career/templates/cover-letter.md`** for the fuller checklist and gap-
handling guidance for cover letters specifically.

---

# 13. Recruiter / Outreach

Networking and recruiter messages should be:

- Short
- Human
- Direct
- Specific
- Low-pressure

Do not write them like cover letters.

Prioritize:

- Existing relationship
- Relevant experience
- Why the specific role is interesting
- Simple request

See **`career/templates/cold-outreach.md`** for the saved reference message
and structural pattern used for direct outreach to a named hiring manager,
and **`career/templates/recruiter-message.md`** for general recruiter/
networking message guidelines.

---

# 14. Interview Preparation

## 14.1 Preparation

For interview preparation, use the target job description and the exact resume
submitted.

Build preparation around:

### Career story
- Tell me about yourself.
- Why are you looking?
- Why this company?
- Why this role?

### Experience
- Most relevant accomplishments
- Leadership examples
- Difficult stakeholder situations
- Failure / learning
- Ambiguity
- Transformation
- Commercial impact
- Data / analytics
- Team management

### Role-specific
Map likely questions to the job description.

### STAR examples

Maintain a reusable bank of:

- Situation
- Task
- Action
- Result
- Key lesson

Never invent interview examples — draw them from `career/career-evidence.md`.

## 14.2 Interview Feedback Loop

After an interview, capture:

- Questions asked
- Questions that were difficult
- Strong answers
- Weak answers
- Missing examples
- Hiring-manager concerns
- New information about the role
- Company information
- Next steps

Use this information to improve future applications and interview preparation.

Do not automatically modify `career/candidate-profile.md` based on an
interviewer's opinion.

---

# 15. Application Tracking

## 15.1 Tracker Fields

Maintain an application tracker where practical.

Recommended fields:

- Company
- Role
- Location
- Job URL
- Date discovered
- Date applied
- Source
- Status
- Recruiter
- Hiring manager
- Resume version
- Positioning track
- Fit score
- Key strengths
- Key gaps
- Interview stages
- Interview dates
- Next action
- Next action date
- Compensation
- Notes
- Outcome

Statuses:

DISCOVERED
INTERESTED
APPLIED
RECRUITER_SCREEN
HIRING_MANAGER
INTERVIEW
FINAL_ROUND
OFFER
REJECTED
WITHDRAWN
ON_HOLD

Never lose the exact resume version used for an application.

**The running log lives in `career/applications/applications.csv`** —
append a row every time a new JD comes in, whether or not a resume was
built. The columns are `company, role, fit_score, scale, resume_built,
status, next_step, contacts, updated, date_applied, furthest_stage,
source_url, folder`. `date_applied` (YYYY-MM-DD) and `furthest_stage`
(none / screen / interview / final / offer, only ever moving forward) feed
`career/applications/calibrate.py`, which reports whether fit scores predict
real outcomes (the `application-outcomes` skill). `source_url` lets
`career/applications/check_postings.py` check the posting is still open. `status` is one of Lead, Applied,
Interviewing, Offer, Closed, Passed; leave it empty to infer it from
`resume_built` (a built resume counts as Applied). When the user reports
progress on a role, update its `status` / `next_step` / `contacts` /
`updated` cells. Quote any value that contains a comma.

The Job Hunt HQ tracker page is built from this file by
`career/applications/build_tracker.py` and published as an Artifact by the
`update-tracker` skill — run that skill after changing the CSV.

## 15.2 Application Folder Structure

Prefer a structure similar to:

career/
    candidate-profile.md
    career-evidence.md
    gaps.md
    resume-mapping.md

    applications/
        applications.csv
        Company_Role/
            job-description.md
            interview-prep.md
            notes.md

    templates/
        cold-outreach.md
        recruiter-message.md
        cover-letter.md

    resumes/
        master/
        targeted/

**Status:** in use. Each scored role gets a folder
(`career/applications/<Company>_<Role>/`, recorded in the `folder` column)
holding `job-description.md` (saved when the JD is scored), and later
`interview-prep.md` (the `interview-prep` skill) and `notes.md` (interview
feedback).

---

# Final QA Checklist

Before declaring a resume ready to submit, confirm:

## Accuracy
- [ ] Company names correct
- [ ] Titles correct
- [ ] Dates correct
- [ ] Locations correct
- [ ] Education correct
- [ ] Metrics supported
- [ ] No invented claims

## Relevance
- [ ] Target role understood
- [ ] Top hiring signals identified
- [ ] Strongest evidence prioritized
- [ ] Important keywords naturally included
- [ ] Low-relevance material reduced

## Writing
- [ ] Clear
- [ ] Concise
- [ ] Authentic
- [ ] No AI clichés
- [ ] No excessive jargon
- [ ] Consistent tense
- [ ] Consistent punctuation
- [ ] No repetitive bullets

## ATS
- [ ] Single-column unless intentionally overridden
- [ ] No important information in graphics
- [ ] Searchable text
- [ ] Conventional headings
- [ ] No hidden keywords

## Visual
- [ ] Correct page count
- [ ] No awkward page breaks
- [ ] No orphan headings
- [ ] Consistent spacing
- [ ] Good white space
- [ ] No clipping or overflow
- [ ] Visually inspected after rendering

## Application
- [ ] Correct company
- [ ] Correct role
- [ ] Correct resume version
- [ ] Job description archived
- [ ] Fit analysis saved
- [ ] Application tracker updated (`career/applications/applications.csv`)
