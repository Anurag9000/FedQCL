"""Prespecified fixed-budget methodology screen on complementary signals."""
SELECTED_SIGNALS=["A01","A03","A06","A08","A22","A56","A103","A112"]
FILTERS=("ewma","cusum","velocity")
OBJECTIVES=("minimax","rms")
def variants():
    from core_suite import read_core_signal_entries
    rows=read_core_signal_entries(include_research=True)
    output=[]
    for x in rows:
        if x["id"].split("-")[0] not in SELECTED_SIGNALS:continue
        if x["method"] in ("M1","M2"):
            for j,method in enumerate(FILTERS,1):
                output.append((f"D{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-score-filter",method]))
        elif x["method"]=="M3":
            for j,method in enumerate(OBJECTIVES,1):
                output.append((f"U{j:02d}-"+x["id"],x["signal"],x["method"],x["policy"],
                    [*x["flags"],"--sync-peer-objective",method]))
    if len(output)!=len(SELECTED_SIGNALS)*(2*len(FILTERS)+len(OBJECTIVES)):
        raise ValueError("methodology inventory mismatch")
    return output
