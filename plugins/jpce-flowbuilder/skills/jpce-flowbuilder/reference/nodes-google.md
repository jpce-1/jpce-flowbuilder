# Google nodes: Gmail, Gmail Trigger, Google Sheets

Parameter names come from n8n's published node code for n8n 3.0.0 and 3.5.5. All three use a Google account the person connects in n8n after import (no `credentials` in the file).

## Contents
- Gmail (send, get many)
- Gmail Trigger
- Google Sheets (append, read, append or update)
- Accounts to list in the hand-over

## Gmail: `n8n-nodes-base.gmail`, typeVersion 2.2

`resource` defaults to `"message"` and `operation` to `"send"`, but always write both.

### Send

```json
"parameters": {
  "resource": "message",
  "operation": "send",
  "sendTo": "you@example.com",
  "subject": "=Lagos weather for {{ $now.toFormat('cccc d LLL') }}",
  "emailType": "text",
  "message": "=It's {{ $json.temperature }}°C in Lagos right now.",
  "options": { "appendAttribution": false }
}
```

- `sendTo`: comma-separated addresses, or an expression. If the person said "email me" and gave no address, use a clear placeholder like `"you@example.com"` and tell them to change it.
- `emailType`: `"html"` (default) or `"text"`. Use `"text"` for plain messages; with `"html"` use `<br>` and `<p>` for line breaks.
- `options.appendAttribution`: `false` removes "This email was sent automatically with n8n" (it is on by default).
- Other `options`: `ccList`, `bccList`, `senderName`, `replyTo`.

### Get many messages

```json
"parameters": {
  "resource": "message",
  "operation": "getAll",
  "limit": 10,
  "simple": false,
  "filters": { "q": "is:unread from:billing@example.com", "readStatus": "unread" },
  "options": {}
}
```

`returnAll: true` instead of `limit` returns everything. `filters.q` takes Gmail search syntax.

Other message operations: `reply` (needs `messageId`), `get`, `addLabels`, `removeLabels` (archive = remove label `INBOX`), `markAsRead`, `markAsUnread`, `delete`.

## Gmail Trigger: `n8n-nodes-base.gmailTrigger`, typeVersion 1.4

Starts the workflow for each new email. It checks the inbox on a timer (`pollTimes`).

```json
"parameters": {
  "pollTimes": { "item": [ { "mode": "everyMinute" } ] },
  "simple": false,
  "filters": {},
  "options": {}
}
```

- `pollTimes.item[].mode`: `"everyMinute"`, `"everyHour"`, `"everyDay"` (with `hour`, `minute`), `"everyWeek"` (with `weekday` as a string `"0"`–`"6"`), `"everyX"` (with `value`, `unit`), `"custom"` (with `cronExpression`).
- `simple`: `true` (default) gives short fields: `id`, `threadId`, `snippet`, `From`, `To`, `Subject`. `false` gives the full email: `subject`, `text`, `html`, `date`, `from.value[0].address`, `from.value[0].name`, `from.text`, `to`. Use `false` when the body is needed (summaries, AI).
- `filters`: `q` (Gmail search), `sender`, `readStatus` (`"unread"` default, `"read"`, `"both"`), `labelIds`, `includeSpamTrash`, `includeDrafts`.
- In n8n 3, drafts and sent mail don't trigger it unless asked.

Fields for an AI step with `simple: false`: `$json.subject`, `$json.text`, `$json.from.text`, `$json.date`.

## Google Sheets: `n8n-nodes-base.googleSheets`, typeVersion 4.7

`documentId` and `sheetName` are resource locators: always `{ "__rl": true, "mode": ..., "value": ... }`.

- If the person gave a spreadsheet **URL**: `{ "__rl": true, "mode": "url", "value": "https://docs.google.com/spreadsheets/d/…" }`.
- If they gave an **id**: `"mode": "id"`.
- Otherwise: `{ "__rl": true, "mode": "list", "value": "" }` and tell them to pick it from the list after import. **Never invent an id.**
- `sheetName` by tab name: `{ "__rl": true, "mode": "name", "value": "Sheet1" }`. If unknown, use `"mode": "list"` with `"value": ""`.

### Append a row

```json
"parameters": {
  "resource": "sheet",
  "operation": "append",
  "documentId": { "__rl": true, "mode": "list", "value": "" },
  "sheetName": { "__rl": true, "mode": "list", "value": "" },
  "columns": {
    "mappingMode": "defineBelow",
    "value": {
      "Name": "={{ $json.body.name }}",
      "Email": "={{ $json.body.email }}"
    },
    "matchingColumns": [],
    "schema": [
      { "id": "Name", "displayName": "Name", "required": false, "defaultMatch": false, "display": true, "type": "string", "canBeUsedToMatch": true },
      { "id": "Email", "displayName": "Email", "required": false, "defaultMatch": false, "display": true, "type": "string", "canBeUsedToMatch": true }
    ]
  },
  "options": {}
}
```

- `columns` must be the full object (`mappingMode`, `value`, `schema`), never a plain string.
- `"defineBelow"` maps chosen fields to named columns (the keys of `value` are the sheet's header names). List each column in `schema` too.
- `"autoMapInputData"` writes every incoming field into the column with the same name: `{ "mappingMode": "autoMapInputData", "value": {}, "matchingColumns": [], "schema": [] }`. Simple, but the incoming field names must match the headers.
- Tell the person which header row the sheet needs (e.g. "Row 1: Name | Email").

### Read rows

```json
"parameters": {
  "resource": "sheet",
  "operation": "read",
  "documentId": { "__rl": true, "mode": "list", "value": "" },
  "sheetName": { "__rl": true, "mode": "list", "value": "" },
  "options": {}
}
```

Each row comes out as one item, with the header names as field names: `$json.Status`, `$json["Due date"]`.

To filter while reading, add `"filtersUI": { "values": [ { "lookupColumn": "Status", "lookupValue": "overdue" } ] }`. This is an exact match; for anything else read all rows and use an If node.

### Append or update (upsert)

Same as append with `"operation": "appendOrUpdate"` and `"matchingColumns": ["Email"]` inside `columns`: rows with the same Email are updated, others are added.

## Accounts to list in the hand-over

| Node | Credential in n8n |
|---|---|
| Gmail, Gmail Trigger | Gmail OAuth2 ("Sign in with Google") |
| Google Sheets | Google Sheets OAuth2 ("Sign in with Google") |

On self-hosted n8n, Google sign-in needs a Google Cloud OAuth client first; n8n's credential page links the steps. On n8n Cloud it is one click.
