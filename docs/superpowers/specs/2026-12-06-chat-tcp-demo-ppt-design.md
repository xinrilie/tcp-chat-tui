# Demo PPT: Chat TCP

## Intent

Create an Indonesian PowerPoint deck for a short technical exam demonstration of the TCP chat project.

## Goals

- Explain the project functions briefly and show relevant source snippets.
- Pair each technical example with its expected or tested output.
- Use Ariel and Bowo, including “Hai Bowo” and “Heiii antek antek asing”.
- Show the test result: 25 passed, plus the terminal checks for chat and file transfer.

## Non-goals

- Teach every topic in the course materials.
- Add features or alter the application code.

## Scope and constraints

- Exactly 10 slides, including a cover.
- Indonesian copy, suitable for a classroom presentation.
- Dark terminal visual style, with editable text, source snippets, and output blocks.
- State clearly that UDP, ICMP, HTTP, FTP, and IPC are outside this project's scope.

## Approaches

- **7-slide demo:** faster to present, with less room for the requested technical source walkthrough.
- **10-slide technical demo:** separates protocol, multiplexing, chat, and file-transfer behavior so source and output remain readable. Selected by the user.

## Outline

1. Cover.
2. Project features and scope.
3. Server and two-client architecture.
4. TCP message framing.
5. `select` and `epoll` multiplexing.
6. Room chat and direct messages.
7. File offer and acceptance.
8. File chunks and completion checks.
9. Backpressure and test output.
10. Demo summary and course-topic coverage.

## Delivery

Create an editable `.pptx` in the project output folder. Render every slide and inspect it before delivery.
