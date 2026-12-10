<a href="https://akshit9162.github.io">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/header-dark.svg">
    <img alt="Akshit Gupta: I build the tools that make AI agents safe to change" src="assets/header-light.svg" width="100%">
  </picture>
</a>

I build agent infrastructure: deploy gates, RL environments and evals. Electrical engineering at BITS Pilani Hyderabad.

### Things I've built

- **[Tidegate](https://github.com/akshit9162/tidegate)**: a deploy gate for AI agents. Every deploy replays real inputs on the new and the live version, and it goes live only if it does no worse. **12 versions** of my PR agent deployed through it. On [npm](https://www.npmjs.com/package/tidegate).
- **[skillscout](https://github.com/akshit9162/skillscout)**: a weekly index of **32,895 agent skills**, scored on your machine for each kind of work, scanned before install.
- **[gst-env](https://github.com/akshit9162/gst-env-core)**: an RL environment for India's GSTR-3B tax filing, graded on the outcome. Doing nothing or guessing scores **0**; the best open-weight model passes **53%**.
- **[Rayo](https://github.com/akshit9162/rayo)**: a search engine for the open agentic web. It crawls **294 agent networks** daily and ranks them on evidence.
- **[logkv](https://github.com/akshit9162/logkv)** and **[raftkv](https://github.com/akshit9162/raftkv)**: a crash-safe key-value store in C++20, and Raft from scratch in Go. **0 acknowledged writes lost** under `kill -9` in both.
- **[fourtheye](https://github.com/akshit9162/fourtheye)**: listeners for AI agents. It watches email, GitHub, feeds and APIs and wakes the agent when something it cares about happens.

### Merged upstream

- **[GitNexus](https://github.com/abhigyanpatwari/GitNexus)**: `detect_changes` maps each diff hunk on the side of the diff the index holds, so deleted functions are no longer missed ([#4148](https://github.com/abhigyanpatwari/GitNexus/pull/4148)).
- **Mozilla [Otari](https://github.com/mozilla-ai/otari)**: guardrail headers on streamed responses ([#2994](https://github.com/mozilla-ai/otari/pull/2994)), a clear error for blocked web access ([#3056](https://github.com/mozilla-ai/otari/pull/3056)), the guardrail error code documented ([#3454](https://github.com/mozilla-ai/otari/pull/3454)).
- **Cognizant [agentic-web](https://github.com/cognizant-ai-labs/agentic-web)**: sites can pay for their own default router ([#55](https://github.com/cognizant-ai-labs/agentic-web/pull/55)), owners confirm each public read ([#83](https://github.com/cognizant-ai-labs/agentic-web/pull/83)).
- **OWASP [GenAI Red Team Lab](https://github.com/GenAI-Security-Project/GenAI-Red-Team-Lab)**: a lab where a poisoned SKILL.md hijacks a coding agent ([#109](https://github.com/GenAI-Security-Project/GenAI-Red-Team-Lab/pull/109)).

---

[akshit9162.github.io](https://akshit9162.github.io) · [LinkedIn](https://www.linkedin.com/in/akshit-gupta-a3b645278) · [X](https://x.com/aksh7ttt)
