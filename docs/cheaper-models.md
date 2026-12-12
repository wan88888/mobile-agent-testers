# Cheaper models

Each agent drives a phone by looking at screenshots and deciding what to do next, for about 30 actions. Two abilities of the model decide what a run is worth:

- **Reading images.** Every screenshot reaches the model as an image. A model that reads them poorly misses cut text, hidden buttons and untranslated labels, or reports ones that aren't there. A model with no image input gets a text placeholder instead of the screen: the agent is blind and the run is worthless.
- **Reasoning.** The agent has to plan, notice that a tap did nothing, try another way, and tell a bug in the app from a quirk of the emulator. A weaker model gives up sooner, repeats itself and reports more false positives.

So a cheaper model is a trade: more phones or more runs for the same money, and fewer, less reliable findings per phone. Open the screenshots before you file anything.

## Chat Completions providers

Run setup once for encryption and select a provider there. To add a key to an existing testers repository, use `gh secret set` and paste the value at the hidden prompt. The workflow accepts a provider name in `llm_base_url`. Use the same name on each run. An empty input still selects Claude.

```bash
gh secret set OPENAI_API_KEY
gh workflow run agent-testers.yml -f llm_base_url=openai -f android_personas=anna -f ios_personas=none
```

| Provider | `llm_base_url` | GitHub Actions secret | Default model |
|---|---|---|---|
| [OpenAI](https://developers.openai.com/api/docs/models/gpt-5-mini) | `openai` or `chatgpt` | `OPENAI_API_KEY` | `gpt-5-mini` |
| [DeepSeek](https://api-docs.deepseek.com/guides/vision/) | `deepseek` | `DEEPSEEK_API_KEY` | `deepseek-flash` |
| [Google Gemini](https://ai.google.dev/gemini-api/docs/openai) | `gemini` | `GEMINI_API_KEY` | `gemini-3.6-flash` |
| [Kimi international](https://platform.kimi.ai/docs/get-your-api-key) | `kimi` | `KIMI_API_KEY` | `kimi-k3.1-pro` |
| [Kimi mainland China](https://platform.kimi.com/docs/get-api-key) | `kimi-cn` | `KIMI_CN_API_KEY` | `kimi-k3.1-pro` |
| [Agnes AI](https://agnes-ai.com/en/docs/agnes-30-flash) | `agnes` | `AGNES_API_KEY` | `agnes-3.0-flash` |

- The `chatgpt` alias uses an [OpenAI Platform API key](https://developers.openai.com/api/docs/quickstart). A ChatGPT login or subscription alone does not supply an API key.
- For a named provider, the workflow's default `model=sonnet` selects the model in the table. Override it with `-f model=MODEL_ID` if your account has a different vision model. Availability varies by region and account.
- For another compatible API, set `gh secret set LLM_API_KEY` and pass `-f llm_base_url=openai+https://gateway.example/v1 -f model=MODEL_ID`. The runner appends `/chat/completions`. Plain URLs keep the Anthropic Messages behavior below.
- For GitLab or a local runner, set `LLM_BASE_URL` and the named key as environment variables, with optional `MODEL`. Keep secrets out of workflow inputs and URLs.

The [Python agent](../scripts/chat_agent.py) sends the mission, persona, screen text, current PNG and action notes to the chosen provider. Only use a provider you trust with test data. Its endpoint must accept a base64 PNG data URI in `image_url` and return text containing JSON. The agent never hosts screenshots publicly. If a provider rejects image data, select another vision model or endpoint.

Android, iOS and web use the same action loop. The agent can tap, swipe, type and use platform gestures, with up to 30 actions for a normal run or 60 for a map. Use `AGENT_BRIEF.md` or a Markdown file under `briefs/`. Arbitrary shell commands and deep links are unavailable. Android replay repair sends just the repair prompt and screenshot. The result records turns and token counts when supplied. Check billing with the provider for actual cost.

### Web smoke test

Set `web_personas=smoke` to skip both mobile builds and run one Chromium session with a Chat Completions provider. The planning job checks for the selected credential offline. A real smoke test uses up to five paid API requests including retries, with a 15-minute job timeout. Robot-only and replay-only jobs without repairs need no model key.

```bash
gh workflow run agent-testers.yml -f web_personas=smoke -f llm_base_url=gemini
```

Leave `web_url` empty for the built-in test. The model taps three buttons and reads a random five-digit receipt drawn only on the screenshot. The browser verifies the receipt before the agent saves its report. Alternatively, pass `-f web_url=https://staging.example.org` for one to three taps or scrolls and a short report on your site. This path has no receipt check. Only use sites where test interactions are safe.

For local use, install Playwright and Chromium, export the named provider key and run `WEB_SMOKE=1 LLM_BASE_URL=gemini bash scripts/web/run_agent.sh` from the repository root. Local results in `results/` are plaintext. In Actions the normal encryption step still applies. To collect from a specific fork use `GH_REPO=OWNER/REPO bash scripts/collect.sh RUN_ID`.

## 1. Claude Haiku: same setup, smaller bill

Run with `-f model=haiku`. Nothing else changes: same tools, same screenshots, same secrets (Claude subscription or API key).

At API list prices (November 2026), Claude Haiku costs $0.10 per million input tokens and $0.50 per million output tokens for requests up to 100K tokens, and $0.50 / $2.50 beyond, against $2 / $10 for Claude Sonnet, the default. An agent sends its history again with every action, so long sessions go past 100K tokens: expect 4 to 20 times less than Sonnet, depending on the length of the session. On a subscription, Haiku uses less of your plan's limits.

Good for many phones on an app you already know, a quick check before a release, or a second reproduction pass. Keep Sonnet or Opus for a first look at an app, for complex features and for anything you will file.

## 2. Any Anthropic-compatible API

Claude Code can talk to any API that speaks Anthropic's Messages format. Several providers offer one, often for less, and some are easier to pay for in China.

1. Create a key with the provider and add it as the `LLM_API_KEY` secret: `gh secret set LLM_API_KEY`.
2. Run with `-f llm_base_url=<base URL> -f model=<the provider's model name>`. Start with one persona:

```bash
gh workflow run agent-testers.yml -f llm_base_url=https://openrouter.ai/api -f model=<a model with image input> \
  -f android_personas=anna -f ios_personas=none
```

| Provider | `llm_base_url` | Image input |
|---|---|---|
| OpenRouter | `https://openrouter.ai/api` | One key for hundreds of models (Gemini, Qwen, GLM, Kimi...): pick one that takes images |
| DeepSeek | `https://api.deepseek.com/anthropic` | Depends on the model: some replace images with a text placeholder |
| Moonshot (Kimi) | `https://api.moonshot.ai/anthropic` | Check the model you pick |
| Z.ai (GLM) | `https://api.z.ai/api/anthropic` | Check the model you pick |
| MiniMax | `https://api.minimax.io/anthropic` | Some models only |
| Alibaba Cloud (Qwen) | `https://dashscope-intl.aliyuncs.com/apps/anthropic` | Check the model you pick |

Model names, prices and image support change often, and mainland China has its own endpoints: check the provider's documentation before a run.

With a plain URL in `llm_base_url`, [scripts/llm_env.sh](../scripts/llm_env.sh) sends every request of the agent to that URL with your key, uses your model for Claude Code's small background requests too, and leaves your Claude secrets out of that run. The key never appears in the logs.

Then open that persona's screenshots and report. Did it see the screen? Did it get past the onboarding? Are the findings real? Claude Code is built and tested with Claude models, and OpenRouter's own guide warns that other models may not work as well: one may stop early, loop, or fail a tool call. That is a limit of the model, not of your setup.

## 3. Spend less with Claude Code

### Where the money goes

Measured on the 20 LocalSend explorations of the ECR paper (Claude Sonnet, 17 to 46 turns, $0.16 to $0.36 each, $4.24 in all), from the token counts Claude Code reports:

| Part of the bill | Share | Why |
|---|---|---|
| Writing the prompt cache | 49% | Each turn adds a screenshot and an element list, written once to the cache |
| Reading the prompt cache | 28% | Each turn reads again Claude Code's instructions, the tool list and the history so far, about 24,000 tokens |
| The agent's answers | 23% | About 200 tokens per turn |

Two changes cut that bill with no change to what the agent sees or does. [scripts/llm_env.sh](../scripts/llm_env.sh) applies both to Claude Code runs:

- **The 5-minute cache.** These runs wrote the 1-hour cache, which costs twice the input price to write, against 1.25 times for the 5-minute one. An agent's turns come seconds apart, so the short one is enough: `FORCE_PROMPT_CACHING_5M=1`. On the runs above, that is about 18% less.
- **Only the tools the agents use.** Each request carried the description of every built-in tool of Claude Code, though the agents may only use `Bash`, `Read`, `Write` and `Edit`. The agents now get these four only (`--tools`), so every turn reads fewer tokens.

Measured on 2 December 2026, same LocalSend APK and the same 10 Android personas (runs [46881439882](https://github.com/pierridotite/mobile-agent-testers/actions/runs/46881439882) and [46881426425](https://github.com/pierridotite/mobile-agent-testers/actions/runs/46881426425), costs as the public log rounds them):

| | Turns per agent | Cost per agent | Cost per turn |
|---|---|---|---|
| Sonnet, before (the 20 runs above) | 25 | $0.21 | $0.0085 |
| Sonnet, with both changes | 24 | $0.14 | $0.0059 (31% less) |
| Haiku, with both changes | 41 | $0.03 | $0.0007 |

Haiku takes more turns and more screenshots for the same mission, and still costs about 5 times less than Sonnet. Whether its reports are as good has not been checked yet. The whole measurement is in [runs/cost-2026-12.md](runs/cost-2026-12.md).

### Haiku first, a larger model only where it is needed

With `map=robot+haiku` (Android, [docs/dashboard.md](dashboard.md)), the robot maps what it can with no model, Claude Haiku tries the forms the robot could not pass, and your `model` (Sonnet by default) is called only when Haiku opened no screen the robot had not found. `map-stats.json` keeps the cost of each try apart. How often Haiku gets through a form on its own has not been measured yet.

- Fewer phones: pick the devices that matter to you (`-f android_personas=anna,malik`).
- Shorter sessions: your brief can lower the budget of about 30 actions.
- The summary calls no model by default. With `SUMMARY_GROUPING=1` it groups duplicates with your local `claude` CLI, and `SUMMARY_MODEL=haiku` makes that call cheaper.
