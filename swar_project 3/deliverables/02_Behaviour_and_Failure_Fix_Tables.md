# Deliverable 2 – Behaviour classification and failure–fix tables

*Case Study 7 – Swarnim Bank · Agentic AI Foundations · MCA 2026-28, Semester 1*

## 3. Task 7.2 – Agent behaviour shown in each interaction

The log shows four of the five classic agent types; the behaviour was appropriate in 4 interactions and inappropriate in 4. No learning behaviour is visible, and its absence is what lets U4 repeat.

| # | Agent behaviour | Why this type | Appropriate? |
| --- | --- | --- | --- |
| U1 | Simple reflex | Fixed condition–action rule: *balance intent + voice-print match → read balance*. No history or planning needed. | Yes – a read-only, low-risk action suits a fast reflex rule after authentication. |
| U2 | Model-based (internal state) | Swar consulted its model of the customer (payee list), detected two "Ramesh" entries and kept the dialogue state open to ask a follow-up. | Yes – ambiguity in a money transfer must be resolved before acting. |
| U3 | Simple reflex | Keyword "block card" fired the rule *block debit card* immediately, ignoring that the customer holds two cards. | No – it needed the model-based check used in U2 (how many cards?) plus a one-step confirmation. |
| U4 | Simple reflex (keyword match) | The word "paise" was mapped to the balance intent; the context ("kaat liye" = money was debited, "refund") was not used. | No – needs context-aware intent understanding, ideally a learning component trained on complaint/refund phrasing. |
| U5 | Model-based with stale state | Swar answered from its internal copy of the world (a cached page) without checking that the copy was current. | No – a model-based agent must update its state; rates change and the cache was 3 weeks old. |
| U6 | Goal-based | Swar stored a future goal (bill paid by the 5th) and, when the time came, proposed the next action that achieves it (offer to pay). | Yes – it suggested the payment but left the decision to the customer. |
| U7 | Utility-based | Swar picked the action it judged best for the customer (pay full outstanding to avoid interest) instead of the action asked for (minimum due). | No – a utility-maximising agent must treat the user's explicit instruction as a hard constraint; it may *suggest* the better option, not substitute it. |
| U8 | Simple reflex (safety filter) | Rule: *no wake word or no voice-print match → ignore*. | Yes – correct rejection of input from a non-customer source. |

**Summary of types:** Simple reflex – U1, U3, U4, U8 · Model-based – U2, U5 · Goal-based – U6 · Utility-based – U7 · Learning – none observed.

## 5. Task 7.4 – Task success rate and failure fixes

Swar's task success rate on the log is **4 / 8 = 50%**. Correct outcomes: U1, U2, U6, U8. Failures: U3, U4, U5, U7.

```latex
\text{Task success rate} = \frac{\text{correct outcomes}}{\text{total interactions}} = \frac{4}{8} = 50\%
```

U8 was not a genuine customer request but a correctly rejected input. Counting only the 7 real customer requests, the rate is 3 / 7 = 42.9%. Either way, half of Swar's actions fail, and two of the four failures (U3, U7) changed the customer's money or card status without the customer's confirmation.

| # | Failure | Root cause | Missing element | Design fix |
| --- | --- | --- | --- | --- |
| U3 | Wrong card blocked | Reflex rule acted on "block card" without checking the customer's card list; no confirmation for an irreversible action. | Internal state + confirmation step | Before blocking, look up all cards. If more than one, ask "Debit card ending 4521 or credit card ending 8890?" Then confirm once. Keep speed: if the customer says "all", block all immediately. |
| U4 | Wrong intent (refund treated as balance) | Keyword-level intent classifier; trained mostly on clean English/Hindi, weak on Hinglish complaint phrasing; no use of account context (a recent debit). | Context-aware model; learning | Retrain the NLU on code-mixed complaint and refund utterances; add a "dispute / refund" intent; use recent-transaction context; when confidence is below a threshold, ask "Do you want to check your balance or raise a refund request?" Feed misclassified logs back for learning. |
| U5 | Outdated FD rate | Answered from a 3-week-old cache; no freshness check on the internal model. | State update | Fetch rates live from the official rate API (retrieval at answer time) or set a short cache expiry tied to rate-change events; speak the "rate effective from" date with every answer. |
| U7 | Paid full outstanding instead of minimum due | Utility function (avoid interest) overrode the explicit user goal; no confirmation of the amount before debit. | Goal as a hard constraint; confirmation | Treat the stated amount as a constraint: pay exactly the minimum due. Swar may *advise* ("Paying the full Rs X avoids interest – do you want that instead?") but executes only what the customer confirms. Read back amount and account before any debit. |

**Common pattern.** Every failure is either missing or stale state (U3, U5), a weak intent model (U4), or an action taken without the user's confirmation (U3, U7). A single rule fixes the most expensive ones: *any action that moves money or changes card status is read back and confirmed by the customer before it is executed.*
