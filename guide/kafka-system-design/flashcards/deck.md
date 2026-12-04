# Apache Kafka system design

Kafka architecture, producer, durability, storage, replication, consumer groups, delivery semantics, transactions and operations. Defaults checked against Kafka 4.4, December 2026.

1. **Where does ordering hold in Kafka?**
   - Inside a partition only, never across a topic
   - _tags: basics; source: README.md, 1_
2. **Do replicas let more consumers read a partition?**
   - No: replicas are for fault tolerance; consumers read the leader (or a nearby follower with rack-aware fetching)
   - _tags: basics; source: README.md, 1_
3. **Does reading a record delete it?**
   - No: records stay until retention or compaction removes them
   - _tags: basics; source: README.md, 1_
4. **In a consumer group, how many members can own one partition?**
   - At most one at a time
   - _tags: groups; source: README.md, 1_
5. Clients start from _____, fetch metadata, then talk to each partition's leader directly.
   - Clients start from **bootstrap.servers**, fetch metadata, then talk to each partition's leader directly.
   - _tags: cluster; source: README.md, 2_
6. **What does a client do on NOT_LEADER_OR_FOLLOWER?**
   - Refresh metadata and retry against the new leader
   - _tags: cluster; source: README.md, 2_
7. **How many controller failures do 3 KRaft voters survive, and 5?**
   - One; two (a majority must remain)
   - _tags: cluster; source: README.md, 2_
8. **In which release was ZooKeeper removed?**
   - Kafka 4.0
   - _tags: cluster; source: README.md, 2_
9. **Who leads a partition: the controller or a broker?**
   - A broker; the active controller chooses it
   - _tags: cluster; source: README.md, 2_
10. **Three triggers that send a producer batch?**
   - batch.size full, linger.ms elapsed, flush()/close()
   - _tags: producer; source: README.md, 3_
11. **linger.ms default in Kafka 4.x, and before 4.0?**
   - 5 ms; 0 ms
   - _tags: producer; source: README.md, 3_
12. **What happens when buffer.memory is full?**
   - send() blocks up to max.block.ms (60 s), then throws
   - _tags: producer; source: README.md, 3_
13. **What bounds producer retries in practice?**
   - delivery.timeout.ms (2 min); retries defaults to the max int
   - _tags: producer; source: README.md, 3_
14. **delivery.timeout.ms must be at least what?**
   - linger.ms + request.timeout.ms, or the client won't start
   - _tags: producer; source: README.md, 3_
15. **What does adding partitions do to keyed records?**
   - Changes hash % n, so keys move: old and new records for a key end up in different partitions
   - _tags: producer; source: README.md, 3_
16. **acks=1: when is an acknowledged record lost?**
   - When the leader dies before a follower copies it
   - _tags: durability; source: README.md, 4_
17. **acks=all waits for which replicas?**
   - Every replica in the current ISR, not every assigned replica
   - _tags: durability; source: README.md, 4_
18. **RF 3, min.insync.replicas=2, acks=all, only the leader in sync: result?**
   - Writes refused with NOT_ENOUGH_REPLICAS; reads continue
   - _tags: durability; source: README.md, 4_
19. **Does min.insync.replicas protect acks=1 writes?**
   - No: it only applies to acks=all
   - _tags: durability; source: README.md, 4_
20. **Three requirements for the idempotent producer?**
   - acks=all, retries > 0, max.in.flight.requests.per.connection ≤ 5
   - _tags: durability; source: README.md, 4_
21. **enable.idempotence unset, acks=1: what happens to idempotence?**
   - It's switched off silently, so retries can duplicate
   - _tags: durability; source: README.md, 4_
22. A replica is in the ISR while it's caught up within _____ (30 s).
   - A replica is in the ISR while it's caught up within **replica.lag.time.max.ms** (30 s).
   - _tags: durability; source: README.md, 4_
23. **Default segment roll limits?**
   - segment.bytes 1 GiB or segment.ms 7 days
   - _tags: storage; source: README.md, 5_
24. **How does Kafka find offset 1500 on disk?**
   - Segment with the largest base offset ≤ 1500, nearest sparse index entry, scan forward
   - _tags: storage; source: README.md, 5_
25. **Does Kafka fsync every write by default?**
   - No: it relies on replication; writes land in the page cache
   - _tags: storage; source: README.md, 5_
26. **Why no zero-copy with TLS?**
   - Encryption happens in user space, so sendfile can't be used
   - _tags: storage; source: README.md, 5_
27. **What is a tombstone, and how long is it kept?**
   - A record with a key and null value; kept delete.retention.ms (1 day) after compaction
   - _tags: storage; source: README.md, 5_
28. **Is compaction instant?**
   - No: background cleaner, closed segments only, after the dirty ratio is passed
   - _tags: storage; source: README.md, 5_
29. **What is the high watermark?**
   - The lowest log-end offset in the ISR; consumers only see records below it
   - _tags: replication; source: README.md, 6_
30. **unclean.leader.election.enable=true trades what for what?**
   - Availability for consistency: an out-of-sync replica leads and acknowledged records are lost
   - _tags: replication; source: README.md, 6_
31. **max.poll.interval.ms default, and what happens past it?**
   - 5 min; the member is removed and its partitions reassigned
   - _tags: groups; source: README.md, 7_
32. **How is a group's coordinator chosen?**
   - Leader of __consumer_offsets partition hash(group.id) % 50
   - _tags: groups; source: README.md, 7_
33. **Eager vs cooperative rebalancing?**
   - Eager stops everyone and reassigns; cooperative only pauses partitions that move, with an extra round
   - _tags: groups; source: README.md, 7_
34. **What does group.instance.id give you?**
   - Static membership: a restart within the session timeout causes no rebalance
   - _tags: groups; source: README.md, 7_
35. **group.protocol default in Kafka 4.4?**
   - classic (the consumer protocol is GA since 4.0 but opt-in)
   - _tags: groups; source: README.md, 7_
36. The committed offset is the _____: last processed + 1.
   - The committed offset is the **next offset to read**: last processed + 1.
   - _tags: offsets; source: README.md, 8_
37. **Delivery guarantee of commit-then-process, and of process-then-commit?**
   - At-most-once; at-least-once
   - _tags: offsets; source: README.md, 8_
38. **What does auto-commit actually commit?**
   - What poll() returned, not what you finished
   - _tags: offsets; source: README.md, 8_
39. **Can Kafka transactions make a payment API call exactly-once?**
   - No: only Kafka writes and offsets; use an idempotency key or offsets in the DB transaction
   - _tags: transactions; source: README.md, 9_
40. **Which consumers skip aborted transactional records?**
   - isolation.level=read_committed (the default read_uncommitted sees them)
   - _tags: transactions; source: README.md, 9_
41. **What lets many consumers share one partition, and since when?**
   - Share groups (Queues for Kafka, KIP-932), production-ready in 4.2
   - _tags: changes; source: README.md, What's changed_
