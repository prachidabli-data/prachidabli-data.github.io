# Build log

Genuine problems found while building this pipeline, how each was caught and
what was done about it. Entries are added as they happen; none are invented.

## 1. The official source could not be reached

The build environment's network blocked the UCI Machine Learning Repository,
the dataset's official home. The same dataset is published on CRAN as the R
package `onlineretail2` (by Allan Quadros), which cites UCI as its source and
carries the donor's permission for non-commercial use. Rather than trust the
copy, step 1 checks it against UCI's published figures before anything else
runs: 1,067,371 rows, the same eight columns, first invoice
01/12/2009 07:45 and last invoice 09/12/2011 12:50. All six ingestion checks
passed.

## 2. The product master check was counting stock adjustments

The first profile found 1,214 stock codes with more than one description.
Looking at the extra descriptions showed many were warehouse notes on
zero-price adjustment lines ("damaged", "check", "found", "thrown away"),
not product names. Restricting the check to sales and returns lines, once
adjustments are routed out, gives 622 stock codes with a genuine description
conflict. The fix list uses that figure.

## 3. "Non-standard codes" turned out to be duplicate products

The rule for product codes that are not five digits plus up to two capital
letters flagged 3,383 sales and returns lines, far more than the handful of
`DCGS` web-shop codes expected. Breaking the flagged codes down by pattern
showed most had a lowercase letter suffix, and that almost every lowercase
code also existed in upper case: `15056bl` and `15056BL` are both
"EDWARDIAN PARASOL BLACK". Sales for one product were being split across two
codes. A separate check now lists these pairs (170 products, 3,236 lines on
the lowercase code) and the clean tables use the upper-case code.

## 4. Bug: a grouping column was not visible inside a grouped function

The first version of the case-duplicate check used pandas `groupby().apply()`
with `include_groups=False`, then read the grouping column inside the
function, which raised `KeyError: 'upper_code'`. Rewritten as a plain loop
over the groups, which is also easier to read.

## 5. 82 invoices carried more than one timestamp

An invoice integrity check expected every line of a sales invoice to share
one timestamp, and 82 of 39,516 invoices failed. Before deciding anything,
the gap was measured: 79 span exactly one minute, consistent with a long
order being keyed across a minute boundary, and three span 2, 4 and 9
minutes. That is a data entry pattern, not missing or corrupt data, so the
pipeline now separates two kinds of check. Reconciliation checks (every row
and every pound accounted for) must pass or the run stops. Integrity checks
are reported as PASS or WARN with the evidence. The 82 invoices stay visible
as a WARN rather than being hidden by loosening the rule.

## 6. The weekly chart hid two weeks with no sales

The first weekly net sales chart drew one continuous line. Counting weeks
showed the extract spans 106 weeks but the SQL report returns 104, because a
week with no sales produces no row. The missing weeks are w/c 28/12/2009 and
w/c 27/12/2010, both over Christmas. The chart now breaks the line at those
weeks and says so in its legend, rather than drawing a slope across a week
in which nothing was sold.
