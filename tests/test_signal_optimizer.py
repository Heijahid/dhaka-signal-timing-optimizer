import math, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
from signal_optimizer import (Approach, webster_optimum_cycle,
    allocate_greens, degree_of_saturation, optimize, sensitivity)

def two():
    # y = 900/1800 = 0.5 and 450/1800 = 0.25  -> Y=0.75, L=8
    return [Approach("A", {"car": 900}, lanes=1),
            Approach("B", {"car": 450}, lanes=1)]

def test_pcu_conversion():
    a = Approach("X", {"car": 100, "rickshaw": 100, "bus": 10})
    assert a.demand_pcu_h == 100 + 150 + 25

def test_webster_cycle_known_case():
    r = webster_optimum_cycle(two())
    # C0 = (1.5*8+5)/(1-0.75) = 17/0.25 = 68 s
    assert abs(r["cycle_s"] - 68.0) < 1e-9 and not r["oversaturated"]

def test_greens_sum_and_proportional():
    apps = two(); greens = allocate_greens(apps, 68.0)
    assert abs(sum(greens) - 60.0) < 1e-6          # 68 - L(8)
    assert abs(greens[0] / greens[1] - 2.0) < 1e-6  # proportional to y

def test_equal_saturation_when_proportional():
    apps = two(); greens = allocate_greens(apps, 68.0)
    xs = [degree_of_saturation(a, g, 68.0) for a, g in zip(apps, greens)]
    assert abs(xs[0] - xs[1]) < 1e-9 and xs[0] < 1.0

def test_oversaturated_flag():
    apps = [Approach("A", {"car": 2000}, lanes=1),
            Approach("B", {"car": 2000}, lanes=1)]
    r = optimize(apps)
    assert r["oversaturated"] and r["Y"] > 1.0

def test_min_green_respected():
    apps = [Approach("A", {"car": 1700}, lanes=1),
            Approach("B", {"car": 10}, lanes=1, min_green_s=15.0)]
    greens = allocate_greens(apps, 120.0)
    assert greens[1] >= 15.0 - 1e-9

def test_sensitivity_monotonic_cycle():
    rows = sensitivity(two(), (0.7, 1.0))
    assert rows[1]["cycle_s"] >= rows[0]["cycle_s"]

def test_unknown_vehicle_rejected():
    try:
        Approach("A", {"hovercraft": 5}).demand_pcu_h
        assert False
    except ValueError:
        pass

if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_"):
            fn(); print("PASS", name)
