# Prediction (b): the result

Registered at `3897289c` (docs/superpowers/specs/2026-12-02-swarm-preregistration.md); analysis `6a14d64e`; run driver
`2783808d`. Run on the Pi on 2026-12-02, from a clean checkout of `2783808d` (run.json: dirty false), made from a
bundle (sha256 cb999cb4f274acd4...) of the 28 commits after the Pi's head `b1ed912e`. In that checkout the swarm suite
passed (808) before the run. The run started at about 08:00 UTC, had 60 rows after 20 s and all 320 by 08:07 UTC.
No run was excluded. These rows, reanalyzed on the Mac, give the same headline.

Files here: rows.jsonl (one row per run), report.txt and report.json (the registered analysis's whole output),
run.json (settings and code), run.log, and secondary.py with secondary.txt (see below).

## The verdict, as registered

- (b) holds in 7 of the 12 complete copying cells. **Predicted: all 12. The prediction is falsified.**
- "(b) holds wherever copying is planted": no.
- Fails after correction in 9 cells:
  - the four c = 0 cells, as predicted;
  - branching 3 at every copy rate, against distinct routes;
  - branching 5 at copy rates 0.25 and 0.5, against distinct routes.

The whole output (report.txt):

```
Prediction (b), registered at 3897289c. D = MAE(counter) - MAE(witnesses); above 0, the witness rule was closer. Per counter: mean D, 95% interval, corrected interval.
branching 1 c 0 (n 20): walks -4.4224 [-5.2219 to -3.6944] (-5.7016 to -3.3633); routes +7.4786 [+6.0563 to +8.9992] (+5.2828 to +10.0310): fails
branching 1 c 0.25 (n 20): walks +6.2913 [+5.1855 to +7.3320] (+4.5403 to +7.9051); routes +4.9567 [+3.8640 to +6.1299] (+3.2274 to +6.8848): holds
branching 1 c 0.5 (n 20): walks +18.1314 [+16.9247 to +19.3471] (+16.2288 to +20.0246); routes +3.4585 [+2.5957 to +4.3676] (+2.0870 to +4.9174): holds
branching 1 c 0.75 (n 20): walks +30.8331 [+28.7048 to +33.1540] (+27.7355 to +34.4714); routes +2.5865 [+2.0262 to +3.2077] (+1.7535 to +3.6467): holds
branching 2 c 0 (n 20): walks -2.1991 [-2.4454 to -1.9419] (-2.5945 to -1.7900); routes +3.4115 [+2.8164 to +4.0281] (+2.3943 to +4.4183): fails
branching 2 c 0.25 (n 20): walks +5.6356 [+5.1572 to +6.1421] (+4.9601 to +6.4931); routes +1.8067 [+1.3634 to +2.2623] (+1.1001 to +2.5579): holds
branching 2 c 0.5 (n 20): walks +14.0109 [+13.2012 to +14.8801] (+12.8189 to +15.5373); routes +0.6889 [+0.3763 to +1.0046] (+0.1690 to +1.1762): holds
branching 2 c 0.75 (n 20): walks +23.0230 [+21.8184 to +24.3568] (+21.2294 to +25.3727); routes +0.3519 [+0.1432 to +0.5636] (+0.0293 to +0.6970): holds
branching 3 c 0 (n 20): walks -1.2336 [-1.3610 to -1.1244] (-1.4461 to -1.0656); routes +0.1240 [-0.0361 to +0.3069] (-0.1180 to +0.4454): fails
branching 3 c 0.25 (n 20): walks +4.6817 [+4.4185 to +4.9924] (+4.3060 to +5.2428); routes -0.6477 [-0.7907 to -0.5044] (-0.8778 to -0.4230): fails
branching 3 c 0.5 (n 20): walks +11.1497 [+10.5707 to +11.7765] (+10.3171 to +12.2074); routes -0.6370 [-0.7316 to -0.5474] (-0.7926 to -0.5017): fails
branching 3 c 0.75 (n 20): walks +17.9450 [+17.1037 to +18.8618] (+16.7228 to +19.5293); routes -0.2976 [-0.4208 to -0.1758] (-0.4894 to -0.1089): fails
branching 5 c 0 (n 20): walks -0.5047 [-0.5291 to -0.4801] (-0.5439 to -0.4650); routes -0.4268 [-0.4570 to -0.3954] (-0.4706 to -0.3738): fails
branching 5 c 0.25 (n 20): walks +3.3445 [+3.1588 to +3.5402] (+3.0537 to +3.6515); routes -0.3695 [-0.4213 to -0.3154] (-0.4483 to -0.2796): fails
branching 5 c 0.5 (n 20): walks +7.4540 [+7.1881 to +7.6980] (+7.0380 to +7.8444); routes -0.1292 [-0.1802 to -0.0755] (-0.2105 to -0.0343): fails
branching 5 c 0.75 (n 20): walks +12.0031 [+11.5955 to +12.3975] (+11.3625 to +12.6006); routes +0.1797 [+0.1190 to +0.2539] (+0.0879 to +0.3111): holds
Excluded runs: none
(b) holds in 7 of the 12 complete copying cells (12 planted).
Holds wherever copying is planted: no.
Fails, after correction, in: branching 1 c 0; branching 2 c 0; branching 3 c 0; branching 3 c 0.25; branching 3 c 0.5; branching 3 c 0.75; branching 5 c 0; branching 5 c 0.25; branching 5 c 0.5.
```

## Secondary, reported and not decided on

Computed by secondary.py, a script written after the run. It takes, per cell, the mean over the cell's runs of each
counter's bias (mean signed error) and exact share, from the summaries the runs kept. It is descriptive only.

```
branching c | bias walks / routes / witnesses | exact walks / routes / witnesses | scored steps (mean)
1 0 | +0.000 / -11.901 / -4.422 | 1.000 / 0.073 / 0.429 | 70.3
1 0.25 | +11.624 / -10.285 / -5.333 | 0.114 / 0.091 / 0.380 | 70.0
1 0.5 | +23.343 / -8.645 / -5.212 | 0.084 / 0.102 / 0.385 | 69.7
1 0.75 | +35.520 / -7.182 / -4.687 | 0.080 / 0.127 / 0.437 | 69.0
2 0 | +0.000 / -5.611 / -2.199 | 1.000 / 0.110 / 0.481 | 95.8
2 0.25 | +8.541 / -4.694 / -2.906 | 0.103 / 0.127 / 0.433 | 95.3
2 0.5 | +17.047 / -3.631 / -3.036 | 0.085 / 0.170 / 0.439 | 95.6
2 0.75 | +25.774 / -2.763 / -2.751 | 0.075 / 0.206 / 0.492 | 95.0
3 0 | +0.000 / -1.358 / -1.234 | 1.000 / 0.399 / 0.631 | 127.3
3 0.25 | +6.357 / -0.794 / -1.675 | 0.163 / 0.450 / 0.577 | 127.0
3 0.5 | +12.860 / -0.248 / -1.710 | 0.120 / 0.465 / 0.578 | 126.6
3 0.75 | +19.505 / +0.004 / -1.560 | 0.139 / 0.460 / 0.633 | 125.0
5 0 | +0.000 / -0.078 / -0.505 | 1.000 / 0.925 / 0.801 | 201.1
5 0.25 | +4.053 / +0.234 / -0.708 | 0.294 / 0.779 / 0.756 | 199.9
5 0.5 | +8.176 / +0.509 / -0.722 | 0.244 / 0.713 / 0.767 | 197.4
5 0.75 | +12.683 / +0.733 / -0.680 | 0.223 / 0.680 / 0.786 | 191.7
```

## Reading (my judgement; none of this was registered)

- **Against walks, the witness rule gains in every copying cell**, by a mean D of 3.3 to 30.8 per step. Walks are
  exact when nobody copies (bias 0, every step exact at c = 0), which is the control.
- **Against distinct routes, it gains at branching 1 and 2 and loses at branching 3 and 5.** The one exception is
  branching 5 at copy rate 0.75, a small gain (+0.18).
- **The rule's bias is negative in all 16 cells: it undercounts.** The undercount is largest at branching 1 (-4.4 to
  -5.3) and smallest at branching 5 (-0.5 to -0.7). At c = 0 nobody copies, yet its bias is -4.4 at branching 1.
  This is its first named error, "a chance match after exposure counts low": where a station offers few next steps,
  an exposed agent often takes the step it was shown by chance, and the rule counts that as a copy.
- **Distinct routes undercount where the world is narrow**: -11.9 to -7.2 at branching 1, where agents share whole
  routes by chance. Their bias is smaller at branching 3 and 5 (-1.4 to +0.7).
- **By the spec's rule, a structure keeps its place only by a measured gain over the plain method.** The witness rule
  keeps its place against counting walks. Against distinct routes, it gains only where branching is low (1 to 2) or,
  at branching 5, where copying is heavy. It is not a general improvement on distinct routes.

## What follows (not decided here)

- **Model turns:** the spec runs them only if (a) or (b) gains with stand-ins. (b) gains in part, so that decision
  gets its own pre-registration.
- **A next design:** a rule that discounts a match by the chance of making it, for example by the number of next
  steps the station offered. That is new design work. It needs its own pre-registration and a fresh grid with other
  seeds, because this grid's data has now been seen.
