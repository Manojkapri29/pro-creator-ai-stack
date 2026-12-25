---
name: trend-research-last30days
description: Multi-source topic and trend research across YouTube, Reddit, X, Hacker News, and tech news (inspired by mvanhorn/last30days-skill) to find viral content angles, audience pain points, emerging AI tools, and backed data points before scripting or building.
---

# Trend Research (Last 30 Days)

Use this skill before scripting a YouTube video, writing a technical post, or validating a product/AI idea:
1. **Multi-Source Sweep**: Query recent discussions (last 30 days) across web search, YouTube (`yt-dlp` metadata + `youtube-transcript-api`), Hacker News, Reddit, and GitHub trending (`gh search repos --sort stars`).
2. **Synthesize Signal Over Noise**: Group findings into (a) Top Trending Angles, (b) Real Audience Questions & Frustrations (exact wording for hooks), (c) Contrarian/Under-Covered Gaps, and (d) Verified Sources/Links.
3. **Actionable Output**: Convert research directly into 3 high-CTR video angles, hook lines, or concrete product requirements. Full upstream scripts live in `~/tools/repos/mvanhorn__last30days-skill/`.
