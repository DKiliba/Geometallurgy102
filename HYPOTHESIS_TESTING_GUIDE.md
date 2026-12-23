# Hypothesis Testing - Statistical Criteria & Implementation Guide

## ✅ Key Criteria for Hypothesis Testing

### 1. **Data Requirements**

#### **One-Sample Tests (Numerical Only - No Grouping Needed)**
- ✅ **One-Sample t-test**: Requires only one numerical variable
- ✅ **One-Sample Wilcoxon**: Non-parametric alternative, requires only one numerical variable
- **Use Case**: Test if a sample mean/median differs from a known value

#### **Two-Sample Tests (Require Grouping Variable)**
- ✅ **Paired t-test**: Requires numerical variable + grouping variable with **exactly 2 groups**
- ✅ **Independent t-test**: Requires numerical variable + grouping variable with **exactly 2 groups**
- ✅ **Mann-Whitney U**: Non-parametric, requires numerical variable + grouping variable with **exactly 2 groups**
- ✅ **Welch's t-test**: For unequal variances, requires numerical variable + grouping variable with **exactly 2 groups**
- **Use Case**: Compare means/medians between two groups

#### **Correlation Tests (Two Numerical Variables)**
- ✅ **Pearson Correlation**: Requires two numerical variables
- ✅ **Spearman Correlation**: Non-parametric, requires two numerical variables
- **Use Case**: Test relationship between two numerical variables

### 2. **Statistical Assumptions Validation**

The tool automatically checks:

#### **Normality Assumptions**
- **Shapiro-Wilk Test**: For small samples (n < 30)
- **D'Agostino-Pearson Test**: Alternative normality test
- **Recommendation**: If violated, use non-parametric alternatives

#### **Equal Variances (for two-sample tests)**
- **Levene's Test**: Checks if variances are equal between groups
- **Recommendation**: If violated, use Welch's t-test instead of independent t-test

#### **Sample Size Requirements**
- **n ≥ 30**: Central Limit Theorem applies, normality less critical
- **n < 30**: Normality assumption becomes critical
- **Paired Tests**: Require equal sample sizes in both groups

### 3. **Test Selection Logic**

The tool follows this decision tree:

```
Do you have only numerical data?
├─ YES → One-Sample Tests or Correlation Tests
│   ├─ Testing against known value? → One-Sample t-test or Wilcoxon
│   └─ Testing relationship? → Pearson or Spearman Correlation
│
└─ NO (Have grouping variable)
    ├─ Exactly 2 groups?
    │   ├─ YES → Two-Sample Tests
    │   │   ├─ Paired data? → Paired t-test
    │   │   ├─ Equal variances? → Independent t-test
    │   │   ├─ Unequal variances? → Welch's t-test
    │   │   └─ Non-normal? → Mann-Whitney U
    │   └─ NO → Error: "This test requires exactly 2 groups"
    │
    └─ 3+ groups? → ANOVA or Kruskal-Wallis (future implementation)
```

### 4. **What the Tool Does**

✅ **Automatic Validation**:
- Checks if grouping variable has exactly 2 groups (for two-sample tests)
- Validates data types (numeric vs categorical)
- Checks sample sizes
- Tests assumptions (normality, equal variances)

✅ **Proper Error Messages**:
- Clear explanation when groups ≠ 2
- Guidance on which test to use
- Recommendations when assumptions are violated

✅ **Statistical Best Practices**:
- Uses appropriate parametric/non-parametric tests
- Reports p-values, test statistics, and interpretations
- Provides assumption checks and recommendations

### 5. **Answering Your Questions**

#### **Q: What if I have only numerical columns?**
**A:** ✅ You can still do analysis! Use:
- **One-Sample Tests**: Test if your data differs from a known value
- **Correlation Tests**: Test relationships between two numerical variables

#### **Q: What are the key criteria for hypothesis analysis?**
**A:** The tool follows these criteria:
1. ✅ **Data Type Validation**: Ensures correct variable types
2. ✅ **Group Requirements**: Validates exact number of groups needed
3. ✅ **Assumption Checking**: Tests normality, equal variances
4. ✅ **Sample Size Consideration**: Applies appropriate tests based on n
5. ✅ **Test Selection**: Chooses parametric vs non-parametric appropriately

#### **Q: Are those key factors followed by this tool now?**
**A:** ✅ **YES!** The implementation now:
- ✅ Validates data requirements before running tests
- ✅ Checks assumptions automatically
- ✅ Provides clear error messages when criteria aren't met
- ✅ Recommends appropriate alternatives
- ✅ Handles numerical-only data correctly
- ✅ Validates group requirements (exactly 2 groups for two-sample tests)

## 📊 Example Usage

### Scenario 1: Only Numerical Data
**Data**: One column "Grade" (numerical)
**Test**: One-Sample t-test
**Question**: Is the mean grade significantly different from 70?
✅ **Works!** No grouping variable needed.

### Scenario 2: Numerical + Categorical (2 Groups)
**Data**: "Grade" (numerical) + "Treatment" (A/B)
**Test**: Independent t-test
**Question**: Do Treatment A and B have different mean grades?
✅ **Works!** Exactly 2 groups detected.

### Scenario 3: Numerical + Categorical (Many Groups)
**Data**: "Grade" (numerical) + "Date" (1055 unique dates)
**Test**: Paired t-test
**Question**: Compare groups
❌ **Error**: "This test requires exactly 2 groups. Found 1055 groups."
✅ **Solution**: Use a different grouping variable with exactly 2 categories, or aggregate dates into 2 groups.

### Scenario 4: Two Numerical Variables
**Data**: "Grade" and "Recovery" (both numerical)
**Test**: Pearson Correlation
**Question**: Is there a relationship between Grade and Recovery?
✅ **Works!** No grouping variable needed.

## 🔧 Technical Implementation

- **Backend**: `/api/statistics/hypothesis-test` endpoint
- **Frontend**: JavaScript in statistics page
- **Libraries**: scipy.stats for statistical tests
- **Validation**: Automatic assumption checking
- **Error Handling**: Clear, actionable error messages

