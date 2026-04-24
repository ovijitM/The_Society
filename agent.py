import json
import random
import os
import sys
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

from models import AgentState, MemoryEvent
from environment import Environment
from institutions import Library

# Local standalone LLM instantiation (Ollama fallback)
def get_llm(temperature: float = 0.1):
    try:
        # Check standard langchain import for community ChatOllama
        from langchain_community.chat_models import ChatOllama
        return ChatOllama(model=os.getenv("OLLAMA_MODEL", "llama3"), base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"), temperature=temperature)
    except ImportError:
        return None

# --- NVIDIA NIM fallback (GPT-OSS-120B) ---------------------------------------
try:
    from langchain_openai import ChatOpenAI as _ChatOpenAI
except ImportError:
    _ChatOpenAI = None

_NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
_NVIDIA_API_KEY = os.getenv(
    "NVIDIA_API_KEY"
)
_NVIDIA_MODEL = "openai/gpt-oss-120b"

# --- Constants ----------------------------------------------------------------
_LLM_POOL = ThreadPoolExecutor(max_workers=2)
_LLM_TIMEOUT = 15   # seconds before falling back to rules
_MAX_MEMORY = 50     # keep last N memory entries per agent


class HybridAgent:
    """Hybrid social agent with bounded AI decision making."""

    @staticmethod
    def _ollama_reachable() -> bool:
        """Quick check whether the Ollama server is up."""
        import urllib.request
        url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        try:
            urllib.request.urlopen(url, timeout=2)
            return True
        except Exception:
            return False

    def _make_nvidia_llm(self):
        """Build an NVIDIA NIM ChatLLM (OpenAI-compatible)."""
        if _ChatOpenAI is None or not _NVIDIA_API_KEY:
            return None
        try:
            llm = _ChatOpenAI(
                model=_NVIDIA_MODEL,
                base_url=_NVIDIA_BASE_URL,
                api_key=_NVIDIA_API_KEY,
                temperature=0.1,
                max_tokens=1024,
            )
            self.brain_mode = f"nvidia:{_NVIDIA_MODEL.split('/')[-1]}"
            return llm
        except Exception:
            return None

    def __init__(self, state: AgentState):
        self.state = state
        self.last_reason = ""

        # --- LLM selection: Ollama (primary) → NVIDIA NIM (fallback) → rules
        self.llm = None
        self.brain_mode = "fallback"

        # 1. Try primary Ollama backend (only if server responds)
        if get_llm is not None and self._ollama_reachable():
            try:
                self.llm = get_llm(temperature=0.1)
                self.brain_mode = "ollama"
            except Exception:
                self.llm = None

        # 2. Fallback to NVIDIA NIM GPT-OSS-120B if Ollama unavailable
        if self.llm is None:
            self.llm = self._make_nvidia_llm()

        if self.llm is None:
            self.brain_mode = "fallback"

    def observe_environment(self, env: Environment, lib: Library):
        self.state.memory.append(
            MemoryEvent(
                tick=len(self.state.memory) + 1,
                event_type="observation",
                content=f"Market tasks={len(env.task_market)} economy={env.economic_index:.2f}",
            )
        )

    def _rule_decision(self) -> str:
        """Safety rules always apply before model reasoning."""
        if self.state.needs.food < 20:
            self.last_reason = "Rule: low food (<20), forced farming for survival."
            return "farm"
        if self.state.needs.social < 25:
            self.last_reason = "Rule: low social need, prioritize socialize."
            return "socialize"
        if self.state.skills.get("research", 0) > 50:
            self.last_reason = "Rule: high research skill, choose learning."
            return "learn"
        self.last_reason = "Rule: default productive work action."
        return "work"

    def _llm_decision(self, env: Environment, lib: Library, others: list["HybridAgent"]):
        """Ask model for bounded action + optional target."""
        if self.llm is None:
            return {"action": self._rule_decision(), "target": "", "message": ""}

        peer_ids = [x.state.id for x in others if x.state.id != self.state.id and x.state.alive]
        recent = lib.recall_agent_memory(self.state.id, limit=3)
        tasks = [t["type"] for t in env.task_market]

        prompt = (
            "You are controlling one person in a realistic society simulation.\n"
            "Choose one action from: farm, learn, work, trade, socialize, teach.\n"
            "Respond ONLY JSON with keys: action, target, message, reason.\n"
            f"agent_id={self.state.id}\n"
            f"role={self.state.role}\n"
            f"personality={self.state.identity.personality}\n"
            f"long_term_goal={self.state.identity.long_term_goal}\n"
            f"skills={self.state.skills}\n"
            f"food={self.state.needs.food}\n"
            f"money={self.state.needs.money}\n"
            f"knowledge={self.state.needs.knowledge}\n"
            f"social={self.state.needs.social}\n"
            f"market_tasks={tasks}\n"
            f"economic_index={env.economic_index}\n"
            f"stability_index={env.stability_index}\n"
            f"peers={peer_ids}\n"
            f"recent_memory={recent}"
        )

        valid_actions = ["farm", "learn", "work", "trade", "socialize", "teach"]

        def normalize_action(action_text: str, fallback_text: str = "") -> str:
            low = f"{action_text} {fallback_text}".lower()
            for candidate in valid_actions:
                if candidate in low:
                    return candidate
            return ""

        try:
            future = _LLM_POOL.submit(self.llm.invoke, prompt)
            result = future.result(timeout=_LLM_TIMEOUT)
            raw = getattr(result, "content", str(result))
            raw_text = raw if isinstance(raw, str) else str(raw)
            if isinstance(raw, str) and raw.strip().startswith("```"):
                raw = raw.strip().strip("`")
                if raw.startswith("json"):
                    raw = raw[4:].strip()
            data = {}
            if isinstance(raw, str):
                try:
                    data = json.loads(raw)
                except Exception:
                    low = raw.lower()
                    action_guess = ""
                    for candidate in ["farm", "learn", "work", "trade", "socialize", "teach"]:
                        if candidate in low:
                            action_guess = candidate
                            break
                    data = {
                        "action": action_guess,
                        "target": "",
                        "message": "",
                        "reason": raw.strip()[:180],
                    }
            else:
                data = raw

            action = normalize_action(str(data.get("action", "")).strip(), raw_text)
            reason = str(data.get("reason", "Model selected action.")).strip()
            target = str(data.get("target", "")).strip()
            message = str(data.get("message", "")).strip()

            if action not in set(valid_actions):
                return {"action": self._rule_decision(), "target": "", "message": ""}

            self.last_reason = f"AI: {reason}"
            return {"action": action, "target": target, "message": message}
        except (FuturesTimeoutError, Exception):
            # Ollama failed — try switching to NVIDIA NIM for this and future calls.
            if "ollama" in self.brain_mode:
                nvidia_llm = self._make_nvidia_llm()
                if nvidia_llm is not None:
                    self.llm = nvidia_llm
                    # Retry once with NVIDIA
                    try:
                        future = _LLM_POOL.submit(self.llm.invoke, prompt)
                        result = future.result(timeout=_LLM_TIMEOUT)
                        raw = getattr(result, "content", str(result))
                        raw_text = raw if isinstance(raw, str) else str(raw)
                        try:
                            data = json.loads(raw_text)
                        except Exception:
                            data = {}
                        action = normalize_action(str(data.get("action", "")), raw_text)
                        if action in valid_actions:
                            self.last_reason = f"AI(nvidia): {str(data.get('reason', ''))[:120]}"
                            return {"action": action, "target": str(data.get("target", "")), "message": str(data.get("message", ""))}
                    except Exception:
                        pass
            self.brain_mode = "fallback"
            return {"action": self._rule_decision(), "target": "", "message": ""}

    def decide_action(self, env: Environment, lib: Library, others: list["HybridAgent"]):
        """Hybrid strategy: safety rules + bounded LLM social choice."""
        if self.state.needs.food < 20:
            return {"action": self._rule_decision(), "target": "", "message": ""}
        return self._llm_decision(env, lib, others)

    def _apply_social_interaction(self, target_agent: "HybridAgent", message: str):
        self.state.needs.social = min(120.0, self.state.needs.social + 8.0)
        target_agent.state.needs.social = min(120.0, target_agent.state.needs.social + 6.0)
        current = self.state.relationships.get(target_agent.state.id, 0.0)
        self.state.relationships[target_agent.state.id] = min(100.0, current + 4.0)
        target_agent.state.relationships[self.state.id] = min(
            100.0,
            target_agent.state.relationships.get(self.state.id, 0.0) + 2.0,
        )
        return f"{self.state.id} socialized with {target_agent.state.id}: {message or 'small talk'}"

    def execute_action(self, action_payload: dict, env: Environment, lib: Library, others: list["HybridAgent"]):
        action = action_payload.get("action", "work")
        target = action_payload.get("target", "")
        message = action_payload.get("message", "")

        if action == "farm":
            recovered = min(env.resources, 20)
            self.state.needs.food += recovered
            env.resources -= recovered
            return f"{self.state.id} farmed (+{recovered:.1f} food)."
        elif action == "learn":
            self.state.needs.knowledge += 10
            # Skill evolution: learning sharpens a random existing skill.
            if self.state.skills:
                skill = random.choice(list(self.state.skills.keys()))
                self.state.skills[skill] = min(100.0, self.state.skills[skill] + random.uniform(0.5, 2.0))
            lib.store(f"{self.state.id} learned from society library.", source_agent=self.state.id)
            return f"{self.state.id} researched (+10 knowledge)."
        elif action == "work":
            earned = int(12 + env.economic_index * 8)
            self.state.needs.money += earned
            # Skill evolution: practice sharpens top skill.
            if self.state.skills:
                top = max(self.state.skills, key=self.state.skills.get)
                self.state.skills[top] = min(100.0, self.state.skills[top] + random.uniform(0.2, 1.0))
            return f"{self.state.id} worked (+{earned} money)."
        elif action == "trade":
            if self.state.needs.money >= 8:
                self.state.needs.money -= 8
                self.state.needs.food += 6
                return f"{self.state.id} traded money for food."
            return f"{self.state.id} wanted to trade but lacked money."
        elif action == "socialize":
            candidates = [x for x in others if x.state.id != self.state.id and x.state.alive]
            if not candidates:
                return f"{self.state.id} had no one to socialize with."

            chosen = next((x for x in candidates if x.state.id == target), None)
            if chosen is None:
                chosen = random.choice(candidates)
            return self._apply_social_interaction(chosen, message)
        elif action == "teach":
            candidates = [x for x in others if x.state.id != self.state.id and x.state.alive]
            if not candidates:
                return f"{self.state.id} found no student to teach."
            chosen = next((x for x in candidates if x.state.id == target), None)
            if chosen is None:
                chosen = random.choice(candidates)
            chosen.state.needs.knowledge += 4
            self.state.needs.social = min(120.0, self.state.needs.social + 3.0)
            # Skill transfer: student gains a point in teacher's strongest skill.
            if self.state.skills:
                best = max(self.state.skills, key=self.state.skills.get)
                cur = chosen.state.skills.get(best, 0.0)
                chosen.state.skills[best] = min(100.0, cur + random.uniform(1.0, 3.0))
            lesson = message or "shared practical advice"
            lib.store(f"{self.state.id} taught {chosen.state.id}: {lesson}", source_agent=self.state.id)
            return f"{self.state.id} taught {chosen.state.id}."
        return f"{self.state.id} idled."

    def _clamp_needs(self):
        """Keep needs within valid bounds."""
        n = self.state.needs
        n.food = max(0.0, min(150.0, n.food))
        n.money = max(0.0, n.money)
        n.knowledge = max(0.0, n.knowledge)
        n.social = max(0.0, min(120.0, n.social))

    def loop(self, env: Environment, lib: Library, others: list["HybridAgent"], tick: int):
        """Standard cycle."""
        if not self.state.alive:
            return {"agent": self.state.id, "action": "dead", "reason": "Agent is not alive.", "summary": "No action."}
        self.observe_environment(env, lib)
        action_payload = self.decide_action(env, lib, others)
        summary = self.execute_action(action_payload, env, lib, others)
        self._clamp_needs()
        event = {
            "agent": self.state.id,
            "role": self.state.role,
            "action": action_payload.get("action", "work"),
            "target": action_payload.get("target", ""),
            "message": action_payload.get("message", ""),
            "reason": self.last_reason,
            "summary": summary,
            "alive": self.state.alive,
        }
        self.state.memory.append(
            MemoryEvent(tick=tick, event_type="decision", content=json.dumps(event, ensure_ascii=True))
        )
        # Trim memory to prevent unbounded growth.
        if len(self.state.memory) > _MAX_MEMORY:
            self.state.memory = self.state.memory[-_MAX_MEMORY:]
        lib.store(f"tick={tick} {self.state.id} -> {event['action']} ({event['summary']})", source_agent=self.state.id)
        return event
