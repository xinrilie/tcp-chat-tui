# Chat TCP Demo PPT Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Create a 10-slide Indonesian PowerPoint demo of the TCP chat project with concise explanations, source snippets, and tested output.

**Architecture:** Use the installed PowerPoint application through minimized COM automation because this session has no Spaces creation tool, workspace-dependency loader, or Artifact Tool module. Keep the deck editable with native PowerPoint text and shapes; render slide previews for visual inspection.

**Tech Stack:** PowerShell, Microsoft PowerPoint COM, native PowerPoint shapes and text.

**Spec:** `docs/superpowers/specs/2026-12-06-chat-tcp-demo-ppt-design.md`

## Global Constraints

- Exactly 10 slides, including a cover.
- All slide copy is in Indonesian.
- Include concise explanations, source snippets, and outputs or observable behavior.
- Use Ariel and Bowo in examples, including the exact requested chat messages.
- Keep the deck within the project's chat TCP and multiplexing scope; identify omitted course topics.
- Do not modify project application code.

## Review Focus

- Source snippets match the current code and remain readable at presentation size.
- Output text reports observed checks accurately and distinguishes terminal checks from pytest results.
- File-transfer slides show both successful completion and rejection of incomplete data.
- Slide count, visual fit, and PPTX open/render integrity are verified.

---

### Task 1: Build the editable PowerPoint

**Files:**
- Create: `dist/Demo_Chat_TCP_Ujian.pptx`
- Temporary: PowerShell builder and slide renders under a private temporary directory; remove after inspection.
- Sources: `server/main.py`, `server/core/multiplexer.py`, `shared/protocol.py`, `client/main.py`, and verified terminal/test output.

**Interfaces:**
- Consumes: the approved outline and exact test/terminal outputs.
- Produces: one editable 16:9 PPTX with 10 slides and readable code/output panels.

- [ ] Create the 10 slides using native PowerPoint shapes and text.
- [ ] Add the source excerpt and output/example to the relevant technical slides.
- [ ] Save the PPTX to the specified output path.

### Task 2: Render and inspect

**Files:**
- Inspect: `dist/Demo_Chat_TCP_Ujian.pptx`
- Temporary: rendered PNGs and validation files in the private temporary directory.

**Interfaces:**
- Consumes: the saved PPTX from Task 1.
- Produces: verified 10-slide deck with no clipped or unreadable content.

- [ ] Render all slides to PNG.
- [ ] Inspect each slide and repair any clipping, overlap, or incorrect source/output text.
- [ ] Confirm the final PPTX opens and the 10-slide count matches the design.
