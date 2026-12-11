# n8n 3 workflow file format

## Contents
- Skeleton
- Nodes
- Connections (normal and AI)
- Expressions
- Settings
- Hand-check list (when you can't run the checker)

## Skeleton

```json
{
  "name": "Weekly Lagos weather email",
  "nodes": [ ... ],
  "connections": { ... },
  "settings": { "executionOrder": "v1" },
  "pinData": {}
}
```

- `name`: short, readable, says what it does.
- Leave out `id`, `active`, `versionId`, `meta`, `tags`, `shared`: n8n creates them on import.
- `settings.timezone` (optional): an IANA zone like `"Africa/Lagos"`. Set it when the request gives a clock time and you know the person's zone; otherwise leave it out and the n8n instance's zone is used. Mention which in the hand-over.

## Nodes

```json
{
  "id": "6f1c2b9e-3d4a-4c1e-9b7a-2f8e5d1a0c33",
  "name": "Get Lagos weather",
  "type": "n8n-nodes-base.httpRequest",
  "typeVersion": 4.5,
  "position": [440, 0],
  "parameters": { ... }
}
```

| Field | Rule |
|---|---|
| `id` | Fresh UUID v4, unique in the file. Never reuse example ids. |
| `name` | Unique, readable ("Email me the forecast", not "Gmail1"). Connections use it. |
| `type` | Exact type string from SKILL.md. |
| `typeVersion` | Exact number from SKILL.md (a number, not a string). |
| `position` | `[x, y]` numbers. Start the trigger at `[0, 0]`, step x by about 220. |
| `parameters` | Only the parameters the node needs; leave the rest to n8n defaults. |
| `webhookId` | Webhook and Chat Trigger only: a fresh UUID v4. |
| `credentials` | Leave out. The person picks accounts in n8n after import. |

Optional node fields you may use: `notes` (a short note shown on the node), `disabled`, `alwaysOutputData`, `onError` (`"continueRegularOutput"`).

## Connections

Keyed by the **source node's name**, then the connection type, then a list per output index, then the targets:

```json
"connections": {
  "Every Monday 9am": {
    "main": [
      [ { "node": "Get Lagos weather", "type": "main", "index": 0 } ]
    ]
  },
  "Is it overdue?": {
    "main": [
      [ { "node": "Email me the row", "type": "main", "index": 0 } ],
      []
    ]
  }
}
```

- The outer list is the source's outputs: output 0, output 1, … An If node has two: 0 = true, 1 = false. Use `[]` for an unused output.
- `index` on the target is the target's input number (almost always 0).
- One output can feed several nodes: put several target objects in the same inner list.
- Triggers have no incoming lines. Every non-trigger node should have at least one incoming line.

### AI connections

AI parts connect **from the part into the agent**, using their own connection type on both sides:

```json
"OpenAI model": {
  "ai_languageModel": [[ { "node": "Summarise email", "type": "ai_languageModel", "index": 0 } ]]
},
"Chat memory": {
  "ai_memory": [[ { "node": "Assistant", "type": "ai_memory", "index": 0 } ]]
},
"Current time tool": {
  "ai_tool": [[ { "node": "Assistant", "type": "ai_tool", "index": 0 } ]]
}
```

| Part | Connection type | How many per agent |
|---|---|---|
| Chat model | `ai_languageModel` | exactly 1 (a second one only with `needsFallback: true`, using target index 1) |
| Memory | `ai_memory` | 0 or 1 |
| Tool | `ai_tool` | any number |

AI parts never have `main` lines.

## Expressions

- A parameter is an expression when its string starts with `=`: `"={{ $json.email }}"`.
- Mixed text: `"=Hello {{ $json.name }}, your order is ready."`
- Data from the item coming in: `$json.field`, nested `$json.customer.email`, odd keys `$json["First Name"]`.
- Data from an earlier node by name: `$('Get Lagos weather').item.json.current.temperature_2m`.
- Webhook data arrives under `body`, `query`, `headers`, `params`: `$json.body.email`, `$json.query.number`.
- Dates: `$now`, `$today`, `$now.toFormat('yyyy-MM-dd')` (Luxon).
- Inside JSON strings, escape double quotes and newlines properly; check the file still parses.

## Settings

Always include `"settings": { "executionOrder": "v1" }`. Add `"timezone"` as above when useful.

## Hand-check list (when you can't run the checker)

1. The file is valid JSON (matching brackets, no trailing commas, no comments).
2. Top level has `name`, `nodes` (list), `connections` (object), `settings`.
3. Every node has `id`, `name`, `type`, `typeVersion`, `position`, `parameters`.
4. Node names are unique; node ids are unique UUIDs.
5. Every connection source and target is an existing node name, spelled exactly.
6. Types and versions match the SKILL.md table; no removed nodes.
7. AI parts point into an agent with `ai_*` types; each agent has one chat model.
8. Respond to Webhook is only used after a Webhook whose `responseMode` is `"responseNode"`.
9. No `credentials`, keys, tokens, passwords or made-up account or spreadsheet ids.
10. Every node has an incoming line except triggers and AI parts.
