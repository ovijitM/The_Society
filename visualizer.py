import os
import sys
import time

import streamlit as st

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from main import build_default_society, run_tick

st.set_page_config(page_title="Society Visualizer", layout="wide")
st.title("Society Visualizer: AI Agent Activity")
st.caption("Live view of agent decisions, social ties, memory, and world state.")
st.info("Run with: streamlit run The_socity/visualizer.py")


def snapshot_state(tick: int):
    agents = st.session_state.soc_agents
    alive = [a for a in agents if a.state.alive]
    avg_food = sum(a.state.needs.food for a in agents) / max(1, len(agents))
    avg_money = sum(a.state.needs.money for a in agents) / max(1, len(agents))
    avg_knowledge = sum(a.state.needs.knowledge for a in agents) / max(1, len(agents))
    avg_social = sum(a.state.needs.social for a in agents) / max(1, len(agents))
    return {
        "tick": tick,
        "alive": len(alive),
        "resources": st.session_state.soc_env.resources,
        "avg_food": avg_food,
        "avg_money": avg_money,
        "avg_knowledge": avg_knowledge,
        "avg_social": avg_social,
    }


def _scale(values: list[float], low: float, high: float, out_low: float, out_high: float) -> list[float]:
    if not values:
        return []
    if high <= low:
        return [(out_low + out_high) / 2.0 for _ in values]
    return [out_low + ((v - low) / (high - low)) * (out_high - out_low) for v in values]


def render_svg_line_chart(points: list[dict], keys: list[str], title: str):
    if len(points) < 2:
        st.info(f"{title}: need at least 2 ticks.")
        return

    width = 900
    height = 260
    margin = 36
    x_values = [float(p["tick"]) for p in points]
    x_min, x_max = min(x_values), max(x_values)
    all_y = []
    for k in keys:
        all_y.extend([float(p[k]) for p in points])
    y_min, y_max = min(all_y), max(all_y)

    sx = _scale(x_values, x_min, x_max, margin, width - margin)
    colors = ["#2563eb", "#16a34a", "#dc2626", "#7c3aed", "#ea580c", "#0f766e"]

    parts = []
    parts.append(f'<svg viewBox="0 0 {width} {height}" width="100%" height="{height}" style="border:1px solid #ddd;background:#fff">')
    parts.append(f'<text x="{margin}" y="22" fill="#111" font-size="14" font-family="sans-serif">{title}</text>')
    parts.append(f'<line x1="{margin}" y1="{height-margin}" x2="{width-margin}" y2="{height-margin}" stroke="#999"/>')
    parts.append(f'<line x1="{margin}" y1="{margin}" x2="{margin}" y2="{height-margin}" stroke="#999"/>')

    for i, key in enumerate(keys):
        y_values = [float(p[key]) for p in points]
        sy = _scale(y_values, y_min, y_max, height - margin, margin)
        path = " ".join([f"{sx[idx]},{sy[idx]}" for idx in range(len(sx))])
        color = colors[i % len(colors)]
        parts.append(f'<polyline points="{path}" fill="none" stroke="{color}" stroke-width="2"/>')
        lx = margin + i * 150
        parts.append(f'<rect x="{lx}" y="{height-24}" width="10" height="10" fill="{color}"/>')
        parts.append(f'<text x="{lx+14}" y="{height-14}" fill="#222" font-size="12" font-family="sans-serif">{key}</text>')

    parts.append("</svg>")
    st.markdown("".join(parts), unsafe_allow_html=True)


def render_action_bars(action_count: dict[str, int]):
    if not action_count:
        st.info("No action data yet.")
        return
    mx = max(action_count.values())
    rows = []
    for action, count in sorted(action_count.items(), key=lambda x: x[1], reverse=True):
        blocks = int((count / max(1, mx)) * 30)
        bar = "#" * blocks
        rows.append(f"{action:<12} | {bar} ({count})")
    st.code("\n".join(rows), language="text")


if "soc_env" not in st.session_state:
    env, lib, agents = build_default_society()
    st.session_state.soc_env = env
    st.session_state.soc_lib = lib
    st.session_state.soc_agents = agents
    st.session_state.soc_tick = 0
    st.session_state.soc_logs = []
    st.session_state.soc_running = False
    st.session_state.soc_tick_delay = 0.35
    st.session_state.soc_action_gap = 0.5
    st.session_state.soc_stats = [
        {
            "tick": 0,
            "alive": len(agents),
            "resources": env.resources,
            "avg_food": sum(a.state.needs.food for a in agents) / len(agents),
            "avg_money": sum(a.state.needs.money for a in agents) / len(agents),
            "avg_knowledge": sum(a.state.needs.knowledge for a in agents) / len(agents),
            "avg_social": sum(a.state.needs.social for a in agents) / len(agents),
        }
    ]


def reset_simulation():
    env, lib, agents = build_default_society()
    st.session_state.soc_env = env
    st.session_state.soc_lib = lib
    st.session_state.soc_agents = agents
    st.session_state.soc_tick = 0
    st.session_state.soc_logs = []
    st.session_state.soc_running = False
    st.session_state.soc_action_gap = 0.5
    st.session_state.soc_stats = [
        {
            "tick": 0,
            "alive": len(agents),
            "resources": env.resources,
            "avg_food": sum(a.state.needs.food for a in agents) / len(agents),
            "avg_money": sum(a.state.needs.money for a in agents) / len(agents),
            "avg_knowledge": sum(a.state.needs.knowledge for a in agents) / len(agents),
            "avg_social": sum(a.state.needs.social for a in agents) / len(agents),
        }
    ]


def run_ticks(num_ticks: int):
    for _ in range(max(0, num_ticks)):
        st.session_state.soc_tick += 1
        tick_summary = run_tick(
            st.session_state.soc_env,
            st.session_state.soc_lib,
            st.session_state.soc_agents,
            st.session_state.soc_tick,
            action_gap=float(st.session_state.soc_action_gap),
        )
        st.session_state.soc_logs.append(tick_summary)
        st.session_state.soc_stats.append(snapshot_state(st.session_state.soc_tick))


left, right = st.columns([1, 2])

with left:
    st.subheader("Controls")
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        if st.button("Run 1 Tick", width="stretch"):
            run_ticks(1)
    with c2:
        if st.button("Run 10 Ticks", width="stretch"):
            run_ticks(10)
    with c3:
        if st.button("Continue", width="stretch"):
            st.session_state.soc_running = True
            st.rerun()
    with c4:
        if st.button("Pause", width="stretch"):
            st.session_state.soc_running = False
    with c5:
        if st.button("Reset", width="stretch"):
            reset_simulation()
            st.rerun()

    st.session_state.soc_tick_delay = st.slider(
        "Tick speed (seconds)",
        min_value=0.05,
        max_value=1.0,
        value=float(st.session_state.soc_tick_delay),
        step=0.05,
    )
    st.session_state.soc_action_gap = st.slider(
        "Per-action gap (seconds)",
        min_value=0.0,
        max_value=1.5,
        value=float(st.session_state.soc_action_gap),
        step=0.05,
    )
    st.write(f"running={st.session_state.soc_running}")

    st.metric("Current Tick", st.session_state.soc_tick)
    st.metric("World Resources", f"{st.session_state.soc_env.resources:.1f}")
    st.metric("Economy Index", f"{st.session_state.soc_env.economic_index:.2f}")
    st.metric("Stability Index", f"{st.session_state.soc_env.stability_index:.2f}")
    llm_count = sum(1 for a in st.session_state.soc_agents if getattr(a, "llm", None) is not None)
    st.metric("AI Brains Connected", f"{llm_count}/{len(st.session_state.soc_agents)}")

    st.subheader("Agent State")
    for agent in st.session_state.soc_agents:
        state = agent.state
        with st.container(border=True):
            st.markdown(f"**{state.id}** ({state.role})")
            st.write(f"alive={state.alive} | food={state.needs.food:.1f} | money={state.needs.money:.1f} | knowledge={state.needs.knowledge:.1f}")
            st.write(f"social={state.needs.social:.1f} | personality={state.identity.personality}")
            st.write(f"brain_mode={agent.brain_mode}")
            st.write(f"last reason: {agent.last_reason or 'N/A'}")
            st.write(f"goal: {state.identity.long_term_goal}")

with right:
    st.subheader("Society Graph")
    graph_lines = [
        "digraph G {",
        "rankdir=LR;",
        'node [style=filled, fontname="Helvetica"];',
        'World [shape=box, fillcolor="#f0f0f0"];',
    ]

    for a in st.session_state.soc_agents:
        graph_lines.append(
            f'{a.state.id} [shape=ellipse, fillcolor="#90caf9", label="{a.state.id}\\n{a.state.role}"];'
        )
        graph_lines.append(f'World -> {a.state.id} [label="constraints", color="#777777", style=dashed];')

    if st.session_state.soc_logs:
        last = st.session_state.soc_logs[-1]
        for ev in last["agent_events"]:
            if not ev:
                continue
            actor = ev["agent"]
            action = ev.get("action", "none")
            target = ev.get("target", "")
            action_node = f'{actor}_act_{st.session_state.soc_tick}'
            graph_lines.append(
                f'{action_node} [shape=box, fillcolor="#a5d6a7", label="{action}"];'
            )
            graph_lines.append(f'{actor} -> {action_node} [label="did", color="#2e7d32"];')
            if target:
                graph_lines.append(f'{actor} -> {target} [label="target", color="#1e88e5"];')

    graph_lines.append("}")
    st.graphviz_chart("\n".join(graph_lines))

st.subheader("Society Growth")
if st.session_state.soc_stats:
    render_svg_line_chart(st.session_state.soc_stats, ["alive", "resources"], "Population and Resources")
    render_svg_line_chart(
        st.session_state.soc_stats,
        ["avg_food", "avg_money", "avg_knowledge", "avg_social"],
        "Average Need Curves",
    )

st.subheader("Action Distribution (Last Tick)")
if st.session_state.soc_logs:
    action_count = {}
    for ev in st.session_state.soc_logs[-1]["agent_events"]:
        if not ev:
            continue
        act = ev.get("action", "none")
        action_count[act] = action_count.get(act, 0) + 1
    render_action_bars(action_count)
else:
    st.info("No action data yet.")

st.subheader("Decision Log")
if not st.session_state.soc_logs:
    st.info("No ticks yet. Press 'Run 1 Tick'.")
else:
    for item in reversed(st.session_state.soc_logs[-10:]):
        with st.container(border=True):
            st.markdown(f"**Tick {item['tick']}**")
            for we in item["world_events"]:
                st.write(f"WORLD: {we['message']}")
            for ae in item["agent_events"]:
                if ae:
                    st.write(
                        f"AGENT {ae['agent']} ({ae['role']}): action={ae['action']}"
                        f" | target={ae.get('target','-') or '-'}"
                        f" | reason={ae['reason']}"
                    )

st.subheader("Shared Library Memory")
if st.session_state.soc_lib.knowledge_base:
    for fact in reversed(st.session_state.soc_lib.knowledge_base[-20:]):
        st.write(f"- {fact}")
else:
    st.info("No shared memory entries yet.")


# Auto-simulation loop controlled by Continue/Pause buttons.
if st.session_state.soc_running:
    run_ticks(1)
    time.sleep(float(st.session_state.soc_tick_delay))
    st.rerun()
