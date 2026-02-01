from __future__ import annotations
import json
import os
from dataclasses import dataclass
from typing import Iterable, List, Set, FrozenSet, Tuple, Optional, Dict, Any

Literal = str
Clause = FrozenSet[Literal]
KB = Set[Clause]


def is_neg(lit: Literal) -> bool:
    return lit.startswith("~")


def neg(lit: Literal) -> Literal:
    return lit[1:] if is_neg(lit) else "~" + lit


def to_clause(*lits: Literal) -> Clause:
    return frozenset(lits)


def simplify_clause(clause: Clause) -> Optional[Clause]:
    # If a clause contains both X and ~X, it’s always true (tautology),
    # so we can drop it from the KB.
    s = set(clause)
    for lit in list(s):
        if neg(lit) in s:
            return None
    return frozenset(s)


def resolve_pair(c1: Clause, c2: Clause) -> Set[Clause]:
    resolvents: Set[Clause] = set()

    # Find any literal that appears as X in one clause and ~X in the other.
    for lit in c1:
        comp = neg(lit)
        if comp in c2:
            new_set = set(c1)
            new_set.remove(lit)
            new_set |= set(c2)
            new_set.remove(comp)

            resolvent = simplify_clause(frozenset(new_set))
            if resolvent is not None:
                resolvents.add(resolvent)

    return resolvents


def pl_resolution(clauses: Iterable[Clause]) -> bool:
    """
    Returns True if KB is UNSAT (i.e., contradiction found / empty clause derived).
    Returns False if no contradiction can be derived (SAT or unknown with this loop limit).
    """
    kb: KB = set()
    for c in clauses:
        sc = simplify_clause(c)
        if sc is None:
            continue
        kb.add(sc)

    # Quick check: if empty clause already in KB, it’s already contradictory.
    if frozenset() in kb:
        return True

    new: Set[Clause] = set()

    # Basic resolution loop (good enough for coursework + demo).
    while True:
        kb_list = list(kb)
        n = len(kb_list)

        for i in range(n):
            for j in range(i + 1, n):
                c1 = kb_list[i]
                c2 = kb_list[j]
                resolvents = resolve_pair(c1, c2)

                if frozenset() in resolvents:
                    return True

                new |= resolvents

        # If we didn’t learn anything new, we’re done.
        if new.issubset(kb):
            return False

        kb |= new


def is_consistent(clauses: Iterable[Clause]) -> bool:
    # Consistent means “no contradiction”, i.e. resolution does NOT derive empty clause.
    return not pl_resolution(clauses)


# ----------------------------
# Rules (CNF clauses)
# ----------------------------

def build_rules_labeled():
    # id, CNF clause, explanation
    return [
        ("R1", to_clause("~TOD", "~FUT"), "Today mode implies NOT Future mode."),
        ("R2", to_clause("~FUT", "~TOD"), "Future mode implies NOT Today mode."),

        ("R3", to_clause("~TOD", "~T5_EXISTS"), "In Today mode, T5 does not exist."),
        ("R4", to_clause("~FUT", "T5_EXISTS"), "In Future mode, T5 exists."),

        ("R6", to_clause("~USE_EWL_AIR", "TOD"), "If route claims EWL airport corridor usage, it must be Today mode."),
        ("R7", to_clause("~USE_TEL_AIR", "FUT"), "If route claims TEL airport corridor usage, it must be Future mode."),

        ("R8", to_clause("~USE_TME_XPO", "SEG_TME_XPO_OPEN"), "If route uses Tanah Merah–Expo, that segment must be open."),
        ("R9", to_clause("~USE_XPO_CGA", "SEG_XPO_CGA_OPEN"), "If route uses Expo–Changi Airport, that segment must be open."),

        ("R10", to_clause("~SEG_TME_XPO_OPEN", "~SEG_TME_XPO_CLOSED"), "Tanah Merah–Expo cannot be both open and closed."),
        ("R11", to_clause("~SEG_TME_XPO_CLOSED", "~SEG_TME_XPO_OPEN"), "Tanah Merah–Expo cannot be both closed and open."),

        ("R12", to_clause("~SEG_XPO_CGA_OPEN", "~SEG_XPO_CGA_CLOSED"), "Expo–Changi Airport cannot be both open and closed."),
        ("R13", to_clause("~SEG_XPO_CGA_CLOSED", "~SEG_XPO_CGA_OPEN"), "Expo–Changi Airport cannot be both closed and open."),

        ("R14", to_clause("~USE_CRL_T5", "FUT"), "If route uses CRL to reach T5, it must be Future mode.")
    ]


def unlabeled_rules(rules_labeled):
    return [c for _rid, c, _txt in rules_labeled]


# ----------------------------
# Route facts builder
# ----------------------------

@dataclass(frozen=True)
class RouteInput:
    # Either provide stations OR edges. If both provided, edges wins.
    stations: Optional[List[str]] = None
    edges: Optional[List[Tuple[str, str, Optional[str]]]] = None
    mode: str = "TOD"  # "TOD" or "FUT"


def build_route_facts(route: RouteInput) -> List[Clause]:
    facts: List[Clause] = []

    # Mode fact
    if route.mode.upper() == "TOD":
        facts.append(to_clause("TOD"))
    elif route.mode.upper() == "FUT":
        facts.append(to_clause("FUT"))
    else:
        raise ValueError("mode must be 'TOD' or 'FUT'")

    # Normalize route representation into edges if possible
    edges: List[Tuple[str, str, Optional[str]]] = []
    if route.edges:
        edges = route.edges
    elif route.stations:
        s = route.stations
        for i in range(len(s) - 1):
            edges.append((s[i], s[i + 1], None))

    # Helper to check if a segment is present in either direction
    def has_undirected(a: str, b: str) -> bool:
        for u, v, _ln in edges:
            if (u == a and v == b) or (u == b and v == a):
                return True
        return False

    # Segment usage facts (based on project corridor)
    if has_undirected("Tanah Merah", "Expo"):
        facts.append(to_clause("USE_TME_XPO"))
    if has_undirected("Expo", "Changi Airport"):
        facts.append(to_clause("USE_XPO_CGA"))

    # Line-claim facts (only if line id is given)
    for u, v, ln in edges:
        if ln is None:
            continue

        # If any airport-corridor edge is tagged as EWL/TEL, treat that as a claim.
        # This is intentionally coarse: it's enough for the logic demo.
        if has_undirected("Tanah Merah", "Expo") or has_undirected("Expo", "Changi Airport"):
            if ln.upper() == "EWL":
                facts.append(to_clause("USE_EWL_AIR"))
            if ln.upper() == "TEL":
                facts.append(to_clause("USE_TEL_AIR"))

    # If they pass in T5 as a station, treat it as "route tries to use T5"
    if route.stations and any(x.strip().lower() in {"t5", "changi t5", "changi terminal 5"} for x in route.stations):
        facts.append(to_clause("USE_CRL_T5"))

    # Deduplicate facts
    uniq = []
    seen = set()
    for f in facts:
        if f not in seen:
            uniq.append(f)
            seen.add(f)

    return uniq


# ----------------------------
# Advisory sets (facts & clauses)
# ----------------------------

def advisory_facts(**kwargs: bool) -> List[Clause]:
    """
    Pass booleans like:
      SEG_TME_XPO_OPEN=True
      SEG_XPO_CGA_CLOSED=True
    It turns them into unit clauses.
    """
    out: List[Clause] = []
    for sym, val in kwargs.items():
        out.append(to_clause(sym if val else "~" + sym))
    return out


# ----------------------------
# Task 2 checks
# ----------------------------

def check_advisory_consistency(rules: List[Clause], advisories: List[Clause]) -> bool:
    # True => advisories are consistent with rules
    return is_consistent(rules + advisories)


def check_route_validity(rules: List[Clause], advisories: List[Clause], route_facts: List[Clause]) -> bool:
    # True => route does not violate rules/advisories (i.e. KB stays consistent)
    return is_consistent(rules + advisories + route_facts)

def find_conflicting_rule_ids(rules_labeled, advisories: List[Clause], route_facts: List[Clause]) -> List[str]:
    full_kb = unlabeled_rules(rules_labeled) + advisories + route_facts
    if is_consistent(full_kb):
        return []

    # Group rule IDs by identical clause (handles duplicates like R1/R2)
    clause_to_ids = {}
    for rid, clause, _txt in rules_labeled:
        clause_to_ids.setdefault(clause, []).append(rid)

    # Helper: remove a set of rule IDs and test consistency
    def kb_without(remove_ids: set) -> List[Clause]:
        kept = [(r, c, t) for (r, c, t) in rules_labeled if r not in remove_ids]
        return unlabeled_rules(kept) + advisories + route_facts

    # 1-group removal: remove all rules that share the same clause
    for clause, ids in clause_to_ids.items():
        remove_ids = set(ids)
        if is_consistent(kb_without(remove_ids)):
            return ids  # return all IDs sharing that clause

    # 2-group removal: try removing two clause-groups
    clauses = list(clause_to_ids.keys())
    for i in range(len(clauses)):
        for j in range(i + 1, len(clauses)):
            remove_ids = set(clause_to_ids[clauses[i]]) | set(clause_to_ids[clauses[j]])
            if is_consistent(kb_without(remove_ids)):
                # Return a compact list of involved rule IDs
                out = list(remove_ids)
                out.sort()
                return out

    return []



def find_conflicting_advisory_clauses(rules: List[Clause], advisories: List[Clause]) -> List[Clause]:
    # If rules + advisories are consistent, nothing to report.
    if is_consistent(rules + advisories):
        return []

    # Trying to drop each advisory to see if consistency is restored.
    bad = []
    for i in range(len(advisories)):
        kb_test = rules + advisories[:i] + advisories[i + 1:]
        if is_consistent(kb_test):
            bad.append(advisories[i])

    return bad


# ----------------------------
# Scenario runner (JSON)
# ----------------------------

def run_scenarios(json_path: str):
    rules_labeled = build_rules_labeled()
    rules = unlabeled_rules(rules_labeled)

    rule_explain = {rid: txt for rid, _c, txt in rules_labeled}

    # Resolve json_path relative to the script's directory if it's not absolute
    if not os.path.isabs(json_path):
        script_dir = os.path.dirname(os.path.abspath(__file__))
        json_path = os.path.join(script_dir, json_path)

    with open(json_path, "r") as f:
        scenarios = json.load(f)

    for sc in scenarios:
        print("=" * 60)
        print("Scenario:", sc["name"])

        advisories = advisory_facts(**sc.get("advisories", {}))

        route_data = sc.get("route", {})
        route = RouteInput(
            stations=route_data.get("stations"),
            edges=[tuple(e) for e in route_data.get("edges", [])] if "edges" in route_data else None,
            mode=sc["mode"]
        )

        route_facts = build_route_facts(route)

        adv_ok = check_advisory_consistency(rules, advisories)
        route_ok = check_route_validity(rules, advisories, route_facts)

        print("  Advisory set consistent:", adv_ok)
        print("  Route valid under advisories:", route_ok)

        if not adv_ok:
            print("  → INVALID (contradictory advisories)")
            bad_advs = find_conflicting_advisory_clauses(rules, advisories)

            if bad_advs:
                print("  Advisory clause(s) contributing to contradiction:")
                for c in bad_advs:
                    print("   -", " OR ".join(sorted(c)))
            else:
                print("  Could not isolate a single advisory clause (multiple may be needed).")

            continue

        if not route_ok:
            print("  → INVALID (route violates rules/advisories)")
            bad_rules = find_conflicting_rule_ids(rules_labeled, advisories, route_facts)

            if bad_rules:
                print("  Likely violated rule(s):", ", ".join(bad_rules))
                for rid in bad_rules:
                    print("   -", rid + ":", rule_explain[rid])
            else:
                print("  Could not isolate a single violated rule (conflict involves multiple rules together).")

            continue

        print("  → VALID")

if __name__ == "__main__":
    run_scenarios("scenarios.json")

    
# # ----------------------------
# # Quick demo run
# # ----------------------------

# if __name__ == "__main__":
#     rules = build_rules()

#     adv_ok = advisory_facts(
#         SEG_TME_XPO_OPEN=True,
#         SEG_XPO_CGA_OPEN=True,
#         SEG_TME_XPO_CLOSED=False,
#         SEG_XPO_CGA_CLOSED=False,
#     )

#     print("Advisories consistent?", check_advisory_consistency(rules, adv_ok))

#     r1 = RouteInput(
#         stations=["Tanah Merah", "Expo", "Changi Airport"],
#         mode="TOD"
#     )
#     rf1 = build_route_facts(r1)
#     print("Route valid?", check_route_validity(rules, adv_ok, rf1))
