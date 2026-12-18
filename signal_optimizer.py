"""Dhaka signal timing optimizer.

Webster (1958) optimum cycle + proportional green splits, degree of
saturation, Webster two-term delay, and a deterministic second-by-second
queue simulation. Vehicle mix is converted to passenger car units (PCU)
so rickshaw / CNG / bus heavy Dhaka approaches can be modelled honestly.

Educational / screening tool only -- not a substitute for a traffic
engineering study, field saturation-flow measurement, or signal design
approval.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import math

# Illustrative PCU factors (user-editable). Values are commonly used
# textbook-style factors, NOT a claimed official Bangladesh standard.
PCU_FACTORS = {
    "car": 1.0, "motorcycle": 0.5, "cng_auto_rickshaw": 0.75,
    "rickshaw": 1.5, "bus": 2.5, "truck": 2.5, "bicycle": 0.5,
}

@dataclass
class Approach:
    name: str
    vehicles_per_hour: dict          # {"car": 600, "rickshaw": 200, ...}
    lanes: int = 2
    saturation_flow_per_lane: float = 1800.0  # PCU/h/lane, measure in field
    min_green_s: float = 10.0

    @property
    def demand_pcu_h(self) -> float:
        total = 0.0
        for kind, count in self.vehicles_per_hour.items():
            if kind not in PCU_FACTORS:
                raise ValueError(f"unknown vehicle type: {kind!r} "
                                 f"(known: {sorted(PCU_FACTORS)})")
            if count < 0:
                raise ValueError("vehicle counts must be >= 0")
            total += count * PCU_FACTORS[kind]
        return total

    @property
    def saturation_flow(self) -> float:
        return self.lanes * self.saturation_flow_per_lane

    @property
    def flow_ratio(self) -> float:   # y = q / s
        return self.demand_pcu_h / self.saturation_flow


def webster_optimum_cycle(approaches, lost_time_per_phase_s=4.0,
                          min_cycle_s=40.0, max_cycle_s=180.0):
    """C0 = (1.5L + 5) / (1 - Y), L = total lost time, Y = sum(y_i)."""
    Y = sum(a.flow_ratio for a in approaches)
    L = lost_time_per_phase_s * len(approaches)
    if Y >= 1.0:
        return {"cycle_s": max_cycle_s, "Y": Y, "lost_time_s": L,
                "oversaturated": True,
                "note": "Y>=1: demand exceeds capacity at any cycle; "
                        "geometric / demand measures needed, not just timing."}
    c0 = (1.5 * L + 5.0) / (1.0 - Y)
    return {"cycle_s": min(max(c0, min_cycle_s), max_cycle_s), "Y": Y,
            "lost_time_s": L, "oversaturated": False, "note": ""}


def allocate_greens(approaches, cycle_s, lost_time_per_phase_s=4.0):
    """Effective greens proportional to y_i, respecting min greens."""
    L = lost_time_per_phase_s * len(approaches)
    available = cycle_s - L
    if available <= 0:
        raise ValueError("cycle too short for lost time")
    Y = sum(a.flow_ratio for a in approaches) or 1e-9
    greens = [max(a.min_green_s, available * a.flow_ratio / Y)
              for a in approaches]
    # rescale non-minimum greens if min-green clamping broke the total
    excess = sum(greens) - available
    if abs(excess) > 1e-6:
        free = [i for i, a in enumerate(approaches)
                if greens[i] > a.min_green_s + 1e-9]
        free_total = sum(greens[i] for i in free)
        if free and free_total > excess:
            for i in free:
                greens[i] -= excess * greens[i] / free_total
    return greens


def degree_of_saturation(approach, green_s, cycle_s):
    capacity = approach.saturation_flow * green_s / cycle_s  # PCU/h
    return approach.demand_pcu_h / capacity if capacity else math.inf


def webster_delay_s(approach, green_s, cycle_s):
    """Webster two-term delay (uniform + random), seconds per PCU."""
    lam = green_s / cycle_s
    x = degree_of_saturation(approach, green_s, cycle_s)
    q = approach.demand_pcu_h / 3600.0          # PCU/s
    if x >= 1.0:
        return math.inf
    uniform = cycle_s * (1 - lam) ** 2 / (2 * (1 - lam * x))
    random = x ** 2 / (2 * q * (1 - x)) if q > 0 else 0.0
    return uniform + random


def simulate_queues(approaches, greens, cycle_s, duration_s=3600):
    """Deterministic 1-second queue simulation, one phase per approach.

    Arrivals are uniform at the mean rate (no platooning); discharge at
    saturation flow during that approach's green. Returns per-approach
    max / mean queue (PCU) and total delay (PCU-seconds).
    """
    starts, t = [], 0.0
    for g in greens:
        starts.append(t); t += g + (cycle_s - sum(greens)) / len(greens)
    stats = []
    for a, g, start in zip(approaches, greens, starts):
        arrival = a.demand_pcu_h / 3600.0
        discharge = a.saturation_flow / 3600.0
        queue = max_q = delay = 0.0
        for sec in range(int(duration_s)):
            phase_t = (sec - start) % cycle_s
            queue += arrival
            if phase_t < g:
                queue = max(0.0, queue - discharge)
            max_q = max(max_q, queue); delay += queue
        stats.append({"approach": a.name, "max_queue_pcu": round(max_q, 1),
                      "mean_queue_pcu": round(delay / duration_s, 2),
                      "total_delay_pcu_s": round(delay)})
    return stats


def optimize(approaches, lost_time_per_phase_s=4.0):
    """Full pipeline: cycle -> greens -> saturation, delay, simulation."""
    cyc = webster_optimum_cycle(approaches, lost_time_per_phase_s)
    cycle = cyc["cycle_s"]
    greens = allocate_greens(approaches, cycle, lost_time_per_phase_s)
    rows = []
    for a, g in zip(approaches, greens):
        d = webster_delay_s(a, g, cycle)
        rows.append({
            "approach": a.name, "demand_pcu_h": round(a.demand_pcu_h),
            "flow_ratio_y": round(a.flow_ratio, 3),
            "green_s": round(g, 1),
            "degree_of_saturation_x": round(
                degree_of_saturation(a, g, cycle), 3),
            "webster_delay_s_per_pcu": (None if math.isinf(d)
                                        else round(d, 1)),
        })
    total_demand = sum(a.demand_pcu_h for a in approaches)
    weighted = [r for r in rows if r["webster_delay_s_per_pcu"] is not None]
    avg_delay = (sum(r["webster_delay_s_per_pcu"] * r["demand_pcu_h"]
                     for r in weighted) / total_demand
                 if weighted and total_demand else None)
    return {"cycle_s": round(cycle, 1), "Y": round(cyc["Y"], 3),
            "oversaturated": cyc["oversaturated"], "note": cyc["note"],
            "approaches": rows,
            "demand_weighted_delay_s_per_pcu":
                None if avg_delay is None else round(avg_delay, 1),
            "simulation_1h": simulate_queues(approaches, greens, cycle)}


def sensitivity(approaches, demand_factors=(0.7, 0.85, 1.0, 1.15, 1.3)):
    """Re-optimize at scaled demand: when does the junction break?"""
    out = []
    for f in demand_factors:
        scaled = [Approach(a.name,
                           {k: v * f for k, v in
                            a.vehicles_per_hour.items()},
                           a.lanes, a.saturation_flow_per_lane,
                           a.min_green_s) for a in approaches]
        r = optimize(scaled)
        out.append({"demand_factor": f, "cycle_s": r["cycle_s"],
                    "Y": r["Y"], "oversaturated": r["oversaturated"],
                    "avg_delay_s_per_pcu":
                        r["demand_weighted_delay_s_per_pcu"]})
    return out


if __name__ == "__main__":
    import json, sys
    data = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else None
    if data:
        apps = [Approach(**a) for a in data["approaches"]]
    else:  # built-in illustrative example (synthetic counts)
        apps = [
            Approach("North (Mirpur Rd)", {"car": 488, "bus": 68,
                     "cng_auto_rickshaw": 165, "rickshaw": 105,
                     "motorcycle": 225}, lanes=3),
            Approach("South", {"car": 435, "bus": 60,
                     "cng_auto_rickshaw": 150, "rickshaw": 90,
                     "motorcycle": 195}, lanes=3),
            Approach("East", {"car": 240, "bus": 30,
                     "cng_auto_rickshaw": 120, "rickshaw": 135,
                     "motorcycle": 135}, lanes=2),
            Approach("West", {"car": 225, "bus": 26,
                     "cng_auto_rickshaw": 112, "rickshaw": 128,
                     "motorcycle": 128}, lanes=2),
        ]
    result = optimize(apps)
    result["sensitivity"] = sensitivity(apps)
    print(json.dumps(result, indent=2))
