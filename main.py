import time

from models import AgentState, Identity
from agent import HybridAgent
from environment import Environment
from institutions import Library


def build_default_society():
    env = Environment()
    lib = Library()

    agents = [
        # --- Primary Production ---
        HybridAgent(AgentState(id="A1", role="FoodProducer",
            skills={"farming": 90, "nutrition": 72},
            identity=Identity(personality="hardworking", long_term_goal="feed the entire society reliably"))),
        HybridAgent(AgentState(id="A2", role="WaterManager",
            skills={"hydrology": 85, "sanitation": 78},
            identity=Identity(personality="meticulous", long_term_goal="guarantee clean water for every citizen"))),
        HybridAgent(AgentState(id="A3", role="EnergyOperator",
            skills={"power_systems": 88, "maintenance": 70},
            identity=Identity(personality="steady", long_term_goal="keep the lights on and energy sustainable"))),

        # --- Infrastructure & Manufacturing ---
        HybridAgent(AgentState(id="A4", role="Builder",
            skills={"construction": 86, "planning": 74},
            identity=Identity(personality="pragmatic", long_term_goal="build durable housing and infrastructure"))),
        HybridAgent(AgentState(id="A5", role="Manufacturer",
            skills={"fabrication": 84, "materials": 76},
            identity=Identity(personality="industrious", long_term_goal="produce essential tools and goods for all"))),
        HybridAgent(AgentState(id="A6", role="Technician",
            skills={"engineering": 82, "repair": 80},
            identity=Identity(personality="analytical", long_term_goal="keep every system and machine running"))),

        # --- Health ---
        HybridAgent(AgentState(id="A7", role="Doctor",
            skills={"medicine": 92, "diagnosis": 85},
            identity=Identity(personality="compassionate", long_term_goal="heal the sick and reduce suffering"))),
        HybridAgent(AgentState(id="A8", role="PublicHealthManager",
            skills={"epidemiology": 80, "prevention": 82},
            identity=Identity(personality="cautious", long_term_goal="prevent disease and protect population health"))),

        # --- Knowledge & Education ---
        HybridAgent(AgentState(id="A9", role="Teacher",
            skills={"pedagogy": 86, "communication": 78},
            identity=Identity(personality="patient", long_term_goal="transfer skills and raise the next generation"))),
        HybridAgent(AgentState(id="A10", role="Researcher",
            skills={"research": 90, "innovation": 84},
            identity=Identity(personality="curious", long_term_goal="discover new knowledge and drive innovation"))),
        HybridAgent(AgentState(id="A11", role="Librarian",
            skills={"classification": 88, "archival": 76},
            identity=Identity(personality="organized", long_term_goal="preserve and provide access to all knowledge"))),

        # --- Economy & Logistics ---
        HybridAgent(AgentState(id="A12", role="Trader",
            skills={"economics": 86, "negotiation": 82},
            identity=Identity(personality="opportunistic", long_term_goal="distribute resources fairly and grow wealth"))),
        HybridAgent(AgentState(id="A13", role="Transporter",
            skills={"logistics": 84, "navigation": 78},
            identity=Identity(personality="energetic", long_term_goal="move goods and people where they are needed"))),

        # --- Governance & Security ---
        HybridAgent(AgentState(id="A14", role="Governor",
            skills={"leadership": 88, "lawmaking": 80},
            identity=Identity(personality="diplomatic", long_term_goal="create fair rules and guide society forward"))),
        HybridAgent(AgentState(id="A15", role="Security",
            skills={"protection": 86, "crisis_response": 82},
            identity=Identity(personality="vigilant", long_term_goal="protect citizens and respond to emergencies"))),
    ]

    # Seed weak social graph so relationships can evolve.
    ids = [a.state.id for a in agents]
    for a in agents:
        a.state.relationships = {x: 5.0 for x in ids if x != a.state.id}

    return env, lib, agents


def run_tick(env: Environment, lib: Library, agents: list[HybridAgent], tick: int, action_gap: float = 0.0):
    world_events = env.tick([a.state for a in agents], tick)
    agent_events = []
    for a in agents:
        agent_events.append(a.loop(env, lib, agents, tick))
        if action_gap > 0:
            time.sleep(action_gap)

    return {
        "tick": tick,
        "world_events": world_events,
        "agent_events": agent_events,
        "world_reserves": env.resources,
    }


def run_simulation(total_ticks=10):
    env, lib, agents = build_default_society()

    print("=== STARTING SOCITY SIMULATION ===")
    for t in range(total_ticks):
        print(f"\n--- TICK {t+1} ---")

        summary = run_tick(env, lib, agents, t + 1, action_gap=0.5)
        for e in summary["world_events"]:
            print(f"[WORLD] {e['message']}")
        for e in summary["agent_events"]:
            print(f"[AGENT] {e['summary']} | reason={e['reason']}")

        print(f"World reserves: {summary['world_reserves']}")
        time.sleep(0.5)


if __name__ == "__main__":
    run_simulation(10)