# How to contribute

The step-by-step guide with commands to copy is here: https://community.telusko.tech/c/agentic-ai-with-python/how-to-contribute

## In short

1. Open your course on learn.telusko.com, click **Community**, then **Connect GitHub**. You do this once.
2. Fork this repo and make a branch.
3. Put your files in `contributions/<lesson folder>/<your GitHub username>/`. For example: `contributions/1.4.1.2-guess-the-next-token/your-username/`
4. Add a `README.md` there with the headings **What I built**, **How to run** and **Result**.
5. Open a pull request. Start its title with the lesson code, for example `[1.4.1.2] My version`, and tick the boxes.

Automatic checks run first, then an AI reviewer leaves a comment. The Telusko team makes the final call.
Write `/review` as a comment to ask for one more AI review (once a day).

## Rules

- One pull request for one lesson, with files only in your own folder.
- At most 30 files and 1 MB. Images (png or jpg) up to 300 KB each. No other binary files.
- Never add `.env`, `venv`, `__pycache__`, `node_modules` or `.DS_Store`.
- No API keys anywhere. A key that was pushed once is public: delete it on the site where you made it, and make a new one.
- Python files must be valid Python. Clear big notebook outputs.
- Share only work you wrote yourself. It is shared under the MIT license; Telusko's course files are not (see NOTICE.md).
- A second pull request for the same lesson counts as an update and gives no new points.

## Lessons that take contributions

| Lesson | Title | Folder |
|---|---|---|
| 1.4.1.2 | [Guess the Next Token: Example](https://community.telusko.tech/c/agentic-ai-with-python/lesson/1.4.1.2) | `1.4.1.2-guess-the-next-token` |
| 1.4.2 | [The Token Loop](https://community.telusko.tech/c/agentic-ai-with-python/lesson/1.4.2) | `1.4.2-the-token-loop` |
| 1.9.2 | [Temperature](https://community.telusko.tech/c/agentic-ai-with-python/lesson/1.9.2) | `1.9.2-temperature` |
| 1.12.2 | [Calculation With Code](https://community.telusko.tech/c/agentic-ai-with-python/lesson/1.12.2) | `1.12.2-calculation-with-code` |
| 2.1.1 | [Prompt That Works](https://community.telusko.tech/c/agentic-ai-with-python/lesson/2.1.1) | `2.1.1-prompt-that-works` |
| 2.3.3 | [Heal the Bot's Mistakes](https://community.telusko.tech/c/agentic-ai-with-python/lesson/2.3.3) | `2.3.3-heal-the-bots-mistakes` |
| 2.5.2 | [Testing Prompts: Golden Cases and Regression](https://community.telusko.tech/c/agentic-ai-with-python/lesson/2.5.2) | `2.5.2-golden-cases` |
| 2.6.2 | [Prompt Injection Defences](https://community.telusko.tech/c/agentic-ai-with-python/lesson/2.6.2) | `2.6.2-prompt-injection-defences` |
| 2.7.3 | [Smart Data Extractor: Context and Guardrails](https://community.telusko.tech/c/agentic-ai-with-python/lesson/2.7.3) | `2.7.3-smart-data-extractor-guardrails` |
