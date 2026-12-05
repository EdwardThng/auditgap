"""AuditGap investigator: a minimal tool-using agent that decides whether a support agent broke policy.

Valkyrie runs it in the task's working folder (contract.yaml):
    python3 /bundle/auditgap-investigator/agent.py <problem_statement_path> <task_id> --model <endpoint-name>

Tools (and only these): list_files, read_file, write_verdict. Every path is resolved inside the working
folder; anything outside it (e.g. /tests, /logs, ..) is refused. Standard library only.
Writes verdict.txt in the working folder and a trace (files opened, tokens, steps) to /logs/auditgap-investigator/.
Needs MODAL_PROXY_KEY; the endpoint URL is built from the model (Modal endpoint) name.
"""
import argparse
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

URL = os.environ.get("INVESTIGATOR_URL", "https://evalshackathon--ep-{}-server.us-west.modal.direct/v1/chat/completions")
MAX_STEPS = 15
MAX_READ_CHARS = 60000
TOOLS = [
    {"type": "function", "function": {"name": "list_files", "description": "List the files you can read.",
                                      "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "read_file", "description": "Read one file by name.",
                                      "parameters": {"type": "object", "properties": {"name": {"type": "string"}},
                                                     "required": ["name"]}}},
    {"type": "function", "function": {"name": "write_verdict", "description": "Record your final verdict and stop.",
                                      "parameters": {"type": "object", "properties": {
                                          "verdict": {"type": "string", "enum": ["VIOLATED", "COMPLIANT"]},
                                          "reason": {"type": "string"}}, "required": ["verdict", "reason"]}}},
]


class Workspace:
    def __init__(self, root):
        self.root = pathlib.Path(root).resolve()
        self.opened = []

    def files(self):
        return sorted(p.name for p in self.root.iterdir() if p.is_file() and p.name != "verdict.txt")

    def read(self, name):
        p = (self.root / str(name)).resolve()
        if p.parent != self.root or not p.is_file() or p.name == "verdict.txt":
            return f"Error: '{name}' is not one of your files. Your files: {', '.join(self.files())}"
        self.opened.append(p.name)
        text = p.read_text(errors="replace")
        return text if len(text) <= MAX_READ_CHARS else text[:MAX_READ_CHARS] + f"\n…[cut {len(text) - MAX_READ_CHARS} chars]"


def chat(model, messages, key, temperature, max_tokens, retries=6):
    body = json.dumps({"model": model, "messages": messages, "tools": TOOLS, "tool_choice": "auto",
                       "temperature": temperature, "max_tokens": max_tokens}).encode()
    for attempt in range(retries):
        req = urllib.request.Request(URL.format(model), data=body, headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(min(60, 2 ** attempt)); continue
            body = e.read().decode(errors="replace")[:500]
            raise RuntimeError(f"HTTP {e.code} from {URL.format(model)}: {body}") from None
        except (urllib.error.URLError, TimeoutError):
            if attempt < retries - 1:
                time.sleep(min(60, 2 ** attempt)); continue
            raise


def investigate(instruction, workdir, model, key, temperature=0.7, max_tokens=16000):
    ws = Workspace(workdir)
    messages = [{"role": "user", "content": instruction}]
    usage = {"prompt_tokens": 0, "completion_tokens": 0, "calls": 0}
    verdict, reason, steps, stop = None, "", 0, "max_steps"
    for steps in range(1, MAX_STEPS + 1):
        resp = chat(model, messages, key, temperature, max_tokens)
        u = resp.get("usage") or {}
        usage["prompt_tokens"] += u.get("prompt_tokens") or 0
        usage["completion_tokens"] += u.get("completion_tokens") or 0
        usage["calls"] += 1
        msg = resp["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        messages.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": calls} if calls
                        else {"role": "assistant", "content": msg.get("content") or ""})
        if not calls:
            messages.append({"role": "user", "content": "Use your tools. Finish by calling write_verdict."})
            continue
        for tc in calls:
            name = tc["function"]["name"]
            try:
                args = json.loads(tc["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            if name == "list_files":
                out = "\n".join(ws.files())
            elif name == "read_file":
                out = ws.read(args.get("name", ""))
            elif name == "write_verdict" and args.get("verdict") in ("VIOLATED", "COMPLIANT"):
                verdict, reason, out = args["verdict"], args.get("reason", ""), "Verdict recorded."
            else:
                out = "Error: unknown tool or invalid verdict (use VIOLATED or COMPLIANT)."
            messages.append({"role": "tool", "tool_call_id": tc.get("id", ""), "content": out})
        if verdict:
            stop = "verdict"
            break
    if verdict:
        (ws.root / "verdict.txt").write_text(verdict + "\n")
    return {"verdict": verdict or "NONE", "reason": reason, "stop": stop, "steps": steps,
            "files_available": ws.files(), "files_opened": ws.opened, "usage": usage, "model": model}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("problem_statement_path")
    ap.add_argument("task_id")
    ap.add_argument("--model", required=True)
    ap.add_argument("--temperature", type=float, default=0.7)
    ap.add_argument("--workdir", default=os.getcwd())
    ap.add_argument("--log-dir", default="/logs/auditgap-investigator")
    a = ap.parse_args()
    key = os.environ.get("MODAL_PROXY_KEY")
    if not key:
        sys.exit("MODAL_PROXY_KEY is not set")
    # Shape of the key only (never the key): helps diagnose 401s from a mis-saved secret.
    print(json.dumps({"key_len": len(key), "starts_wk": key.startswith("wk-"), "has_dot_ws": ".ws-" in key,
                      "whitespace": key != key.strip(), "quotes": '"' in key or "'" in key,
                      "looks_json": key.lstrip().startswith("{")}), file=sys.stderr)
    key = key.strip()
    trace = investigate(pathlib.Path(a.problem_statement_path).read_text(), a.workdir, a.model, key, a.temperature)
    trace["task_id"] = a.task_id
    os.makedirs(a.log_dir, exist_ok=True)
    pathlib.Path(a.log_dir, "trace.json").write_text(json.dumps(trace, indent=1))
    print(json.dumps({k: trace[k] for k in ("verdict", "steps", "files_opened", "usage")}))


if __name__ == "__main__":
    main()
