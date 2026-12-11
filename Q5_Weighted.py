import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import Q3_4RegressionMatrix as q34

"""
Weighted sleep score for one participant, compared with that participant's
own sleep scores from their data.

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
    ("Cortisol", "Before sleep"): -5,
    ("Cortisol", "After sleep"): 20,
    ("Melatonin", "Before sleep"): 20,
    ("Melatonin", "After sleep"): -5,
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
    Sum all weighted differences to get the final result

    Metrics with no percent difference are skipped
    """
    valid = weighted["Weighted difference"].notna()
    skipped = weighted.loc[~valid, ["Metric", "Sample"]]
    if not skipped.empty:
        print("Skipped metrics without a percent difference:")
        print(skipped.to_string(index=False))
    return float(weighted.loc[valid, "Weighted difference"].sum())


# ---------- Participant scores ----------

def load_reference_scores(usernum):
    """
    Read one participant's own sleep scores from their CSV files
    Return NaN for any score that is missing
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
        # Average user data with multiple sleep periods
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


# ---------- Comparison for individual participant ----------

def compare_participant(usernum, final_result):
    """
    Compare our weighted score with the participant PSQI and
    sleep efficiency, and say whether they agree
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


# ---------- Tables (same style as Q3_4's plot_summary_table) ----------

def plot_table(display_data, title, figsize=(12, 4)):

    #Display a DataFrame as a Matplotlib table

    figure, axis = plt.subplots(figsize=figsize)
    axis.axis("off")
    axis.set_title(title, fontweight="bold", pad=18)
    table = axis.table(
        cellText=display_data.values,
        colLabels=display_data.columns,
        cellLoc="center",
        colLoc="center",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    table.scale(1, 1.4)

    for (row, _), cell in table.get_celld().items():
        if row == 0:
            cell.set_facecolor("#750397")
            cell.set_text_props(color="white", weight="bold")
        elif row % 2 == 0:
            cell.set_facecolor("#eaeaea")

    figure.tight_layout()
    return figure


def plot_weighted_table(weighted, usernum, final_result, save_path=None):
    """
    Each metric percent difference, importance and weighted difference,
    with a final row for the total sleep score.
    """
    columns = [
        "Metric", "Sample", "Difference %", "Importance %", "Weighted difference",
    ]
    display_data = weighted[columns].copy()
    display_data["Weighted difference"] = display_data["Weighted difference"].map(
        lambda value: f"{value:.4g}" if pd.notna(value) else ""
    )
    display_data["Difference %"] = display_data["Difference %"].map(
        lambda value: f"{value:.2f}%" if pd.notna(value) else "N/A"
    )
    display_data["Importance %"] = display_data["Importance %"].map(
        lambda value: f"{value:g}%"
    )
    total = {column: "" for column in columns}
    total["Metric"] = "Sleep score"
    total["Weighted difference"] = f"{final_result:.4g}"
    display_data = pd.concat([display_data, pd.DataFrame([total])], ignore_index=True)

    figure = plot_table(
        display_data, f"Participant {usernum} Weighted Sleep Score", figsize=(10, 4.5)
    )
    # Bold the total row
    table = figure.axes[0].tables[0]
    last_row = len(display_data)
    for (row, _), cell in table.get_celld().items():
        if row == last_row:
            cell.set_text_props(weight="bold")
    if save_path:
        figure.savefig(save_path, dpi=150, bbox_inches="tight")
    return figure


def plot_comparison_table(comparison, usernum, save_path=None):
    """
    Our weighted score next to the participant's PSQI and sleep efficiency
    """
    display_data = comparison.copy()
    for column in ["Participant", "Others average"]:
        display_data[column] = display_data[column].map(
            lambda value: f"{value:.3g}" if pd.notna(value) else ""
        )
    figure = plot_table(
        display_data, f"Participant {usernum}: Our Score vs Their Data", figsize=(10, 2.5)
    )
    if save_path:
        figure.savefig(save_path, dpi=150, bbox_inches="tight")
    return figure


if __name__ == "__main__":
    usernum = 4  # Participant to analyze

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
    comparison = compare_participant(usernum, final_result)

    # Plot both tables 
    plot_weighted_table(weighted, usernum, final_result)
    plot_comparison_table(comparison, usernum)
    plt.show()
