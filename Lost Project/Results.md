### Step 1: Compute **cost per Km**

$Cost per Km=PriceDistance\text{Cost per Km} = \frac{\text{Price}}{\text{Distance}}$

| From              | To                | Price (EGP) | Distance (Km) | Cost per Km (EGP/Km) | Km per 1 EGP |
| ----------------- | ----------------- | ----------- | ------------- | -------------------- | ------------ |
| Shoubra El Khiema | Obour             | 15          | 43            | 0.35                 | 2.87         |
| Salam             | 10th Ramadan      | 21          | 40            | 0.53                 | 1.90         |
| Salam             | Obour             | 10          | 10            | 1.00                 | 1.00         |
| Salam             | Shoubra El Khiema | 10          | 24            | 0.42                 | 2.40         |
| Shoubra El Khiema | Kalafawy          | 5           | 3             | 1.67                 | 0.60         |
| Shoubra El Khiema | El Tahrir         | 6           | 10            | 0.60                 | 1.67         |
| Home              | Bani Ebid         | 6           | 10            | 0.60                 | 1.67         |
| Home              | Dekerns           | 12          | 20            | 0.60                 | 1.67         |
| Dekerns           | El Mansoura       | 10          | 22            | 0.45                 | 2.20         |
| Met Fares         | El Mansoura       | 15          | 28            | 0.54                 | 1.87         |
| El Mansoura       | Shoubra El Khiema | 50          | 115           | 0.43                 | 2.30         |
| Dekerns           | Shoubra El Khiema | 65          | 137           | 0.47                 | 2.11         |

---

## Step 2: Average Cost per Km

The average cost per kilometer is the average of the 12 individual cost ratios (Price/Distance):

$$\text{Average} = \frac{\text{sum of all (Price/Distance)}}{12}$$

$$\begin{aligned}
\text{Average} &= \frac{0.35 + 0.53 + 1.00 + 0.42 + 1.67 + 0.60 + 0.60 + 0.60 + 0.45 + 0.54 + 0.43 + 0.47}{12} \\
&= \frac{8.66}{12} \\
&\approx 0.7217 \\
&\approx \mathbf{0.72 \text{ EGP/Km}}
\end{aligned}$$
---

### Step 3: Predictions

- **20 Km trip:**
    
    $20×0.64≈12.8 EGP,20 \times 0.64 \approx 12.8 \, \text{EGP}$
    
    → ~13 EGP
    
- **45 Km trip:**
    
    $45×0.64≈28.8 EGP , 45 \times 0.64 \approx 28.8 \, \text{EGP}$
    
    → ~29 EGP
    
- **100 Km trip (example):**
    
    $100×0.64≈64 EGP,100 \times 0.64 \approx 64 \, \text{EGP}$

---

✅ **Estimated price range:**

- Short trips (3–10 Km) → **5–10 EGP**
    
- Medium trips (20–45 Km) → **13–30 EGP**
    
- Long trips (100+ Km) → **50–65 EGP**
    

---

👉 Do you want me to also build a **formula** (like linear regression) so you can just plug in any distance and instantly get a predicted fare?