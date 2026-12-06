# Experiment CO results (bystander on GPU 1 of the source and destination hosts)

CO-H1 SUPPORTED ; CO-H2 SUPPORTED ; CO-H3 SUPPORTED

| workload | valid | dest B:1 Wm / W0 | B:1 replay Wr / W0 | B:1 post Wp / W0 | src A:1 Wm / W0 | A:1 Wp / W0 | P95 ratio B / A | gap (s) [Fig. 7] | TTFO (s) [Fig. 7] | GB |
|---|---|---|---|---|---|---|---|---|---|---|
| dog | 5 / 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.001 / 0.999 | 1.61 [1.63] | 23.7 [23.3] | 1.76 |
| bfly | 5 / 5 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 | 1.000 / 1.001 | 1.70 [1.59] | 25.9 [24.6] | 2.28 |

Bystander alone (no migration, calls >= 40): A 0.5196 s, B 0.5228 s per call (3 / 3 runs); W0 / alone: dog A 1.009 B 1.008, bfly A 1.007 B 1.008
