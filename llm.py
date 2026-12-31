"""The only file that talks to Gemini.

It picks the fixed model for each job, waits between calls, counts requests,
saves every good answer in a cache, and stops cleanly at the daily limit.
"""
import hashlib
import json
import time
from datetime import datetime, timedelta, timezone

from common import ROOT, StopRun, get_key, http_json, read_json, write_json

URL = "https://generativelanguage.googleapis.com/v1beta/interactions"
PACIFIC = timezone(timedelta(hours=-8))  # Google resets daily limits at midnight here (winter time)
TRIES = 5


def send_to_gemini(body):
    headers = {"x-goog-api-key": get_key("GEMINI_API_KEY"),
               "Content-Type": "application/json", "Api-Revision": "2026-05-20"}
    return http_json(URL, headers, body)


class LLM:
    def __init__(self, config, folder=ROOT / "data", send=send_to_gemini, sleep=time.sleep):
        self.config, self.folder = config, folder
        self.send, self.sleep = send, sleep
        self.last_call = {}

    # ----- counting requests -----

    def usage(self):
        path = self.folder / "usage.json"
        today = datetime.now(PACIFIC).date().isoformat()
        saved = read_json(path) if path.exists() else {}
        return today, saved

    def used_today(self, model):
        today, saved = self.usage()
        return saved.get(today, {}).get(model, 0)

    def left_today(self, model):
        return self.config["limits"][model]["per_day"] - self.used_today(model)

    def count(self, model):
        today, saved = self.usage()
        day = saved.setdefault(today, {})
        day[model] = day.get(model, 0) + 1
        write_json(self.folder / "usage.json", saved)

    def log(self, **line):
        """Numbers only. Prompts and answers are never written to the log."""
        path = self.folder / "logs" / "llm.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        line = {"time": datetime.now().isoformat(timespec="seconds"), **line}
        with open(path, "a", encoding="utf-8") as file:
            file.write(json.dumps(line) + "\n")

    # ----- one question -----

    def ask(self, job, system, data, schema, tag=""):
        """Send data (a dict) to the model of this job. Returns a dict that fits the schema.

        tag makes repeated plays of the same puzzle separate in the cache.
        """
        model = self.config["models"][job]
        body = {
            "model": model,
            "system_instruction": system,
            "input": json.dumps(data, ensure_ascii=False, indent=1),
            "response_format": {"type": "text", "mime_type": "application/json", "schema": schema},
            "generation_config": {"thinking_level": self.config["thinking"][job]},
            "store": False,
        }
        key = hashlib.sha256((json.dumps(body, sort_keys=True) + tag).encode()).hexdigest()
        cache = self.folder / "cache" / f"{key}.json"
        if cache.exists():
            return read_json(cache)["answer"]

        for attempt in range(1, TRIES + 1):
            if self.left_today(model) <= 0:
                raise StopRun(f"Daily limit reached for {model}. Progress is saved. "
                              "Run the same command after midnight Pacific time.")
            self.wait_for_turn(model)
            status, reply = self.send(body)
            self.count(model)
            answer = self.read_answer(reply) if status == 200 else None
            error = reply.get("error", {}) if isinstance(reply, dict) else {}
            tokens = (reply.get("usage") or {}).get("total_tokens") if status == 200 else None
            self.log(job=job, model=model, status=status, attempt=attempt, ok=answer is not None,
                     tokens=tokens, error=error.get("code"))
            if answer is not None:
                write_json(cache, {"job": job, "model": model, "answer": answer})
                return answer
            if status == 429 and error.get("code") == "quota_exceeded":
                raise StopRun(f"Google says the daily limit for {model} is used up. Progress is saved.")
            if status in (400, 401, 402, 403, 404):
                raise StopRun(f"Gemini refused the request: {status} {error.get('message', '')[:300]}")
            if status != 200:
                self.sleep(15 * attempt)  # busy or too fast: wait longer each time
        raise StopRun(f"Gemini gave no usable answer for '{job}' after {TRIES} tries. Progress is saved.")

    def wait_for_turn(self, model):
        gap = 60 / self.config["limits"][model]["per_minute"]
        wait = self.last_call.get(model, -gap) + gap - time.monotonic()
        if wait > 0:
            self.sleep(wait)
        self.last_call[model] = time.monotonic()

    @staticmethod
    def read_answer(reply):
        """Get the JSON answer out of the reply, or None if it is not complete."""
        if reply.get("status") != "completed":
            return None
        text = "".join(part.get("text", "") for step in reply.get("steps", [])
                       if step.get("type") == "model_output"
                       for part in step.get("content", []) if part.get("type") == "text")
        try:
            answer = json.loads(text)
        except ValueError:
            return None
        return answer if isinstance(answer, dict) else None
