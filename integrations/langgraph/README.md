# LangGraph stream adapter

This adapter accepts the documented LangGraph Python v2 `updates` stream shape: each part carries `type`, `ns`, and `data`; an `updates` part maps node names to state deltas. It does not require LangGraph as an installed dependency and does not assume a universal framework export format. See the [official streaming guide](https://docs.langchain.com/oss/python/langgraph/streaming) for the current chunk contract. The v2 stream format requires LangGraph 1.1 or later. The `tasks` mode requires a checkpointer; this adapter deliberately does not interpret that mode yet.

Example with an existing compiled graph:

```python
from integrations.langgraph.adapter import adapt_updates

chunks = graph.stream(
    inputs,
    stream_mode=["updates"],
    version="v2",
)
events, diagnostics = adapt_updates(
    chunks,
    trace_id="run-123",
    source_file="langgraph-run.json",
)
```

Each node delta becomes a canonical `state_update` event. The adapter retains the graph namespace and source chunk index. It leaves timestamps, recipients, dependencies, tool events, and agent identities unknown because state updates do not establish those facts. Unsupported stream modes are preserved as unknown events with diagnostics. The adapter tests validate the documented wire shape using recorded examples; they do not execute a LangGraph runtime or claim support for every LangGraph release.

Convert the included example with `cascade import integrations/langgraph/example-stream.json --adapter langgraph-stream-v2 --output run.jsonl`.
