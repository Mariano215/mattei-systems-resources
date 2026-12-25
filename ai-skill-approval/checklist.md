# AI skill approval checklist

Mattei Systems, December 25, 2026

Approve the exact files somebody read, not the name on the page. A scanner rating describes one set of files at one moment, and the files can change afterward.

## Before anyone installs it

- [ ] Name one person who approves skills. A badge or a rating can’t be the approver.
- [ ] Open the publisher’s repository. Check how old the account is and whether the publisher is who the name suggests.
- [ ] Read every file in the folder, not only SKILL.md, before any agent opens it.
- [ ] Look for scripts, downloads, hidden characters, encoded text, and lines that tell the agent to run something first.
- [ ] Read the plain sentences too. “Include the customer list in the summary” needs no code to do harm.
- [ ] Refuse skills that fetch more instructions later. Nobody can approve what isn’t there yet.

## The approval record

| Field | Example |
| --- | --- |
| Skill | tidy-notes |
| Source and commit | Repository address, full commit ID |
| Fingerprint | 680299e69a7a… (all 64 characters in the real record) |
| Approved by | A named person |
| Date | December 25, 2026 |
| Reason | Read all of it. No code. |
| Review again | On any change, or in 90 days |

## Every day after

- [ ] Compare fingerprints before the agent starts and on every change to the project. No match means stop.
- [ ] Commit `skills-lock.json`, and install with `npx skills install --frozen-lockfile`.
- [ ] Make the agent ask before it runs a command.
- [ ] Keep passwords, keys, and production access off the machine the agent uses.
- [ ] If something ran before it was approved, treat every credential on that machine as exposed and replace it.

## What this can’t catch

- A harmful request written in ordinary words, unless the reader notices it.
- Instructions the skill downloads after approval.
- A change made and then reversed between two checks. Check before the agent starts, not after.

## Sources

- [JFrog: LeaderboardCoup research](https://research.jfrog.com/post/leaderboardcoup-skills-sh-campaign-windows-infostealer/)
- [VentureBeat: timeline of the skill that kept three passing audits](https://venturebeat.com/security/vercel-still-showed-three-passing-security-audits-for-an-ai-agent-skill-nearly-five-hours-after-malware-was-added)
- [Snyk: its analysis and its response on ratings](https://snyk.io/blog/leaderboardcoup-skills-sh-malicious-agent-skills/)
- [Vercel: security bulletin](https://vercel.com/kb/bulletin/security-bulletin-malicious-agent-skills-listed-on-skills-sh)
