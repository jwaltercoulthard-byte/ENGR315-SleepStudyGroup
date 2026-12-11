# Sleep Quality Quantification Program

**Team:** The Sleep Supporters (Group 1)  
**Authors:** Declan Pitsinger, Joseph Herberger, James Coulthard

This project uses wearable, sleep, saliva, questionnaire, and demographic data to quantify an individual's sleep quality. It analyzes heart rate, movement, cortisol, melatonin, participant demographics, Pittsburgh Sleep Quality Index (PSQI) values, and sleep efficiency.

## Table of Contents

- [Motivation](#motivation)
- [Dataset](#dataset)
- [Project Questions](#project-questions)
- [Implementation](#implementation)
- [Results](#results)
- [Conclusion](#conclusion)
- [Setup and Usage](#setup-and-usage)
- [Repository Files](#repository-files)
- [References](#references)

## Motivation

The goal of this project is to determine the quality of an individual's sleep over a single 24-hour period and examine how physical and physiological characteristics affect sleep quality.

The MMASH dataset provides continuous heart-rate and triaxial accelerometer measurements, sleep and activity records, saliva measurements, questionnaire responses, and participant demographics.

## Dataset

**Source:** [Multilevel Monitoring of Activity and Sleep in Healthy People](https://doi.org/10.13026/cerq-fc86) (PhysioNet)

- 22 healthy participants
- 24 hours of continuous heart-rate and accelerometer data
- Polar H7 heart-rate monitor
- ActiGraph wGT3X-BT actigraph
- Before-sleep and wake-up saliva samples
- Cortisol and melatonin measurements
- Sleep duration, sleep efficiency, PSQI, stress, activity, and demographic characteristics

The repository's data is organized by participant:

```text
Data/DataPaper/
  user_1/
    Actigraph.csv
    RR.csv
    saliva.csv
    sleep.csv
    questionnaire.csv
    user_info.csv
    Activity.csv
  ...
  user_22/
```

Most files are CSV files with timestamped or participant-specific observations.

| File | Relevant contents |
| --- | --- |
| `Actigraph.csv` | Triaxial accelerometer/inclinometer measurements and heart rate |
| `RR.csv` | Beat-to-beat heart-rate interval data |
| `sleep.csv` | Time in bed, sleep duration, awakenings, efficiency, and sleep characteristics |
| `saliva.csv` | Cortisol and melatonin measurements |
| `questionnaire.csv` | PSQI and psychological characteristics |
| `user_info.csv` | Age, sex/gender, weight, and height |
| `Activity.csv` | Activity categories throughout the day |

## Project Questions

- **Q1:** What are the average heart rate and number of heart-rate spikes during the participant's sleep periods?
- **Q2:** How much movement occurs during sleep, and how many accelerometer spikes are detected?
- **Q3/Q4:** How do sleep characteristics compare with participant demographics, and how much does an individual deviate from a predicted cohort baseline?
- **Q5:** How does the calculated weighted sleep score compare with the participant's PSQI and sleep efficiency?

## Implementation

### Q1: Heart Rate

[`Q1Heartrate.py`](Q1Heartrate.py) loads `Actigraph.csv` and `sleep.csv`, identifies the readings within each recorded sleep window, smooths heart rate with a moving average, and uses SciPy peak detection to find readings above the configured threshold.

The script reports:

- Average heart rate
- Number of detected heart-rate spikes

It also plots heart rate over time with detected peaks marked.

### Q2: Accelerometer Movement

[`Q2_Accelerometer.py`](Q2_Accelerometer.py) loads accelerometer data and selects readings during the participant's sleep windows. It combines the X, Y, and Z axes into acceleration magnitude:

```text
magnitude = sqrt(Axis1^2 + Axis2^2 + Axis3^2)
```

SciPy peak detection finds movement spikes, and the script plots magnitude over elapsed sleep time with detected peaks marked.

### Q3/Q4: Cohort Regression and Deviations

[`Q3_4RegressionMatrix.py`](Q3_4RegressionMatrix.py) combines the wearable and saliva results into a participant-level dataset.

The analysis:

1. Loads cortisol and melatonin from before-sleep and wake-up saliva samples.
2. Adds average heart rate, heart-rate spikes, and movement spikes from Q1 and Q2.
3. Builds demographic features from age and weight, with sex/gender represented by indicator variables.
4. Holds out the selected participant.
5. Fits one multi-output least-squares regression using the remaining participants.
6. Uses the model to predict the selected participant's baseline for every metric.
7. Calculates the measured value, predicted baseline, absolute difference, and percent difference.

The output is a combined table and a Matplotlib plot. This is a leave-one-participant-out cohort comparison, not an estimate from a clinical reference range.

### Q5: Weighted Sleep Score

[`Q5_Weighted.py`](Q5_Weighted.py) assigns importance weights to metric deviations. Negative weights indicate that higher values are associated with worse sleep. The weighted differences are summed to create a participant sleep score:

```text
weighted difference = metric percent difference x metric importance / 100
sleep score = sum of weighted differences
```

The script then compares the result with participant-level reference values:

- **PSQI:** Lower is better; values above 5 indicate poor sleep.
- **Sleep efficiency:** Higher is better; 85% or more is treated as good sleep.

For a positive weighted score, the implementation labels the participant as better than average. It compares this result with PSQI and efficiency verdicts and reports whether they agree or disagree.

![Q3/Q4 regression flowchart](images/Q3_4RegressionMatrix_Flowchart.png)

## Results

### Q1: Heart Rate

![Participant 4 heart-rate graph](images/Q1%20Graph%20User%204.png)

For **participant 4**, the generated result reports **11 heart-rate spikes** and an average heart rate of **71.92 BPM**.

### Q2: Accelerometer

![Participant 4 accelerometer magnitude graph](images/Q2%20Graph%20User%204.png)

For **participant 4**, the accelerometer magnitude graph detects **24 movement spikes**.

### Q3/Q4: Sleep Metrics

![Participant 4 Q3/Q4 sleep metric table](images/Q34%20Table%20User%204.png)

The participant 4 table compares measured values with cohort-predicted baselines. Its wearable measurements are 71.92 BPM average heart rate, 11 heart-rate spikes, and 24 movement spikes.

### Q5: Weighted Comparison

Q5 summarizes each participant 4 metric's difference, importance, and weighted contribution. The final weighted sleep score is **43.93**. It compares this result with participant 4's PSQI score of **4** and sleep efficiency of **85.5%**; both references indicate good sleep and agree with the weighted score.

![Participant 4 weighted sleep score](images/Q5%20Weighted%20Table%20User%204.png)

![Participant 4 weighted score comparison](images/Q5%20Comparison%20Table%20User%204.png)

The [demonstration video](SleepStudyDemo.mp4) shows the complete demo run.

## Conclusion

- The regression matrix is useful for estimating participant baselines and quantifying deviations within this dataset.
- Results depend heavily on the participant pool and data quality.
- PSQI is qualitative and participant-reported, with scores from 0 to 21; scores greater than 5 indicate poor sleep difficulty.
- Comparing the weighted score with PSQI and sleep efficiency is difficult because the cohort baseline comes from this 22-person dataset, while PSQI uses a separate, larger population baseline.
- A larger local dataset or a high-quality reference dataset of good sleep would allow more consistent comparisons.

## Setup and Usage

Python 3 and the packages in `requirements.txt` are required.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python DemoRun.py
```

You can also run each analysis independently:

```powershell
python Q1Heartrate.py
python Q2_Accelerometer.py
python Q3_4RegressionMatrix.py
python Q5_Weighted.py
```

The demo and standalone scripts default to participant 4. Edit the `usernum` value near the bottom of a script to analyze another participant.

## Repository Files

| File | Purpose |
| --- | --- |
| `DemoRun.py` | Runs Q1 through Q5 for one participant |
| `Q1Heartrate.py` | Heart-rate statistics and peak plot |
| `Q2_Accelerometer.py` | Accelerometer magnitude and movement peaks |
| `Q3_4RegressionMatrix.py` | Cohort regression baselines and metric deviations |
| `Q5_Weighted.py` | Weighted sleep score and PSQI/efficiency comparison |
| `Sleep Study Presentation.pdf` | Project presentation |
| `SleepStudyDemo.mp4` | Presentation demonstration video |

## References

Rossi, Alessio, et al. "Multilevel Monitoring of Activity and Sleep in Healthy People" (version 1.0.0). *PhysioNet* (2020). RRID:SCR_007345. https://doi.org/10.13026/cerq-fc86
