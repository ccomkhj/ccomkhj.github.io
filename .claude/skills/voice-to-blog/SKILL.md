---
name: voice-to-blog
description: "Turn Huijo's dictated, rambling thoughts (often from voice mode) into a draft post in _posts/. Use whenever Huijo says he wants to write a blog/post about something and then talks it through, pastes a long spoken-style monologue, or asks to 'turn this into a post', even without the word 'blog'."
---

The dictation is the source: his ideas, examples, and order. You add structure and clarity,
not content. Tag and provenance rules: `AGENTS.md`.

1. **Ask 1–2 questions, then wait.** Only what changes the draft and only he knows: the
   one idea the post is about (dictation wanders; a post needs a spine), the title, a
   half-remembered name or number. Decide tags, file name, and structure yourself.

2. **Draft** `_posts/YYYY-MM-DD-CamelCaseTitle.md`. Copy the front-matter shape and voice from
   1–2 recent `ai_researched: false` posts. Set `ai_researched: false`.
   - Keep his points that serve the spine, in his order, under a few sentence-case `##`.
   - Keep his asides and doubts. Add no facts he didn't say.
   - Fix misspoken technical terms lightly.

3. **Humanize** the body with the `humanizer` skill, using those posts as the voice sample.

4. **Check** `just check-posts` for the new file only.

5. **Report** tersely: path, tags + reason, term fixes, points cut, claims to verify
   (numbers, names, anything past your cutoff). Don't commit.
