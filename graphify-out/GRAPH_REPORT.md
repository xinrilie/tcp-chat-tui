# Graph Report - chat_system  (2026-12-01)

## Corpus Check
- 14 files · ~8,953 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 1 file(s) not represented in the graph (top: (none) 1)

## Summary
- 230 nodes · 521 edges · 19 communities (6 shown, 13 thin omitted)
- Extraction: 96% EXTRACTED · 4% INFERRED · 0% AMBIGUOUS · INFERRED: 20 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `9b01dca9`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- ChatScreen
- ChatServer
- IOMultiplexer
- FileOfferScreen
- Urutan demo
- Message
- FrameDecoder
- server/main.py
- client/main.py

## God Nodes (most connected - your core abstractions)
1. `ChatServer` - 45 edges
2. `Message` - 42 edges
3. `ChatScreen` - 40 edges
4. `Client` - 38 edges
5. `create_error()` - 18 edges
6. `IOMultiplexer` - 14 edges
7. `FrameDecoder` - 12 edges
8. `Urutan demo` - 10 edges
9. `tcp-chat-tui` - 10 edges
10. `create_info()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `Kaitan dengan materi` --references--> `ChatServer`  [INFERRED]
  README.md → server/main.py
- `Kaitan dengan materi` --references--> `Client`  [INFERRED]
  README.md → server/models/client.py
- `Kaitan dengan materi` --references--> `FrameDecoder`  [INFERRED]
  README.md → shared/protocol.py
- `ChatScreen` --uses--> `FrameDecoder`  [INFERRED]
  client/main.py → shared/protocol.py
- `ChatScreen` --uses--> `Message`  [INFERRED]
  client/main.py → shared/protocol.py

## Import Cycles
- None detected.

## Communities (19 total, 13 thin omitted)

### Community 1 - "ChatServer"
Cohesion: 0.21
Nodes (4): ChatServer, Client, create_error(), create_info()

### Community 3 - "FileOfferScreen"
Cohesion: 0.11
Nodes (3): ChatClient, FileOfferScreen, LoginScreen

### Community 4 - "Urutan demo"
Cohesion: 0.11
Nodes (16): 1. Arsitektur (20 detik), 2. Jalankan server, 3. Dua client login, 4. Room, 5. DM dan action, 5b. History (opsional, 20 detik), 6. Client putus, 7. Kirim file (+8 more)

### Community 5 - "Message"
Cohesion: 0.18
Nodes (11): create_action_msg(), create_file_accept(), create_file_offer(), create_heartbeat(), create_join_room(), create_leave_room(), create_login(), create_private_msg() (+3 more)

### Community 6 - "FrameDecoder"
Cohesion: 0.12
Nodes (12): Batasan yang diketahui, Command, Dari komputer lain, File transfer, Fitur, Instalasi, Kaitan dengan materi, Kebutuhan (+4 more)

### Community 7 - "server/main.py"
Cohesion: 0.18
Nodes (4): main(), main(), MessageType, parse_command()

## Knowledge Gaps
- **13 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Message` connect `Message` to `ChatScreen`, `ChatServer`, `IOMultiplexer`, `server/main.py`, `client/main.py`, `.to_bytes`, `.from_json`?**
  _High betweenness centrality (0.246) - this node is a cross-community bridge._
- **Are the 5 inferred relationships involving `ChatServer` (e.g. with `Kaitan dengan materi` and `IOMultiplexer`) actually correct?**
  _`ChatServer` has 5 INFERRED edges - model-reasoned connections that need verification._
- **Should `ChatScreen` be split into smaller, more focused modules?**
  _Cohesion score 0.10676532769556026 - nodes in this community are weakly interconnected._
- **Why does `ChatScreen` connect `ChatScreen` to `FileOfferScreen`, `Message`, `FrameDecoder`, `server/main.py`, `client/main.py`?**
  _High betweenness centrality (0.228) - this node is a cross-community bridge._
- **Are the 2 inferred relationships involving `Message` (e.g. with `ChatScreen` and `ChatServer`) actually correct?**
  _`Message` has 2 INFERRED edges - model-reasoned connections that need verification._
- **Should `IOMultiplexer` be split into smaller, more focused modules?**
  _Cohesion score 0.09462365591397849 - nodes in this community are weakly interconnected._
- **Why does `FrameDecoder` connect `FrameDecoder` to `ChatScreen`, `ChatServer`, `Urutan demo`, `Message`, `client/main.py`, `client.py`?**
  _High betweenness centrality (0.214) - this node is a cross-community bridge._