class Library:
    """Shared Vector DB mock."""
    def __init__(self):
        self.knowledge_base = []
        self.agent_memories = {}
    
    def store(self, fact: str, source_agent: str | None = None):
        self.knowledge_base.append(fact)
        if source_agent:
            self.agent_memories.setdefault(source_agent, []).append(fact)

    def query(self, topic: str) -> str:
        matches = [f for f in self.knowledge_base if topic.lower() in f.lower()]
        return "Known facts: " + ", ".join(matches[-5:])

    def recall_agent_memory(self, agent_id: str, limit: int = 5) -> list[str]:
        return self.agent_memories.get(agent_id, [])[-limit:]
