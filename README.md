# Sleep Quality Quantification Program

**Team:** The Sleep Supporters (Group 1)  
**Authors:** Declan Pitsinger, Joseph Herberger, James Coulthard

This project uses wearable, sleep, saliva, questionnaire, and demographic data to quantify an individual's sleep quality. It analyzes heart rate, movement, cortisol, melatonin, participant demographics, Pittsburgh Sleep Quality Index (PSQI) values, and sleep efficiency.

## Table of Contents

- [Motivation](#motivation)
- [Dataset](#dataset)
- [Project Questions](#project-questions)
- [Introduction/Context](#introductioncontext)
- [Implementation](#implementation)
- [Results](#results)
- [Conclusions](#conclusions)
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
- Sleep duration, sleep efficiency, Pittsburg Sleep Quality Index (PSQI), stress, activity, and demographic characteristics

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

| Question | Expected answer | Potential benefit |
| --- | --- | --- |
| **Q1:** What is the participant's average heart rate and number of heart-rate spikes during sleep? | A numeric average in BPM and an integer spike count, displayed in a table and time-series plot. | Helps identify unusually elevated or disturbed overnight heart-rate patterns. |
| **Q2:** How much movement occurs during sleep, and how many accelerometer spikes are detected? | A calculated triaxial acceleration magnitude time series and an integer movement-spike count. | Provides a non-invasive indicator of restlessness and sleep disruption. |
| **Q3/Q4:** How do sleep characteristics compare with participant demographics, and how much does an individual deviate from a cohort baseline? | Measured values, predicted baseline values, absolute differences, and percent differences for cortisol, melatonin, heart rate, and movement. | Allows demographic-adjusted comparison of an individual's sleep measurements with the project cohort. |
| **Q5:** How does the weighted sleep score compare with the participant's PSQI and sleep efficiency? | A numeric weighted score and comparison with PSQI and sleep-efficiency classifications. | Produces a combined summary that can help compare objective measurements with a participant's reported sleep quality. |

## Introduction/Context

Heart rate, movement, saliva hormones, sleep efficiency, and questionnaires are all valuable pieces of information that can paint a picture about sleep quality. Heart-rate and accelerometer measurements describe activity over time, while saliva measurements capture cortisol and melatonin before-sleep and after-sleep. PSQI provides numerical results from a medically approved questionnaire, and sleep efficiency provides percent of time spent in bed.

This project uses heart rate, movement, and saliva hormones to generate numerical values that can be interpreted and compared to sleep efficiency and PSQI. 

## Implementation

### Q1: Heart Rate

[`Q1Heartrate.py`](Q1Heartrate.py) loads `Actigraph.csv` and `sleep.csv`, identifies the readings within each recorded sleep window, smooths heart rate with a moving average, and uses SciPy peak detection to find reading 'spikes' above the configured threshold.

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

![Q3/Q4 regression flowchart](images/Q3_4RegressionMatrix_Flowchart.png)

### Q5: Weighted Sleep Score

[`Q5_Weighted.py`](Q5_Weighted.py) assigns importance weights to metric deviations. Negative weights indicate that higher values are associated with worse sleep. 

Weight Conversions:

| Metric | Importance % | Weight Reasoning |
| --- | --- | --- |
| Average Heart Rate (Overnight) | -20% | A lower overnight heart rate signals good recovery and relaxation (negative weight). It is a good indicator of sleep quality (high percentage). |
| Heart Rate Spikes (Overnight) | -15% | Fewer spikes mean fewer arousals or disturbances, fewer is better (negative weight). Spikes are less comprehensive than average heart rate (mid percentage). |
| Movement Spikes (Overnight) | -15% | Less movement points to continuous, restful sleep, fewer is better (negative weight). Spikes are less comprehensive than average heart rate (mid percentage). |
| Cortisol (Before sleep) | -5% | Cortisol should be low in the evening. A decrease is good (negative weight), but less important than a melatonin increase (low percentage). |
| Melatonin (Before sleep) | 20% | Rising melatonin in the evening drives sleep onset and the sleep-wake cycle, higher is better (positive percentage). It is one of the most important metrics (high percentage). |
| Cortisol (After sleep) | 20% | A strong cortisol rise on waking reflects a healthy wake-up response and good circadian rhythm, higher is better (positive weight). It is one of the most important metrics (high percentage). |
| Melatonin (After sleep) | -5% | Melatonin should fall by morning. A decrease is good (negative weight), but less important than a cortisol increase (low percentage). |
```text
weighted difference = metric percent difference x metric importance / 100
sleep score = sum of weighted differences
```

The script then compares the result with participant-level reference values:

- **PSQI:** Lower is better; values above 5 indicate poor sleep.
- **Sleep efficiency:** Higher is better; 85% or more is treated as good sleep.

For a positive weighted score, the implementation labels the participant as better than average. It compares this result with PSQI and efficiency verdicts and reports whether they agree or disagree.



## Results

The following example uses results from participant 4.

### Q1: Heart Rate

![Participant 4 heart-rate graph](images/Q1%20Graph%20User%204.png)

- Average heart rate: **71.92 BPM**
- Detected heart-rate spikes: **11**

### Q2: Accelerometer

![Participant 4 accelerometer magnitude graph](images/Q2%20Graph%20User%204.png)

- Detected movement spikes: **24**

### Q3/Q4: Sleep Metrics

![Participant 4 Q3/Q4 sleep metric table](images/Q34%20Table%20User%204.png)

| Metric | Sample | Measured | Predicted baseline | Difference |
| --- | --- | ---: | ---: | ---: |
| Average heart rate | Overnight | 71.92 BPM | 75.59 BPM | -3.67 BPM |
| Heart-rate spikes | Overnight | 11 | 47.91 | -36.91 spikes |
| Movement spikes | Overnight | 24 | 47.10 | -23.10 spikes |
| Cortisol | Before sleep | 0.02377 | 0.02713 | -0.003356 |
| Melatonin | Before sleep | 2.15e-08 | 8.045e-09 | 1.345e-08 |
| Cortisol | After sleep | 0.04172 | 0.07990 | -0.03818 |
| Melatonin | After sleep | 8.056e-09 | 7.378e-09 | 6.779e-10 |

The cohort regression predicted a higher average heart rate, more heart-rate spikes, and more movement spikes than participant 4's measured values. Cortisol and melatonin results also varied between measured and predicted values at each collection time.

### Q5: Weighted Sleep Score

![Participant 4 weighted sleep score](images/Q5%20Weighted%20Table%20User%204.png)

![Participant 4 weighted score comparison](images/Q5%20Comparison%20Table%20User%204.png)

- Weighted sleep score: **43.93**, classified as better than average
- PSQI: **4**, classified as good
- Sleep efficiency: **85.5%**, classified as good

The weighted score agreed with both participant 4's PSQI result and sleep-efficiency result.

## Conclusions

For participant 4, the heart-rate, movement, saliva, weighted-score, PSQI, and sleep-efficiency analyses provide mostly consistent evidence of good sleep. Participant 4 averaged 71.92 BPM, had 11 heart-rate spikes and 24 movement spikes, and received a PSQI score of 4 and weighted sleep score of 43.93, our results agreed with the PSQI and Sleep Efficency.

The Regression Matrix is a good tool for quantifying quality of sleep within dataset, but depends heavily on the unit pool and the quality of unit data.
The PSQI is qualitative, with users rating themselves with this index coming out of a range of 0 o 21, with ratings greater than 5 indicating difficulties during sleep. Comparing these two methods is difficult because our method is based on the unit pool while PSQI is based on baseline values calculated in a much larger dataset. With a larger data set of our own (or a reference data set of high quality sleep), results between the two methods  would match more consistently.

## Individual Reflections

### James C

Thoughts on Process:
The process was very straightfoward by my perspective, and I very much so enjoyed this project as a creative leaning application of the skills learned in lecture. I was surprised how easy it was to keep things moving once getting the repo set up, as for most of the deliverables I could just send a ping in the groupchat and everyone could work throught their part in their own time with minimal communication. I think we accomplished what we set out to do with this project, being making a quantitative sleep analizer, with more time though I'd like to go through and do a lot of the regression analysis most groups did to see how accurate our regression matrix outputs are.

Thoughts on experience with course / growth:
I will be honest and say my coding skills haven't grown very much since the start of the course: at the end of the day I'm just as confident now as I was then that given an evening and a web browswer I could figure out how to do most of the stuff in here. Tinkering and looking up examples is just how I've found best to learn code. What I can say I've improved with though is github. Most other experiences I've had with it were very steamlined and permissions light, but being expected to manage my own for a project was a great way to learn it. I definetly think this course should be taught early on (300 level seems like a bit much, especially with how much coding we're expected to do elsewhere in the ENGR department). I understand that I'm not the target audience and that this stuff is scary to people, but I think it would do a lot of early students good to be exposed to it sooner rather than later.



### Declan P

### Joseph H
Thoughts on Process: 
This project certainly had a interesting process, as opposed to the regular coursework in this class I felt there was a lot more data interpretation necessary. As we realized our assumptions about the data were inaccurate or discovered new elements we were not aware of we fit our process to match the data. This meant rephrasing our questions and approaching implementation differently. We narrowed the scope of our questions as we encountered elements of the data that made answering them easier, and elements that shaped how we interpret the results. If we were to do this again I would want to use more data, and involve a medical professional that could give us input about our methods and how to interpret our results. I would like to build this to provide the information that 

Thoughts on experience with course / growth:
I think that this course was great for improving my understanding of how certain datasets can be analyzed. I came in with experience from other more complex languages and data analysis, but I learned about how to use Python specifically. I would say my study habits for this class have normalized over the semester, I got a better understanding of how my time should be managed while completing assignments. I feel that this class is best suited as a earlier in degree course, and the material could be covered with little to no prerequisites. 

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

### Dataset and Scientific References

- Rossi, Alessio, et al. "Multilevel Monitoring of Activity and Sleep in Healthy People" (version 1.0.0). *PhysioNet* (2020). RRID:SCR_007345. https://doi.org/10.13026/cerq-fc86
- Buysse, D. J., Reynolds, C. F., Monk, T. H., Berman, S. R., and Kupfer, D. J. "The Pittsburgh Sleep Quality Index: A New Instrument for Psychiatric Practice and Research." *Psychiatry Research* 28(2), 193-213 (1989). https://doi.org/10.1016/0165-1781(89)90047-4

### Software and Library References

- [Pandas](https://pandas.pydata.org/) - tabular data loading and transformation
- [NumPy](https://numpy.org/) - numerical arrays and least-squares regression
- [SciPy](https://scipy.org/) - signal peak detection
- [Matplotlib](https://matplotlib.org/) - graphs and result tables

### Project Source Files

- [Sleep Study Presentation.pdf](Sleep%20Study%20Presentation.pdf) - project presentation
- [SleepStudyDemo.mp4](SleepStudyDemo.mp4) - demonstration video
- [Q1Heartrate.py](Q1Heartrate.py) - heart-rate analysis
- [Q2_Accelerometer.py](Q2_Accelerometer.py) - accelerometer analysis
- [Q3_4RegressionMatrix.py](Q3_4RegressionMatrix.py) - regression and deviation analysis
- [Q5_Weighted.py](Q5_Weighted.py) - weighted sleep score
- [DemoRun.py](DemoRun.py) - complete analysis runner
- [MMASH.zip](MMASH.zip) - source dataset archive
