# The spark_logical Bug: A Simple Explanation

## What We're Computing

The **code distance** is the minimum number of faults that can cause an undetectable logical error.

Given an effective parity matrix H_eff with structure:
```
[ syndrome rows  ]   <- detectable information
[ flag rows      ]   <- detectable information
[ logical row    ]   <- whether a logical error occurred
```

We want to find the minimum weight combination of columns where:
- All syndrome + flag bits XOR to zero (undetectable)
- The logical bit XORs to 1 (logical error)

## Toy Example

Consider this simple 3x4 matrix (2 syndrome rows + 1 logical row):

```
        Col A   Col B   Col C   Col D
Syn 1:    1       1       0       0
Syn 2:    0       1       1       0
Logical:  0       1       0       1
```

### What combinations cause undetectable logical errors?

**Distance-1 check:** Is there any single column with syndrome=[0,0] and logical=1?
- Col A: syn=[1,0], logical=0 → No
- Col B: syn=[1,1], logical=1 → No (syndrome not zero)
- Col C: syn=[0,1], logical=0 → No
- Col D: syn=[0,0], logical=1 → **YES! Distance = 1**

But let's say Col D didn't exist. Then:

```
        Col A   Col B   Col C
Syn 1:    1       1       0
Syn 2:    0       1       1
Logical:  0       1       0
```

**Distance-2 check:** Are there two columns that XOR to syn=[0,0] and logical=1?
- A⊕B: syn=[0,1], logical=1 → No
- A⊕C: syn=[1,1], logical=0 → No
- B⊕C: syn=[1,0], logical=1 → No

No distance-2 errors. Distance ≥ 3.

## The Meet-in-the-Middle Algorithm

Before explaining the bug, let's understand how `spark_logical` works.

### The Naive Approach (Too Slow)

To find the minimum weight combination of columns that produces a logical error:
- Check all single columns (distance-1): O(n)
- Check all pairs (distance-2): O(n²)
- Check all triples (distance-3): O(n³)
- Check all 4-tuples (distance-4): O(n⁴)
- ...

For 80 columns and distance-5, checking all 5-tuples = C(80,5) ≈ 24 million combinations.

### Meet-in-the-Middle (Faster)

The key insight: instead of checking all k-tuples directly, split the work in half.

**Goal:** Find columns {c₁, c₂, ..., cₖ} where c₁ ⊕ c₂ ⊕ ... ⊕ cₖ = target (zero syndrome, logical=1)

**Strategy:**
1. Build a cache of all XOR combinations of up to k/2 columns from the "left half"
2. For each combination of up to k/2 columns from the "right half", check if its complement exists in the cache

**Example for distance-4:**

```
Columns: [A, B, C, D, E, F, G, H]

Step 1: Cache all 1-col and 2-col XORs
  Cache[A] = signature of A
  Cache[B] = signature of B
  Cache[A⊕B] = signature of A⊕B
  Cache[A⊕C] = signature of A⊕C
  ... etc

Step 2: For each 1-col and 2-col combo from remaining columns,
        look for complement in cache

  If signature(E) has complement in Cache → distance ≤ 2
  If signature(E⊕F) has complement in Cache → distance ≤ 4
  If signature(E⊕F⊕G) ... → distance ≤ 5 (if we expand to 3)
```

**Complexity improvement:**
- Naive distance-4: O(n⁴)
- Meet-in-middle: O(n² + n²) = O(n²)

### How the Cache Works

The cache maps: `signature → list of column combinations that produce it`

```
signature = (syndrome bits, logical bit)
```

When checking if a new combination `X` produces a logical error:
1. Compute `X`'s signature
2. Look for the "complement" signature in the cache
   - Complement = whatever XORs with X to give (zero syndrome, logical=1)
3. If found, we have a logical error!

### The Deduplication Step

Before building the cache, `spark_logical` deduplicates columns:

```cpp
std::unordered_set<bitset> unique_cols;
for (size_t i = 0; i < c; i++) {
    bitset col = extract_syndrome(m, i);  // syndrome ONLY, no logical bit

    if (unique_cols.find(col) == unique_cols.end()) {
        unique_cols.insert(col);
        bool logical = m.coeff(r - 1, i);  // Get logical separately
        cols.emplace_back(col);
        logicals.emplace_back(logical);    // Keep first logical seen
    }
}
```

**Critical detail:** The deduplication is by **syndrome only** (not including logical bit), but it keeps only the **first** logical value encountered for each unique syndrome.

## The Bug: Why Distance-2 Was Missed

### The Implicit Assumption

The algorithm was designed with an implicit assumption:

> "If two columns have the same syndrome, they must have the same logical value."

This assumption is **true for simple stabilizer codes** where:
- Each data qubit error has a unique syndrome
- The syndrome uniquely determines the error and its logical effect

But this assumption is **FALSE for fault-tolerant circuits** where:
- Circuit faults (not just data qubit errors) can trigger syndromes
- Different fault mechanisms can produce the same syndrome but different logical outcomes

### What Happens in Ken's Example

```
Column 1 (data qubit 1):     syndrome=10000000, logical=0
Column 76 (circuit fault):   syndrome=10000000, logical=1
```

When processing:
1. Column 1 is processed first: syndrome=10000000 added, logical=0 stored
2. Column 76 is processed: syndrome=10000000 **already exists**, so **SKIPPED**

The algorithm never sees that Column 76 has logical=1. It thinks all columns with syndrome=10000000 have logical=0.

### Why Meet-in-the-Middle Doesn't Help

The meet-in-the-middle looks for combinations where:
- Left side XOR = some signature S with logical L1
- Right side XOR = same signature S with logical L2
- L1 ⊕ L2 = 1 (they differ)

But if Column 76 was skipped, the algorithm never builds any combinations containing it. The distance-2 pair (Column 1, Column 76) is invisible because Column 76 doesn't exist in the search space.

## Concrete Walkthrough with Toy Example

Consider this 2x4 matrix (1 syndrome row + 1 logical row):

```
        Col 1   Col 2   Col 3   Col 4
Syn:      1       0       1       0
Logical:  0       0       1       1
```

**True distance-2 pairs:**
- Col 1 ⊕ Col 3: syn=0, logical=1 → Undetectable logical error!
- Col 2 ⊕ Col 4: syn=0, logical=1 → Undetectable logical error!

**What spark_logical does:**

Step 1: Process columns and deduplicate by syndrome:
```
Col 1: syn=1, logical=0 → NEW syndrome, add (syn=1, logical=0)
Col 2: syn=0, logical=0 → NEW syndrome, add (syn=0, logical=0)
Col 3: syn=1, logical=1 → syn=1 ALREADY EXISTS, SKIP!
Col 4: syn=0, logical=1 → syn=0 ALREADY EXISTS, SKIP!
```

After deduplication, the algorithm only sees:
```
cols = [(syn=1, logical=0), (syn=0, logical=0)]
```

Step 2: Meet-in-the-middle searches for pairs that XOR to zero syndrome with differing logicals:
- (syn=1, logical=0) ⊕ (syn=0, logical=0) = (syn=1, logical=0) → Not zero syndrome

**Result: No distance-2 found!**

The algorithm reports distance ≥ 3, but the true distance is 2.

## Ken's Real Example

### H_eff Column Structure

The 80 columns in H_eff represent different fault locations:
- **Columns 0-16**: 17 data qubit X errors
- **Columns 17-25**: 9 flag measurement errors
- **Columns 26-79**: 54 circuit faults (ancilla errors propagating through CNOTs)

### Why Same Syndrome, Different Logical?

```
Column 1 (data qubit 1):     syndrome=10000000, flags=000000000, logical=0
Column 76 (circuit fault):   syndrome=10000000, flags=000000000, logical=1
```

These are **completely different physical errors** that happen to produce the same observable signature:

**Column 1: X error on data qubit 1**
- Qubit 1 is in stabilizer 1's support → triggers syndrome bit 0
- Qubit 1 is NOT in the logical X operator → logical = 0

**Column 76: Ancilla fault in weight-8 circuit**
- Error on ancilla propagates through CNOTs to data qubits {3, 6, 10, 14}
- These 4 qubits together trigger only syndrome bit 0 (due to stabilizer structure)
- These 4 qubits together ARE in the logical X operator → logical = 1
- The flags don't trigger because Ken's flag placement leaves {3, 6, 10, 14} unflagged!

**This is the whole point of flag circuits:** Different faults can produce identical syndromes but different logical effects. Flags are supposed to distinguish them. But Ken's configuration has a "hole" where the flags fail to distinguish Column 1 from Column 76.

### The Bug's Effect

Column 1 is processed first, so (syndrome=10000000, logical=0) is stored.
Column 76 is skipped because syndrome=10000000 already exists.

The algorithm never learns that Column 76 has logical=1.
True distance = 2, but `spark_logical` reports distance = 3.

## The Fix: compute_code_distance

The new function explicitly checks for distance-2:

```cpp
// Step 2: Check for distance-2
// Group columns by their syndrome+flags signature
std::unordered_map<Signature, SigInfo> sig_info;

for (size_t c = 0; c < NUM_COLS; c++) {
    Signature sig = get_syndrome_and_flags(column[c]);
    bool logical = get_logical(column[c]);

    if (logical == 0) {
        sig_info[sig].has_logical_0 = true;
    } else {
        sig_info[sig].has_logical_1 = true;
    }

    // If same signature has both logical=0 and logical=1: DISTANCE 2!
    if (sig_info[sig].has_logical_0 && sig_info[sig].has_logical_1) {
        return 2;  // Found undetectable logical error with 2 faults
    }
}
```

This explicitly tracks whether each signature (syndrome+flags) has been seen with both logical=0 and logical=1. If so, XORing those two columns gives an undetectable logical error.

## Summary

| Algorithm | Distance-1 | Distance-2 | Higher |
|-----------|------------|------------|--------|
| spark_logical | ✓ Correct | ✗ BUG | ✓ Correct |
| compute_code_distance | ✓ Correct | ✓ Correct | ✓ Correct |

**The bug:** `spark_logical` only found distance-2 if the meet-in-the-middle search happened to combine those specific columns. It never explicitly checked: "Do two columns exist with identical syndrome but opposite logical?"

**The fix:** Explicitly check for distance-2 by grouping columns by syndrome and checking if any group has both logical=0 and logical=1.
