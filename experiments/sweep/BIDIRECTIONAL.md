# Two-sided joint minimum experiment

This standalone experiment reuses the current [row transfer](ROW_FRONTIER.md)
and the original packed plan. It does not change either solver header.
A single modified block can make the entire remainder of a one-sided
traversal more expensive. A cut just after that block leaves its effect
in one batch and the final join.

## Exactness

Select any packed item and cut after its original diagonal. The prefix
uses the original forward rows. The suffix sweeps diagonals backwards.
Items touching more than three physical checks are delayed by one
diagonal inside the suffix, placing full octagons at the symmetric
position in the reverse sweep. The last batch is never delayed. Every
packed item appears once, with its supplied masks and prices. The order
inside each half is free because different items combine by XOR and
addition. All alternatives of one item remain mutually exclusive.

Each side starts with zero parity and zero syndrome. For the reverse
side the first and last uses of each check are recomputed. Any check
used by both halves remains active on both until the join. Every other
check must finish at zero in the half that uses it. The two active
lists, including their order, are checked for equality. A check must
either be closed on exactly one side and unused on the other, or live
on both sides.

Let $F(p,s)$ and $G(p,s)$ be the exact side minima on logical bit $p$
and crossing syndrome $s$. The full optimum is

$$
\min_{p,s}\big[F(p,s)+G(1-p,s)\big].
$$

Indeed the two partial syndromes must agree for their XOR to vanish.
At zero full syndrome the transformed parity equals raw parity, so the
logical bits must differ. Every feasible global choice splits into two
such partial choices. Conversely any finite pair with these conditions
combines into a feasible global choice of exactly the summed cost.
The implementation pairs the actual DD nodes bottom-up, trying both
matched bits at each check and opposite bits only at the parity layer.

A different pivot changes work and never the objective. The default
`middle_block` finds the middle geometric octagon by its incident checks
alone. It needs no price information or expected answer. The budgeted
entry point accepts an explicit zero-based packed-item index.

```cpp
bool used = false;
auto pivot = bidirectional::middle_block(plan, geometry);
auto result = bidirectional::bounded(plan, geometry, pivot, 1024, &used);
```

Both sides share one machine and its exact caches. The reverse order
uses $O(d^2)$ item indices and first/last-use labels, plus one batch of
packed steps. The join costs $O(\sum_i w_{F,i}w_{G,i})$ time and two
successive layers of pair costs, with $w$ the actual layer widths. The
same row budgets apply on both sides. A failed invariant, unsupported
plan, or exhausted budget in `bounded` triggers the original
`dd::bounded` on the untouched plan and leaves `used` false. No width
bound for modified prices or reverse rows is assumed.

## Reproduction

```sh
c++ -std=c++20 -O3 -march=native experiments/sweep/audit_bidirectional.cpp -o /tmp/bi
/tmp/bi 101 all ctrl audit
/tmp/bi 151 minimal ctrl audit
/tmp/bi 11 sub normal audit 0
/tmp/bi 9 all ctrl random 100
/tmp/bi 101 all ctrl legacy
/tmp/bi 101 all ctrl rows
/tmp/bi 101 all ctrl solve
```

`solve` requires the two-sided path to succeed. `audit` checks each
packed item and price by global face ID, verifies the partition of all
checks, and independently replays each batch as individual items in
the existing single-step transfer. It compares all reachable normalized
branches at every batch boundary and checks the joined minimum against
the original full traversal. At $d\le11$ it also verifies the answer
against a literal dense vector DP on the original unbatched steps.
The optional final argument is a pivot index, except for `random`, where
it is a trial count. The latter changes prices, shuffles and drops
alternatives, selects random cuts and compares with dense DP.

A local single-thread check of the negative control gave these median
milliseconds over three fresh processes per method. Each time includes
geometry, plan construction, pivot selection and the solve. These are
host-specific measurements. The control block's location varies with
distance, so the work can be nonmonotonic.

| Distance | Choices | Original items | One-sided rows | Two-sided rows |
|---:|:---|---:|---:|---:|
| 35 | Minimal | 7.208 | 11.906 | 2.415 |
| 101 | Minimal | 43.675 | 19.142 | 4.033 |
| 101 | All | 150.163 | 83.745 | 9.157 |
| 151 | Minimal | 167.979 | 23.996 | 6.944 |
| 201 | Minimal | 84.250 | 24.660 | 9.897 |

The seeded tests used 100 trials each at $d=5,7,9$ and ten at $d=11$
for each of the three modes and both original/control inputs. All 1860
matched dense DP. Of those, 52 triggered the resource fallback. The
$d=101$ full-table negative control audited 6426 items and 160776 supplied
nonidentity choices over 201 batches, with minimum 100.
