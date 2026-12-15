# Task 7.3 – Environment classification

*Case Study 7 – Swarnim Bank · Agentic AI Foundations · MCA 2026-28, Semester 1*

## 4. Task 7.3 – Environment classification

Swar works in a partially observable, stochastic, multi-agent environment, and speech makes the observability problem worse than in a typed chat.

| Dimension | Classification | Evidence from the case |
| --- | --- | --- |
| Observability | **Partially observable** | Swar cannot see the customer's true intent (U4), which card was lost (U3), or whether the cached rate is still valid (U5). It only sees audio and API responses. |
| Determinism | **Stochastic** | The same words can mean different things ("paise kaat liye" vs a balance check); ASR and voice-print give probabilistic outputs; payments can fail or be delayed; rates change without notice. |
| Agents | **Multi-agent** | The customer (cooperative), background sources such as a TV (U8), possible fraudsters imitating a voice (adversarial), and other bank systems and human staff that change account state. |

**Why speech is harder to observe than typed chat**

- **Noisy channel:** background noise, TVs and other speakers enter the microphone; text arrives only from the person typing (U8).
- **Recognition errors:** ASR converts sound to text with errors, especially for Hindi–English code-mixing, accents and names (two "Ramesh", U2). Typed text has no transcription step.
- **Who is speaking:** a typed chat inside a logged-in app has a known sender; with voice, Swar must also verify the speaker (voice-print), and a recording or mimic could fool it.
- **No visible draft:** the user cannot read and correct what Swar "heard" before it acts, so a misheard word becomes a wrong action.
- **Fewer clues:** no punctuation, spelling or on-screen selection; prosody and hesitation carry meaning that ASR largely discards.
- **Ephemeral output:** spoken answers cannot be re-read, so a wrong amount or card number is easy to miss.

The environment is also **sequential** (U6's reminder leads to a later payment), **dynamic** (balances and rates change while Swar works) and mostly **continuous** at the audio level but **discrete** at the action level (a fixed set of banking actions).
