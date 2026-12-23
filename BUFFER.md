# Publishing only the proof records that survive the search

The solver tries many moves before it finds a winning one. It can prove hundreds of useful facts during a failed attempt. Some support the eventual win. Others will never be needed again.

The usual proof stream sends every completed fact with the requested sign to the checker immediately. This keeps memory use small and lets checking start right away. The older two-pass reducer can discard unused facts later, once it knows which records the final result cites. That needs a copy of the large original proof.

I added an optional middle ground to the solver. It uses a bounded circular buffer of complete records in memory. An outstanding reference keeps a record and its children available. Dropping the last reference to an unpublished record also releases its children. The solver publishes a record only when it needs to show an answer or when it has to reuse the part of the buffer holding a live record.

To publish a conclusion, the writer first publishes its premises and replaces their internal numbers with the storage slots assigned by the writer. Each live fact gets a distinct slot. It can be reused only once the final reference disappears. Each record still goes through the same independent checker. A lost premise or a bad reference prevents acceptance. There is no new inference rule.

For a list of positions, the writer also publishes any record that answers another listed question. For a batch of replies, each completed reply and its reflection, if used, are published immediately. A partial batch can therefore certify its successful members. It never certifies the whole position.

## Measurement

I replayed the five-wall position after **d2 d6 d3 d5 c1v d6h** on 7×7. All four settings used the same ordering suggestions, visited 21,602,709 nodes and proved P2 can win by turn 60 against all 69 legal replies.

| Buffer | Records checked | Bytes sent | Solver user CPU | Checker user CPU | Sum |
|---:|---:|---:|---:|---:|---:|
| Off | 4,945,235 | 333,521,809 | 29.943 s | 7.644 s | 37.588 s |
| 1 MiB | 4,839,584 | 327,431,602 | 33.738 s | 7.151 s | 40.889 s |
| 64 MiB | 4,499,702 | 304,930,846 | 32.982 s | 5.869 s | 38.850 s |
| 384 MiB | 2,306,058 | 154,658,899 | 31.209 s | 3.282 s | 34.491 s |

The largest buffer saved **53.4% of records** and matched the record count from the full two-pass reduction. The two smaller buffers added more work for the solver than they saved for the checker on this run. The figures are one measurement per setting on a shared machine. The two processes can run in parallel, so their summed CPU seconds differ from elapsed time. The memory setting covers only the circular buffer. Retaining more records can also increase memory use for references and slot bookkeeping.

Use `--defer-mib N` with 1 to 1024 MiB. The default keeps immediate publication. The larger the full proof, the more likely a live fact will need to be written before the solver knows whether the final result needs it.

## Reproducing the checks

    make test-defer
    make build/verify
    python3 defer_benchmark.py

The [test log](results/test-defer.log) includes positive and negative proofs, mirrored and partial batches, imports, independent position lists, a first-reply proof file, ring wraparound and rejected arguments. The [measurement log](results/defer-benchmark.log) includes the four proof digests. The same records may be published in a different order with each buffer size.
