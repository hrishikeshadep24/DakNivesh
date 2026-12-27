import json

res = json.load(open("tests/edge_case_results.json", encoding="utf-8"))
for r in res:
    print(f"==================================================")
    print(f"TEST {r['test_num']} — {r['name']}")
    print(f"==================================================")
    print(f"1. Input summary: {r['inputs']}")
    print(f"2. API status: {r['api_status']}")
    print(f"3. Recommendation status: {r['rec_status']}")
    print(f"4. Eligible scheme count: {r['eligible_count']}")
    print(f"5. Financially feasible/infeasible/unknown: Available in decision trace / feasibility gate")
    print(f"6. Primary recommendation: {r['primary_rec']}")
    print(f"7. Clarifying question(s): {r['clarifying_qs']}")
    match_str = "YES (PASS)" if r["pass"] else "NO (FAIL)"
    print(f"8. Matches expected behavior: {match_str}")
    if not r["pass"]:
        print(f"9. Likely root cause: {r['root_cause']}")
    else:
        print(f"9. Failure analysis: N/A (Test passed)")
    print(f"10. Code fix status: Unchanged (diagnostics only)")
    print()
