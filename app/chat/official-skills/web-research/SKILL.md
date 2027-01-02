---
name: web-research
description: In-depth web research on a question, checked against several sources, with links
---
# Web research

1. Split the question into 1–3 search queries (in English, and in the user's language if that helps).
2. Call `web_search` for each query.
3. Pick the 2–4 most reliable sources (official sites, documentation, major media, Wikipedia) and read them with `fetch_url`.
4. If the sources contradict each other, say so and state who claims what.
5. Answer in the user's language: a short conclusion first, then the details, and a list of source links at the end.
