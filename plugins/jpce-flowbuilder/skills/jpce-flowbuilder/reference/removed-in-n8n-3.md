# Nodes removed or changed in n8n 3, and what replaces them

n8n 3.0 became the stable release on 1 December 2026. Checked against n8n's v3.0 breaking-changes page and the node list in the published `n8n-nodes-base` and `@n8n/n8n-nodes-langchain` 3.x packages: none of the old nodes below exist there.

A workflow that still contains one of these fails when it runs, and a published workflow with one stops activating.

## Replacements

| Old node (type) | Replace with | How |
|---|---|---|
| Function (`n8n-nodes-base.function`) | Code (`n8n-nodes-base.code`, 2), mode `runOnceForAllItems` | Move the JavaScript into `jsCode`. `items` → `$input.all()`. Return value stays a list of `{ json }`. |
| Function Item (`n8n-nodes-base.functionItem`) | Code, mode `runOnceForEachItem` | `item` → `$json` (read) and `return { json: {...} }`. |
| Item Lists (`n8n-nodes-base.itemLists`) | Split Out, Aggregate, Sort, Limit, Remove Duplicates, Summarize (outside version 1) or Code | In version 1, rebuild the step as a Code node and say a dedicated node can replace it later. |
| Cron (`n8n-nodes-base.cron`) | Schedule Trigger (`n8n-nodes-base.scheduleTrigger`, 1.4) | Map each time rule to a `rule.interval` entry (see nodes-starters.md), or use `field: "cronExpression"`. |
| Interval (`n8n-nodes-base.interval`) | Schedule Trigger, 1.4 | `{ "field": "minutes", "minutesInterval": N }` (or seconds/hours). |
| Start (`n8n-nodes-base.start`) | Manual Trigger (`n8n-nodes-base.manualTrigger`, 1) | Same position and name. |
| AI Transform (`n8n-nodes-base.aiTransform`) | Code | Copy its generated code into `jsCode` if present; otherwise rewrite the logic. |
| OpenAI legacy node (`n8n-nodes-base.openAi`) | AI Agent + OpenAI chat model, or HTTP Request to the OpenAI API | For "ask the model and use the answer", an AI Agent with `promptType: "define"` is simplest. |
| AI Agent version 1 (`@n8n/n8n-nodes-langchain.agent` with typeVersion 1 to 1.9, especially with an `agent` mode other than `toolsAgent`) | AI Agent 3.1 | Drop `agent` (e.g. `conversationalAgent`, `sqlAgent`) and other old fields; keep `text`, `promptType`, `options.systemMessage`. Keep its model, memory and tool connections. |

## Old code patterns that break in n8n 3's Code node

| Old | New |
|---|---|
| `$getPairedItem(...)` | `$('Node name').item` or `.itemMatching(i)` |
| `$evaluateExpression(...)` | build the value in plain JavaScript |
| `fetch(...)`, `axios`, `require('https')` | an HTTP Request node before the Code node |
| Code that runs over 60 seconds | split the work or move it out of Code |

## Other n8n 3 changes worth mentioning when relevant

- "Import from URL" is gone: import with **Import from File** or paste the JSON.
- Gmail Trigger 1.0–1.3 behave like 1.4: drafts and sent mail no longer start runs.
- Slack credentials need a signing secret, or publishing fails.
- If and Switch with "Always Output Data" add an empty item only when every output is empty.

## Fix procedure

1. Keep the old node's `name` and `position`, so connections still match.
2. Give the new node a fresh `id`, the new `type` and `typeVersion`, and rewritten `parameters`.
3. Update any expression that read a field name the new node outputs differently.
4. Run the checker, then list for the person what you replaced and why.
