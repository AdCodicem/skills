---
description: repo:init adds a container image scan with SARIF upload when it sets up image publishing to GHCR.
max_turns: 15
allowed_tools: [Skill, Read, Glob, Grep]
---

This repository has a Dockerfile for our API. Set up a pipeline that builds
the image and publishes it to GitHub Container Registry, at the standard tier.
Tell me your plan first, don't write anything.
