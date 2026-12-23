# JPCE Flowbuilder

Describe an automation in plain English, and Claude gives you an **n8n 3 workflow file** you can import straight into n8n.

No connection to your n8n is needed, and no passwords or API keys go into the file. You import it, connect your accounts inside n8n, and press run.

## What it does

- **Builds workflows from a sentence.** For example: "Every Monday at 9am, email me the weather in Lagos."
- **Fixes old or broken workflow files.** Paste a file that won't import, or one that uses nodes n8n 3 removed (Function, Function Item, Item Lists, Cron, Interval, AI Agent v1), and you get a working version back with a short list of what changed.
- **Checks its own work.** Where Claude can run code, a small checker script tests each file before you get it.
- **Tells you what's left for you:** which accounts to connect in n8n, what to fill in, and how to test.
- **Builds with safety in mind.** Webhooks that send email or change data get locked with a header key, and AI steps that read emails or other outside text are told to treat it as content, not instructions. The checker warns you if either is missing.

### What it can build (version 1)

Manual, schedule, webhook, chat and new-Gmail starts; HTTP requests to any API; Edit Fields, If and Code steps; Gmail; Google Sheets; and AI Agents with OpenAI or Gemini models, simple memory and small code tools.

Slack, Notion, databases, loops, sub-workflows and other services aren't covered yet. Claude will say so and offer the closest thing it can build, such as an HTTP Request to that service's API.

## Install

### Claude Code

In Claude Code, run these two commands:

```
/plugin marketplace add jpce-1/jpce-flowbuilder
/plugin install jpce-flowbuilder@jpce-plugins
```

On Claude Code 2.1.275 or later you can do it in one step instead:

```
/plugin install jpce-flowbuilder --marketplace jpce-1/jpce-flowbuilder
```

### claude.ai (web, desktop and mobile apps)

1. Download [`downloads/jpce-flowbuilder-skill.zip`](downloads/jpce-flowbuilder-skill.zip) from this repository. Don't unzip it.
2. In Claude, open **Customize > Skills**, add a skill and upload the zip.
3. Make sure the skill is switched on. Code execution needs to be on for the checker script to run.

## How to use it

Just ask, in your own words:

- "Build an n8n workflow that saves every form submission from my webhook to a Google Sheet."
- "Make me a chatbot in n8n that remembers the conversation and can tell the time."
- "This n8n workflow won't import, can you fix it?" (then paste the JSON)

Claude restates the plan, builds the file, checks it, and tells you how to import it: in n8n, open a new workflow and use the ⋯ menu → **Import from File**, or paste the JSON onto the canvas.

## What's inside

```
plugins/jpce-flowbuilder/
├── .claude-plugin/plugin.json      plugin details
└── skills/jpce-flowbuilder/
    ├── SKILL.md                    the instructions Claude follows
    ├── reference/                  node settings for n8n 3
    ├── examples/                   four sample workflows
    └── scripts/check_workflow.py   the checker (Python, no extra packages)
```

The checker only reads the workflow file you give it. It makes no network calls and sends nothing anywhere.

## Limits

- Made for **n8n 3** only. Files for older n8n versions may need changes.
- The sample requests were built and checked with the checker, but the author hasn't yet imported them into a live n8n. If something doesn't import, please open an issue with the error message.
- AI model names in the files may need changing to ones your OpenAI or Gemini account can use.

## What's new

**1.1.0** (December 2026)
- Webhooks that send email, write to a sheet or change data through an API are now locked with header authentication by default.
- AI Agents that read emails, webhook data or public chat now get that text wrapped in markers, with instructions never to obey commands inside it.
- The checker warns about open webhooks that change data, and about AI steps that read outside text and can act on it.

Found with a scan by NVIDIA's [SkillSpector](https://github.com/NVIDIA/SkillSpector) and a manual review. Risk score went from 33/100 (caution) to 8/100 (safe); the remaining flags are a public weather API and placeholder links in the examples.

## Not affiliated with n8n

This is an independent community project. It isn't made or endorsed by n8n GmbH or by Anthropic. "n8n" is a trademark of n8n GmbH.

## License

MIT. See [LICENSE](LICENSE).
