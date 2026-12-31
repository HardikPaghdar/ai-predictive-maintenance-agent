# Model card — synthetic pump risk

## Training and features
Seed 3101 generates 2,600 fictional hourly sensor windows (6–24 readings) and service intervals. The same feature extraction is used in training and inference: mean of the latest three readings relative to fixed demo baselines (55 °C, 1.5 mm/s, 8 A); linear temperature/vibration trends; hours since service. Features are clipped to finite ranges. A simulated logistic label process generates binary 7-day event labels; regularized gradient descent fits a logistic regression classifier. First 80% of generated rows are training, last 20% held out. The training mean and standard deviation are used to standardize both sets.

Feature contributions use standardized feature × fitted weight (signed contribution to log-odds, not causality). Sensor flags compare the last-three mean to the synthetic baseline at ±2 demo standard deviations, not industrial limits. Separate from the model, scores ≥0.70 are High, scores ≥0.40 are Moderate, otherwise Low. The demo assigns a review queue and illustrative date 1/7/30 days ahead by tier; these are arbitrary simulation rules, not recommended maintenance intervals. A local human approval records the review plan.

## Evaluation and limitations
The API returns synthetic holdout row count, accuracy and Brier score for reproducibility. The labels come from the same simulated process as the training data, so metrics cannot establish performance on real machines, calibration, safe operation, actual failure probability, or remaining useful life. Real systems require calibrated sensors, historical failures, site-specific validation, drift monitoring, and an independent qualified safety process. Do not apply this demo to production equipment.
