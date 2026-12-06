import numpy as np
import pandas as pd
import Q3_4RegressionMatrix as q34

"""
Weighted sleep score for one participant, compared with that participant's
own sleep scores from their data.

Score: each metric's percent difference from its baseline (from Q3_4) is
multiplied by its importance to sleep, and the weighted values are summed.
Because baselines come from the other participants, the score says how this
person compares with everyone else. Set the weight signs so that a POSITIVE
score means BETTER sleep than average.

Reference scores (MMASH dataset):
- Pittsburgh (questionnaire.csv): PSQI, 0-21, HIGHER = WORSE sleep,
  above 5 = poor sleep
- Efficiency (sleep.csv): % of time in bed spent asleep, HIGHER = BETTER,
  85% or more = good sleep
"""

DATA_DIR = "Data/DataPaper"
USERS = range(1, 23)
PSQI_POOR_CUTOFF = 5
EFFICIENCY_GOOD_CUTOFF = 85

# Percent importance of each metric to sleep, keyed by (Metric, Sample).
# Placeholder values: adjust to your own weighting. Use a negative weight for
# metrics where higher means worse sleep (e.g. heart rate, movement).
SLEEP_IMPORTANCE = {
    ("Average Heart Rate", "Overnight"): -20,
    ("Heart Rate Spikes", "Overnight"): -15,
    ("Movement Spikes", "Overnight"): -15,
    ("Cortisol", "Before sleep"): 10,
    ("Cortisol", "After sleep"): 10,
    ("Melatonin", "Before sleep"): 20,
    ("Melatonin", "After sleep"): 10,
}


# ---------- Weighted score ----------

def get_differences(usernum):
    """
    Call Q3_4 to get the metric differences for a specific individual.
    """
    saliva_results = q34.analyze_saliva(usernum)
    metric_results = q34.analyze_additional_metrics(usernum)
    return q34.create_summary_table(saliva_results, metric_results)


def weight_differences(summary, importance=SLEEP_IMPORTANCE):
    """
    Set each metric's weighted difference equal to its percent difference
    multiplied by its percent importance to sleep.
    """
    weighted = summary.copy()
    weighted["Importance %"] = [
        importance.get((metric, sample), 0)
        for metric, sample in zip(weighted["Metric"], weighted["Sample"])
    ]
    weighted["Weighted difference"] = (
        weighted["Difference %"] * weighted["Importance %"] / 100
    )
    return weighted


def calculate_sleep_score(weighted):
    """
    Sum all weighted differences to get the final result.

    Metrics with no percent difference (e.g. a zero baseline) are skipped.
    """
    valid = weighted["Weighted difference"].notna()
    skipped = weighted.loc[~valid, ["Metric", "Sample"]]
    if not skipped.empty:
        print("Skipped metrics without a percent difference:")
        print(skipped.to_string(index=False))
    return float(weighted.loc[valid, "Weighted difference"].sum())


# ---------- Participant's own scores ----------

def load_reference_scores(usernum):
    """
    Read one participant's own sleep scores from their CSV files.
    Returns NaN for any score that is missing.
    """
    scores = {"Pittsburgh": np.nan, "Efficiency": np.nan}

    try:
        questionnaire = pd.read_csv(f"{DATA_DIR}/user_{usernum}/questionnaire.csv")
        scores["Pittsburgh"] = pd.to_numeric(
            questionnaire["Pittsburgh"], errors="coerce"
        ).iloc[0]
    except (FileNotFoundError, KeyError, IndexError):
        pass

    try:
        sleep = pd.read_csv(f"{DATA_DIR}/user_{usernum}/sleep.csv")
        # Some participants have more than one sleep period; average them.
        scores["Efficiency"] = pd.to_numeric(
            sleep["Efficiency"], errors="coerce"
        ).mean()
    except (FileNotFoundError, KeyError):
        pass

    return scores


def reference_averages(usernum):
    """
    Average PSQI and efficiency of the OTHER participants, so the person's
    own scores are judged against the same group as our weighted score.
    Only reads small CSV files, so it is fast.
    """
    others = pd.DataFrame(
        [load_reference_scores(user) for user in USERS if user != usernum]
    )
    return others.mean()


# ---------- Comparison for one participant ----------

def compare_participant(usernum, final_result):
    """
    Compare our weighted score with the participant's own PSQI and
    sleep efficiency, and say whether they agree.
    """
    own = load_reference_scores(usernum)
    others = reference_averages(usernum)

    # Each verdict: True = better sleep than average / good sleep.
    our_better = final_result > 0
    verdicts = {"Our weighted score": our_better}

    rows = [
        {
            "Score": "Our weighted score",
            "Participant": final_result,
            "Others average": 0.0,
            "Quality": "better than average" if our_better else "worse than average",
        }
    ]

    psqi = own["Pittsburgh"]
    if pd.notna(psqi):
        psqi_good = psqi <= PSQI_POOR_CUTOFF
        verdicts["PSQI"] = psqi_good
        rows.append(
            {
                "Score": "PSQI (lower = better)",
                "Participant": psqi,
                "Others average": others["Pittsburgh"],
                "Quality": "good" if psqi_good else "poor",
            }
        )

    efficiency = own["Efficiency"]
    if pd.notna(efficiency):
        efficiency_good = efficiency >= EFFICIENCY_GOOD_CUTOFF
        verdicts["Sleep efficiency"] = efficiency_good
        rows.append(
            {
                "Score": "Sleep efficiency %",
                "Participant": efficiency,
                "Others average": others["Efficiency"],
                "Quality": "good" if efficiency_good else "poor",
            }
        )

    table = pd.DataFrame(rows)
    print(f"\n=== Participant {usernum}: our score vs their data ===")
    print(table.to_string(index=False, float_format=lambda v: f"{v:.3g}"))

    print()
    for name, good in verdicts.items():
        if name == "Our weighted score":
            continue
        match = "AGREES" if good == our_better else "DISAGREES"
        print(f"Our score {match} with {name}.")
    if len(verdicts) == 1:
        print("No PSQI or sleep efficiency found for this participant.")

    return table


if __name__ == "__main__":
    usernum = 12  # Participant to analyze

    # Call Q3_4 to get the difference for specific individual
    summary = get_differences(usernum)

    # Set var equal to difference x percent importance to sleep
    weighted = weight_differences(summary)

    # Sum all weighted differences to get final result
    final_result = calculate_sleep_score(weighted)

    print(
        weighted[
            ["Metric", "Sample", "Difference %", "Importance %", "Weighted difference"]
        ].to_string(index=False, float_format=lambda value: f"{value:.4g}")
    )
    print(f"\nParticipant {usernum} weighted sleep score: {final_result:.2f}")

    # Compare our score with this participant's own sleep scores
    compare_participant(usernum, final_result)
