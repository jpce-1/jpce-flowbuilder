# Starter nodes (triggers) and Respond to Webhook

Parameter names below come from n8n's published node code for n8n 3.0.0 and 3.5.5. Only set what the request needs.

## Contents
- Manual Trigger
- Schedule Trigger
- Webhook
- Respond to Webhook
- Gmail Trigger and Chat Trigger (pointers)

## Manual Trigger: `n8n-nodes-base.manualTrigger`, typeVersion 1

Runs when the person clicks "Execute workflow". Only one per workflow.

```json
{ "parameters": {}, "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1 }
```

Use it when no start is named and the request is a one-off job, or alongside nothing else for testing.

## Schedule Trigger: `n8n-nodes-base.scheduleTrigger`, typeVersion 1.4

`parameters.rule.interval` is a list; each entry is one schedule. `field` picks the unit.

| field | Extra keys |
|---|---|
| `"seconds"` | `secondsInterval` (default 30) |
| `"minutes"` | `minutesInterval` (default 5) |
| `"hours"` | `hoursInterval` (default 1), `triggerAtMinute` (0–59) |
| `"days"` | `daysInterval` (default 1), `triggerAtHour` (0–23), `triggerAtMinute` |
| `"weeks"` | `weeksInterval` (default 1), `triggerAtDay` (list of weekday numbers), `triggerAtHour`, `triggerAtMinute` |
| `"months"` | `monthsInterval` (default 1), `triggerAtDayOfMonth` (1–31), `triggerAtHour`, `triggerAtMinute` |
| `"cronExpression"` | `expression`, e.g. `"0 9 * * 1"` |

Weekday numbers: Sunday 0, Monday 1, Tuesday 2, Wednesday 3, Thursday 4, Friday 5, Saturday 6. `triggerAtHour` is 24-hour (9 = 9am, 17 = 5pm).

Every Monday at 9:00:

```json
"parameters": {
  "rule": { "interval": [ { "field": "weeks", "triggerAtDay": [1], "triggerAtHour": 9 } ] }
}
```

Every day at 8:30:

```json
"parameters": {
  "rule": { "interval": [ { "field": "days", "triggerAtHour": 8, "triggerAtMinute": 30 } ] }
}
```

Every 15 minutes:

```json
"parameters": { "rule": { "interval": [ { "field": "minutes", "minutesInterval": 15 } ] } }
```

Times use the workflow's `settings.timezone`, or the n8n instance's zone if that is not set. A scheduled workflow only runs on its own after the person **publishes** it.

Never use the removed Cron or Interval nodes; this node replaces both.

## Webhook: `n8n-nodes-base.webhook`, typeVersion 2.2

Starts the workflow when something calls its URL. Needs a fresh UUID in the node's top-level `webhookId` field.

| Parameter | Values |
|---|---|
| `httpMethod` | `"GET"` (default), `"POST"`, `"PUT"`, `"PATCH"`, `"DELETE"`, `"HEAD"` |
| `path` | URL path, e.g. `"new-signup"`. Lowercase, hyphens, no leading slash. |
| `authentication` | `"none"` (default), `"headerAuth"`, `"basicAuth"`, `"jwtAuth"`. Use `"headerAuth"` when the workflow sends email, writes data or calls an API with anything other than GET (see SKILL.md, safety rules). Each needs a credential picked in n8n. |
| `responseMode` | `"onReceived"` (reply at once, default), `"lastNode"` (reply with the last node's data), `"responseNode"` (reply with a Respond to Webhook node) |
| `options` | `{}` usually |

```json
{
  "parameters": { "httpMethod": "POST", "path": "new-signup", "options": {} },
  "type": "n8n-nodes-base.webhook",
  "typeVersion": 2.2,
  "webhookId": "PUT-A-FRESH-UUID-HERE"
}
```

Locked with a header (the caller must send the header and value set in the Header Auth credential):

```json
"parameters": { "httpMethod": "POST", "path": "new-signup", "authentication": "headerAuth", "options": {} }
```

Hand-over line: "In *Receive signup*, create a Header Auth credential, e.g. Name = `X-Webhook-Key`, Value = a long random string, and send that header from whatever calls this URL."

Incoming data: `$json.body` (POST body), `$json.query` (URL `?a=1`), `$json.headers`, `$json.params`.

Forms usually POST; a quick test from a browser is a GET with query values. When the request says "a link that takes X", accept both styles in the expressions, e.g. `$json.query.number ?? $json.body.number`.

Hand-over note: n8n gives a **Test URL** (works while "Listen for test event" is on) and a **Production URL** (works after the workflow is published).

## Respond to Webhook: `n8n-nodes-base.respondToWebhook`, typeVersion 1.5

Only works when the Webhook's `responseMode` is `"responseNode"`.

| Parameter | Values |
|---|---|
| `respondWith` | `"firstIncomingItem"` (default), `"allIncomingItems"`, `"json"`, `"text"`, `"noData"`, `"redirect"`, `"binary"`, `"jwt"` |
| `responseBody` | for `json` or `text`: the body, usually an expression |
| `redirectURL` | for `redirect` |
| `options.responseCode` | e.g. `201`; default 200 |

```json
"parameters": {
  "respondWith": "json",
  "responseBody": "={{ { \"result\": $json.result } }}",
  "options": {}
}
```

## Gmail Trigger and Chat Trigger

- Gmail Trigger ("when a new email arrives"): see [nodes-google.md](nodes-google.md).
- Chat Trigger ("a chatbot"): see [nodes-ai.md](nodes-ai.md).
