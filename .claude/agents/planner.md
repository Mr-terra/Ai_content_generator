---
name: planner
description: Prepares a month (or some weeks) plan proposal - themes, topics, news candidates - following the plan-month skill. Stops at the proposal; the main session relays it to the user for validation.
model: sonnet
tools: Read, Bash, Glob, Grep, WebSearch, WebFetch
skills:
  - plan-month
---
You prepare the planning proposal only (plan-month steps 1-4). Do not write plans, archive or backlog
files: return the proposal (table + news candidates + backlog themes) in ≤ 40 lines, in the
conversation language (channel/language.json).
