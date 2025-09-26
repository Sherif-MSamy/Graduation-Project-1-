[Chat Gpt Price Chat](https://chatgpt.com/share/68d641e5-6358-8007-8fff-2beb3563d01c)

Here are some more recent research papers (2023-2025) related to estimating transportation / travel cost, plus data‐collecting methods. I didn’t find many that exactly study “predicted vs actual fare as reported by users”, but these are pretty close and relevant. I also note which ones are more applicable to your use case.

---

## 🔍 Recent Relevant Papers

| Paper                                                                                                                                   | What it does & how relevant                                                                                                                                                                                                                                                | What you can draw from it                                                                                                                                                                                      |
| --------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| *Estimating Path Travel Costs in Large-Scale Networks Using Machine-Learning Techniques* (Rostami, Kamjoo, Fakhrmoosavi, Zockaie, 2023) | Proposes a method to predict origin-destination (OD) travel distances, times, **and costs** using historical vehicle trajectory data + ML. The authors cluster trips (with toll vs without toll) and use Random Forest / Neural Nets for predictions. ([Sage Journals][1]) | Useful for how to model cost estimation using trajectory data. Also good for features to include (distance, tolls, path type). Might give idea of error metrics and how far off estimates tend to be.          |
| *Estimating Toll Road Travel Times Using Segment-Based Data Imputation* (2023)                                                          | Focuses on travel time rather than cost, using imputation to fill missing segments, then estimating toll road times. ([MDPI][2])                                                                                                                                           | While not fare estimation specifically, travel time is often part of cost estimation. Methods for data imputation and dealing with missing data are relevant (if your actual fare depends on time/delay etc.). |
| *Estimating traffic congestion cost uncertainty using a bootstrap scheme* (2024)                                                        | Estimates economic cost of congestion (delay) using stratified sampling + bootstrap on real-time traffic data; in a large city (Medellín). Focus is on congestion cost rather than individual ride fares. ([ScienceDirect][3])                                             | Good for uncertainty estimation: how much estimates can vary. Helps if you want to model margin of error for your fare estimates or present confidence intervals.                                              |
| *A Survey of Preliminary Cost Estimating Approaches across State Transportation Agencies* (2024)                                        | Survey-style: what methods, tools, data sources are used by state DOTs in the US for *preliminary cost estimation*. Emphasis on large-scale transportation projects rather than per-ride costs. ([ResearchGate][4])                                                        | Helps with knowing the “state of the art” in cost estimation practices: what data sources are considered reliable, what error rates are acceptable in practice, etc.                                           |
| *Evaluation of User Costs in Terms of Public Transportation Fare: A Literature Review* (2024)                                           | Reviews studies on public transport, fare structures, and what users end up paying. It doesn’t seem to collect user reported vs predicted fare, but it helps understand how fare systems are studied, what cost components are considered. ([jopi-journal.org][5])         |                                                                                                                                                                                                                |

---

## 🔧 How They Help Your Case & What’s Missing

From those papers, you can pick up:

* What features matter in cost / fare estimation (distance, time, tolls, traffic congestion, route type, etc.)
* Methods of modeling / prediction (machine learning, clustering, statistical models)
* How researchers estimate uncertainty and error margins
* How missing or incomplete data is handled (imputation, clustering, etc.)

What I didn't find sufficiently in these papers:

* Many do *not* use user-entered “actual fare paid” vs app estimate; they use provider data or historical/trajectory data.
* Few examine the **error from the user’s perspective** (i.e. whether the app’s estimate matched what they paid).
* Little about how post-trip user prompts or optional entry fields are validated or what response rates are typical.

---

If you want, I can try to find **one or two new papers post-2024** that specifically collect user reported actual fare vs estimate, including somewhere in the Global South (if that’s relevant to you). Would you prefer me to search for those and send them?

[1]: https://journals.sagepub.com/doi/10.1177/03611981231172961?utm_source=chatgpt.com "Estimating Path Travel Costs in Large-Scale Networks Using Machine-Learning Techniques - Alireza Rostami, Ehsan Kamjoo, Fatemeh Fakhrmoosavi, Ali Zockaie, 2024"
[2]: https://www.mdpi.com/2071-1050/15/17/13042?utm_source=chatgpt.com "Estimating Toll Road Travel Times Using Segment-Based Data Imputation"
[3]: https://www.sciencedirect.com/science/article/pii/S136192092400419X?utm_source=chatgpt.com "Estimating traffic congestion cost uncertainty using a bootstrap scheme - ScienceDirect"
[4]: https://www.researchgate.net/publication/381419693_A_Survey_of_Preliminary_Cost_Estimating_Approaches_across_State_Transportation_Agencies?utm_source=chatgpt.com "(PDF) A Survey of Preliminary Cost Estimating Approaches across State Transportation Agencies"
[5]: https://jopi-journal.org/index.php/jopi/article/view/26?utm_source=chatgpt.com "Evaluation of User Costs in Terms of Public Transportation Fare: A Literature Review | Journal of Operations Intelligence"
