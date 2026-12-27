# Agent Spend Firewall — intent middleware

Install for policy enforcement. Receipts are the byproduct.

The Issuing `intent_mismatch` / `injection_destination` rules only fire when
the agent’s stated intent (or prompt hash) is on the authorization context.

## MCP

```
tools/call attach_intent { agent_id, stated_intent, prompt }
```

## LangChain

```python
from gate.sdk.intent.langchain_callback import GateIntentCallback

cb = GateIntentCallback(gate_url="https://gate.velaru.xyz", agent_id="my_agent")
# pass cb into the chain callbacks
```
