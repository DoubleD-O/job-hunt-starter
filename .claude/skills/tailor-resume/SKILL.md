---
name: tailor-resume
description: Use whenever a job description is pasted or referenced and the user wants their resume/cover letter assessed or tailored against it. Fit-scores the JD against the master career profile, then follows the project's standing auto-build/ask-first threshold before producing a tailored resume.
---

This wraps the standing workflow already defined in `CLAUDE.md` — read that file for the actual rules (fit-scoring rubric § 6, resume writing rules § 9, ATS rules § 10, cover letter rules § 12). This skill is the checklist for *when* to do what, not a restatement of the rules.

1. **Read the job description** the user pasted or linked.
2. **Score fit 0–100** (`CLAUDE.md` § 6, including the self-challenge step) against `career/candidate-profile.md`, `career/career-evidence.md`, and `career/gaps.md` — same rigor every time, flag real gaps rather than papering over them (`CLAUDE.md` § 2.1 Accuracy Above All Else).
3. **Branch on the overall score:**
   - **>= 70**: automatically build the tailored resume as both `.docx` and `.pdf` without waiting to be asked separately — this is the standing instruction, not optional.
   - **< 70**: report the score and reasoning first; only build the resume if the user confirms they want to proceed.
4. **Save new tailored resumes to `career/resumes/targeted/`** using the naming convention in `CLAUDE.md` § 11.3: `<Your_Name>_Resume_<Company>.docx` and `<Your Name> - Resume - <Year> - <Company>.pdf`.
5. **Never invent** employers, titles, dates, metrics, or scope not evidenced in `career/career-evidence.md` — use `[METRIC NEEDED]` rather than estimating.
6. **Log the application** in `career/applications/applications.csv` if the user confirms they're applying, and update `career/resume-mapping.md` if this resume establishes a new archetype worth reusing. Then run the `update-tracker` skill so the Job Hunt HQ page reflects it.

If a tailored cover letter or outreach message is also wanted, use the matching template in `career/templates/` and the rules in `CLAUDE.md` § 12–13.
