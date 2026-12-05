# Ablation R results

R-C1 PASS; R-H1 NOT SUPPORTED (7 / 7 valid runs at ages 150 / 240 fail the digest); R-H2 {'dog_a10': None, 'dog_a60': None, 'dog_a150': True, 'dog_a240': True, 'bfly_a10': None, 'bfly_a60': None, 'bfly_a150': True, 'bfly_a240': None}

| workload | age | valid | digest fails | fallbacks | mismatching blocks | readiness composed / ordered / full (s) | base composed (MB) |
|---|---|---|---|---|---|---|---|
| dog | 10 | 3 / 3 | 0 | 0 | [0, 0, 0] | - / 8.8 / 22.5 | - |
| dog | 60 | 3 / 3 | 0 | 0 | [0, 0, 0] | - / 8.8 / 22.5 | - |
| dog | 150 | 3 / 3 | 3 | 3 | [73, 73, 73] | 23.6 / 8.8 / 22.4 | 1749.2 |
| dog | 240 | 3 / 3 | 3 | 3 | [73, 73, 73] | 24.0 / 8.9 / 22.4 | 1778.0 |
| bfly | 10 | 3 / 3 | 0 | 0 | [0, 0, 0] | - / 9.3 / 25.5 | - |
| bfly | 60 | 3 / 3 | 0 | 0 | [0, 0, 0] | - / 9.0 / 23.4 | - |
| bfly | 150 | 1 / 3 | 1 | 1 | [58] | 28.3 / 9.1 / 24.7 | 2123.0 |
| bfly | 240 | 0 / 3 | 0 | 0 | [] | - / 9.0 / 23.4 | - |
