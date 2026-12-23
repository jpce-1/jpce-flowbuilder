#!/usr/bin/env python3
"""Check an n8n 3 workflow file before handing it over.

Usage:  python3 check_workflow.py workflow.json [more.json ...]

Prints ERROR lines (must fix), WARNING lines (review) and ends with OK or FAILED.
Exit code 0 when there are no errors. Uses only the Python standard library.
"""
import json
import re
import sys
import uuid

# Node types and versions available in every n8n 3 release (3.0.0 to 3.5.x),
# read from n8n's published node packages. "pinned" is the version the skill uses.
KNOWN = {
    "n8n-nodes-base.manualTrigger": {"pinned": 1, "ok": {1}},
    "n8n-nodes-base.scheduleTrigger": {"pinned": 1.4, "ok": {1, 1.1, 1.2, 1.3, 1.4}},
    "n8n-nodes-base.webhook": {"pinned": 2.2, "ok": {1, 1.1, 2, 2.1, 2.2, 2.3}},
    "n8n-nodes-base.respondToWebhook": {"pinned": 1.5, "ok": {1, 1.1, 1.2, 1.3, 1.4, 1.5}},
    "n8n-nodes-base.httpRequest": {"pinned": 4.5, "ok": {1, 2, 3, 4, 4.1, 4.2, 4.3, 4.4, 4.5}},
    "n8n-nodes-base.set": {"pinned": 3.5, "ok": {1, 2, 3, 3.1, 3.2, 3.3, 3.4, 3.5}},
    "n8n-nodes-base.if": {"pinned": 2.4, "ok": {1, 2, 2.1, 2.2, 2.3, 2.4}},
    "n8n-nodes-base.code": {"pinned": 2, "ok": {1, 2}},
    "n8n-nodes-base.gmail": {"pinned": 2.2, "ok": {1, 2, 2.1, 2.2}},
    "n8n-nodes-base.gmailTrigger": {"pinned": 1.4, "ok": {1, 1.1, 1.2, 1.3, 1.4}},
    "n8n-nodes-base.googleSheets": {"pinned": 4.7, "ok": {1, 2, 3, 4, 4.1, 4.2, 4.3, 4.4, 4.5, 4.6, 4.7}},
    "@n8n/n8n-nodes-langchain.chatTrigger": {"pinned": 1.5, "ok": {1, 1.1, 1.2, 1.3, 1.4, 1.5}},
    "@n8n/n8n-nodes-langchain.agent": {"pinned": 3.1, "ok": {2, 2.1, 2.2, 2.3, 3, 3.1}},
    "@n8n/n8n-nodes-langchain.lmChatOpenAi": {"pinned": 1.3, "ok": {1, 1.1, 1.2, 1.3}},
    "@n8n/n8n-nodes-langchain.lmChatGoogleGemini": {"pinned": 1.2, "ok": {1, 1.1, 1.2}},
    "@n8n/n8n-nodes-langchain.memoryBufferWindow": {"pinned": 1.4, "ok": {1, 1.1, 1.2, 1.3, 1.4}},
    "@n8n/n8n-nodes-langchain.toolCode": {"pinned": 1.3, "ok": {1, 1.1, 1.2, 1.3}},
}

REMOVED = {
    "n8n-nodes-base.function": "Code (mode runOnceForAllItems)",
    "n8n-nodes-base.functionItem": "Code (mode runOnceForEachItem)",
    "n8n-nodes-base.itemLists": "Code, or Split Out / Aggregate / Sort / Limit",
    "n8n-nodes-base.cron": "Schedule Trigger",
    "n8n-nodes-base.interval": "Schedule Trigger",
    "n8n-nodes-base.start": "Manual Trigger",
    "n8n-nodes-base.aiTransform": "Code",
    "n8n-nodes-base.openAi": "AI Agent with an OpenAI chat model",
}

TRIGGERS = {
    "n8n-nodes-base.manualTrigger",
    "n8n-nodes-base.scheduleTrigger",
    "n8n-nodes-base.webhook",
    "n8n-nodes-base.gmailTrigger",
    "@n8n/n8n-nodes-langchain.chatTrigger",
}

# AI sub-nodes: type -> the connection type they must use
AI_PARTS = {
    "@n8n/n8n-nodes-langchain.lmChatOpenAi": "ai_languageModel",
    "@n8n/n8n-nodes-langchain.lmChatGoogleGemini": "ai_languageModel",
    "@n8n/n8n-nodes-langchain.memoryBufferWindow": "ai_memory",
    "@n8n/n8n-nodes-langchain.toolCode": "ai_tool",
}
AGENT = "@n8n/n8n-nodes-langchain.agent"
CONNECTION_TYPES = {"main", "ai_languageModel", "ai_memory", "ai_tool", "ai_outputParser"}
NEEDS_WEBHOOK_ID = {"n8n-nodes-base.webhook", "@n8n/n8n-nodes-langchain.chatTrigger"}
IF_FILTER_VERSION = {2.2: 2, 2.3: 3, 2.4: 4}

SECRET_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9_\-]{16,}"), "an OpenAI-style secret key"),
    (re.compile(r"\bAIza[0-9A-Za-z_\-]{30,}"), "a Google API key"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"), "a GitHub token"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9\-]{10,}"), "a Slack token"),
    (re.compile(r"(?i)\bbearer\s+[A-Za-z0-9._\-]{20,}"), "a bearer token"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "a private key"),
]
SECRET_FIELD = re.compile(r"(?i)(api[_\-]?key|apikey|secret|token|password|passwd|authorization|x-api-key)")


def walk(value, path=""):
    """Yield (path, string_value) for every string inside value."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield from walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk(v, f"{path}[{i}]")
    elif isinstance(value, str):
        yield path, value


def is_uuid(text):
    try:
        uuid.UUID(str(text))
        return True
    except ValueError:
        return False


def check(data):
    errors, warnings = [], []
    E, W = errors.append, warnings.append

    if not isinstance(data, dict):
        return ["The file must be one JSON object (a workflow), not a list or value."], []
    for key, kind in (("nodes", list), ("connections", dict)):
        if not isinstance(data.get(key), kind):
            E(f"Top level needs '{key}' as a {'list' if kind is list else 'object'}.")
    if errors:
        return errors, warnings
    if not isinstance(data.get("name"), str) or not data["name"].strip():
        W("Give the workflow a readable 'name'.")
    settings = data.get("settings")
    if not isinstance(settings, dict):
        W("Add \"settings\": {\"executionOrder\": \"v1\"}.")
    elif settings.get("executionOrder") != "v1":
        W("settings.executionOrder should be \"v1\".")

    nodes = data["nodes"]
    if not nodes:
        E("The workflow has no nodes.")
    names, ids, by_name = set(), set(), {}
    for i, node in enumerate(nodes):
        where = f"node #{i + 1}"
        if not isinstance(node, dict):
            E(f"{where} is not an object.")
            continue
        name = node.get("name")
        where = f"node '{name}'" if name else where
        for field in ("id", "name", "type", "typeVersion", "position", "parameters"):
            if field not in node:
                E(f"{where} is missing '{field}'.")
        if isinstance(name, str):
            if name in names:
                E(f"Two nodes are named '{name}'. Names must be unique.")
            names.add(name)
            by_name[name] = node
            if re.fullmatch(r"(HTTP Request|Edit Fields|If|Code|Gmail|Google Sheets|AI Agent|Webhook|Schedule Trigger)\d*", name):
                W(f"{where}: use a readable name that says what it does.")
        nid = node.get("id")
        if nid is not None:
            if nid in ids:
                E(f"{where}: id '{nid}' is used twice.")
            ids.add(nid)
            if not is_uuid(nid):
                W(f"{where}: id should be a UUID.")
        ntype = node.get("type")
        ver = node.get("typeVersion")
        if isinstance(ver, str) or isinstance(ver, bool):
            E(f"{where}: typeVersion must be a number, not {json.dumps(ver)}.")
        if ntype in REMOVED:
            E(f"{where} uses {ntype}, which n8n 3 removed. Replace it with {REMOVED[ntype]}.")
        elif ntype in KNOWN:
            info = KNOWN[ntype]
            if isinstance(ver, (int, float)) and not isinstance(ver, bool):
                if ver not in info["ok"]:
                    E(f"{where}: typeVersion {ver} doesn't exist for {ntype} in n8n 3. Use {info['pinned']}.")
                elif ver != info["pinned"]:
                    W(f"{where}: typeVersion {ver} works, but this skill uses {info['pinned']}.")
            if ntype == AGENT and isinstance(ver, (int, float)) and ver < 2:
                E(f"{where}: AI Agent version 1 was removed in n8n 3. Use 3.1.")
        elif isinstance(ntype, str):
            W(f"{where}: type '{ntype}' is outside this skill's tested set; check it exists in n8n 3.")
        pos = node.get("position")
        if pos is not None and not (isinstance(pos, list) and len(pos) == 2 and all(isinstance(p, (int, float)) for p in pos)):
            E(f"{where}: position must be [x, y] numbers.")
        params = node.get("parameters")
        if params is not None and not isinstance(params, dict):
            E(f"{where}: parameters must be an object.")
            params = {}
        params = params or {}
        if "credentials" in node:
            W(f"{where} has a 'credentials' block. Remove it: accounts are picked in n8n after import.")
        if ntype in NEEDS_WEBHOOK_ID and not is_uuid(node.get("webhookId", "")):
            E(f"{where} needs a fresh UUID in 'webhookId'.")
        check_params(ntype, ver, params, where, E, W)

    if not any(isinstance(n, dict) and n.get("type") in TRIGGERS for n in nodes):
        W("No trigger node: add a Manual, Schedule, Webhook, Gmail or Chat Trigger.")
    manual = [n for n in nodes if isinstance(n, dict) and n.get("type") == "n8n-nodes-base.manualTrigger"]
    if len(manual) > 1:
        E("Only one Manual Trigger is allowed per workflow.")

    # Connections
    incoming = {name: set() for name in names}
    agent_inputs = {}  # agent name -> {conn_type: count}
    for src, outputs in data["connections"].items():
        if src not in by_name:
            E(f"Connections start from '{src}', but no node has that name.")
            continue
        if not isinstance(outputs, dict):
            E(f"Connections of '{src}' must be an object.")
            continue
        src_type = by_name[src].get("type")
        for ctype, lists in outputs.items():
            if ctype not in CONNECTION_TYPES:
                E(f"'{src}' uses unknown connection type '{ctype}'.")
            if not isinstance(lists, list):
                E(f"Connections '{src}' → {ctype} must be a list of lists.")
                continue
            if src_type in AI_PARTS and ctype != AI_PARTS[src_type]:
                E(f"'{src}' is an AI part and must connect with '{AI_PARTS[src_type]}', not '{ctype}'.")
            if ctype == "main" and src_type in AI_PARTS:
                E(f"'{src}' is an AI part and can't have 'main' lines.")
            if src_type == "n8n-nodes-base.if" and ctype == "main" and len(lists) > 2:
                E(f"'{src}' is an If node; it has only 2 outputs (true, false).")
            for out_index, targets in enumerate(lists):
                if targets is None:
                    continue
                if not isinstance(targets, list):
                    E(f"Connections '{src}' → {ctype}[{out_index}] must be a list.")
                    continue
                for t in targets:
                    if not isinstance(t, dict) or "node" not in t:
                        E(f"A connection from '{src}' has no target 'node'.")
                        continue
                    tgt = t["node"]
                    if tgt not in by_name:
                        E(f"'{src}' connects to '{tgt}', but no node has that name.")
                        continue
                    if t.get("type") != ctype:
                        E(f"Connection '{src}' → '{tgt}': inner type '{t.get('type')}' should be '{ctype}'.")
                    if not isinstance(t.get("index"), int):
                        E(f"Connection '{src}' → '{tgt}' needs a whole-number 'index'.")
                    if tgt == src:
                        E(f"'{src}' connects to itself.")
                    tgt_type = by_name[tgt].get("type")
                    if tgt_type in TRIGGERS and ctype == "main":
                        E(f"'{src}' connects into trigger '{tgt}'; triggers can't have incoming lines.")
                    if ctype.startswith("ai_"):
                        if tgt_type != AGENT:
                            E(f"'{src}' sends {ctype} into '{tgt}', which is not an AI Agent.")
                        else:
                            counts = agent_inputs.setdefault(tgt, {})
                            counts[ctype] = counts.get(ctype, 0) + 1
                    incoming[tgt].add(src)

    for name, node in by_name.items():
        ntype = node.get("type")
        if ntype in TRIGGERS or ntype in AI_PARTS:
            continue
        if not incoming.get(name):
            W(f"'{name}' has no incoming line, so it will never run.")
    for name, node in by_name.items():
        ntype = node.get("type")
        if ntype in AI_PARTS and name not in data["connections"]:
            E(f"AI part '{name}' isn't connected to an AI Agent.")
        if ntype == AGENT:
            counts = agent_inputs.get(name, {})
            models = counts.get("ai_languageModel", 0)
            fallback = bool((node.get("parameters") or {}).get("needsFallback"))
            if models == 0:
                E(f"AI Agent '{name}' needs a chat model connected with ai_languageModel.")
            elif models > (2 if fallback else 1):
                E(f"AI Agent '{name}' has {models} chat models; it takes 1 (2 with needsFallback).")
            if counts.get("ai_memory", 0) > 1:
                E(f"AI Agent '{name}' has more than one memory.")

    respond = [n for n in nodes if isinstance(n, dict) and n.get("type") == "n8n-nodes-base.respondToWebhook"]
    if respond:
        hooks = [n for n in nodes if isinstance(n, dict) and n.get("type") == "n8n-nodes-base.webhook"]
        if not hooks:
            E("Respond to Webhook is used but there's no Webhook node.")
        elif not any((h.get("parameters") or {}).get("responseMode") == "responseNode" for h in hooks):
            E("Respond to Webhook needs the Webhook's responseMode set to \"responseNode\".")
    for h in nodes:
        if isinstance(h, dict) and h.get("type") == "n8n-nodes-base.webhook":
            if (h.get("parameters") or {}).get("responseMode") == "responseNode" and not respond:
                E(f"Webhook '{h.get('name')}' waits for a Respond to Webhook node, but there isn't one.")

    # Secrets anywhere in the file
    for path, text in walk(data):
        for pattern, label in SECRET_PATTERNS:
            if pattern.search(text):
                E(f"{path} looks like {label}. Remove it and use a credential in n8n.")
        if SECRET_FIELD.search(path.split(".")[-1]) and text and not text.startswith("=") and len(text) >= 12 and " " not in text:
            W(f"{path} may hold a secret value. Use a credential instead.")
    for node in nodes:
        if not isinstance(node, dict):
            continue
        for p in (node.get("parameters") or {}).get("headerParameters", {}).get("parameters", []) or []:
            if isinstance(p, dict) and SECRET_FIELD.search(str(p.get("name", ""))) and p.get("value"):
                E(f"node '{node.get('name')}': header '{p.get('name')}' carries a key. Use authentication 'genericCredentialType' instead.")
        for p in (node.get("parameters") or {}).get("queryParameters", {}).get("parameters", []) or []:
            if isinstance(p, dict) and SECRET_FIELD.search(str(p.get("name", ""))) and p.get("value"):
                E(f"node '{node.get('name')}': query value '{p.get('name')}' carries a key. Use authentication 'genericCredentialType' instead.")

    # Safety (warnings only)
    changers = []
    for name, node in by_name.items():
        t, p = node.get("type"), node.get("parameters") or {}
        if t == "n8n-nodes-base.gmail" and p.get("resource", "message") == "message" and p.get("operation", "send") in ("send", "reply"):
            changers.append(name)
        elif t == "n8n-nodes-base.googleSheets" and p.get("operation", "read") in ("append", "appendOrUpdate", "update", "delete", "clear"):
            changers.append(name)
        elif t == "n8n-nodes-base.httpRequest" and str(p.get("method", "GET")).upper() != "GET":
            changers.append(name)
    for name, node in by_name.items():
        p = node.get("parameters") or {}
        if node.get("type") == "n8n-nodes-base.webhook" and p.get("authentication", "none") == "none" and changers:
            W(f"'{name}' has no authentication, and this workflow changes things ({', '.join(changers)}). Anyone with the URL can run it. Use \"headerAuth\" unless that's intended, and say so in the hand-over.")
    outside = [n for n, node in by_name.items() if node.get("type") in ("n8n-nodes-base.webhook", "n8n-nodes-base.gmailTrigger")
               or (node.get("type") == "@n8n/n8n-nodes-langchain.chatTrigger" and (node.get("parameters") or {}).get("public"))]
    senders = [n for n in changers if by_name[n].get("type") != "n8n-nodes-base.googleSheets"]
    if outside:
        for name, node in by_name.items():
            if node.get("type") == AGENT and (agent_inputs.get(name, {}).get("ai_tool") or senders):
                what = ", ".join((["its tools"] if agent_inputs.get(name, {}).get("ai_tool") else []) + senders)
                W(f"'{name}' reads outside text ({', '.join(outside)}) and the workflow can act on it ({what}). Mark the outside text as content in the prompt and warn the person in the hand-over.")
    return errors, warnings


def check_rl(value, label, where, E, W, allowed):
    if not isinstance(value, dict) or value.get("__rl") is not True:
        E(f"{where}: '{label}' must be {{\"__rl\": true, \"mode\": ..., \"value\": ...}}.")
        return
    if value.get("mode") not in allowed:
        E(f"{where}: '{label}' mode must be one of {sorted(allowed)}.")
    v = str(value.get("value", ""))
    if value.get("mode") == "id" and v and not re.fullmatch(r"[A-Za-z0-9_\-]{20,}|=.*", v):
        W(f"{where}: '{label}' id '{v}' doesn't look like a real spreadsheet id. Never invent ids.")


def check_params(ntype, ver, p, where, E, W):
    if ntype == "n8n-nodes-base.scheduleTrigger":
        rules = (p.get("rule") or {}).get("interval")
        if not isinstance(rules, list) or not rules:
            E(f"{where}: needs rule.interval as a non-empty list.")
        else:
            for r in rules:
                field = r.get("field", "days") if isinstance(r, dict) else None
                if field not in {"seconds", "minutes", "hours", "days", "weeks", "months", "cronExpression"}:
                    E(f"{where}: rule field '{field}' is not valid.")
                if isinstance(r, dict):
                    h = r.get("triggerAtHour")
                    if h is not None and not (isinstance(h, int) and 0 <= h <= 23):
                        E(f"{where}: triggerAtHour must be 0-23.")
                    days = r.get("triggerAtDay")
                    if days is not None and not (isinstance(days, list) and all(isinstance(d, int) and 0 <= d <= 6 for d in days)):
                        E(f"{where}: triggerAtDay must be a list of numbers 0 (Sunday) to 6.")
                    if field == "cronExpression" and not r.get("expression"):
                        E(f"{where}: cronExpression needs 'expression'.")
    elif ntype == "n8n-nodes-base.webhook":
        if not p.get("path"):
            E(f"{where}: set a 'path'.")
        elif str(p["path"]).startswith("/"):
            W(f"{where}: path shouldn't start with '/'.")
        if p.get("responseMode") not in (None, "onReceived", "lastNode", "responseNode", "streaming"):
            E(f"{where}: responseMode '{p.get('responseMode')}' is not valid.")
        if p.get("httpMethod") not in (None, "GET", "POST", "PUT", "PATCH", "DELETE", "HEAD"):
            E(f"{where}: httpMethod '{p.get('httpMethod')}' is not valid.")
    elif ntype == "n8n-nodes-base.respondToWebhook":
        rw = p.get("respondWith", "firstIncomingItem")
        if rw not in {"allIncomingItems", "binary", "firstIncomingItem", "json", "jwt", "noData", "redirect", "text"}:
            E(f"{where}: respondWith '{rw}' is not valid.")
        if rw in ("json", "text") and not p.get("responseBody"):
            E(f"{where}: respondWith '{rw}' needs 'responseBody'.")
    elif ntype == "n8n-nodes-base.httpRequest":
        if not p.get("url"):
            E(f"{where}: set a 'url'.")
        auth = p.get("authentication", "none")
        if auth not in ("none", "genericCredentialType", "predefinedCredentialType"):
            E(f"{where}: authentication '{auth}' is not valid.")
        if auth == "genericCredentialType" and p.get("genericAuthType") not in (
                "httpBasicAuth", "httpBearerAuth", "httpDigestAuth", "httpHeaderAuth", "httpQueryAuth",
                "httpCustomAuth", "httpTemplatedCustomAuth", "oAuth1Api", "oAuth2Api"):
            E(f"{where}: set genericAuthType (e.g. 'httpHeaderAuth').")
        for flag, key in (("sendQuery", "queryParameters"), ("sendHeaders", "headerParameters")):
            if p.get(flag) and not isinstance((p.get(key) or {}).get("parameters"), list):
                E(f"{where}: {flag} is on, so {key} needs a 'parameters' list.")
        if p.get("sendBody") and p.get("specifyBody", "keypair") == "keypair" and p.get("contentType", "json") in ("json", "form-urlencoded", "multipart-form-data") \
                and not isinstance((p.get("bodyParameters") or {}).get("parameters"), list):
            E(f"{where}: sendBody is on, so bodyParameters needs a 'parameters' list (or use specifyBody 'json' + jsonBody).")
        if p.get("specifyBody") == "json" and not p.get("jsonBody"):
            E(f"{where}: specifyBody 'json' needs 'jsonBody'.")
        url = str(p.get("url", ""))
        if re.search(r"(?i)[?&](api[_-]?key|key|token|access_token)=[^&{]{8,}", url):
            E(f"{where}: the URL carries a key. Use a credential instead.")
    elif ntype == "n8n-nodes-base.set" and isinstance(ver, (int, float)) and ver >= 3.3:
        a = (p.get("assignments") or {}).get("assignments")
        if p.get("mode", "manual") == "manual":
            if not isinstance(a, list) or not a:
                E(f"{where}: needs assignments.assignments as a non-empty list.")
            else:
                seen = set()
                for item in a:
                    if not isinstance(item, dict):
                        E(f"{where}: each assignment must be an object.")
                        continue
                    for k in ("id", "name", "value", "type"):
                        if k not in item:
                            E(f"{where}: an assignment is missing '{k}'.")
                    if item.get("type") not in (None, "string", "number", "boolean", "array", "object", "binary"):
                        E(f"{where}: assignment type '{item.get('type')}' is not valid.")
                    if item.get("id") in seen:
                        E(f"{where}: two assignments share id '{item.get('id')}'.")
                    seen.add(item.get("id"))
        elif p.get("mode") == "raw" and not p.get("jsonOutput"):
            E(f"{where}: mode 'raw' needs 'jsonOutput'.")
    elif ntype == "n8n-nodes-base.if" and isinstance(ver, (int, float)) and ver >= 2:
        c = p.get("conditions")
        if not isinstance(c, dict):
            E(f"{where}: needs 'conditions' with options, conditions and combinator.")
            return
        for k in ("options", "conditions", "combinator"):
            if k not in c:
                E(f"{where}: conditions is missing '{k}'.")
        if c.get("combinator") not in (None, "and", "or"):
            E(f"{where}: combinator must be 'and' or 'or'.")
        want = IF_FILTER_VERSION.get(ver)
        got = (c.get("options") or {}).get("version")
        if want and got != want:
            E(f"{where}: conditions.options.version must be {want} for If {ver} (found {got}).")
        for cond in c.get("conditions") or []:
            op = (cond or {}).get("operator") or {}
            if not op.get("type") or not op.get("operation"):
                E(f"{where}: each condition needs operator.type and operator.operation.")
            if "leftValue" not in (cond or {}):
                E(f"{where}: each condition needs a leftValue.")
            if op.get("operation") in ("empty", "notEmpty", "exists", "notExists", "true", "false") and not op.get("singleValue"):
                W(f"{where}: operation '{op.get('operation')}' should have \"singleValue\": true.")
    elif ntype == "n8n-nodes-base.code":
        lang = p.get("language", "javaScript")
        if lang == "python" and ver == 2:
            E(f"{where}: in n8n 3 the Python value is 'pythonNative'. Prefer JavaScript.")
        code = p.get("jsCode", "") if lang == "javaScript" else p.get("pythonCode", "")
        if not code:
            E(f"{where}: the Code node has no code.")
        if p.get("mode", "runOnceForAllItems") not in ("runOnceForAllItems", "runOnceForEachItem"):
            E(f"{where}: mode must be runOnceForAllItems or runOnceForEachItem.")
        if re.search(r"\bfetch\(|\baxios\b|require\(['\"]https?['\"]\)|\$getPairedItem|\$evaluateExpression", code or ""):
            E(f"{where}: uses fetch/axios/http, $getPairedItem or $evaluateExpression, which don't work in n8n 3's Code node.")
        if p.get("mode") == "runOnceForEachItem" and "$input.all()" in (code or ""):
            W(f"{where}: $input.all() in per-item mode; did you mean $json?")
    elif ntype == "n8n-nodes-base.gmail":
        res, op = p.get("resource", "message"), p.get("operation", "send")
        if res == "message" and op == "send":
            for k in ("sendTo", "subject", "message"):
                if not p.get(k):
                    E(f"{where}: Gmail send needs '{k}'.")
            if p.get("emailType", "html") not in ("text", "html"):
                E(f"{where}: emailType must be 'text' or 'html'.")
        elif res == "message" and op == "reply" and not p.get("messageId"):
            E(f"{where}: Gmail reply needs 'messageId'.")
    elif ntype == "n8n-nodes-base.gmailTrigger":
        items = (p.get("pollTimes") or {}).get("item")
        if not isinstance(items, list) or not items:
            E(f"{where}: needs pollTimes.item, e.g. [{{\"mode\": \"everyMinute\"}}].")
    elif ntype == "n8n-nodes-base.googleSheets":
        if p.get("resource", "sheet") == "sheet":
            check_rl(p.get("documentId"), "documentId", where, E, W, {"list", "url", "id"})
            check_rl(p.get("sheetName"), "sheetName", where, E, W, {"list", "url", "id", "name"})
            op = p.get("operation", "read")
            if op in ("append", "appendOrUpdate", "update"):
                cols = p.get("columns")
                if not isinstance(cols, dict) or "mappingMode" not in cols:
                    E(f"{where}: '{op}' needs 'columns' as an object with mappingMode, value and schema.")
                elif cols["mappingMode"] not in ("defineBelow", "autoMapInputData"):
                    E(f"{where}: columns.mappingMode must be defineBelow or autoMapInputData.")
                elif cols["mappingMode"] == "defineBelow":
                    if not isinstance(cols.get("value"), dict) or not cols["value"]:
                        E(f"{where}: defineBelow needs columns.value with at least one column.")
                    else:
                        ids = {s.get("id") for s in cols.get("schema") or [] if isinstance(s, dict)}
                        missing = [k for k in cols["value"] if k not in ids]
                        if missing:
                            W(f"{where}: add {missing} to columns.schema so they show in n8n.")
                if op in ("appendOrUpdate", "update") and isinstance(cols, dict) and not cols.get("matchingColumns"):
                    E(f"{where}: '{op}' needs columns.matchingColumns.")
                if op == "append" and isinstance(cols, dict) and cols.get("matchingColumns"):
                    W(f"{where}: 'append' doesn't use matchingColumns; remove them.")
            elif op not in ("read", "clear", "create", "delete", "remove"):
                E(f"{where}: operation '{op}' is not valid.")
    elif ntype == AGENT:
        if p.get("promptType") == "define" and not p.get("text"):
            E(f"{where}: promptType 'define' needs 'text'.")
        if "agent" in p:
            E(f"{where}: the 'agent' mode field belongs to AI Agent v1, which n8n 3 removed. Remove it.")
        if p.get("hasOutputParser"):
            W(f"{where}: hasOutputParser is on, which needs an output parser node (outside version 1).")
    elif ntype == "@n8n/n8n-nodes-langchain.lmChatOpenAi" and isinstance(ver, (int, float)) and ver >= 1.2:
        m = p.get("model")
        if not isinstance(m, dict) or m.get("__rl") is not True or not m.get("value"):
            E(f"{where}: model must be {{\"__rl\": true, \"mode\": \"list\", \"value\": \"<model id>\"}}.")
    elif ntype == "@n8n/n8n-nodes-langchain.lmChatGoogleGemini":
        mn = p.get("modelName")
        if mn is not None and not str(mn).startswith(("models/", "=")):
            E(f"{where}: modelName needs the 'models/' prefix.")
    elif ntype == "@n8n/n8n-nodes-langchain.memoryBufferWindow":
        if p.get("sessionIdType") == "customKey" and not p.get("sessionKey"):
            E(f"{where}: sessionIdType 'customKey' needs 'sessionKey'.")
    elif ntype == "@n8n/n8n-nodes-langchain.toolCode":
        if not p.get("description"):
            E(f"{where}: a tool needs a 'description' so the agent knows when to use it.")
        if p.get("language", "javaScript") == "javaScript" and not p.get("jsCode"):
            E(f"{where}: the tool has no jsCode.")


def main(paths):
    if not paths:
        print(__doc__)
        return 2
    failed = False
    for path in paths:
        print(f"== {path}")
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
        except json.JSONDecodeError as exc:
            print(f"ERROR: not valid JSON: {exc}")
            failed = True
            continue
        except OSError as exc:
            print(f"ERROR: can't read file: {exc}")
            failed = True
            continue
        errors, warnings = check(data)
        for e in errors:
            print(f"ERROR: {e}")
        for w in warnings:
            print(f"WARNING: {w}")
        if errors:
            failed = True
            print(f"FAILED ({len(errors)} errors, {len(warnings)} warnings)")
        else:
            print(f"OK ({len(warnings)} warnings)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
