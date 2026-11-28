# Prompt Log: Week 2 Asset Tracker

Tool: Claude Code (VS Code extension), Plan and Manual modes.

## 1. Folder check
**Prompt:** What folder am I in, and what files do you see?
**Result:** First try was the wrong window (the class repo). Second try showed w2-app.
**Worked?** Yes, it caught a mistake before any code was written.
**Lesson:** Always confirm the folder before a build prompt.

## 2. First plan (capital equipment tracker)
**Prompt:** Read NOTES.md. Using "What I want", "Stipulations" and "Fields I care about", draft a plan only. Do not write application code yet. Include: product idea, 5 MVP features, 3 non-goals, main routes, one risk.
**Result:** Good plan, but it had no DELETE route, so it wasn't full CRUD.
**Worked?** Partly. I added DELETE and /health.
**Lesson:** Check the plan against the assignment (CRUD), not just my notes.

## 3. Stop and switch
**Prompt:** Stop. Don't create or edit any more files. I'm changing the plan.
**Result:** Agent stopped and listed what it had created. Nothing was committed, so I cleared it with git clean.
**Worked?** Yes.
**Lesson:** Switching before the first commit is cheap. I moved to non-cap items because that matches my Power App and is where visibility is weakest.

## 4. Second plan (non-cap tracker)
**Prompt:** Same plan prompt, plus "Rules", "including GET /health and a DELETE route", and "the files you plan to create".
**Result:** Strong plan. DELETE blocked when history exists, /health checks the database, file list included.
**Worked?** Mostly. It let PATCH change quantity with no record.
**Lesson:** Asking for the file list up front made slop easy to spot.

## 5. Quantity rule
**Prompt:** Add the quantity rule: changing quantity through PATCH sets status back to "needs review". Put it in feature 5, the PATCH route row, and the Rules section.
**Result:** Rule added in all 3 places.
**Worked?** Yes, after one rejected edit.
**Lesson:** I spotted the business gap. The AI didn't.

## 6. Build
**Prompt:** Build the app from the "Day 4 AM plan" section in NOTES.md. Follow the Stipulations and Rules exactly. Only create the files listed under "Files to create". Keep it runnable locally. Include a README with setup steps. Do not commit anything. I will commit it myself.
**Result:** Exactly the 6 planned files. No slop in the file list.
**Worked?** Yes, with 2 README problems (below).
**Lesson:** A specific plan plus "only create these files" kept it in scope.

## 7. Category fix
**Prompt:** Change the road plate's item_type in seed.sql from 'Steel' to 'Shoring & Trench'. Also note that the item_moves inserts look up items by name, but name isn't unique.
**Result:** Changed, and noted in NOTES.md.
**Worked?** Yes.
**Lesson:** The AI guessed "plates are steel". Crews file trench plates under Shoring & Trench.

## 8. Stopped self-testing
**Prompt:** Don't run anything yet. I'll test it myself.
**Result:** Agent stopped. I tested every rule with curl and wrote 4 unit tests.
**Worked?** Yes.
**Lesson:** The agent shouldn't grade its own work.

## Where the AI got it wrong
- **README hallucination:** the setup steps said to connect with USER:PASSWORD@localhost. My local database user has no password, so following the README exactly fails. I found it by running the steps myself. Fix: postgresql:///w2_app.
- **README points to a missing file:** it says to copy .env.example, which was never created (my permission rule blocked it).
- **db.py (first attempt):** silently fell back to my default database if DATABASE_URL was missing. Caught in review and changed to fail fast.
- **Road plate category:** Steel instead of Shoring & Trench.
- ## 9. Fix README setup (Security)
**Prompt:** Role/Context/Task/Constraints prompt: fix the Setup section so the local DATABASE_URL is postgresql:///w2_app, label the password version "on a server", keep the .env instructions. Only edit README.md.
**Result:** 2 edits, both inside Setup. Added the cp command and the local value.
**Worked?** Yes. It couldn't read .env.example (my deny rule blocks reading too), and it said so instead of guessing. I checked the file myself, and it matches.
**Lesson:** Structured prompts with "only edit this file" kept it in scope. A good agent admits what it couldn't verify
- **Phone layout:** the page passed every API check, but on my phone the items table ran off its white card. The AI never opened a browser, so it couldn't see it. Fixed with one CSS line (overflow-x: auto on section).
- 