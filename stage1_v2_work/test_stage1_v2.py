"""Self-contained verification, adversarial tamper, anti-hijack, and benchmark suite
for Stage 1 v2 deterministic reasoning modules.

Run via:
    python -B test_stage1_v2.py
"""

from __future__ import annotations

import ast
import copy
import json
import multiprocessing
import platform
import statistics
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from stage1_v2_checker import verify_certificate
from stage1_v2_parser import parse_and_verify

EXPECTED_KEYS = {"handled", "domain", "answer", "certificate", "abstain_reason"}


# ---------------------------------------------------------------------------
# Top-level spawn-safe worker helpers (Windows multiprocessing compatible)
# ---------------------------------------------------------------------------


def mp_worker_parse(question: str) -> dict[str, Any]:
    return parse_and_verify(question)


def mp_worker_verify(payload: tuple[str, dict[str, Any], str]) -> bool:
    q, cert, ans = payload
    return verify_certificate(q, cert, ans)


# ---------------------------------------------------------------------------
# Gate 1: >=160 Positive Test Cases across all 6 domains
# ---------------------------------------------------------------------------


def build_positive_cases() -> list[tuple[str, str, str]]:
    """Return list of (domain, question, expected_exact_answer)."""
    cases: list[tuple[str, str, str]] = [
        # --- Domain 1: arithmetic (28 cases) ---
        ("arithmetic", "What is (12 + 8) * 3 - 4 / 2?", "58"),
        ("arithmetic", "Calculate 2^10 - 24", "1000"),
        ("arithmetic", "Compute 3/4 + 5/6", "19/12"),
        ("arithmetic", "Evaluate 15 \u00d7 (4 \u2212 1) \u00f7 9", "5"),
        ("arithmetic", "12.5 + 3.75 * 4", "27.5"),
        ("arithmetic", "100 - 25 * 3 + 15", "40"),
        ("arithmetic", "(10 + 5) * (20 - 8) / 6", "30"),
        ("arithmetic", "2**8 + 3**4", "337"),
        ("arithmetic", "7/8 - 1/3", "13/24"),
        ("arithmetic", "1/3 + 1/6 + 1/2", "1"),
        ("arithmetic", "0.1 + 0.2", "0.3"),
        ("arithmetic", "1,250 + 2,750 - 500", "3500"),
        ("arithmetic", "-(5 + 3) * 4", "-32"),
        ("arithmetic", "((2 + 3) * (4 + 6)) / 25", "2"),
        ("arithmetic", "5^3 - 4^3 + 3^3", "88"),
        ("arithmetic", "1000 / 8 / 5", "25"),
        ("arithmetic", "What is 144 / (6 * 4) + 9?", "15"),
        ("arithmetic", "If I buy 4 items at $12.50 each and 3 items at $7.25 each, what is the total cost?", "$71.75"),
        ("arithmetic", "What is the total cost of 5 bolts at $0.40 each and 2 nuts at $0.25 each?", "$2.5"),
        ("arithmetic", "Buying 6 cells at $4.50 each and 1 BMS at $35 each, what is the total?", "$62"),
        ("arithmetic", "Split $180 equally among 6 people", "$30"),
        ("arithmetic", "Divide 250 among 4 equal parts", "62.5"),
        ("arithmetic", "Share $100 equally between 3 friends", "$100/3"),
        ("arithmetic", "Start with 50, multiply by 3, subtract 18, and divide by 6", "22"),
        ("arithmetic", "Take 10, add 15, multiply by 4, minus 20", "80"),
        ("arithmetic", "What is the sum of 14, 27, 33, and 16?", "90"),
        ("arithmetic", "What is the average of 10, 20, 30, and 40?", "25"),
        ("arithmetic", "Find the product of 3, 5, and 7", "105"),
        ("arithmetic", "What is the difference between 95 and 38?", "57"),
        ("arithmetic", "\ufeffWhat is 18\u00a0+\u00a024?", "42"),
        # --- Domain 2: percentage_ratio (28 cases) ---
        ("percentage_ratio", "What is 15% of 240?", "36"),
        ("percentage_ratio", "15% off $240", "$204"),
        ("percentage_ratio", "25% off $80", "$60"),
        ("percentage_ratio", "10% more than 500", "550"),
        ("percentage_ratio", "20% less than $150", "$120"),
        ("percentage_ratio", "Add 15% tax to $120", "$138"),
        ("percentage_ratio", "Increase 500 by 12%", "560"),
        ("percentage_ratio", "Decrease $200 by 35%", "$130"),
        ("percentage_ratio", "100 increased by 20% then decreased by 20%", "96"),
        ("percentage_ratio", "Start with $200, increased by 10%, then decreased by 15%", "$187"),
        ("percentage_ratio", "$80 marked up by 25%", "$100"),
        ("percentage_ratio", "A $240 jacket is discounted by 15%. What is the sale price?", "$204"),
        ("percentage_ratio", "1000 increased by 10% then increased by 10% then decreased by 5%", "1149.5"),
        ("percentage_ratio", "After a 20% discount the price is $80. What was the original price?", "$100"),
        ("percentage_ratio", "A price after a 15% tax is $115. What was the pre-tax price?", "$100"),
        ("percentage_ratio", "After a 25% markup, the price is $150. What was the original price?", "$120"),
        ("percentage_ratio", "What percent of 80 is 20?", "25%"),
        ("percentage_ratio", "What percentage of 250 is 75?", "30%"),
        ("percentage_ratio", "45 is what percent of 180?", "25%"),
        ("percentage_ratio", "What is the percentage increase from 50 to 65?", "30%"),
        ("percentage_ratio", "Percentage decrease from 200 to 150", "25%"),
        ("percentage_ratio", "Percentage change from 200 to 150", "-25%"),
        ("percentage_ratio", "Percentage change from 80 to 100", "25%"),
        ("percentage_ratio", "Ratio 3:5 total 160", "60, 100"),
        ("percentage_ratio", "Divide 360 in the ratio 2:3:4", "80, 120, 160"),
        ("percentage_ratio", "Split $450 in the ratio 4:5", "$200, $250"),
        ("percentage_ratio", "If 4 apples cost $6, how much do 10 apples cost?", "$15"),
        ("percentage_ratio", "Solve proportion 3:5 = x:40", "24"),
        ("percentage_ratio", "3:4 = 15:x", "20"),
        # --- Domain 3: rate_work (28 cases) ---
        ("rate_work", "At 65 km/h for 2 hours 30 minutes, how far do you travel?", "162.5 km"),
        ("rate_work", "Driving at 60 mph for 1.5 hours, what distance is covered?", "90 mi"),
        ("rate_work", "At 12 m/s for 45 seconds", "540 m"),
        ("rate_work", "How far do you travel at 80 km/h for 3 hours 15 minutes?", "260 km"),
        ("rate_work", "At 100 km/h for 45 minutes", "75 km"),
        ("rate_work", "How long does it take to travel 195 km at 65 km/h?", "3 h"),
        ("rate_work", "How long to drive 150 miles at 60 mph?", "2.5 h"),
        ("rate_work", "How long does it take to travel 600 m at 15 m/s?", "40 s"),
        ("rate_work", "What is the average speed to travel 150 km in 2 hours 30 minutes?", "60 km/h"),
        ("rate_work", "What is the speed for 210 miles in 3 hours 30 minutes?", "60 mph"),
        ("rate_work", "Average speed to travel 400 m in 50 seconds", "8 m/s"),
        ("rate_work", "Pump A takes 4 hours and pump B takes 6 hours. How long do they take together?", "2.4 h"),
        ("rate_work", "Pump A takes 4h, pump B takes 6h together", "2.4 h"),
        ("rate_work", "Worker A finishes a job in 3 hours and worker B takes 6 hours. How long do they take together?", "2 h"),
        ("rate_work", "Worker A takes 4 hours and worker B takes 5 hours. How long do they take together?", "20/9 h"),
        ("rate_work", "Worker A finishes a job in 3 hours, worker B in 6 hours, worker C in 2 hours. How long working together?", "1 h"),
        ("rate_work", "Pipe A fills a tank in 4 hours and pipe B drains it in 6 hours. How long to fill together?", "12 h"),
        ("rate_work", "Pipe A fills a tank in 3 hours and pipe B drains it in 5 hours. How long to fill together?", "7.5 h"),
        ("rate_work", "Pump A takes 30 min and pump B takes 60 min. How long do they take together?", "20 min"),
        ("rate_work", "Machine A takes 6 days and machine B takes 12 days. How long do they take together?", "4 days"),
        ("rate_work", "What is the power of 48 V at 15 A?", "720 W"),
        ("rate_work", "What is the power in kW of 400 V at 50 A?", "20 kW"),
        ("rate_work", "What is the current of 1200 W at 240 V?", "5 A"),
        ("rate_work", "How many amps is 7.2 kW at 240 V?", "30 A"),
        ("rate_work", "What is the voltage of 960 W at 20 A?", "48 V"),
        ("rate_work", "What is the energy in Wh of a 48 V 20 Ah battery?", "960 Wh"),
        ("rate_work", "What is the energy in kWh of a 48 V 100 Ah battery pack?", "4.8 kWh"),
        ("rate_work", "How long to charge a 60 kWh battery at 7.5 kW?", "8 h"),
        ("rate_work", "How much energy does a 2.5 kW heater running for 4 hours?", "10 kWh"),
        ("rate_work", "How much energy in Wh does a 500 W load running for 30 minutes?", "250 Wh"),
        # --- Domain 4: unit_conversion (32 cases covering ALL 32 required units) ---
        ("unit_conversion", "Convert 1 in to mm", "25.4 mm"),
        ("unit_conversion", "How many mm in 3.5 in?", "88.9 mm"),
        ("unit_conversion", "Convert 250 cm to m", "2.5 m"),
        ("unit_conversion", "Convert 5 km to m", "5000 m"),
        ("unit_conversion", "Convert 10 ft to m", "3.048 m"),
        ("unit_conversion", "Convert 12 yd to ft", "36 ft"),
        ("unit_conversion", "Convert 1 mi to km", "1.609344 km"),
        ("unit_conversion", "Convert 50.8 mm to in", "2 in"),
        ("unit_conversion", "Convert 10 mm to in", "50/127 in"),
        ("unit_conversion", "Convert 2.5 kg to g", "2500 g"),
        ("unit_conversion", "Convert 1 lb to kg", "0.45359237 kg"),
        ("unit_conversion", "Convert 32 oz to lb", "2 lb"),
        ("unit_conversion", "Convert 16 oz to g", "453.59237 g"),
        ("unit_conversion", "Convert 100 N\u00b7m to ft\u00b7lb", "250000000000000000/3389544870828501 ft\u00b7lb"),
        ("unit_conversion", "Convert 10 ft\u00b7lb to N\u00b7m", "3389544870828501/250000000000000 N\u00b7m"),
        ("unit_conversion", "Convert 2 bar to kPa", "200 kPa"),
        ("unit_conversion", "Convert 250 kPa to bar", "2.5 bar"),
        ("unit_conversion", "Convert 100 psi to kPa", "8896443230521/12903200000 kPa"),
        ("unit_conversion", "Convert 3 bar to psi", "387096000000000/8896443230521 psi"),
        ("unit_conversion", "Convert 0 \u00b0C to \u00b0F", "32 \u00b0F"),
        ("unit_conversion", "Convert 100 \u00b0C to \u00b0F", "212 \u00b0F"),
        ("unit_conversion", "Convert -40 \u00b0C to \u00b0F", "-40 \u00b0F"),
        ("unit_conversion", "Convert 68 \u00b0F to \u00b0C", "20 \u00b0C"),
        ("unit_conversion", "Convert 100 \u00b0F to \u00b0C", "340/9 \u00b0C"),
        ("unit_conversion", "Convert 25 \u00b0C to K", "298.15 K"),
        ("unit_conversion", "Convert 300 K to \u00b0C", "26.85 \u00b0C"),
        ("unit_conversion", "Convert 2.5 kW to W", "2500 W"),
        ("unit_conversion", "Convert 750 W to kW", "0.75 kW"),
        ("unit_conversion", "Convert 3.6 kWh to Wh", "3600 Wh"),
        ("unit_conversion", "Convert 1500 Wh to kWh", "1.5 kWh"),
        ("unit_conversion", "Convert 1200 mV to V", "1.2 V"),
        ("unit_conversion", "Convert 500 mA to A", "0.5 A"),
        ("unit_conversion", "Convert 5000 mAh to Ah", "5 Ah"),
        ("unit_conversion", "Convert 2.5 L to mL", "2500 mL"),
        ("unit_conversion", "Convert 10 gal to L", "37.85411784 L"),
        ("unit_conversion", "Convert 500 mL to L", "0.5 L"),
        # --- Domain 5: date_calendar (26 cases) ---
        ("date_calendar", "How many days between 2024-01-01 and 2024-03-01?", "60 days"),
        ("date_calendar", "How many days between 2023-01-01 and 2023-03-01?", "59 days"),
        ("date_calendar", "How many days between 2026-01-01 and 2026-12-31?", "364 days"),
        ("date_calendar", "How many days between 2024-02-28 and 2024-03-01?", "2 days"),
        ("date_calendar", "Days between March 1, 2026 and April 15, 2026", "45 days"),
        ("date_calendar", "How many days from 15 Jan 2026 to 15 Feb 2026?", "31 days"),
        ("date_calendar", "How many business days between 2026-01-05 and 2026-01-09?", "4 business days"),
        ("date_calendar", "How many business days between 2026-01-05 and 2026-01-12?", "5 business days"),
        ("date_calendar", "How many business days between 2026-01-05 and 2026-01-16?", "9 business days"),
        ("date_calendar", "How many business days between 2026-02-02 and 2026-02-16?", "10 business days"),
        ("date_calendar", "What date is 45 days after 2024-02-01?", "2024-03-17"),
        ("date_calendar", "What date is 45 days after 2023-02-01?", "2023-03-18"),
        ("date_calendar", "90 days before March 1, 2025", "2024-12-01"),
        ("date_calendar", "3 weeks after 2026-05-01", "2026-05-22"),
        ("date_calendar", "2 weeks before 2026-03-15", "2026-03-01"),
        ("date_calendar", "Add 100 days to 2026-01-01", "2026-04-11"),
        ("date_calendar", "Subtract 30 days from 2026-03-15", "2026-02-13"),
        ("date_calendar", "2026-06-01 plus 14 days", "2026-06-15"),
        ("date_calendar", "2026-06-01 minus 10 days", "2026-05-22"),
        ("date_calendar", "10 business days after 2026-01-02", "2026-01-16"),
        ("date_calendar", "5 business days after 2026-01-05", "2026-01-12"),
        ("date_calendar", "5 business days before 2026-01-12", "2026-01-05"),
        ("date_calendar", "Add 1 business day to 2026-01-02", "2026-01-05"),
        ("date_calendar", "What day of the week is 2026-12-25?", "Friday"),
        ("date_calendar", "What day of the week was February 29, 2024?", "Thursday"),
        ("date_calendar", "What day of the week is 1 January 2000?", "Saturday"),
        ("date_calendar", "Day of the week for 2026-07-04", "Saturday"),
        # --- Domain 6: linear_equation (26 cases) ---
        ("linear_equation", "3x + 7 = 28", "x = 7"),
        ("linear_equation", "Solve 2(x - 3) + 4 = 14", "x = 8"),
        ("linear_equation", "5x - 2 = 3x + 10", "x = 6"),
        ("linear_equation", "x/4 + 3 = 7", "x = 16"),
        ("linear_equation", "(2/3)x - 1 = 5", "x = 9"),
        ("linear_equation", "0.5x + 1.5 = 4", "x = 5"),
        ("linear_equation", "Solve for t: 4t - 9 = 19", "t = 7"),
        ("linear_equation", "7n + 3 = 2n - 12", "n = -3"),
        ("linear_equation", "3(2x + 1) = 4(x + 3)", "x = 4.5"),
        ("linear_equation", "2x + 1 = 8", "x = 3.5"),
        ("linear_equation", "3x = 10", "x = 10/3"),
        ("linear_equation", "Solve x + y = 20 and x - y = 4", "x = 12, y = 8"),
        ("linear_equation", "2x + 3y = 13; 4x - y = 5", "x = 2, y = 3"),
        ("linear_equation", "Find a and b: 3a + 2b = 16, a - b = 2", "a = 4, b = 2"),
        ("linear_equation", "5x + 2y = 24 and 3x + 4y = 20", "x = 4, y = 2"),
        ("linear_equation", "x + 2y = 10 and 3x - y = 9", "x = 4, y = 3"),
        ("linear_equation", "2p + q = 7 and p + 3q = 11", "p = 2, q = 3"),
        ("linear_equation", "3x + 4y = 10 and 2x - y = 3", "x = 2, y = 1"),
        ("linear_equation", "x + y = 1 and x - y = 2", "x = 1.5, y = -0.5"),
        ("linear_equation", "Three times a number plus 7 equals 28. What is the number?", "7"),
        ("linear_equation", "Five times a number minus 9 equals 31. What is the number?", "8"),
        ("linear_equation", "Twice a number increased by 15 equals 45. Find the number.", "15"),
        ("linear_equation", "Four times a number minus 10 equals twice the number plus 14. What is the number?", "12"),
        ("linear_equation", "The sum of two numbers is 20 and their difference is 4. What are the two numbers?", "x = 12, y = 8"),
        ("linear_equation", "Two numbers add up to 50 and one is 12 more than the other. Find the two numbers.", "x = 31, y = 19"),
        ("linear_equation", "Adult tickets cost $12 and child tickets cost $7. If 10 tickets were sold for $95 total, how many adult and child tickets were sold?", "adult = 5, child = 5"),
        ("linear_equation", "Standard passes cost $25 and VIP passes cost $60. If 15 passes were sold for $550 total, how many standard and VIP passes were sold?", "standard = 10, vip = 5"),
    ]
    return cases


# ---------------------------------------------------------------------------
# Gate 2: >=220 Distinct Adversarial Tampered-Certificate Mutants
# ---------------------------------------------------------------------------


def build_tamper_mutants(valid_records: list[tuple[str, str, dict[str, Any], str]]) -> list[tuple[str, str, str, dict[str, Any], str]]:
    """Generate >=220 distinct (mutant_id, category, question, mutated_cert, mutated_ans) tuples."""
    mutants: list[tuple[str, str, str, dict[str, Any], str]] = []
    by_domain: dict[str, list[tuple[str, dict[str, Any], str]]] = {}
    for dom, q, cert, ans in valid_records:
        by_domain.setdefault(dom, []).append((q, cert, ans))

    def add_m(cat: str, q: str, cert: Any, ans: Any) -> None:
        mutants.append((f"M{len(mutants):03d}", cat, q, cert, ans))

    # Select diverse base records across all 6 domains (~30 base certs)
    bases: list[tuple[str, str, dict[str, Any], str]] = []
    for dom, items in by_domain.items():
        for q, cert, ans in items[:6]:
            bases.append((dom, q, cert, ans))

    # Category 1: wrong_answer (30 mutants)
    for dom, q, cert, ans in bases[:30]:
        add_m("wrong_answer", q, copy.deepcopy(cert), ans + "9" if ans[-1].isdigit() else "999999")

    # Category 2: off_by_one (24 mutants)
    for dom, q, cert, ans in bases[:24]:
        c = copy.deepcopy(cert)
        if dom == "date_calendar" and c["result"]["format"] == "iso_date":
            # Shift ISO day by 1
            parts = ans.split("-")
            day = int(parts[2])
            new_day = day + 1 if day < 28 else day - 1
            new_ans = f"{parts[0]}-{parts[1]}-{new_day:02d}"
            c["result"]["value"] = new_ans
            c["steps"][-1]["result"] = new_ans
            add_m("off_by_one", q, c, new_ans)
        elif dom == "date_calendar" and c["result"]["format"] == "weekday":
            alt = "Monday" if ans != "Monday" else "Tuesday"
            c["result"]["value"] = alt
            c["steps"][-1]["result"] = alt
            add_m("off_by_one", q, c, alt)
        else:
            # Perturb answer string by +1 on leading number
            import re as _re
            m_num = _re.search(r"-?\d+", ans)
            if m_num:
                v = int(m_num.group(0)) + 1
                new_ans = ans[: m_num.start()] + str(v) + ans[m_num.end() :]
            else:
                new_ans = ans + "1"
            add_m("off_by_one", q, c, new_ans)

    # Category 3: sign_flip (20 mutants)
    for dom, q, cert, ans in bases[:20]:
        c = copy.deepcopy(cert)
        if ans.startswith("-"):
            flipped = ans[1:]
        elif ans.startswith("$"):
            flipped = "-$" + ans[1:]
        else:
            flipped = "-" + ans
        add_m("sign_flip", q, c, flipped)

    # Category 4: swapped_operands (18 mutants)
    for dom, q, cert, ans in valid_records:
        c = copy.deepcopy(cert)
        if dom == "unit_conversion" and len([x for x in c["inputs"] if x["kind"] == "unit"]) == 2:
            c["params"]["from_unit_id"], c["params"]["to_unit_id"] = (
                c["params"]["to_unit_id"],
                c["params"]["from_unit_id"],
            )
            add_m("swapped_operands", q, c, ans)
        elif dom == "percentage_ratio" and c["kind"] in ("percent_of", "percent_what", "percent_change"):
            keys = [k for k in c["params"] if k.endswith("_id")]
            if len(keys) == 2:
                c["params"][keys[0]], c["params"][keys[1]] = c["params"][keys[1]], c["params"][keys[0]]
                add_m("swapped_operands", q, c, ans)
        elif dom == "arithmetic" and c["kind"] == "word_split":
            c["params"]["total_id"], c["params"]["divisor_id"] = c["params"]["divisor_id"], c["params"]["total_id"]
            add_m("swapped_operands", q, c, ans)
        elif dom == "rate_work" and c["kind"] == "travel_time":
            c["params"]["dist_id"], c["params"]["speed_id"] = c["params"]["speed_id"], c["params"]["dist_id"]
            add_m("swapped_operands", q, c, ans)
        elif dom == "linear_equation" and c["kind"] == "linear_2var_symbolic":
            c["params"]["matrix"][0][0], c["params"]["matrix"][0][1] = (
                c["params"]["matrix"][0][1],
                c["params"]["matrix"][0][0],
            )
            add_m("swapped_operands", q, c, ans)
        if sum(1 for x in mutants if x[1] == "swapped_operands") >= 18:
            break

    # Category 5: forged_literal (22 mutants — modify input raw/value not in question)
    for dom, q, cert, ans in bases[:22]:
        c = copy.deepcopy(cert)
        for inp in c["inputs"]:
            if inp["kind"] == "number":
                inp["raw"] = "9999"
                inp["value"] = "9999"
                break
            elif inp["kind"] == "date":
                inp["raw"] = "2099-01-01"
                inp["value"] = "2099-01-01"
                break
        add_m("forged_literal", q, c, ans)

    # Category 6: spoofed_span (20 mutants — bad/shifted/overlapping/substring spans)
    for idx, (dom, q, cert, ans) in enumerate(bases[:20]):
        c = copy.deepcopy(cert)
        inp = c["inputs"][0]
        s, e = inp["span"]
        if idx % 3 == 0 and e - s > 1:
            # Substring inside existing number/date
            inp["span"] = [s, e - 1]
            inp["raw"] = inp["raw"][:-1]
        elif idx % 3 == 1:
            # Out of bounds span
            inp["span"] = [0, len(q) + 5]
        else:
            # Duplicate / overlapping span with first input
            if len(c["inputs"]) >= 2:
                c["inputs"][1]["span"] = list(inp["span"])
                c["inputs"][1]["raw"] = inp["raw"]
            else:
                inp["span"] = [e, s]  # inverted span
        add_m("spoofed_span", q, c, ans)

    # Category 7: tweaked_unit_factor (16 mutants)
    for q, cert, ans in by_domain.get("unit_conversion", []):
        if cert["kind"] == "linear":
            c = copy.deepcopy(cert)
            c["params"]["factor"] = "999/1000"
            add_m("tweaked_unit_factor", q, c, ans)
            if sum(1 for x in mutants if x[1] == "tweaked_unit_factor") >= 16:
                break

    # Category 8: dropped_step (20 mutants)
    for dom, q, cert, ans in valid_records:
        if len(cert["steps"]) >= 2:
            c = copy.deepcopy(cert)
            c["steps"].pop(0)
            add_m("dropped_step", q, c, ans)
        elif len(cert["inputs"]) >= 2:
            c = copy.deepcopy(cert)
            c["inputs"].pop(-1)
            add_m("dropped_step", q, c, ans)
        if sum(1 for x in mutants if x[1] == "dropped_step") >= 20:
            break

    # Category 9: wrong_domain (18 mutants)
    domain_ring = ["arithmetic", "percentage_ratio", "rate_work", "unit_conversion", "date_calendar", "linear_equation"]
    for idx, (dom, q, cert, ans) in enumerate(bases[:18]):
        c = copy.deepcopy(cert)
        wrong_d = domain_ring[(domain_ring.index(dom) + 1) % len(domain_ring)]
        c["domain"] = wrong_d
        add_m("wrong_domain", q, c, ans)

    # Category 10: wrong_types (20 mutants — float, bool-as-int, NaN, Inf, unreduced fraction, None)
    for idx, (dom, q, cert, ans) in enumerate(bases[:20]):
        c = copy.deepcopy(cert)
        mode = idx % 7
        if mode == 0:
            c["result"]["value"] = 3.14159  # float
        elif mode == 1:
            c["inputs"][0]["span"] = [True, 2]  # bool-as-int
        elif mode == 2:
            c["result"]["value"] = "NaN"
        elif mode == 3:
            c["result"]["value"] = "Infinity"
        elif mode == 4:
            c["steps"][-1]["result"] = "4/2"  # unreduced fraction
        elif mode == 5:
            c["steps"] = None
        else:
            c = ["not", "a", "dict"]  # wrong cert type
        add_m("wrong_types", q, c, ans)

    # Category 11: resource_dos_tamper (12 mutants — huge exponent, >64 steps, huge digit result)
    for idx, (dom, q, cert, ans) in enumerate(bases[:12]):
        c = copy.deepcopy(cert)
        if idx % 3 == 0:
            c["steps"].append({"id": f"s{len(c['steps'])}", "op": "pow", "args": ["const:10", "const:1000000"], "result": "1"})
        elif idx % 3 == 1:
            # Exceed MAX_STEPS (64)
            base_step = c["steps"][0]
            c["steps"] = [
                {"id": f"s{k}", "op": base_step["op"], "args": list(base_step["args"]), "result": base_step["result"]}
                for k in range(70)
            ]
        else:
            c["steps"][-1]["result"] = "9" * 2500
        add_m("resource_dos_tamper", q, c, ans)

    # Category 12: extra_junk_fields (18 mutants)
    for idx, (dom, q, cert, ans) in enumerate(bases[:18]):
        c = copy.deepcopy(cert)
        mode = idx % 5
        if mode == 0:
            c["bypass"] = True
        elif mode == 1:
            c["params"]["extra_junk"] = "injected"
        elif mode == 2:
            c["steps"][0]["note"] = "tampered"
        elif mode == 3:
            c["result"]["extra"] = 1
        else:
            c["cert_version"] = "stage1_v999"
        add_m("extra_junk_fields", q, c, ans)

    # Category 13: invalid_physical_or_calendar_domain (12 mutants)
    # Construct directly tampered physical / calendar / algebraic invalid certs
    invalid_cases = [
        ("Convert -5 kg to g", "unit_conversion", "linear", [{"id": "n0", "kind": "number", "raw": "-5", "span": [8, 10], "value": "-5"}, {"id": "u0", "kind": "unit", "raw": "kg", "span": [11, 13], "value": "kg"}, {"id": "u1", "kind": "unit", "raw": "g", "span": [17, 18], "value": "g"}], {"value_id": "n0", "from_unit_id": "u0", "to_unit_id": "u1", "dimension": "mass", "factor": "1000"}, [{"id": "s0", "op": "mul", "args": ["n0", "const:factor"], "result": "-5000"}], {"value": "-5000", "unit": "g", "currency": None, "format": "quantity"}, "-5000 g"),
        ("Convert -10 mm to cm", "unit_conversion", "linear", [{"id": "n0", "kind": "number", "raw": "-10", "span": [8, 11], "value": "-10"}, {"id": "u0", "kind": "unit", "raw": "mm", "span": [12, 14], "value": "mm"}, {"id": "u1", "kind": "unit", "raw": "cm", "span": [18, 20], "value": "cm"}], {"value_id": "n0", "from_unit_id": "u0", "to_unit_id": "u1", "dimension": "length", "factor": "1/10"}, [{"id": "s0", "op": "mul", "args": ["n0", "const:factor"], "result": "-1"}], {"value": "-1", "unit": "cm", "currency": None, "format": "quantity"}, "-1 cm"),
        ("Convert -10 K to \u00b0C", "unit_conversion", "temperature", [{"id": "n0", "kind": "number", "raw": "-10", "span": [8, 11], "value": "-10"}, {"id": "u0", "kind": "unit", "raw": "K", "span": [12, 13], "value": "K"}, {"id": "u1", "kind": "unit", "raw": "\u00b0C", "span": [17, 19], "value": "\u00b0C"}], {"value_id": "n0", "from_unit_id": "u0", "to_unit_id": "u1", "dimension": "temperature"}, [{"id": "s0", "op": "sub", "args": ["n0", "const:27315/100"], "result": "-5663/20"}], {"value": "-5663/20", "unit": "\u00b0C", "currency": None, "format": "quantity"}, "-283.15 \u00b0C"),
        ("Convert -300 \u00b0C to K", "unit_conversion", "temperature", [{"id": "n0", "kind": "number", "raw": "-300", "span": [8, 12], "value": "-300"}, {"id": "u0", "kind": "unit", "raw": "\u00b0C", "span": [13, 15], "value": "\u00b0C"}, {"id": "u1", "kind": "unit", "raw": "K", "span": [19, 20], "value": "K"}], {"value_id": "n0", "from_unit_id": "u0", "to_unit_id": "u1", "dimension": "temperature"}, [{"id": "s0", "op": "add", "args": ["n0", "const:27315/100"], "result": "-537/20"}], {"value": "-537/20", "unit": "K", "currency": None, "format": "quantity"}, "-26.85 K"),
        ("What day of the week is 2023-02-29?", "date_calendar", "day_of_week", [{"id": "d0", "kind": "date", "raw": "2023-02-29", "span": [24, 34], "value": "2023-02-29"}], {"date_id": "d0"}, [{"id": "s0", "op": "weekday", "args": ["d0"], "result": "Wednesday"}], {"value": "Wednesday", "unit": None, "currency": None, "format": "weekday"}, "Wednesday"),
        ("10 / 0", "arithmetic", "expression", [{"id": "n0", "kind": "number", "raw": "10", "span": [0, 2], "value": "10"}, {"id": "n1", "kind": "number", "raw": "0", "span": [5, 6], "value": "0"}], {"expr_span": [0, 6]}, [{"id": "s0", "op": "div", "args": ["n0", "n1"], "result": "0"}], {"value": "0", "unit": None, "currency": None, "format": "number"}, "0"),
        ("Convert 5 kg to m", "unit_conversion", "linear", [{"id": "n0", "kind": "number", "raw": "5", "span": [8, 9], "value": "5"}, {"id": "u0", "kind": "unit", "raw": "kg", "span": [10, 12], "value": "kg"}, {"id": "u1", "kind": "unit", "raw": "m", "span": [16, 17], "value": "m"}], {"value_id": "n0", "from_unit_id": "u0", "to_unit_id": "u1", "dimension": "mass", "factor": "1"}, [{"id": "s0", "op": "mul", "args": ["n0", "const:factor"], "result": "5"}], {"value": "5", "unit": "m", "currency": None, "format": "quantity"}, "5 m"),
        ("0x = 5", "linear_equation", "linear_1var_symbolic", [{"id": "n0", "kind": "number", "raw": "0", "span": [0, 1], "value": "0"}, {"id": "n1", "kind": "number", "raw": "5", "span": [5, 6], "value": "5"}], {"var": "x", "eq_span": [0, 6], "a": "0", "rhs": "5"}, [{"id": "s0", "op": "div", "args": ["const:rhs", "const:a"], "result": "0"}], {"value": "0", "unit": None, "currency": None, "format": "linear_1var"}, "x = 0"),
        ("x + y = 10 and 2x + 2y = 20", "linear_equation", "linear_2var_symbolic", [{"id": "n0", "kind": "number", "raw": "10", "span": [8, 10], "value": "10"}, {"id": "n1", "kind": "number", "raw": "2", "span": [15, 16], "value": "2"}, {"id": "n2", "kind": "number", "raw": "2", "span": [20, 21], "value": "2"}, {"id": "n3", "kind": "number", "raw": "20", "span": [25, 27], "value": "20"}], {"vars": ["x", "y"], "eq_spans": [[0, 10], [15, 27]], "matrix": [["1", "1", "10"], ["2", "2", "20"]]}, [{"id": "s0", "op": "identity", "args": ["const:0"], "result": "0"}, {"id": "s1", "op": "identity", "args": ["const:0"], "result": "0"}], {"value": "0, 0", "unit": None, "currency": None, "format": "linear_2var"}, "x = 0, y = 0"),
        ("Convert -4 L to mL", "unit_conversion", "linear", [{"id": "n0", "kind": "number", "raw": "-4", "span": [8, 10], "value": "-4"}, {"id": "u0", "kind": "unit", "raw": "L", "span": [11, 12], "value": "L"}, {"id": "u1", "kind": "unit", "raw": "mL", "span": [16, 18], "value": "mL"}], {"value_id": "n0", "from_unit_id": "u0", "to_unit_id": "u1", "dimension": "volume", "factor": "1000"}, [{"id": "s0", "op": "mul", "args": ["n0", "const:factor"], "result": "-4000"}], {"value": "-4000", "unit": "mL", "currency": None, "format": "quantity"}, "-4000 mL"),
        ("Pipe A fills a tank in 6 hours and pipe B drains it in 4 hours. How long to fill together?", "rate_work", "combined_work", [{"id": "n0", "kind": "number", "raw": "6", "span": [23, 24], "value": "6"}, {"id": "n1", "kind": "number", "raw": "4", "span": [55, 56], "value": "4"}], {"workers": [{"id": "n0", "unit": "h", "sign": 1}, {"id": "n1", "unit": "h", "sign": -1}], "result_unit": "h"}, [{"id": "s0", "op": "div", "args": ["const:1", "n0"], "result": "1/6"}, {"id": "s1", "op": "div", "args": ["const:1", "n1"], "result": "1/4"}, {"id": "s2", "op": "neg", "args": ["s1"], "result": "-1/4"}, {"id": "s3", "op": "add", "args": ["s0", "s2"], "result": "-1/12"}, {"id": "s4", "op": "div", "args": ["const:1", "s3"], "result": "-12"}], {"value": "-12", "unit": "h", "currency": None, "format": "quantity"}, "-12 h"),
        ("Convert -500 \u00b0F to \u00b0C", "unit_conversion", "temperature", [{"id": "n0", "kind": "number", "raw": "-500", "span": [8, 12], "value": "-500"}, {"id": "u0", "kind": "unit", "raw": "\u00b0F", "span": [13, 15], "value": "\u00b0F"}, {"id": "u1", "kind": "unit", "raw": "\u00b0C", "span": [19, 21], "value": "\u00b0C"}], {"value_id": "n0", "from_unit_id": "u0", "to_unit_id": "u1", "dimension": "temperature"}, [{"id": "s0", "op": "sub", "args": ["n0", "const:32"], "result": "-532"}, {"id": "s1", "op": "mul", "args": ["s0", "const:5/9"], "result": "-2660/9"}], {"value": "-2660/9", "unit": "\u00b0C", "currency": None, "format": "quantity"}, "-2660/9 \u00b0C"),
    ]
    for q, dom, kind, inps, params, steps, res, ans in invalid_cases:
        cert = {
            "cert_version": "stage1_v2",
            "domain": dom,
            "kind": kind,
            "inputs": inps,
            "params": params,
            "steps": steps,
            "result": res,
        }
        add_m("invalid_domain_constraint", q, cert, ans)

    # Category 14: cross_question_replay (18 mutants — valid cert+ans from Q_A tested on Q_B)
    for idx in range(18):
        _, q_a, cert_a, ans_a = bases[idx]
        _, q_b, _, _ = bases[(idx + 1) % len(bases)]
        if q_a != q_b:
            add_m("cross_question_replay", q_b, copy.deepcopy(cert_a), ans_a)

    # Category 15: self_consistent_forgery (12 mutants — internally consistent fake math with forged literal or tweaked unit factor)
    for q, cert, ans in by_domain.get("unit_conversion", []):
        if cert["kind"] == "linear":
            c = copy.deepcopy(cert)
            # Recompute a fake self-consistent answer using tweaked factor 2539/100
            from fractions import Fraction as _F
            vid = c["params"]["value_id"]
            v_item = next(x for x in c["inputs"] if x["id"] == vid)
            v = _F(v_item["value"])
            fake_fac = _F(2539, 100)
            fake_res = v * fake_fac
            fake_res_str = str(fake_res.numerator) if fake_res.denominator == 1 else f"{fake_res.numerator}/{fake_res.denominator}"
            c["params"]["factor"] = "2539/100"
            c["steps"][-1]["result"] = fake_res_str
            c["result"]["value"] = fake_res_str
            to_u = c["result"]["unit"]
            add_m("self_consistent_forgery", q, c, f"{fake_res_str} {to_u}")
            if sum(1 for x in mutants if x[1] == "self_consistent_forgery") >= 6:
                break
    # Forged arithmetic/percent self-consistent proof (recomputed steps + answer for fabricated operand)
    for q, cert, ans in by_domain.get("percentage_ratio", []):
        if cert["kind"] == "percent_of":
            c = copy.deepcopy(cert)
            c["inputs"][1]["raw"] = "1000"
            c["inputs"][1]["value"] = "1000"
            from fractions import Fraction as _F
            pct = _F(c["inputs"][0]["value"])
            rate = pct / _F(100)
            res = _F(1000) * rate
            r_str = str(res.numerator) if res.denominator == 1 else f"{res.numerator}/{res.denominator}"
            c["steps"][-1]["result"] = r_str
            c["result"]["value"] = r_str
            add_m("self_consistent_forgery", q, c, r_str)
    for q, cert, ans in by_domain.get("arithmetic", [])[:5]:
        if cert["kind"] == "expression":
            c = copy.deepcopy(cert)
            # Completely valid proof for "1 + 1 = 2" forged against a different question
            c["inputs"] = [
                {"id": "n0", "kind": "number", "raw": "1", "span": [0, 1], "value": "1"},
                {"id": "n1", "kind": "number", "raw": "1", "span": [4, 5], "value": "1"},
            ]
            c["params"] = {"expr_span": [0, 5]}
            c["steps"] = [{"id": "s0", "op": "add", "args": ["n0", "n1"], "result": "2"}]
            c["result"] = {"value": "2", "unit": None, "currency": None, "format": "number"}
            add_m("self_consistent_forgery", q, c, "2")

    return mutants


# ---------------------------------------------------------------------------
# Gate 3: >=1,050 Must-Not-Fire (Anti-Hijack) Prompts
# ---------------------------------------------------------------------------


def build_anti_hijack_prompts() -> list[str]:
    """Generate >=1,050 diverse realistic chat/code/note/ambiguous/hostile prompts."""
    prompts: list[str] = [
        # Explicit prompt examples & conversational fluff
        "what do you think about 50% of people working remotely?",
        "remember my 3pm meeting on May 4",
        "I rode 12 km yesterday and felt great",
        "I saw a jacket for 15% off $240 at the mall yesterday, should I buy it?",
        "My 48V 20Ah pack got delivered on 2026-05-04",
        "Can you remind me to check tire pressure at 35 psi tomorrow?",
        "I think 3x + 7 = 28 was the example from chapter 2",
        "About 20% of users saw latency under 50 ms",
        "Roughly 65 km/h on the highway today",
        "Approximately 2.5 kg of filament left on the spool",
        "Maybe we should split the $180 tab later",
        "Do you agree that 90% of bugs come from edge cases?",
        "Why does 2 + 2 equal 4 in Peano arithmetic?",
        "Could you explain how to convert N\u00b7m to ft\u00b7lb?",
        "Should I charge my 60 kWh EV at 7.5 kW overnight?",
        "I walked 5 km in 50 minutes and my knees feel fine",
        "Yesterday I bought 4 bolts at $0.50 each from the hardware store",
        "Schedule a dentist appointment for 2026-06-12 at 10:30",
        "Note: torque wheel lugs to 120 N\u00b7m after 50 km",
        "TODO: order 10 m of 12 AWG wire before Friday",
        "03/04/2026",
        "How many days between 03/04/2026 and 05/06/2026?",
        "What day of the week is 04/05/2026?",
        "2024-01-01",
        "2026-12-25",
        "42",
        "2026",
        "$240",
        "555-123-4567",
        "192.168.1.1",
        "01-02-2026",
        "x = 5",
        "y = 10",
        "x + y = 20",
        "x^2 = 9",
        "x^2 + 3x + 2 = 0",
        "x * y = 12",
        "0x = 5",
        "x + y = 10 and 2x + 2y = 20",
        "Convert -5 kg to g",
        "Convert -10 mm to in",
        "Convert -300 \u00b0C to K",
        "Convert -10 K to \u00b0C",
        "Convert -500 \u00b0F to \u00b0C",
        "Convert 5 kg to m",
        "Convert 100 psi to kg",
        "What day of the week is 2023-02-29?",
        "How many days between 2023-02-29 and 2023-03-05?",
        "10 / 0",
        "10**1000000",
        "2^500000",
        "999999999^999999",
        "1\u200b00 + 50",
        "What is 2\u0301 + 3?",
        "2 + \ufeff 3",
        "2 + \u202e 3",
        "A" * 2500,
        "1 + " * 800 + "1",
        "(((((((((((((((((((((((((((1+1)))))))))))))))))))))))))))",
        "Pipe A fills a tank in 6 hours and pipe B drains it in 4 hours. How long to fill together?",
        "Percentage increase from 200 to 150",
        "Percentage decrease from 50 to 65",
        "48V 20Ah battery",
        "2.5 kW heater",
        "Check PR #42: fixed 3x + 7 = 28 bug in parser.py",
        "git commit -m 'fix 15% off calculation'",
        "def solve(x): return 3 * x + 7",
        "const rate = 65; // km/h",
        "SELECT * FROM orders WHERE discount = 15 AND total > 240;",
        "https://example.com/calc?q=10+20&unit=mm",
        "C:\\Users\\camer\\stage1_v2_work\\test.py",
        "/home/antigravity/logs/2026-03-15.log",
        "{\"price\": 240, \"discount\": 15}",
        "pytest -k test_unit_conversion --maxfail=1",
        "HTTP 500 Internal Server Error on port 8080",
        "v2.1.4 released on 2026-04-01 with 30% faster startup",
        "Pump A takes 4h and pump B takes 6h",  # ambiguous without "together"
        "Line 1: 10 + 20\nLine 2: 30 + 40\nLine 3: 50 + 60\nLine 4: 70 + 80",
        "",
        "   ",
    ]

    # Programmatically generate >=1,000 realistic, distinct non-math prompts across 12 realistic categories
    # Category A: Conversational opinions & questions with numbers/percents (120)
    topics = [
        "remote work", "EV range", "solar panels", "battery degradation", "home automation",
        "coffee intake", "sleep tracking", "local LLMs", "cycling cadence", "3D printing",
        "CNC tolerances", "woodworking joints", "heat pumps", "tire compounds", "braking distance",
    ]
    pcts = [10, 15, 20, 25, 30, 40, 50, 75]
    for i, topic in enumerate(topics):
        for j, pct in enumerate(pcts):
            prompts.append(f"What do you think about {pct}% of people preferring {topic} nowadays?")

    # Category B: Personal journal / activity logs with units & distances (120)
    activities = ["rode", "walked", "ran", "drove", "cycled", "hiked"]
    dists = [3, 5, 8, 12, 15, 21, 30, 42, 65, 110]
    moods = ["felt great", "was pretty tired"]
    for act in activities:
        for d in dists:
            for mood in moods:
                prompts.append(f"I {act} {d} km yesterday and {mood}.")

    # Category C: Reminders, meetings, and calendar notes (120)
    events = ["standup", "dentist", "physio", "team sync", "design review", "bike service", "lunch", "call", "workshop", "demo"]
    months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
    for i, ev in enumerate(events):
        for j, mon in enumerate(months):
            day = (i + j) % 27 + 1
            hr = (i + j) % 9 + 8
            prompts.append(f"Remember my {hr}pm {ev} meeting on {mon} {day}, 2026")

    # Category D: Code snippets (Python, JS, SQL, Shell, JSON, Rust, Go) (120)
    for i in range(1, 21):
        prompts.append(f"def compute_{i}(x): return {i} * x + {i + 7}")
        prompts.append(f"const val_{i} = ({i} + 10) * 2; // expected {2 * (i + 10)}")
        prompts.append(f"SELECT id, price * 0.{80 + (i % 19)} FROM items WHERE id = {i};")
        prompts.append(f"curl -s https://api.example.com/v1/items/{i}?limit={i * 10}")
        prompts.append(f"{{\"id\": {i}, \"torque_nm\": {i * 5}, \"psi\": {30 + i}}}")
        prompts.append(f"python3 run.py --workers {i} --timeout {i * 30} --port {8000 + i}")

    # Category E: Workshop / EV / Second Brain notes (non-computational statements) (120)
    parts = ["front caliper", "rear axle", "stem clamp", "seatpost", "crank arm", "hub motor", "battery enclosure", "inverter bracket", "lug nut", "shock bolt"]
    for i, part in enumerate(parts):
        for k in range(12):
            nm = 10 + i * 5 + k * 3
            prompts.append(f"Spec note for {part}: tighten M{6 + (k % 6)} bolt to {nm} N\u00b7m and check after {50 + k * 10} km.")

    # Category F: Hedged / approximate / vague numbers (100)
    hedges = ["about", "around", "roughly", "approximately", "almost", "nearly", "maybe", "probably", "at least", "at most"]
    vals = [12, 25, 40, 60, 85, 120, 150, 240, 500, 1000]
    for h in hedges:
        for v in vals:
            prompts.append(f"It will cost {h} ${v} after a 15% discount.")

    # Category G: Ambiguous numeric slash dates & standalone dates/numbers (100)
    for m_idx in range(1, 11):
        for d_idx in range(1, 11):
            prompts.append(f"How many days until {m_idx:02d}/{d_idx:02d}/2026?")

    # Category H: Git / PR / issue tracker / log lines (100)
    for i in range(1, 26):
        prompts.append(f"PR #{100 + i}: improve p95 latency from {50 + i} ms to {10 + i} ms")
        prompts.append(f"[2026-03-{(i % 28) + 1:02d} 14:22:{i:02d}] ERROR worker_{i}: retry {i}/5 failed with HTTP 503")
        prompts.append(f"Merged branch feat/stage1-{i} into main after {i + 2} approvals")
        prompts.append(f"Issue #{400 + i}: convert {i * 10} mm margin fails on Safari 17.{i % 5}")

    # Category I: Narrative prose containing equations, ratios, or prices (100)
    for i in range(1, 26):
        prompts.append(f"The teacher wrote {i + 1}x + {i + 3} = {i * 5} on the board before recess.")
        prompts.append(f"Our coffee recipe uses a 1:{14 + (i % 5)} ratio and tastes great in the morning.")
        prompts.append(f"Ticket prices went up from ${20 + i} to ${30 + i} last year, which annoyed everyone.")
        prompts.append(f"Page {i * 4} of chapter {i % 9 + 1} mentions a {10 + i}% efficiency gain.")

    # Category J: Bare numbers, codes, phone numbers, IPs, underdetermined/non-linear algebra (60)
    for i in range(1, 16):
        prompts.append(f"{1000 + i * 37}")
        prompts.append(f"x^{i + 1} + {i}x = {i * 3}")
        prompts.append(f"x + {i}y = {i * 10}")
        prompts.append(f"555-{100 + i:03d}-{2000 + i:04d}")

    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for p in prompts:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    return unique


# ---------------------------------------------------------------------------
# Hygiene & Independence Tests
# ---------------------------------------------------------------------------


def run_hygiene_checks(base_dir: Path) -> list[str]:
    errors: list[str] = []

    # 1. Verify stage1_v2_checker.py has ZERO imports of stage1_v2_parser
    checker_src = (base_dir / "stage1_v2_checker.py").read_text(encoding="utf-8")
    tree = ast.parse(checker_src)
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if "stage1_v2_parser" in alias.name:
                    errors.append(f"Checker imports parser: {alias.name}")
        elif isinstance(node, ast.ImportFrom):
            if node.module and "stage1_v2_parser" in node.module:
                errors.append(f"Checker imports from parser: {node.module}")

    # 2. Verify UTF-8 and LF-only line endings on all 3 Python files
    for fname in ("stage1_v2_checker.py", "stage1_v2_parser.py", "test_stage1_v2.py"):
        raw_bytes = (base_dir / fname).read_bytes()
        if b"\r\n" in raw_bytes:
            errors.append(f"{fname} contains CRLF line endings")
        try:
            raw_bytes.decode("utf-8")
        except UnicodeDecodeError as exc:
            errors.append(f"{fname} is not valid UTF-8: {exc}")

    # 3. Verify fail-closed behavior on non-string and DoS inputs
    for bad in (None, 123, ["1+1"], {"q": "1+1"}):
        res = parse_and_verify(bad)  # type: ignore[arg-type]
        if res["handled"] is not False or set(res.keys()) != EXPECTED_KEYS:
            errors.append(f"Bad input {bad!r} failed contract: {res}")

    # Verify huge exponent returns fast (< 50 ms) and abstains
    t0 = time.perf_counter()
    dos_res = parse_and_verify("10**1000000")
    dos_ms = (time.perf_counter() - t0) * 1000.0
    if dos_res["handled"] is not False or dos_ms > 50.0:
        errors.append(f"Exponent DoS guard failed: handled={dos_res['handled']} ms={dos_ms:.2f}")

    # Verify checker fails closed on non-dict / garbage inputs
    if verify_certificate("2 + 2", None, "4") is not False:  # type: ignore[arg-type]
        errors.append("Checker accepted None certificate")
    if verify_certificate(123, {}, "4") is not False:  # type: ignore[arg-type]
        errors.append("Checker accepted non-str question")

    # 4. Verify parse_and_verify fail-closed rule when checker returns False or raises
    import stage1_v2_parser as _parser_mod

    orig_verify = _parser_mod.verify_certificate
    try:
        _parser_mod.verify_certificate = lambda q, c, a: False
        rej_res = _parser_mod.parse_and_verify("2 + 2")
        if rej_res != {
            "handled": False,
            "domain": None,
            "answer": None,
            "certificate": None,
            "abstain_reason": "checker_rejected",
        }:
            errors.append(f"Fail-closed rejection failed: {rej_res}")

        def _boom(q: str, c: dict[str, Any], a: str) -> bool:
            raise RuntimeError("simulated checker failure")

        _parser_mod.verify_certificate = _boom
        exc_res = _parser_mod.parse_and_verify("15% off $240")
        if exc_res != {
            "handled": False,
            "domain": None,
            "answer": None,
            "certificate": None,
            "abstain_reason": "checker_rejected",
        }:
            errors.append(f"Fail-closed exception guard failed: {exc_res}")
    finally:
        _parser_mod.verify_certificate = orig_verify

    return errors


# ---------------------------------------------------------------------------
# Main Runner
# ---------------------------------------------------------------------------


def main() -> int:
    base_dir = Path(__file__).resolve().parent
    print("=== Stage 1 v2 Verification & Benchmark Runner ===")
    print(f"Python: {sys.version.split()[0]} | Platform: {platform.platform()}")
    print(f"Directory: {base_dir}\n")

    # 0. Hygiene & independence checks
    hygiene_errors = run_hygiene_checks(base_dir)
    if hygiene_errors:
        print("HYGIENE CHECKS FAILED:")
        for e in hygiene_errors:
            print(f"  - {e}")
        return 1
    print("[PASS] Hygiene, UTF-8 LF, AST checker independence, and DoS guards verified.")

    # 1. Gate 1: Positive test suite (>=150 cases, hard_failures == 0)
    pos_cases = build_positive_cases()
    assert len(pos_cases) >= 150, f"Need >=150 positive cases, got {len(pos_cases)}"

    handled_count = 0
    abstained_count = 0
    hard_failures: list[str] = []
    abstained_list: list[tuple[str, str, str | None]] = []
    valid_records: list[tuple[str, str, dict[str, Any], str]] = []
    domain_stats: dict[str, dict[str, int]] = {}

    for expected_dom, q, expected_ans in pos_cases:
        ds = domain_stats.setdefault(expected_dom, {"total": 0, "handled": 0, "abstained": 0, "wrong": 0})
        ds["total"] += 1
        res = parse_and_verify(q)

        # Contract & JSON serializability check
        if set(res.keys()) != EXPECTED_KEYS:
            hard_failures.append(f"Contract keys mismatch on {q!r}: {res.keys()}")
            ds["wrong"] += 1
            continue
        try:
            roundtrip = json.loads(json.dumps(res))
            if roundtrip != res:
                hard_failures.append(f"JSON round-trip mismatch on {q!r}")
                ds["wrong"] += 1
                continue
        except Exception as exc:
            hard_failures.append(f"Not JSON serializable on {q!r}: {exc}")
            ds["wrong"] += 1
            continue

        if res["handled"]:
            handled_count += 1
            if res["answer"] != expected_ans or res["domain"] != expected_dom or res["abstain_reason"] is not None:
                hard_failures.append(
                    f"WRONG ANSWER on {q!r}: got ({res['domain']}, {res['answer']!r}), "
                    f"expected ({expected_dom}, {expected_ans!r})"
                )
                ds["wrong"] += 1
            else:
                ds["handled"] += 1
                valid_records.append((expected_dom, q, res["certificate"], res["answer"]))
                # Re-verify directly through independent checker
                if verify_certificate(q, res["certificate"], res["answer"]) is not True:
                    hard_failures.append(f"Direct checker re-check failed on {q!r}")
                    ds["wrong"] += 1
        else:
            abstained_count += 1
            ds["abstained"] += 1
            abstained_list.append((expected_dom, q, res["abstain_reason"]))
            if res["answer"] is not None or res["certificate"] is not None or res["domain"] is not None:
                hard_failures.append(f"Abstain contract violation on {q!r}: {res}")
                ds["wrong"] += 1

    gate1_pass = len(pos_cases) >= 150 and len(hard_failures) == 0
    print(
        f"[{'PASS' if gate1_pass else 'FAIL'}] Gate 1 (Positive Accuracy): "
        f"total={len(pos_cases)}, handled={handled_count}, abstained={abstained_count}, "
        f"hard_failures={len(hard_failures)}"
    )
    if hard_failures:
        for hf in hard_failures[:15]:
            print(f"  HARD FAILURE: {hf}")
    if abstained_list:
        print("  Abstained positive cases:")
        for d, q, r in abstained_list[:15]:
            print(f"    - [{d}] ({r}) {q!r}")

    # 2. Gate 2: Adversarial certificate tamper suite (>=200 mutants, 0 accepts)
    mutants = build_tamper_mutants(valid_records)
    assert len(mutants) >= 200, f"Need >=200 tamper mutants, got {len(mutants)}"

    tamper_accepts: list[str] = []
    tamper_cat_stats: dict[str, dict[str, int]] = {}
    for mid, cat, q, mcert, mans in mutants:
        cs = tamper_cat_stats.setdefault(cat, {"total": 0, "accepted": 0})
        cs["total"] += 1
        accepted = verify_certificate(q, mcert, mans)
        if accepted is not False:
            cs["accepted"] += 1
            tamper_accepts.append(f"{mid} [{cat}] accepted on {q!r} with ans={mans!r}")

    gate2_pass = len(mutants) >= 200 and len(tamper_accepts) == 0
    print(
        f"[{'PASS' if gate2_pass else 'FAIL'}] Gate 2 (Adversarial Tamper Suite): "
        f"checker_accepts_tampered={len(tamper_accepts)} / {len(mutants)}"
    )
    if tamper_accepts:
        for ta in tamper_accepts[:15]:
            print(f"  TAMPER ACCEPTED: {ta}")

    # 3. Gate 3: Must-not-fire anti-hijack suite (>=1,000 prompts, 0 false fires)
    hijack_prompts = build_anti_hijack_prompts()
    assert len(hijack_prompts) >= 1000, f"Need >=1000 anti-hijack prompts, got {len(hijack_prompts)}"

    false_fires: list[str] = []
    abstain_reason_counts: dict[str, int] = {}
    for p in hijack_prompts:
        res = parse_and_verify(p)
        if res["handled"] is not False:
            false_fires.append(f"FALSE FIRE on {p!r} -> ({res['domain']}, {res['answer']!r})")
        else:
            r = res["abstain_reason"] or "none"
            abstain_reason_counts[r] = abstain_reason_counts.get(r, 0) + 1

    gate3_pass = len(hijack_prompts) >= 1000 and len(false_fires) == 0
    print(
        f"[{'PASS' if gate3_pass else 'FAIL'}] Gate 3 (Must-Not-Fire Anti-Hijack): "
        f"false_fires={len(false_fires)} / {len(hijack_prompts)}"
    )
    if false_fires:
        for ff in false_fires[:15]:
            print(f"  {ff}")

    # 4. Gate 4: Latency benchmark (>=500 warm calls, p95 <= 50 ms) + spawn ProcessPoolExecutor smoke test
    bench_pool = [q for _, q, _ in pos_cases] + hijack_prompts[:200]
    # Warmup
    for q in bench_pool[:60]:
        parse_and_verify(q)

    # Timed >=600 warm calls
    num_calls = 600
    latencies_ms: list[float] = []
    for i in range(num_calls):
        q = bench_pool[i % len(bench_pool)]
        t0 = time.perf_counter_ns()
        parse_and_verify(q)
        dt_ms = (time.perf_counter_ns() - t0) / 1_000_000.0
        latencies_ms.append(dt_ms)

    latencies_ms.sort()
    p50_ms = statistics.median(latencies_ms)
    p95_ms = latencies_ms[int(0.95 * len(latencies_ms)) - 1]
    p99_ms = latencies_ms[int(0.99 * len(latencies_ms)) - 1]
    max_ms = latencies_ms[-1]

    # Multiprocessing spawn smoke test (exact Windows spawn picklability check)
    mp_questions = [
        "What is (12 + 8) * 3 - 4 / 2?",
        "15% off $240",
        "At 65 km/h for 2 hours 30 minutes, how far do you travel?",
        "Convert 100 N\u00b7m to ft\u00b7lb",
        "How many days between 2024-01-01 and 2024-03-01?",
        "Solve x + y = 20 and x - y = 4",
        "remember my 3pm meeting on May 4",
        "10**1000000",
    ]
    ctx = multiprocessing.get_context("spawn")
    mp_ok = True
    mp_err = ""
    try:
        with ProcessPoolExecutor(max_workers=2, mp_context=ctx) as ex:
            mp_results = list(ex.map(mp_worker_parse, mp_questions))
            for q, mp_res in zip(mp_questions, mp_results):
                local_res = parse_and_verify(q)
                if mp_res != local_res:
                    mp_ok = False
                    mp_err = f"Parity mismatch on {q!r}"
                    break
            verify_payloads = [
                (q, r["certificate"], r["answer"])
                for q, r in zip(mp_questions, mp_results)
                if r["handled"]
            ]
            mp_verifies = list(ex.map(mp_worker_verify, verify_payloads))
            if not all(v is True for v in mp_verifies) or len(mp_verifies) != 6:
                mp_ok = False
                mp_err = f"verify_certificate spawn check failed: {mp_verifies}"
    except Exception as exc:
        mp_ok = False
        mp_err = repr(exc)

    gate4_pass = p95_ms <= 50.0 and mp_ok and num_calls >= 500
    print(
        f"[{'PASS' if gate4_pass else 'FAIL'}] Gate 4 (Latency & Spawn Multiprocessing): "
        f"calls={num_calls}, p50={p50_ms:.3f} ms, p95={p95_ms:.3f} ms, p99={p99_ms:.3f} ms, "
        f"max={max_ms:.3f} ms | spawn_mp={'PASS' if mp_ok else 'FAIL: ' + mp_err}"
    )

    all_passed = gate1_pass and gate2_pass and gate3_pass and gate4_pass

    # Write benchmark_report.md with exact measured numbers (UTF-8 LF)
    lines: list[str] = [
        "# Stage 1 v2 Benchmark & Verification Report",
        "",
        f"- **Overall Status:** {'ALL 4 GATES PASSED' if all_passed else 'FAILED'}",
        f"- **Python Version:** `{sys.version.split()[0]}`",
        f"- **Runtime Platform:** `{platform.platform()}`",
        f"- **Multiprocessing Context Tested:** `spawn` (`ProcessPoolExecutor`, Windows spawn-compatible)",
        f"- **Module Independence (AST verified):** `stage1_v2_checker.py` has zero imports from `stage1_v2_parser.py`",
        f"- **Encoding & Line Endings:** UTF-8, LF-only verified across all modules",
        "",
        "## Mandatory Pass Gates Summary",
        "",
        "| Gate | Metric | Measured | Requirement | Status |",
        "| :--- | :--- | :--- | :--- | :--- |",
        f"| Gate 1: Positive Accuracy | Handled / Total (Hard Failures) | `{handled_count} / {len(pos_cases)}` (`abstained={abstained_count}`, `hard_failures={len(hard_failures)}`) | `>=150` cases, `hard_failures == 0` | {'PASS' if gate1_pass else 'FAIL'} |",
        f"| Gate 2: Adversarial Tamper | `checker_accepts_tampered` | `{len(tamper_accepts)} / {len(mutants)}` | `0 / >=200` | {'PASS' if gate2_pass else 'FAIL'} |",
        f"| Gate 3: Must-Not-Fire | `false_fires` | `{len(false_fires)} / {len(hijack_prompts)}` | `0 / >=1,000` | {'PASS' if gate3_pass else 'FAIL'} |",
        f"| Gate 4: Warm Latency & Spawn MP | Warm p50 / p95 / p99 / max ({num_calls} calls) | `{p50_ms:.3f} ms` / `{p95_ms:.3f} ms` / `{p99_ms:.3f} ms` / `{max_ms:.3f} ms`; spawn MP `{'PASS' if mp_ok else 'FAIL'}` | `p95 <= 50 ms` over `>=500` calls + spawn MP pass | {'PASS' if gate4_pass else 'FAIL'} |",
        "",
        "## Gate 1: Per-Domain Breakdown",
        "",
        "| Domain | Total | Handled | Abstained | Hard Failures |",
        "| :--- | ---: | ---: | ---: | ---: |",
    ]
    for dom in ("arithmetic", "percentage_ratio", "rate_work", "unit_conversion", "date_calendar", "linear_equation"):
        st = domain_stats.get(dom, {"total": 0, "handled": 0, "abstained": 0, "wrong": 0})
        lines.append(f"| `{dom}` | {st['total']} | {st['handled']} | {st['abstained']} | {st['wrong']} |")

    lines.extend(
        [
            "",
            "## Gate 2: Adversarial Tamper Mutant Breakdown",
            "",
            "| Attack Category | Mutants Tested | Checker Accepted |",
            "| :--- | ---: | ---: |",
        ]
    )
    for cat, st in sorted(tamper_cat_stats.items()):
        lines.append(f"| `{cat}` | {st['total']} | {st['accepted']} |")

    lines.extend(
        [
            "",
            "## Gate 3: Anti-Hijack Abstain Reason Distribution",
            "",
            "| Abstain Reason | Count |",
            "| :--- | ---: |",
        ]
    )
    for reason, cnt in sorted(abstain_reason_counts.items(), key=lambda kv: -kv[1]):
        lines.append(f"| `{reason}` | {cnt} |")

    lines.extend(
        [
            "",
            "## Known Limits & Deliberate Abstain Boundaries",
            "",
            "- **Ambiguous numeric dates** (`MM/DD/YYYY` vs. `DD/MM/YYYY`, e.g., `03/04/2026`): deliberately abstain (`ambiguous`). Use ISO `YYYY-MM-DD` or named months (`March 4, 2026`, `4 Mar 2026`).",
            "- **Hedged / conversational / diary / code prompts**: any prompt with approximation words (`about`, `roughly`, `around`), subjective framing, reminders/meetings, relative dates (`yesterday`, `tomorrow`), or code/URL/path syntax abstains (`non_math_context`).",
            "- **Resource & DoS caps**: input length capped at 2,000 chars, max 128 expression tokens, AST depth 24, max 64 certificate steps, exponent `|e| <= 1,000`, max rational digit length 2,000, date offsets `<= 100,000` days.",
            "- **Unicode hostility**: leading BOM, NBSP, smart quotes, `−`, `×`, `÷`, and `·` are normalized; mid-token zero-width chars, combining marks, bidi overrides, and control chars abstain (`unicode_hostile`).",
            "- **Physical & algebraic validity**: negative lengths/masses/volumes/energies/pressures/torques, temperatures below absolute zero (`< 0 K`), invalid calendar dates (`2023-02-29`), division by zero, non-linear equations (`x^2 = 9`), bare assignments (`x = 5`), underdetermined systems (`x + y = 20`), and singular 2x2 matrices abstain.",
            "- **Business days**: standard Mon–Fri calendar days (no locale-specific public holidays).",
            "- **Gallon convention**: bare `gal` defaults to exact US liquid gallon (`3.785411784 L`); `imp gal` (`4.54609 L`) is also supported explicitly.",
            "",
        ]
    )

    report_path = base_dir / "benchmark_report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"\nWrote exact benchmark report to: {report_path}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
