import numpy as np
import pandas as pd
import Q1Heartrate as q1
import Q2_Accelerometer as q2

"""
Collection of methods for sleep metric analysis using participant demographics.

The script predicts participant-specific saliva and wearable metric baselines
from age, sex, and weight using the other participants as a reference.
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

        if user_info.empty:
            raise ValueError(f"Participant {usernum} has an empty user_info.csv")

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
    include_sample_timing=True,
):
    """
    Create regression features for age, weight, sex, and optionally sample timing.

    The first observed gender is the reference category. Additional genders
    are represented with indicator columns.
    """
    features = [
        np.ones(len(data)),
        (data["Age"].to_numpy(dtype=float) - age_mean) / age_std,
        (data["Weight"].to_numpy(dtype=float) - weight_mean) / weight_std,
    ]

    for gender in genders[1:]:
        features.append((data["Gender"].to_numpy() == gender).astype(float))

    if include_sample_timing:
        sample_names = data["SAMPLES"].astype(str).str.strip().str.lower()
        features.append((sample_names == "wake up").to_numpy(dtype=float))
    return np.column_stack(features)


def predict_personal_baseline(
    training_data, target_sample, metric, genders, include_sample_timing=True
):
    """
    Predict one metric for a target sample using other participants.
    """
    age_mean = training_data["Age"].mean()
    age_std = training_data["Age"].std()
    weight_mean = training_data["Weight"].mean()
    weight_std = training_data["Weight"].std()



    training_features = build_feature_matrix(
        training_data,
        genders,
        age_mean,
        age_std,
        weight_mean,
        weight_std,
        include_sample_timing,
    )
    target_features = build_feature_matrix(
        target_sample,
        genders,
        age_mean,
        age_std,
        weight_mean,
        weight_std,
        include_sample_timing,
    )
    measurements = training_data[metric].to_numpy(dtype=float)
    coefficients = np.linalg.lstsq(training_features, measurements, rcond=None)[0]

    # Hormone concentrations cannot be negative, even if a linear fit predicts it.
    return max(0.0, float((target_features @ coefficients).item()))


def analyze_saliva(usernum, data=None):
    """
    Compare a participant's saliva samples with demographics-based baselines.

    Each baseline is estimated from the other participants, so the target
    participant's measurements do not train their own reference values.
    """
    if data is None:
        data, missing_users = load_saliva_data()
        if missing_users:
            print("Skipped users without both CSV files:", missing_users)

    complete_data = data.loc[
        (data["Age"] > 0)
        & (data["Weight"] > 0)
        & (data["Gender"] != "")
    ].copy()
    target = complete_data.loc[complete_data["usernum"] == usernum].copy()

    if target.empty:
        raise ValueError(
            f"Participant {usernum} has no samples with valid age, sex, and weight"
        )

    training = complete_data.loc[complete_data["usernum"] != usernum].copy()
    genders = sorted(complete_data["Gender"].unique())

    target_info = target.iloc[0]
    print(
        f"Participant {usernum}: sex={target_info['Gender']}, "
        f"age={target_info['Age']:g}, weight={target_info['Weight']:g} kg"
    )
    print(
        "Baselines are cohort estimates, not clinical reference ranges; "
        "each participant is excluded from their own model."
    )


    results = []
    for _, sample in target.iterrows():
        sample_frame = sample.to_frame().T
        result = {"Sample": sample["SAMPLES"]}

        for metric, label in [
            ("Cortisol NORM", "Cortisol"),
            ("Melatonin NORM", "Melatonin"),
        ]:
            metric_training = training.dropna(subset=[metric])
            baseline = predict_personal_baseline(
                metric_training, sample_frame, metric, genders
            )
            measured = float(sample[metric])
            difference = measured - baseline
            percent_difference = (
                difference / baseline * 100 if baseline > 0 else np.nan
            )

            result[f"{label} measured"] = measured
            result[f"{label} baseline"] = baseline
            result[f"{label} difference %"] = percent_difference

        results.append(result)

    return pd.DataFrame(results)


def run_q1_q2_metrics(usernum):
    """
    Run the Q1 and Q2 calculations for one participant's sleep periods.
    """
    heart_data, sleep_times = q1.load_heart_data(usernum)
    heart_slices = q1.slice_data(heart_data, sleep_times)
    valid_heart_slices = [sleep_slice for sleep_slice in heart_slices if not sleep_slice.empty]

    if valid_heart_slices:
        heart_rates = np.concatenate(
            [sleep_slice["HR"].to_numpy(dtype=float) for sleep_slice in valid_heart_slices]
        )
        average_heart_rate = float(np.mean(heart_rates))
        heart_rate_spikes = sum(
            len(q1.find_heart_spikes(sleep_slice, threshold=105, window_size=3))
            for sleep_slice in valid_heart_slices
            if len(sleep_slice) >= 3
        )
    else:
        average_heart_rate = np.nan
        heart_rate_spikes = np.nan

    accelerometer_data, sleep_windows = q2.load_accelerometer_data(usernum)
    sleep_accelerometer = q2.Parsed_data(accelerometer_data, sleep_windows)
    if sleep_accelerometer.empty:
        movement_spikes = np.nan
    else:
        magnitude = q2.calculate_accelerometer_magnitude(sleep_accelerometer)
        movement_spikes = len(q2.sig.find_peaks(magnitude, distance=30)[0])

    return {
        "Average Heart Rate": average_heart_rate,
        "Heart Rate Spikes": heart_rate_spikes,
        "Movement Spikes": movement_spikes,
    }


def analyze_additional_metrics(usernum):
    """
    Compare Q1/Q2 metrics for one participant with averages from other users.
    """
    training_metrics = []
    for participant in range(1, 23):
        if participant != usernum:
            training_metrics.append(run_q1_q2_metrics(participant))

    training_average = pd.DataFrame(training_metrics).mean()
    target_metrics = run_q1_q2_metrics(usernum)

    results = []
    for metric, measured in target_metrics.items():
        baseline = float(training_average[metric])
        measured = float(measured)
        difference = measured - baseline
        percent_difference = (
            difference / baseline * 100 if baseline > 0 else np.nan
        )
        results.append(
            {
                "Metric": metric,
                "Measured": measured,
                "Training average": baseline,
                "Difference": difference,
                "Difference %": percent_difference,
            }
        )

    return pd.DataFrame(results)


if __name__ == "__main__":
    usernum = 1  # Example participant
    saliva_results = analyze_saliva(usernum)
    print(saliva_results.to_string(index=False, float_format=lambda value: f"{value:.4g}"))
    metric_results = analyze_additional_metrics(usernum)
    print(metric_results.to_string(index=False, float_format=lambda value: f"{value:.4g}"))