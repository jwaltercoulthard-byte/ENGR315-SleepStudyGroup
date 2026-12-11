import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import Q1Heartrate as q1
import Q2_Accelerometer as q2

"""
Analyze saliva and wearable metrics using one participant-level regression.

General flow of how this file works:
1. Load saliva and demographic data for all participants with both CSV files.
2. For each participant, build a feature matrix using age, weight, and sex. (This is the bulk of 
the work in this file.)
3. Fit a multi-output regression model using all other participants' data.
4. Predict the participant's saliva and wearable metrics using the fitted model.
5. Compare the participant's measured metrics to the predicted baseline and report the difference.
6. Display the results in a table and plot it.
"""


def load_saliva_data():
    """
    Load saliva and demographic data for participants with both CSV files.

    Returns:
    tuple[pd.DataFrame, list[int]]: Sample-level data and users missing either file.
    """
    participant_data = []
    missing_users = []

    for usernum in range(1, 23):
        saliva_path = f"Data/DataPaper/user_{usernum}/saliva.csv"
        info_path = f"Data/DataPaper/user_{usernum}/user_info.csv"

        try:
            saliva = pd.read_csv(saliva_path)
            user_info = pd.read_csv(info_path)
        except FileNotFoundError:
            missing_users.append(usernum)
            continue

        saliva_columns = ["SAMPLES", "Cortisol NORM", "Melatonin NORM"]
        info_columns = ["Gender", "Weight", "Age"]


        info = user_info.iloc[0]
        age = pd.to_numeric(info["Age"])
        weight = pd.to_numeric(info["Weight"])
        gender = "" if pd.isna(info["Gender"]) else str(info["Gender"]).strip().upper()

        #construct participant data frame
        participant = saliva.loc[:, saliva_columns].copy()
        participant["Cortisol NORM"] = pd.to_numeric(participant["Cortisol NORM"])
        participant["Melatonin NORM"] = pd.to_numeric(participant["Melatonin NORM"])
        participant["usernum"] = usernum
        participant["Gender"] = gender
        participant["Age"] = age
        participant["Weight"] = weight

        #append to master df
        participant_data.append(participant)


    return pd.concat(participant_data, ignore_index=True), missing_users


def build_feature_matrix(
    data,
    genders,
    age_mean,
    age_std,
    weight_mean,
    weight_std,
):
    """
    Create regression features for age, weight, and sex.

    The first observed gender is the reference category. Additional genders
    are represented with indicator columns.
    """
    features = [
        np.ones(len(data)),
        # Standardize demographics using the training cohort statistics.
        (data["Age"].to_numpy(dtype=float) - age_mean) / age_std,
        (data["Weight"].to_numpy(dtype=float) - weight_mean) / weight_std,
    ]

    # Encode all but the reference gender as indicator columns.
    for gender in genders[1:]:
        features.append((data["Gender"].to_numpy() == gender).astype(float))

    return np.column_stack(features)


def analyze_all_metrics(usernum, saliva_data=None):
    """Fit one multi-output model using other participants' data."""
    # Load saliva samples and demographics if data was not supplied.
    if saliva_data is None:
        saliva_data, missing_users = load_saliva_data()
        if missing_users:
            print("Skipped users without both CSV files:", missing_users)

    #Saliva data includes both collection times for cortisol and melatonin, plus participant 
    #demographics. Must seperate and pivot the data to have one row per participant with separate columns for each hormone and collection time.

    saliva_data = saliva_data.copy()
    saliva_data["Sample type"] = (
        saliva_data["SAMPLES"].astype(str).str.strip().str.lower()
    )
    # Keep the two collection times as separate regression outcomes.
    # As they are not independent, we will fit them in one multi-output regression.
    saliva_data = saliva_data.loc[
        saliva_data["Sample type"].isin(["before sleep", "wake up"])
    ]

    saliva_values = saliva_data.pivot(
        index="usernum",
        columns="Sample type",
        values=["Cortisol NORM", "Melatonin NORM"],
    )
    saliva_values.columns = [
        f"{metric.replace(' NORM', '')} - {sample.title()}"
        for metric, sample in saliva_values.columns
    ]
    participant_data = saliva_data.drop_duplicates("usernum").set_index("usernum")[
        ["Gender", "Age", "Weight"]
    ].join(saliva_values, how="inner")

    # Exclude participants without usable demographic predictors.
    participant_data = participant_data.loc[
        (participant_data["Age"] > 0)
        & (participant_data["Weight"] > 0)
        & (participant_data["Gender"] != "")
    ].copy()

    wearable_metrics = [
        "Average Heart Rate",
        "Heart Rate Spikes",
        "Movement Spikes",
    ]
    wearable_rows = []
    # Attach each participant's Q1/Q2 results to their saliva record.
    for participant in participant_data.index:
        metrics = run_q1_q2_metrics(int(participant))
        print(f"Participant {participant} metrics:\n{metrics}\n")
        if not metrics.empty:
            wearable_rows.append(metrics.iloc[0])

    if wearable_rows:
        wearable_data = pd.DataFrame(wearable_rows).set_index("usernum")
        missing_wearable = sorted(set(participant_data.index) - set(wearable_data.index))
        if missing_wearable:
            print("Skipped participants without wearable metrics:", missing_wearable)
        participant_data = participant_data.join(
            wearable_data[wearable_metrics], how="inner"
        )
    else:
        raise ValueError("No participants have both saliva and wearable metrics")

    outcome_columns = [
        "Cortisol - Before Sleep",
        "Melatonin - Before Sleep",
        "Cortisol - Wake Up",
        "Melatonin - Wake Up",
        *wearable_metrics,
    ]
    #filter out incomplete participants
    complete_data = participant_data.dropna(subset=outcome_columns)
    skipped_users = sorted(set(participant_data.index) - set(complete_data.index))
    if skipped_users:
        print("Skipped participants with incomplete metrics:", skipped_users)

    #build target data set for the user number
    target_data = complete_data.loc[complete_data.index == usernum]
    if target_data.empty:
        raise ValueError(
            f"Participant {usernum} has no complete saliva and wearable metrics "
            "with valid age, sex, and weight"
        )

    #build training data set for all other participants
    training_data = complete_data.loc[complete_data.index != usernum]
    if training_data.empty:
        raise ValueError("At least one other complete participant is required")

    # Hold out the target and scale features using only training participants.
    genders = sorted(complete_data["Gender"].unique())
    age_mean = training_data["Age"].mean()
    age_std = training_data["Age"].std()
    weight_mean = training_data["Weight"].mean()
    weight_std = training_data["Weight"].std()

    # Build feature matrices for training and target participants.
    training_features = build_feature_matrix(
        training_data,
        genders,
        age_mean,
        age_std,
        weight_mean,
        weight_std,
    )
    target_features = build_feature_matrix(
        target_data,
        genders,
        age_mean,
        age_std,
        weight_mean,
        weight_std,
    )
    training_measurements = training_data[outcome_columns].to_numpy(dtype=float)
    # Fit all hormone and wearable outcomes in one least-squares solve.
    coefficients = np.linalg.lstsq(
        training_features, training_measurements, rcond=None
    )[0]
    predictions = np.maximum(0.0, (target_features @ coefficients).ravel())
    target_values = target_data.iloc[0]
    baselines = dict(zip(outcome_columns, predictions))

    print(
        f"Participant {usernum}: sex={target_values['Gender']}, "
        f"age={target_values['Age']:g}, weight={target_values['Weight']:g} kg"
    )
    print(
        "All baselines use one multi-output cohort model trained without "
        "the selected participant."
    )
    # Report saliva and wearable metrics separately for clarity.
    # Calculate deviation from baseline for each metric and sample and append to results.
    saliva_results = []
    for sample_name, sample_label in [
        ("Before Sleep", "before sleep"),
        ("Wake Up", "wake up"),
    ]:
        result = {"Sample": sample_label}
        for metric in ["Cortisol", "Melatonin"]:
            outcome = f"{metric} - {sample_name}"
            measured = float(target_values[outcome])
            baseline = float(baselines[outcome])
            result[f"{metric} measured"] = measured
            result[f"{metric} baseline"] = baseline
            result[f"{metric} difference %"] = (
                (measured - baseline) / baseline * 100
                if baseline > 0
                else np.nan
            )
        saliva_results.append(result)

    metric_results = []
    for metric in wearable_metrics:
        measured = float(target_values[metric])
        baseline = float(baselines[metric])
        metric_results.append(
            {
                "Metric": metric,
                "Measured": measured,
                "Baseline": baseline,
                "Difference": measured - baseline,
                "Difference %": (
                    (measured - baseline) / baseline * 100
                    if baseline > 0
                    else np.nan
                ),
            }
        )

    return pd.DataFrame(saliva_results), pd.DataFrame(metric_results)


def analyze_saliva(usernum, data=None):
    """Return saliva comparisons from the shared multi-output regression."""
    saliva_results, _ = analyze_all_metrics(usernum, data)
    return saliva_results


def analyze_additional_metrics(usernum):
    """Return wearable comparisons from the shared multi-output regression."""
    _, metric_results = analyze_all_metrics(usernum)
    return metric_results


def run_q1_q2_metrics(usernum):
    """
    Combine Q1's metric DataFrame with Q2's movement-spike count.
    """
    accelerometer_data, sleep_windows = q2.load_accelerometer_data(usernum)
    sleep_accelerometer = q2.Parsed_data(accelerometer_data, sleep_windows)
    if sleep_accelerometer.empty:
        movement_spikes = np.nan
    else:
        magnitude = q2.calculate_accelerometer_magnitude(sleep_accelerometer)
        movement_spikes = q2.find_peaks(magnitude)

    heart_metrics = q1.create_heart_metrics(usernum)
    heart_metrics["Movement Spikes"] = movement_spikes
    return heart_metrics


#Rest of file is just for displaying the results in a table and plotting it, 
#so it is not part of the regression analysis itself.
def create_summary_table(saliva_results, metric_results):
    """
    Combine wearable and saliva comparisons into one consistently formatted table.
    """
    saliva_rows = []
    for _, sample in saliva_results.iterrows():
        sample_name = str(sample["Sample"]).strip().lower()
        if sample_name == "before sleep":
            sample_name = "Before sleep"
        elif sample_name == "wake up":
            sample_name = "After sleep"
        else:
            sample_name = sample_name.title()

        for metric in ["Cortisol", "Melatonin"]:
            measured = sample[f"{metric} measured"]
            baseline = sample[f"{metric} baseline"]
            saliva_rows.append(
                {
                    "Metric": metric,
                    "Sample": sample_name,
                    "Measured": measured,
                    "Baseline": baseline,
                    "Difference": measured - baseline,
                    "Difference %": sample[f"{metric} difference %"],
                }
            )

    wearable_rows = metric_results.copy()
    wearable_rows["Sample"] = "Overnight"
    columns = [
        "Metric",
        "Sample",
        "Measured",
        "Baseline",
        "Difference",
        "Difference %",
    ]
    return pd.concat(
        [wearable_rows[columns], pd.DataFrame(saliva_rows)[columns]],
        ignore_index=True,
    )


def plot_summary_table(summary, save_path=None):
    """
    Display the combined metric summary as a Matplotlib table.
    """
    display_data = summary.copy()
    for column in ["Measured", "Baseline", "Difference"]:
        display_data[column] = display_data[column].map(
            lambda value: f"{value:.4g}" if pd.notna(value) else ""
        )
    display_data["Difference %"] = display_data["Difference %"].map(
        lambda value: f"{value:.2f}%" if pd.notna(value) else "N/A"
    )

    figure, axis = plt.subplots(figsize=(8.2, 4))
    axis.axis("off")
    axis.set_title("Sleep Metrics Summary", fontweight="bold", pad=18)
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
    if save_path:
        figure.savefig(save_path, dpi=150, bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    usernum = 4  # Example participant
    saliva_results, metric_results = analyze_all_metrics(usernum)
    summary = create_summary_table(saliva_results, metric_results)
    print(summary.to_string(index=False, float_format=lambda value: f"{value:.4g}"))
    plot_summary_table(summary)