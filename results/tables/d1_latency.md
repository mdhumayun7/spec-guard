# D1 latency and parity (generated from results/deploy/d1_bench.json)

Code version 726f184. Cold start (s): {'coder_qwen_s': 9.99, 'coders_s': 10.0, 'perception_s': 0.02, 'vlm_s': 4.37, 'total_s': 14.39}. One H100 NVL shard allocation; mean / median over the rows of each group.

| Group | n | Route T | End-to-end ms | Normaliser ms | Program ms | Execution ms | Qwen3-VL-8B ms | Peak GPU MiB | Parity normaliser | Parity route | Parity boxes (route T) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ordinal template | 25 | 25 | 1476 / 1000 | 724 / 412 | 0 / 0 | 751 / 592 | 7806 / 2838 | 35227 | 25 | 25 | 25 of 25 |
| ordinal paraphrase | 25 | 25 | 1090 / 1007 | 504 / 414 | 0 / 0 | 586 / 598 | 5397 / 2341 | 35227 | 25 | 25 | 25 of 25 |
| multi-target | 25 | 0 | 6606 / 2653 | 771 / 244 | 5178 / 1500 | 657 / 594 | 5303 / 2543 | 35336 | 21 | 25 | 0 of 0 |
| single-target | 25 | 0 | 2656 / 2322 | 291 / 236 | 1646 / 1487 | 718 / 594 | 4487 / 2306 | 40950 | 21 | 25 | 0 of 0 |
| all | 100 | 50 | 2957 / 2114 | 573 / 358 | 1706 / 656 | 678 / 594 | 5748 / 2363 | 40950 | 92 | 100 | 50 of 50 |

Parity is measured against the archived E28 run. Route-T answers are deterministic given the normaliser line; route-P programs are regenerated in another transformers version and are reported, not required, to match (D28).
