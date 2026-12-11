# JPCE Flowbuilder

Describe an automation in plain English, and Claude gives you an n8n 3 workflow file you can import straight into n8n. No connection to your n8n is needed, and no passwords or API keys go into the file.

## What it does

- Builds workflows from a sentence, such as "Every Monday at 9am, email me the weather in Lagos."
- Fixes old or broken workflow files, including ones that use nodes n8n 3 removed (Function, Function Item, Item Lists, Cron, Interval, AI Agent v1).
- Checks each file with a small Python script before handing it over, where Claude can run code. The script only reads the file you give it; it makes no network calls.
- Tells you which accounts to connect in n8n, what to fill in, and how to test.

Version 1 covers manual, schedule, webhook, chat and new-Gmail starts; HTTP requests; Edit Fields, If and Code; Gmail; Google Sheets; and AI Agents with OpenAI or Gemini models, memory and code tools. Other services aren't covered yet, and Claude offers the closest thing it can build.

## Install

In Claude Code (2.1.275 or later):

```
/plugin install jpce-flowbuilder --marketplace jpce-1/jpce-flowbuilder
```

On older versions, run `/plugin marketplace add jpce-1/jpce-flowbuilder`, then `/plugin install jpce-flowbuilder@jpce-plugins`.

## How to use it

Ask in your own words, for example "Build an n8n workflow that saves every webhook submission to a Google Sheet", or paste a workflow that won't import and ask Claude to fix it. Then import the file in n8n with the ⋯ menu → Import from File.

## Limits

Made for n8n 3 only. The sample workflows pass the built-in checker but haven't yet been imported into a live n8n by the author. AI model names may need changing to ones your account can use.

This is an independent community project, not made or endorsed by n8n GmbH or Anthropic.

## License

MIT. See LICENSE.
