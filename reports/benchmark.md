# Benchmark report

Seeds: 0..19 (20 episodes/scenario), 1500 ticks/episode, position limit 50, runtime 13.8s.

All numbers come from the **self-built simulator** (see README: assumptions). They are not official Yubi results.

## Average over scenarios

| participant | mean PnL | mean max-DD | scenarios won (seed-wins) |
|---|---:|---:|---:|
| adaptive_mm | 73.8 | 7.3 | 133 |
| fixed_spread | 51.2 | 61.1 | 51 |
| simple_skew | 23.8 | 12.6 | 8 |
| bg_mm_tight | 5.1 | 40.3 | 5 |
| bg_mm_wide | 0.2 | 15.7 | 3 |

## calm

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 89.0 | 7.8 | 67.1 | 11.40 | 1.8 | 7.9 | 18 | 1684 | 0.0314 | 19 |
| fixed_spread | 41.6 | 30.1 | -23.6 | 1.38 | 23.9 | 49.4 | 50 | 647 | 0.0443 | 1 |
| simple_skew | 21.8 | 14.8 | 6.2 | 1.47 | 3.1 | 11.6 | 41 | 316 | 0.0526 | 0 |
| bg_mm_tight | 6.1 | 17.7 | -21.4 | 0.34 | 16.1 | 41.0 | 50 | 31 | 0.0829 | 0 |
| bg_mm_wide | 1.9 | 4.9 | -1.2 | 0.38 | 5.1 | 36.8 | 50 | 8 | 0.1236 | 0 |

## high_vol

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 59.8 | 12.0 | 42.9 | 4.98 | 11.5 | 35.0 | 18 | 1106 | 0.0323 | 6 |
| fixed_spread | 83.5 | 66.0 | -36.3 | 1.26 | 52.6 | 136.1 | 50 | 1013 | 0.0429 | 12 |
| simple_skew | 37.1 | 16.2 | 4.6 | 2.28 | 5.7 | 16.6 | 42 | 496 | 0.0504 | 2 |
| bg_mm_tight | 7.2 | 35.2 | -36.5 | 0.20 | 45.0 | 150.2 | 50 | 42 | 0.0820 | 0 |
| bg_mm_wide | 3.5 | 11.3 | -4.5 | 0.31 | 9.0 | 95.4 | 50 | 8 | 0.1265 | 0 |

## toxic_flow

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 90.2 | 4.4 | 81.7 | 20.31 | 1.5 | 6.1 | 18 | 1717 | 0.0308 | 20 |
| fixed_spread | 41.9 | 27.3 | -15.7 | 1.53 | 23.0 | 48.2 | 50 | 690 | 0.0437 | 0 |
| simple_skew | 17.4 | 9.3 | 6.3 | 1.87 | 2.4 | 8.9 | 36 | 265 | 0.0515 | 0 |
| bg_mm_tight | 4.2 | 12.4 | -20.0 | 0.34 | 12.6 | 38.7 | 50 | 26 | 0.0832 | 0 |
| bg_mm_wide | 1.2 | 3.5 | -1.7 | 0.33 | 2.4 | 18.2 | 48 | 5 | 0.1260 | 0 |

## flash_crash

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 84.7 | 10.1 | 72.4 | 8.37 | 12.8 | 44.7 | 18 | 1459 | 0.0316 | 10 |
| fixed_spread | 57.8 | 106.8 | -120.7 | 0.54 | 150.3 | 314.8 | 50 | 807 | 0.0372 | 7 |
| simple_skew | 13.2 | 43.8 | -17.1 | 0.30 | 23.9 | 52.3 | 41 | 414 | 0.0420 | 0 |
| bg_mm_tight | 26.9 | 72.7 | -92.7 | 0.37 | 76.0 | 237.7 | 50 | 37 | 0.0615 | 3 |
| bg_mm_wide | 11.5 | 25.5 | -7.2 | 0.45 | 16.5 | 126.6 | 50 | 10 | 0.1216 | 0 |

## trend

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 89.7 | 9.4 | 76.0 | 9.52 | 2.8 | 10.1 | 18 | 1668 | 0.0320 | 15 |
| fixed_spread | 36.4 | 61.1 | -76.7 | 0.60 | 74.1 | 176.0 | 50 | 689 | 0.0441 | 3 |
| simple_skew | 21.1 | 19.7 | 0.2 | 1.07 | 6.8 | 24.6 | 38 | 309 | 0.0524 | 0 |
| bg_mm_tight | 16.3 | 35.2 | -74.6 | 0.46 | 38.6 | 147.8 | 50 | 30 | 0.0816 | 0 |
| bg_mm_wide | 14.2 | 32.9 | -1.9 | 0.43 | 4.7 | 22.2 | 50 | 7 | 0.1251 | 2 |

## jumps

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 53.5 | 15.3 | 6.2 | 3.51 | 9.5 | 21.7 | 18 | 952 | 0.0320 | 5 |
| fixed_spread | 78.4 | 72.4 | -109.6 | 1.08 | 61.2 | 163.9 | 50 | 1102 | 0.0443 | 13 |
| simple_skew | 43.1 | 18.5 | 24.6 | 2.33 | 7.1 | 29.5 | 41 | 548 | 0.0516 | 1 |
| bg_mm_tight | -1.1 | 65.4 | -146.0 | -0.02 | 54.8 | 171.4 | 50 | 47 | 0.0846 | 0 |
| bg_mm_wide | -0.5 | 37.2 | -109.8 | -0.01 | 16.0 | 124.1 | 50 | 9 | 0.1244 | 1 |

## liquidity_drought

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 67.8 | 5.0 | 55.4 | 13.67 | 2.4 | 5.9 | 18 | 1309 | 0.0313 | 17 |
| fixed_spread | 44.1 | 26.8 | -7.5 | 1.65 | 24.5 | 58.5 | 50 | 631 | 0.0444 | 3 |
| simple_skew | 21.8 | 7.0 | 10.6 | 3.09 | 3.1 | 11.4 | 37 | 302 | 0.0530 | 0 |
| bg_mm_tight | 6.4 | 12.0 | -17.6 | 0.53 | 11.7 | 40.1 | 50 | 48 | 0.0845 | 0 |
| bg_mm_wide | 2.1 | 3.6 | -2.4 | 0.60 | 3.0 | 9.6 | 37 | 10 | 0.1260 | 0 |

## feed_outage

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 66.3 | 8.1 | 49.0 | 8.15 | 7.9 | 19.5 | 18 | 1277 | 0.0315 | 17 |
| fixed_spread | 26.8 | 36.0 | -35.2 | 0.75 | 44.6 | 89.9 | 50 | 616 | 0.0129 | 2 |
| simple_skew | 25.8 | 24.0 | -25.7 | 1.07 | 21.2 | 48.5 | 50 | 471 | 0.0250 | 1 |
| bg_mm_tight | -2.2 | 27.7 | -58.9 | -0.08 | 38.1 | 98.5 | 50 | 57 | -0.1100 | 0 |
| bg_mm_wide | -0.9 | 29.0 | -74.6 | -0.03 | 27.5 | 77.2 | 50 | 25 | -0.2120 | 0 |

## spoofing

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 88.8 | 7.8 | 66.1 | 11.40 | 1.8 | 8.2 | 18 | 1679 | 0.0314 | 18 |
| fixed_spread | 41.3 | 30.0 | -23.2 | 1.38 | 24.1 | 48.7 | 50 | 647 | 0.0443 | 1 |
| simple_skew | 22.3 | 15.2 | 6.7 | 1.46 | 3.0 | 11.6 | 41 | 321 | 0.0527 | 1 |
| bg_mm_tight | 6.2 | 18.8 | -22.1 | 0.33 | 16.3 | 40.8 | 50 | 31 | 0.0828 | 0 |
| bg_mm_wide | 1.8 | 4.9 | -1.2 | 0.36 | 5.2 | 36.8 | 50 | 8 | 0.1238 | 0 |

## combined_stress

| participant | mean PnL | std | worst seed | PnL/std | mean max-DD | worst DD | max |pos| | fills | edge/unit | seed wins |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| adaptive_mm | 47.8 | 18.4 | 15.1 | 2.60 | 21.2 | 56.9 | 18 | 960 | 0.0341 | 6 |
| fixed_spread | 60.0 | 100.7 | -97.4 | 0.60 | 132.7 | 262.9 | 50 | 802 | 0.0255 | 9 |
| simple_skew | 14.8 | 36.4 | -47.3 | 0.41 | 49.5 | 111.7 | 50 | 633 | 0.0227 | 3 |
| bg_mm_tight | -19.2 | 66.5 | -162.5 | -0.29 | 94.1 | 203.2 | 50 | 55 | -0.1841 | 2 |
| bg_mm_wide | -32.9 | 44.2 | -143.3 | -0.74 | 67.6 | 150.7 | 50 | 33 | -0.2980 | 0 |
