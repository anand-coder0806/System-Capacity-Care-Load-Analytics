# System Capacity & Care Load Analytics for Unaccompanied Children (UAC)
**A Quantitative Healthcare Pipeline Capacity Model and Policy Framework for the U.S. Department of Health and Human Services (HHS)**

---

## Abstract
This paper establishes a rigorous, centralized analytical framework to assess and monitor the capacity of the Unaccompanied Alien Children (UAC) Care Pipeline. Operating under a federal mandate, the UAC program transfers apprehended children from U.S. Customs and Border Protection (CBP) to the Department of Health and Human Services (HHS) for medical screening, quarantine, sheltering, and eventual reunification with vetted sponsors. By transitioning raw, daily operational log counts into structured healthcare system metrics, we model the care pipeline as a dynamic intake-reservoir-discharge system. Through quantitative time-series analysis (2023–2025), we audit data quality anomalies, formulate capacity strain indicators, analyze the hand-off correlation between agencies, and establish a predictive operational cockpit. Finally, we propose actionable, data-driven policy recommendations for healthcare staffing, shelter planning, and inter-agency coordination to mitigate reactive bottlenecking and improve humanitarian response sustainability.

---

## 1. Introduction and Healthcare System Context

The Unaccompanied Alien Children (UAC) Program represents a critical intersection of humanitarian aid, national security, and public health systems. Under the Homeland Security Act of 2002 and the William Wilberforce Trafficking Victims Protection Reauthorization Act (TVPRA) of 2008, children apprehended by U.S. Customs and Border Protection (CBP) without a legal guardian must be transferred to the Office of Refugee Resettlement (ORR) within the Department of Health and Human Services (HHS) within 72 hours under ordinary circumstances.

From a healthcare operations and systems engineering perspective, the UAC program is not merely an administrative tracking pipeline; it is a **dynamic care pipeline** characterized by:
1.  **Intake/Inflow Pulse**: Apprehension by CBP and short-term placement in custody, which acts as a highly volatile, surge-prone input.
2.  **Inter-Agency Transfer (Hand-off)**: The physical and administrative transfer of children from CBP border facilities to HHS shelter facilities.
3.  **Active Reservoir (Care Load)**: Placements in HHS-funded shelters, group homes, or specialized facilities where children receive intensive medical screenings, psychological support, immunizations, and welfare evaluations.
4.  **Discharge/Outflow**: The successful placement of children with vetted family sponsors or designated guardians, which acts as the primary release mechanism of the care system.

### The Analytical Deficit
Despite extensive daily data collection, HHS has historically suffered from an analytical deficit. Operation-level reports are typically reviewed reactively as isolated counts. This lack of a centralized, system-wide capacity framework prevents policymakers and facility directors from anticipating capacity stress, managing staffing ratios, or evaluating the sustainability of the care delivery system. Overcrowding at CBP stations and delayed placements in HHS care represent systemic failures that can be mitigated through continuous capacity awareness.

---

## 2. Ingestion & Structured Preprocessing Methodology

Our research leverages the historical daily operational logs from January 12, 2023, to December 21, 2025, comprising 720 raw data points. To transition this raw log into a professional-grade analytical dataset, we developed a structured ingestion and preprocessing pipeline.

### Chronological Structuring & Date Indexing
A primary methodological hurdle was the presence of severe reporting gaps. While the timeline spans 1,075 calendar days, only 720 days contain active logs—meaning **33% of the calendar days are missing**. To establish a mathematically valid time-series model, we reindexed the dataset against a complete, continuous daily calendar index.

### Gap-Filling Modeling Assumptions
To reconstruct the missing 355 days, we implemented and evaluated four gap-filling strategies inside our capacity engine, giving policymakers analytical control over mathematical assumptions:
1.  **Linear Interpolation (Primary Recommendation)**: Assumes changes in active loads and flow rates occur gradually between reporting boundaries. Counts are rounded to the nearest integer.
    $$y_t = y_0 + t \cdot \frac{y_n - y_0}{n}$$
2.  **Forward Fill (Last Observation Carried Forward - LOCF)**: Assumes the last reported status persists until the next log is recorded. This is highly accurate for active care loads during holiday weekends but underestimates daily flow variances.
3.  **Fill with Zeros**: Assumes no activity occurred on missing days. While mathematically simple, this introduces artificial spikes and severely distorts active custody and care levels.
4.  **Drop Gaps**: Analyzes only reported days, which distorts long-term rolling averages and time-series trend continuity.

---

## 3. Data Quality & Validation Audit

To ensure policy transparency, we conducted a rigorous data quality audit, scoring the dataset's integrity and identifying reporting anomalies.

### reporting Completeness
The dataset achieves a **66.98% reporting completeness score**. The missing logs are not randomly distributed; they exhibit a heavy concentration on weekends and federal holidays, indicating that data logging is primarily an administrative weekday function. Gaps average $2.20$ consecutive days, with a maximum prolonged reporting blackout of $9$ consecutive days during administrative transition periods.

### Mathematical Constraint Violations
We evaluated the dataset against two physical system constraints:
1.  **HHS Care Inflow Constraint**: $\text{Discharges} \le \text{HHS Care}$. (Outflow cannot exceed active load). **0 violations detected**; HHS care accounting is mathematically sound.
2.  **CBP Custody Flow Constraint**: $\text{Transfers out of CBP} \le \text{CBP Custody} + \text{Apprehended}$. (The number of children transferred out in a day cannot exceed the total pool of children present in custody plus new apprehensions). **3 violations detected**.

### The Administrative Template Anomaly
Our audit isolated three dates where the CBP Custody Flow Constraint was violated: **May 23, 2023**, **October 4, 2023**, and **January 1, 2025**. On all three dates, the recorded values are mathematically impossible:

| Date | Apprehended | CBP Custody | Transfers Out | HHS Care | HHS Discharged | Impossibility Margin |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **2023-05-23** | 25 | 66 | 94 | 7,788 | 246 | +3 Children |
| **2023-10-04** | 25 | 66 | 94 | 10,963 | 330 | +3 Children |
| **2025-01-01** | 25 | 66 | 94 | 6,405 | 144 | +3 Children |

Crucially, **the CBP logs on these three dates are completely identical** (25 Apprehended, 66 in Custody, 94 Transferred), despite occurring in different years and seasons. This is a classic signature of **administrative template recycling**. During holiday periods or administrative transitions, reporting officers apparently reused a default data template rather than logging actual counts, resulting in minor mathematical inconsistencies. We have flagged these anomalies in our analytical model to prevent policy distortions.

---

## 4. Mathematical Modeling & Capacity Metrics

To translate raw numbers into actionable capacity indicators, we formulated a healthcare capacity metrics framework:

### A. Total System Load ($L_t$)
Represents the total active humanitarian and medical responsibility of the federal government, combining short-term CBP border custody and active HHS shelter care:
$$L_t = C_t + H_t$$
Where $C_t$ is the active CBP custody load and $H_t$ is the active HHS care load on day $t$.

### B. Net Daily Intake Pressure ($P_t$)
Measures the daily volume balance entering and leaving the HHS care system. It is the primary indicator of system accumulation or relief:
$$P_t = T_t - D_t$$
Where $T_t$ is the number of children transferred out of CBP custody (HHS Inflow) and $D_t$ is the number of children discharged from HHS care to family sponsors (HHS Outflow).

### C. Care Load Growth Rate ($G_t$)
The day-over-day percentage change in the Total System Load, tracking the acceleration of capacity expansion:
$$G_t = \frac{L_t - L_{t-1}}{L_{t-1}} \times 100$$

### D. Discharge Offset Ratio ($R_t$)
Quantifies the rate at which HHS relieves system pressure relative to new inflows:
$$R_t = \frac{D_t}{T_t}$$
*   **$R_t > 1.0$**: System is in relief (discharging children faster than they enter).
*   **$R_t < 1.0$**: System is accumulating backlog (inflow exceeds outflow capacity).

### E. Backlog Accumulation Rate ($B_t$) and Backlog Indicator ($I_t$)
To identify sustained pressure rather than single-day fluctuations, we define the Backlog Accumulation Rate as a 14-day rolling sum of Net Daily Intake:
$$B_t = \sum_{i=0}^{13} P_{t-i}$$
The boolean **Backlog Indicator ($I_t$)** is flagged as `True` if Net Daily Intake remains strictly positive ($P_t > 0$) for 5 or more consecutive days:
$$I_t = \begin{cases} \text{True} & \text{if } \min(P_t, P_{t-1}, ..., P_{t-4}) > 0 \\ \text{False} & \text{otherwise} \end{cases}$$

### F. Care Load Volatility Index ($V_t$)
A 30-day rolling standard deviation of the Care Load Growth Rate, capturing system instability and surge volatility:
$$V_t = \sqrt{\frac{1}{29} \sum_{i=0}^{29} (G_{t-i} - \bar{G}_t)^2}$$

---

## 5. Exploratory Data Analysis & Statistical Findings

Applying our mathematical framework to the preprocessed dataset yielded critical insights into the care pipeline:

### System Scaling and Historical Volatility
The care pipeline operates on two vastly different scales. While the active CBP custody load fluctuates between 7 and 531 children (average ~253), the HHS shelter care load averages **7,314 children** (ranging from 1,972 to 11,516). This indicates that HHS acts as the primary reservoir of the system, bearing 96% of the system-wide active care load. 

### Pearson Correlation Analysis
We computed the Pearson correlation matrix across the primary variables:

| Variable | Apprehensions | CBP Custody | CBP Transfers | HHS Care | HHS Discharges |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Apprehensions** | 1.00 | 0.95 | 0.89 | 0.69 | 0.63 |
| **CBP Custody** | 0.95 | 1.00 | 0.87 | 0.64 | 0.60 |
| **CBP Transfers** | 0.89 | 0.87 | 1.00 | 0.69 | 0.66 |
| **HHS Care** | 0.69 | 0.64 | 0.69 | 1.00 | 0.92 |
| **HHS Discharges**| 0.63 | 0.60 | 0.66 | 0.92 | 1.00 |

#### Insights:
1.  **CBP Apprehensions and Custody (0.95)**: There is an almost perfect linear relationship. CBP border custody levels swell immediately with new apprehensions, indicating that CBP facilities lack a buffering mechanism and function reactively.
2.  **HHS Care and Discharges (0.92)**: A strong linear relationship. Discharges (sponsor placements) are highly dependent on the active care load volume. This is because a larger shelter population increases the statistical output of vetting pipelines concluding.
3.  **Cross-Agency Lag (0.69 / 0.63)**: The moderate correlation between CBP apprehensions and HHS care/discharges represents a structural time lag in the system. Border surges do not translate to sponsor placements immediately; they pile up in HHS care for weeks as medical screenings and sponsor vetting are conducted.

---

## 6. System Capacity Stress Analysis

By applying our capacity stress auditing algorithms, we mapped out distinct historical capacity stress waves and relief windows:

```mermaid
graph TD
    A[CBP Apprehensions Spike] -->|Immediate Load| B(CBP Custody Stress)
    B -->|Administrative Delay| C{Transfer Pipeline}
    C -->|High Inflow Rate| D[HHS Shelter Care Reservoirs]
    D -->|Vetting & Medical Lag| E{Placement Pipelines}
    E -->|Slow Release| F[Backlog Accumulation & System Strain]
    E -->|Accelerated Sponsor Vetting| G[Discharge Outflow & Capacity Relief]
```

### Analysis of Capacity Strain Waves
We defined "Capacity Strain Periods" where the Total System Load ($L_t$) exceeded the 90th percentile of the historical distribution (representing loads $> 10,800$ children). The data reveals two major prolonged capacity crises:
*   **The Late 2023 Wave (Sept – Dec 2023)**: Driven by a sustained border influx where CBP apprehensions routinely topped 250 daily children. HHS care loads peaked at 11,516 active children. The Discharge Offset Ratio remained below $0.80$ for weeks, triggering a massive backlog accumulation that strained facility staffing and medical reserves.
*   **The Spring 2024 Surge (March – June 2024)**: A seasonal migration surge where active system load hovered near 9,000 children. Although discharges were high, the volatility index spiked to $2.4\%$, reflecting extreme day-over-day operational instability.

### Analysis of Capacity Relief Windows
Conversely, "Capacity Relief Periods" (Total System Load in the bottom 10th percentile, $< 2,400$ children) were concentrated in the **mid-to-late 2025 timeline**. During this period:
*   Apprehensions dropped to single digits (averaging ~5 daily).
*   Active HHS Care fell to a low of 1,972 children.
*   The Discharge Offset Ratio surged to an average of **2.12x**, meaning HHS discharged children twice as fast as new entries, rapidly deflating system-wide pressure. This created a safe operational window where HHS could conduct facility maintenance, adjust staffing contracts, and consolidate shelter inventories.

---

## 7. Actionable Recommendations for HHS & CBP Policymakers

To transition from a reactive, crisis-driven stance to a proactive, data-guided operations model, we recommend the following strategic initiatives:

### 1. Dynamic Staffing & Healthcare Reserve Models
*   **The Staffing Volatility Formula**: HHS facilities should link staffing contracts to the **Care Load Volatility Index ($V_t$)** and **Total System Load ($L_t$)**. Rather than static annual contracts, shelters should utilize a baseline staffing level (handling up to the 50th percentile load) supplemented by on-call "surge staff" activated when $V_t > 1.5\%$ or $L_t$ crosses the 75th percentile.
*   **Cross-Training**: Medical and welfare staff should be cross-trained to rapidly shift between CBP intake screening and HHS shelter care as the pipeline flow moves.

### 2. Strategic Shelter Space Allocation
*   **Buffer Reservoirs**: Establish specialized "transit shelters" at key geographic hubs. These transit shelters should operate under a flexible footprint, acting as buffer reservoirs to absorb sudden border surges and prevent children from lingering in short-term CBP holding cells beyond the 72-hour legal limit.
*   **Bed Inventory Tiering**: Implement a three-tiered bed system: Active beds (always open), Reserve beds (activated within 48 hours), and Surge beds (emergency facilities activated when Backlog Accumulation exceeds $+300$ children over 14 days).

### 3. Accelerated Sponsor Vetting and Discharge Velocity
*   **Risk-Segmented Vetting**: Implement a tiered vetting system for sponsors:
    *   *Tier 1 (Parents/Legal Guardians)*: Accelerated pathway utilizing automated background check integrations, targeting a 10-day discharge velocity.
    *   *Tier 2 (Close Relatives)*: Standard vetting, target 20 days.
    *   *Tier 3 (Unrelated Sponsors)*: Comprehensive vetting, target 30+ days.
*   By accelerating Tier 1 discharges during capacity strain periods, HHS can immediately increase the Discharge Offset Ratio, deflating system pressure without compromising child safety.

### 4. Inter-Agency Data Integration and Anomaly Prevention
*   **Unified API Pipeline**: Transition from manual spreadsheet logging to a unified inter-agency API database. Real-time logging of apprehensions, transfers, and placements will eliminate the "administrative template recycling" identified in our audit (e.g., the repeated 25-66-94 signature) and ensure a single source of truth for policymakers.
*   **Predictive Dashboard Deployment**: Integrate our Streamlit capacity cockpits into both CBP field offices and HHS ORR command centers to synchronize situational awareness.

---

## 8. Conclusion

The Unaccompanied Children program is a vital federal pipeline where operational efficiency directly impacts child welfare and system sustainability. This paper has successfully demonstrated that raw count data can be synthesized into a highly sophisticated, predictive capacity dashboard. By formulating key performance indicators—such as the Discharge Offset Ratio and the Backlog Accumulation Rate—we expose the systemic lags and bottlenecks inherent in the cross-agency hand-off. The findings show that border influxes immediately overwhelm CBP custody, while HHS acts as the primary buffering reservoir. Operational sustainability requires shifting from static capacity planning to dynamic, data-driven staffing and risk-segmented sponsor vetting. Implementing these frameworks will empower HHS and CBP to deliver federally mandated care services with unprecedented foresight, efficiency, and compassion.
