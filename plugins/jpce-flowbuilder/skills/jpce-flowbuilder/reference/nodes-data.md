# Data and logic nodes

HTTP Request, Edit Fields (Set), If, Code. Parameter names come from n8n's published node code for n8n 3.0.0 and 3.5.5.

## Contents
- HTTP Request
- Edit Fields (Set)
- If
- Code

## HTTP Request: `n8n-nodes-base.httpRequest`, typeVersion 4.5

Use it for any web API without a dedicated node in the starting set. Prefer a dedicated node (Gmail, Google Sheets) when one exists.

| Parameter | Values / shape |
|---|---|
| `method` | `"GET"` (default), `"POST"`, `"PUT"`, `"PATCH"`, `"DELETE"`, `"HEAD"`, `"OPTIONS"` |
| `url` | full URL, may be an expression |
| `authentication` | `"none"` (default), `"genericCredentialType"`, `"predefinedCredentialType"` |
| `genericAuthType` | with `genericCredentialType`: `"httpHeaderAuth"` (key in a header like `X-API-Key`), `"httpBearerAuth"` (`Authorization: Bearer …`), `"httpQueryAuth"` (key in the URL), `"httpBasicAuth"` (user + password) |
| `sendQuery` + `queryParameters` | `true` + `{ "parameters": [ { "name": "q", "value": "Lagos" } ] }` |
| `sendHeaders` + `headerParameters` | `true` + `{ "parameters": [ { "name": "Accept", "value": "application/json" } ] }` |
| `sendBody` | `true` to send a body |
| `contentType` | `"json"` (default), `"form-urlencoded"`, `"multipart-form-data"`, `"raw"`, `"binaryData"` |
| `specifyBody` | `"keypair"` (default; uses `bodyParameters.parameters`) or `"json"` (uses `jsonBody`) |
| `bodyParameters` | `{ "parameters": [ { "name": "email", "value": "={{ $json.email }}" } ] }` |
| `jsonBody` | a JSON string or expression, e.g. `"={{ JSON.stringify({ email: $json.email }) }}"` |
| `options` | `{}` usually |

**API keys never go in the file.** Not in `url`, not in `headerParameters`, not in `queryParameters`. Use a credential:

```json
"parameters": {
  "url": "https://api.example.com/v1/orders",
  "authentication": "genericCredentialType",
  "genericAuthType": "httpHeaderAuth",
  "options": {}
}
```

Then tell the person: "In *Get orders*, create a Header Auth credential with Name = `X-API-Key` and Value = your key."

GET with query values (no key needed), e.g. Open-Meteo weather:

```json
"parameters": {
  "url": "https://api.open-meteo.com/v1/forecast",
  "sendQuery": true,
  "queryParameters": { "parameters": [
    { "name": "latitude", "value": "6.5244" },
    { "name": "longitude", "value": "3.3792" },
    { "name": "current", "value": "temperature_2m,weather_code,wind_speed_10m" },
    { "name": "timezone", "value": "Africa/Lagos" }
  ] },
  "options": {}
}
```

The response's JSON becomes `$json` for the next node. An API that returns a list returns one item per element when the top level is an array.

## Edit Fields (Set): `n8n-nodes-base.set`, typeVersion 3.5

Adds, renames, reshapes or keeps only some fields.

```json
"parameters": {
  "assignments": {
    "assignments": [
      { "id": "FRESH-UUID", "name": "city", "value": "Lagos", "type": "string" },
      { "id": "FRESH-UUID", "name": "temperature", "value": "={{ $json.current.temperature_2m }}", "type": "number" }
    ]
  },
  "options": {}
}
```

- Each assignment needs its own fresh UUID `id`, a `name`, a `value` and a `type`: `"string"`, `"number"`, `"boolean"`, `"array"`, `"object"`.
- By default the output has **only** the fields you set (`includeOtherFields` defaults to `false`). To keep the incoming fields too, add `"includeOtherFields": true`.
- "Keep only three fields" = three assignments, `includeOtherFields` left out.
- Dots in `name` create nested objects (`"customer.email"`), unless `options.dotNotation` is `false`.

## If: `n8n-nodes-base.if`, typeVersion 2.4

Two outputs: 0 = true, 1 = false.

```json
"parameters": {
  "conditions": {
    "options": { "caseSensitive": true, "leftValue": "", "typeValidation": "strict", "version": 4 },
    "conditions": [
      {
        "id": "FRESH-UUID",
        "leftValue": "={{ $json.status }}",
        "rightValue": "overdue",
        "operator": { "type": "string", "operation": "equals" }
      }
    ],
    "combinator": "and"
  },
  "options": {}
}
```

- `conditions.options.version` must be `4` for typeVersion 2.4.
- `combinator`: `"and"` or `"or"`.
- For "any capitalisation" add `"ignoreCase": true` to the node's own `options`, and set `caseSensitive` to `false`.
- If data types may be loose (numbers stored as text in a sheet), add `"looseTypeValidation": true` at the top of `parameters` and set `typeValidation` to `"loose"`.

Operators (`operator.type` → `operation`):

| type | operations |
|---|---|
| `string` | `equals`, `notEquals`, `contains`, `notContains`, `startsWith`, `notStartsWith`, `endsWith`, `notEndsWith`, `regex`, `notRegex`, `empty`, `notEmpty`, `exists`, `notExists` |
| `number` | `equals`, `notEquals`, `gt`, `lt`, `gte`, `lte`, `empty`, `notEmpty`, `exists`, `notExists` |
| `dateTime` | `equals`, `notEquals`, `after`, `before`, `afterOrEquals`, `beforeOrEquals`, `exists`, `notExists` |
| `boolean` | `true`, `false`, `equals`, `notEquals`, `empty`, `notEmpty`, `exists`, `notExists` |
| `array` | `contains`, `notContains`, `lengthEquals`, `lengthNotEquals`, `lengthGt`, `lengthLt`, `lengthGte`, `lengthLte`, `empty`, `notEmpty` |

Operations that take no right-hand value (`empty`, `notEmpty`, `exists`, `notExists`, `true`, `false`) add `"singleValue": true` inside `operator` and set `"rightValue": ""`.

## Code: `n8n-nodes-base.code`, typeVersion 2

Last resort for logic the other nodes can't express. It has **no network access**: never call APIs from it (use HTTP Request).

| Parameter | Values |
|---|---|
| `mode` | `"runOnceForAllItems"` (default) or `"runOnceForEachItem"` |
| `language` | leave out for JavaScript (default). Use JavaScript unless Python is asked for. |
| `jsCode` | the code |

Run once for each item (simplest for per-item maths):

```json
"parameters": {
  "mode": "runOnceForEachItem",
  "jsCode": "const n = Number($json.query?.number ?? $json.body?.number ?? 0);\nreturn { json: { input: n, result: n * 2 } };"
}
```

Run once for all items:

```json
"parameters": {
  "jsCode": "return $input.all().map(item => ({ json: { ...item.json, total: item.json.price * item.json.qty } }));"
}
```

- All-items mode must return a list of `{ json: {...} }` objects. Each-item mode returns one `{ json: {...} }`.
- Read other nodes with `$('Node name').all()` or `$('Node name').item.json`. `$getPairedItem` was removed in n8n 3.
- Code runs have a 60-second limit by default in n8n 3.
- This node replaces the removed Function and Function Item nodes.
