"""
Runs Q1-Q5 in sequence for selected user.
"""

import Q1Heartrate as Q1
import Q2_Accelerometer as Q2
import Q3_4RegressionMatrix as Q34  
import Q5_Weighted as Q5
import matplotlib.pyplot as plt

def run_all(usernum):
    """
    Run all analysis steps for a specific user.

    Parameters:
    usernum (int): The user number to analyze.
    """
    data, sleep_time = Q1.load_heart_data(usernum)

    sliced_data = Q1.slice_data(data, sleep_time)

    spikes = Q1.find_heart_spikes(data, threshold=105, window_size=3)

    print("DF for user", usernum)
    final_list = Q1.create_heart_metrics(usernum)
    print(final_list)

    Q1.plot_heart_rate(
        data,
        spikes=spikes,
        save_path=f"images/Q1 Graph User {usernum}.png",
    )

    # Step 2: Accelerometer Analysis
    data, sleep_times = Q2.load_accelerometer_data(usernum)
    parsed_data = Q2.Parsed_data(data,sleep_times)
    magnitude = Q2.calculate_accelerometer_magnitude(parsed_data)
    Q2.plot_accelerometer_data(
        parsed_data,
        magnitude,
        save_path=f"images/Q2 Graph User {usernum}.png",
    )

    print(f"Number of peaks in accelerometer data for user {usernum}: {Q2.find_peaks(magnitude)}")

    # Step 3 & 4: Saliva and Additional Metrics Analysis
    saliva_results, metric_results = Q34.analyze_all_metrics(usernum)
    summary = Q34.create_summary_table(saliva_results, metric_results)
    print(summary.to_string(index=False, float_format=lambda value: f"{value:.4g}"))
    Q34.plot_summary_table(
        summary,
        save_path=f"images/Q34 Table User {usernum}.png",
    )

    # Step 5: Weighted Sleep Score Calculation
        # Call Q3_4 to get the difference for specific individual

    # Set var equal to difference x percent importance to sleep
    weighted = Q5.weight_differences(summary)

    # Sum all weighted differences to get final result
    final_result = Q5.calculate_sleep_score(weighted)

    print(
        weighted[
            ["Metric", "Sample", "Difference %", "Importance %", "Weighted difference"]
        ].to_string(index=False, float_format=lambda value: f"{value:.4g}")
    )
    print(f"\nParticipant {usernum} weighted sleep score: {final_result:.2f}")

    # Compare our score with this participant's own sleep scores
    comparison = Q5.compare_participant(usernum, final_result)

    Q5.plot_weighted_table(
        weighted,
        usernum,
        final_result,
        save_path=f"images/Q5 Weighted Table User {usernum}.png",
    )
    Q5.plot_comparison_table(
        comparison,
        usernum,
        save_path=f"images/Q5 Comparison Table User {usernum}.png",
    )
    plt.show()

if __name__ == "__main__":
    usernum = 4  # Example user number
    run_all(usernum)