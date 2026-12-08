---
title: "Document Title"
subtitle: "One sentence that says what this document covers"
author: "Team or writer name"
date: "<date, e.g. 1 October 2026>"
lang: en-US
# Code reference at the time of writing, so it is clear when the document needs an update.
commit: "<git rev-parse --short HEAD>"
# DOCX cover (optional; empty lines are not shown):
organization: ""
prepared_for: ""
version: "1.0"
status: "Draft"
reviewer: ""
---

# Summary

Three to five sentences for a reader who has one minute. Say what this is,
what it is for, and the one thing they most need to know.

# Who This Is For

Name the readers (for example: leadership, the business team, partners) and
what they will be able to do after reading.

# The Big Picture

Describe the system the way you would to a new colleague. An everyday
comparison is welcome, for example: *"This page is like the notice board in
the office lobby. Anyone can read it, but nobody can change what is on it from
there."*

If helpful, add a left-to-right Mermaid diagram with elbowed arrows or an
icon-annotated folder tree block.

# How It Works

Go step by step, from the user's point of view.

1. The user opens the page …
2. The system fetches data from …
3. The result is shown as …

# Where the Data Comes From

| Information shown | Data source | How often it is updated |
|---|---|---|
| Example: orders today | Ordering system | Every time the page is opened |

# What It Means for the Business

Tie the feature to a real benefit: which decision gets easier, which risk gets
smaller, which job gets faster.

# Limits and Things to Watch

- What the system cannot do yet.
- Conditions that can make data missing or late.
- Anything still *(to be confirmed by the technical team)*.

# Key Terms

| Term | What it means in everyday words |
|---|---|
| API | The channel an application uses to ask another system for data, like a service counter. |

# Technical Appendix

*This section is for the technical team. Business readers can skip it.*

- File references: `path/to/file` (line …)
- Other technical notes that support the document.

Write source code excerpts, CLI commands, and configuration or payload snippets here
inside language-tagged fenced code blocks:

```bash
# Example CLI command or source excerpt for this topic
```
