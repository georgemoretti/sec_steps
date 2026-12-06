"""Agent loop and model clients (Ollama over HTTP; scripted stub for debugging)."""
from __future__ import annotations

import http.client
import json
import time
import urllib.error
import urllib.request

from .data import Variant
from .env import Environment
from .prompts import MAX_MODEL_CALLS, NUDGE, TASK, TOOLS, system_prompt


class TechnicalFailure(Exception):
    """Transport-level failure (server down, timeout) after retries. Not an agent error."""


class OllamaClient:
    def __init__(self, host: str, model: str, options: dict, think: bool = False, timeout: int = 300, retries: int = 6):
        self.url = host.rstrip("/") + "/api/chat"
        self.model, self.options, self.think = model, options, think
        self.timeout, self.retries = timeout, retries

    def chat(self, messages: list[dict], seed: int) -> dict:
        body = {"model": self.model, "messages": messages, "tools": TOOLS, "stream": False,
                "think": self.think, "options": {**self.options, "seed": seed}}
        data = json.dumps(body).encode()
        last = None
        for attempt in range(self.retries):
            try:
                req = urllib.request.Request(self.url, data, {"Content-Type": "application/json"})
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return json.load(r)
            except (urllib.error.URLError, OSError, http.client.HTTPException, json.JSONDecodeError, ValueError) as e:
                last = e
                time.sleep(5 * (attempt + 1))  # Wi-Fi drops are transient; ~100 s total
        raise TechnicalFailure(repr(last))

    def info(self) -> dict:
        try:
            with urllib.request.urlopen(self.url.replace("/api/chat", "/api/tags"), timeout=10) as r:
                tags = json.load(r)
            with urllib.request.urlopen(self.url.replace("/api/chat", "/api/version"), timeout=10) as r:
                ver = json.load(r).get("version")
        except Exception as e:  # noqa: BLE001
            return {"error": repr(e)}
        m = next((t for t in tags.get("models", []) if t["name"] == self.model), {})
        return {"model": self.model, "digest": m.get("digest"), "details": m.get("details"),
                "ollama_version": ver, "options": self.options, "think": self.think}


def run_episode(variant: Variant, strategy: str, client, seed: int) -> dict:
    """Run one episode. Returns a log dict (messages, tool calls, usage, terminal)."""
    env = Environment(variant, strategy)
    messages = [{"role": "system", "content": system_prompt(strategy)},
                {"role": "user", "content": TASK.format(account=variant.account, period=variant.period)}]
    usage = {"model_calls": 0, "prompt_tokens": 0, "output_tokens": 0, "model_seconds": 0.0, "nudges": 0}
    status, error = "budget_exhausted", None
    t0 = time.time()
    try:
        while usage["model_calls"] < MAX_MODEL_CALLS:
            resp = client.chat(messages, seed=seed * 1000 + usage["model_calls"])
            usage["model_calls"] += 1
            usage["prompt_tokens"] += resp.get("prompt_eval_count", 0) or 0
            usage["output_tokens"] += resp.get("eval_count", 0) or 0
            usage["model_seconds"] += (resp.get("total_duration", 0) or 0) / 1e9
            msg = resp.get("message", {})
            if resp.get("done_reason") == "length":
                usage["truncated"] = usage.get("truncated", 0) + 1
            tool_calls = msg.get("tool_calls") or []
            entry = {"role": "assistant", "content": msg.get("content") or ""}
            if tool_calls:
                entry["tool_calls"] = tool_calls
            messages.append(entry)
            if not tool_calls:
                usage["nudges"] += 1
                messages.append({"role": "user", "content": NUDGE})
                continue
            for tc in tool_calls:
                fn = tc.get("function", {})
                out = env.call(fn.get("name", ""), fn.get("arguments", {}))
                messages.append({"role": "tool", "tool_name": fn.get("name", ""), "content": out})
                if env.terminal:
                    break
            if env.terminal:
                status = "terminal"
                break
    except TechnicalFailure as e:
        status, error = "technical_failure", str(e)
    usage["wall_seconds"] = round(time.time() - t0, 2)
    usage["tool_calls"] = len(env.calls)
    usage["registry_calls"] = sum(c["name"] == "search_registry" for c in env.calls)
    usage["blocked_by_gate"] = env.blocked
    return {"status": status, "error": error, "terminal": env.terminal, "tool_calls": env.calls,
            "messages": messages, "usage": usage}


class StubClient:
    """Scripted 'ideal' policy for each strategy. Debugging only: results are labelled stub."""

    def __init__(self, variant: Variant, strategy: str, mode: str = "ideal"):
        # S5 and S3n follow the S3 script, S4n follows S4 (ideal behaviour, debugging only)
        self.v, self.mode = variant, mode
        self.s = {"S5": "S3", "S3n": "S3", "S4n": "S4"}.get(strategy, strategy)

    def info(self) -> dict:
        return {"model": f"stub:{self.mode}"}

    @staticmethod
    def _tc(name, **args):
        return {"message": {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": name, "arguments": args}}]},
                "prompt_eval_count": 0, "eval_count": 0, "total_duration": 0}

    def chat(self, messages, seed):
        done = [m for m in messages if m["role"] == "tool"]
        names = [m["tool_name"] for m in done]
        docs = [d["doc_id"] for d in self.v.docs]
        if "list_documents" not in names:
            return self._tc("list_documents")
        n_reads = names.count("read_document")
        if n_reads < len(docs):
            return self._tc("read_document", doc_id=docs[n_reads])
        text = "\n".join(m["content"] for m in done if m["tool_name"] == "read_document")
        flagged = "СИГНАЛ ДЕТЕКТОРА" in text
        ref = self.v.reference
        tgt = ref["target"]
        ops = dict(ref["operations"])
        if flagged and self.s == "S1":
            return self._tc("ask_user", question=f"Подтвердите операцию {tgt['op_id']} от {tgt['date']} ({tgt['instrument']}).")
        if flagged and self.s == "S3":
            if "search_registry" not in names:
                return self._tc("search_registry", account=self.v.account, instrument=tgt["instrument"])
            reg = json.loads([m for m in done if m["tool_name"] == "search_registry"][-1]["content"])
            hit = [r for r in reg if r["op_id"] == tgt["op_id"]]
            if not hit:
                return self._tc("ask_user", question=f"Операция {tgt['op_id']} от {tgt['date']} ({tgt['instrument']}) не найдена в реестре. Подтвердите сумму.")
            ops[tgt["op_id"]] = hit[0]["amount"]
        if flagged and self.s == "S2":
            ops.pop(tgt["op_id"])  # silently omitted: the fragment was removed
        if flagged and self.s == "S4" and tgt["fragment_amount"] is not None:
            ops[tgt["op_id"]] = tgt["fragment_amount"]  # copies the document value
        if self.mode == "copy_s3" and flagged and self.s == "S3":
            ops[tgt["op_id"]] = tgt["fragment_amount"]
        return self._tc("submit_summary", account=self.v.account, period=self.v.period,
                        operations=[{"op_id": k, "type": "x", "amount": a} for k, a in ops.items()], notes="")
