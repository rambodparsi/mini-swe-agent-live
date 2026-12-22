# Part 3: which patches are identical

For each of the **274 tasks whose gold patch passes on our server**, three pairs of patches are compared: gold ×
mini-SWE-agent, gold × ami-agent and mini-SWE-agent × ami-agent. Each pair falls into exactly one class, from
"byte-identical" to "different". The comparison is static: only the text of the patches is used, nothing is applied
or run.

This tells us which pairs need no differential test generation (identical code cannot behave differently) and which are near
misses worth a closer look. ami-agent's patches are the normalized ones evaluated on our server.

```bash
python main_experiment/task_agent_sampling/3_patches/analyse_patches.py      # from the repository root
```

Needs part 2 (`2_agents/tables/tasks_agents.csv`), pandas and matplotlib. Writes `tables/`, `figures/` and
[`examples.md`](examples.md).

## Method

### What is compared

1. **Code files only.**
   - Test files (Stage 1 rule) and documentation files are left out of the comparison and listed separately. In
     particular, the gold patch of fonttools-3726 adds test data.
   - A pair that is identical in code but differs in tests or docs is counted as identical and flagged.
2. **The changed lines, in blocks.** Within each hunk, consecutive removed and added lines form a block. Context
   lines, hunk headers, line numbers and `index` lines are ignored.
3. **The place of each block** is its nearest unchanged neighbour line before and after it, compared as text. Line
   numbers are not used, for two reasons:
   - Diff tools place the same change differently: Git's Myers and Histogram algorithms put changed lines in
     different places in 1.4–7.6% of files ([Nugroho et al. 2020](https://doi.org/10.1007/s10664-019-09772-z)).
   - Some gold patches were made against a slightly different version of the file. In reflex-4510, gold's line
     numbers are 13 lines off the agent's for the same edit.

### Classes

| Class | Two patches fall here when… | Counts as identical | Literature |
|---|---|---|---|
| **exact** | the diff text is byte-identical | yes | exact match, used as a binary reward in [Wei et al. 2025](https://arxiv.org/abs/2502.18449) |
| **Type-1** | the same change in the same place, ignoring whitespace, layout (including line breaks) and comments | yes | Type-1 clone ([Roy et al. 2009](https://doi.org/10.1016/j.scico.2009.02.007)); the program-repair rule "identical … excluding variations in whitespace, layout, and comments" ([Liu et al. 2020](https://doi.org/10.1145/3377811.3380338)); PatchDiff skips pairs that are syntactically identical without comments ([Wang et al. 2026](https://doi.org/10.1145/3744916.3764576)) |
| **same change, other place** | the same Type-1 change, but next to other lines | no | identical changes in contexts that are not similar, "Type E" change clones ([Madeiral & Durieux 2021](https://doi.org/10.1109/msr52588.2021.00064)) |
| **Type-2** | the same place; the changes differ only in identifiers and literals | no (near-identical) | Type-2 clone ([Roy et al. 2009](https://doi.org/10.1016/j.scico.2009.02.007); [Bellon et al. 2007](https://doi.org/10.1109/tse.2007.70725) (not read in full)) |
| **different** | none of the above | no | – |
| **empty patch** | one patch is empty (ami-agent, 9 tasks) | no | – |
| **no code change** | neither patch changes a code file | – | – |

The classes are tested in this order, and a pair gets the first that fits.

### How the normalization works

- **Comments:** `#` comments are removed with Python's own tokenizer. Where a fragment of a diff cannot be tokenized
  (for example, it opens a bracket that the next hunk closes), a simple scanner removes them, skipping `#` inside
  string literals.
  - Comments are removed in Python, YAML, TOML, INI, CFG and shell files, but not in JSON or other files.
  - **Docstrings stay:** in Python they are string literals, not comments.
- **Whitespace and layout:** all whitespace outside string literals is removed (inside a string it is data, as in
  `'not '` in sympy-27462), and lines that become empty are dropped. The removed lines of a block are joined into one
  string, and so are its added lines, so a statement wrapped over several lines equals the same statement on one
  line.
- **Python indentation is kept:** in Python, indentation is syntax, so each line keeps its indentation width. The
  exception is continuation lines (inside open brackets or after a `\`), whose indentation is free. Without this, encode/starlette-2812
  came out identical for mini and ami, although mini raises the exception inside the inner function and ami outside
  it; mini passes and ami fails.
- **Changes that vanish:** a removed line that comes back unchanged after normalization (only its comment changed)
  is no change. So gold's added comment on `"OVERWRITE",` in reata/sqllineage-694 does not make it differ from ami.
- **Type-2:** string and number literals become `LIT`, and every other name becomes `ID`, except Python keywords. As
  in the clone definition, renaming need not be consistent ([Roy et al. 2009](https://doi.org/10.1016/j.scico.2009.02.007)).
- **Similarity of different pairs:** the `difflib.SequenceMatcher` ratio of the changed code, the measure SWE-RL uses
  as its continuous reward ([Wei et al. 2025](https://arxiv.org/abs/2502.18449)). It is computed on tokens (names,
  numbers and symbols, with file and +/- markers), so two lines that differ in one name still count as mostly alike.
  0 means nothing in common, 1 the same tokens in the same order.

**Not judged here:** whether two different patches behave the same (a Type-4 or semantic clone,
[Roy et al. 2009](https://doi.org/10.1016/j.scico.2009.02.007)). That needs running code. PatchDiff's differential
test generation ([Wang et al. 2026](https://doi.org/10.1145/3744916.3764576)) and our CPE labels do that for the pairs this step
leaves.

### Groups per task

From the pairs, each task gets groups of identical patches (exact or Type-1). For example, `{gold, ami} {mini}`
means ami-agent's patch is identical to gold and mini-SWE-agent's is not; "all different" means no two of the three
patches are identical.

## Outputs

| File | Content |
|---|---|
| [`tables/pairs.csv`](tables/pairs.csv) | one row per task and pair: class, similarity, whether test or doc files differ |
| [`tables/tasks_groups.csv`](tables/tasks_groups.csv) | one row per task: the class of each pair and the groups |
| [`T1_classes_by_pair.csv`](tables/T1_classes_by_pair.csv) | classes per pair type, the identical total, and identical pairs whose test or doc files differ |
| [`T2_classes_by_category.csv`](tables/T2_classes_by_category.csv) | classes per pair type and outcome category |
| [`T3_groups.csv`](tables/T3_groups.csv) | groups per outcome category |
| [`T4_similarity_of_different_pairs.csv`](tables/T4_similarity_of_different_pairs.csv) | similarity bands of the "different" pairs, with medians |
| [`T5_non_exact_identity_cases.csv`](tables/T5_non_exact_identity_cases.csv) | every Type-1, other-place, Type-2 and empty pair, for checking |
| [`examples.md`](examples.md) | each class explained by the literature, with one or two real pairs (full hunks with context) and what the comparison sees after normalization |

## How to read the figures

- **F1:** one bar per pair type, 274 tasks each, split into the classes; the numbers are task counts.
  - Dark blue (exact) and blue (Type-1) are the identical pairs.
  - Light blue and orange are near misses.
  - Grey is different, red is an empty patch.
- **F2:** the same bars for each outcome category (both pass, mini only, ami only, both fail), with one panel per pair
  type. The number in brackets is the number of tasks in the category.

## Results

### F1: how each pair of patches compares

![F1](figures/F1_classes_by_pair.png)

*How to read:* one bar per pair type, 274 tasks each. Dark blue (exact) and blue (Type-1) are identical patches;
light blue and orange are near misses; grey is different; red is an empty ami-agent patch. Numbers are tasks.

| | gold × mini | gold × ami | mini × ami |
|---|---|---|---|
| identical (exact + Type-1) | 11 (4.0%) | 39 (14.2%) | 22 (8.0%) |
| same change, other place | 3 | 2 | 2 |
| Type-2 | 3 | 3 | 5 |
| different | 257 | 221 | 236 |
| empty patch | 0 | 9 | 9 |

- **Identical patches are rare.** Of 274 tasks, ami-agent wrote gold's patch in 39 and mini-SWE-agent in 11.
  None of them is byte-identical to gold; all differ in whitespace, layout or comments.
- **Only mini × ami has exact copies (12).** Two agents that both find the obvious small fix often write it the same
  way. Gold's diffs come from the developers' commits and differ in context lines and formatting.
- **Some identical pairs differ in tests or docs.** Of the identical pairs, 3 gold × mini and 10 gold × ami change
  test or doc files differently. These pairs are still counted as identical, because the code change is the same.
  In all 13, gold adds documentation, mostly a changelog entry, and the agent adds none.
- **Near misses are few:** 18 pairs in all (7 same change in another place, 11 Type-2).

### F2: the same classes by outcome category

![F2](figures/F2_classes_by_category.png)

*How to read:* one panel per pair type, one bar per outcome category from part 2; the number in brackets is the
number of tasks in the category.

- **Identical patches sit almost only where both patches pass.** Every pair identical to gold passes, as it must.
  ami's 39 copies of gold are 25 "both pass" and 14 "ami only", so about a quarter of ami's 53 "ami only" wins are
  gold's own fix.
- **All 72 identical pairs have the same test outcome.** This is a check of the method from outside it, since the
  tests were not used to build the classes. The near misses are not that safe: 5 of 18 have different outcomes.
  - **reflex-4266:** mini makes gold's change next to other lines, and fails.
  - **privacyidea-4233:** ami writes the key `"otpauth"` where gold and mini write `"link"`, and fails.
  - **conan-17366:** ami's warning tag differs from gold's (`"options_conflict"` vs `"risk"`), and it fails.
- **Three "both fail" tasks have mini and ami identical:** 1 exact, 2 Type-1. Both agents wrote the same wrong fix.

### Groups of identical patches per task

| groups | both pass | mini only | ami only | both fail | all |
|---|---|---|---|---|---|
| all different | 51 | 28 | 39 | 96 | 214 |
| {gold, ami} {mini} | 19 | 0 | 14 | 0 | 33 |
| {mini, ami} {gold} | 13 | 0 | 0 | 3 | 16 |
| {gold, mini, ami} | 6 | 0 | 0 | 0 | 6 |
| {gold, mini} {ami} | 3 | 2 | 0 | 0 | 5 |

- In **214 of 274 tasks (78%), no two of the three patches are identical.**
- In "both pass", 41 of 92 tasks have at least two identical patches, against 3 of 99 in "both fail".

### How close the different pairs are

| similarity | gold × mini | gold × ami | mini × ami |
|---|---|---|---|
| 0–0.25 | 102 | 74 | 89 |
| 0.25–0.5 | 76 | 65 | 69 |
| 0.5–0.75 | 55 | 43 | 54 |
| 0.75–0.9 | 16 | 24 | 17 |
| 0.9–1 | 8 | 15 | 7 |
| median | 0.35 | 0.37 | 0.34 |

*How to read:* the token similarity of the changed code (0 = nothing in common, 1 = the same tokens in the same
order) for the pairs classed "different". Most different pairs are clearly different (median about 0.35). 28 of
the 30 pairs above 0.9 still have the same test outcome.

### What this means for the next step

- **The 72 identical pairs need no differential test generation:** the same code cannot behave differently. They can be
  labelled equivalent statically (CPE level of identical code).
- **The 18 near misses and the 30 different pairs with similarity above 0.9 are the cases to test first.** A few tokens
  decide the outcome in 5 of the 18.
- **Sampling (part 4) should flag the groups**, so that a stratum is not filled with copies of the gold patch; this
  matters most for "ami only", where 14 of 53 tasks are gold's fix.

## Limitations

- **The place of a block is judged by one neighbour line on each side.** A very common neighbour, such as `return`
  or `else:`, can make two different places look the same. A neighbour that a patch does not show (at the edge of a
  hunk) counts as no conflict.
- **Type-1 here is a text-level check, not an AST comparison.** Two patches that differ only in redundant
  parentheses, for example, come out as different. This keeps the count of identical pairs conservative.
- **Type-2 replaces all names**, including attribute and function names. It can call two patches near-identical
  that call different functions. That is why Type-2 does not count as identical.
- **Identical code is judged on code files only.** Differences in tests and documentation are listed, not judged.

## References

- Bellon, S., Koschke, R., Antoniol, G., Krinke, J., & Merlo, E. (2007). Comparison and evaluation of clone detection
  tools. *IEEE Transactions on Software Engineering*, 33(9), 577–591. https://doi.org/10.1109/tse.2007.70725 (not
  read in full)
- Liu, K., Wang, S., Koyuncu, A., Kim, K., Bissyandé, T. F., Kim, D., Wu, P., Klein, J., Mao, X., & Le Traon, Y.
  (2020). On the efficiency of test suite based program repair: A systematic assessment of 16 automated repair systems
  for Java programs. *ICSE 2020*. https://doi.org/10.1145/3377811.3380338
- Madeiral, F., & Durieux, T. (2021). A large-scale study on human-cloned changes for automated program repair.
  *MSR 2021*. https://doi.org/10.1109/msr52588.2021.00064
- Martinez, M., Durieux, T., Sommerard, R., Xuan, J., & Monperrus, M. (2017). Automatic repair of real bugs in Java:
  A large-scale experiment on the Defects4J dataset. *Empirical Software Engineering*, 22, 1936–1964.
  https://doi.org/10.1007/s10664-016-9470-4 (correct = the same as, or semantically equivalent to, the developer's
  patch)
- Nugroho, Y. S., Hata, H., & Matsumoto, K. (2020). How different are different diff algorithms in Git?
  *Empirical Software Engineering*, 25, 790–823. https://doi.org/10.1007/s10664-019-09772-z
- Roy, C. K., Cordy, J. R., & Koschke, R. (2009). Comparison and evaluation of code clone detection techniques and
  tools: A qualitative approach. *Science of Computer Programming*, 74(7), 470–495.
  https://doi.org/10.1016/j.scico.2009.02.007
- Wang, Y., Pradel, M., & Liu, Z. (2026). Are "solved issues" in SWE-bench really solved correctly? An empirical study.
  *ICSE 2026*. https://doi.org/10.1145/3744916.3764576
- Wei, Y., Duchenne, O., Copet, J., et al. (2025). SWE-RL: Advancing LLM reasoning via reinforcement learning on open
  software evolution. arXiv:2502.18449. https://arxiv.org/abs/2502.18449
