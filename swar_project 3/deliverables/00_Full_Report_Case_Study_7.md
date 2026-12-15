# Case Study 7 – Swarnim Bank: Analysing the Swar Voice Assistant

Agentic AI Foundations · MCA 2026-28, Semester 1 · CO1, Session 2

Dec 14, 2026 · @Jitesh

## 1. Introduction

Swar is a mixed agent – mostly simple reflex rules, with some model-based, goal-based and utility-based behaviour – and it lacks two things a banking agent needs: a persistent world model it consults before acting, and a confirmation step scaled to the risk of the action. On the 8-interaction log it succeeds 4 times out of 8 (50%), and all four failures trace back to those two gaps.

**Problem statement.** Swarnim Bank launched Swar, a Hindi–English voice assistant in its mobile app. Swar can read balances, transfer money to saved payees, block cards, set reminders and answer product questions. Before expanding Swar to Marathi and Tamil, the bank wants to know what kind of agent Swar really is and where it fails.

**Objectives**

- Analyse a deployed assistant with the PEAS framework.
- Identify agent types from observed behaviour.
- Link agent failures to missing state, goals or confirmation steps.

**Deliverables covered in this report**

1. PEAS sheets for Swar (Section 2) and for Amazon Alexa (Section 6).
2. Behaviour classification table (Section 3) and failure–fix table (Section 5).
3. Half-page comparison note (Section 7).
4. Practical project: a runnable Swar prototype with tests (Section 8).

**Interaction log (Table 7.1, from the case)**

| # | What the customer said | What Swar did | Outcome |
| --- | --- | --- | --- |
| U1 | "Mera balance batao" | Verified voice-print, read the balance | Correct |
| U2 | "Send 5,000 to Ramesh" | Found two payees named Ramesh, asked which one | Correct |
| U3 | "Block my card, I lost it" | Blocked the debit card at once, no confirmation | Wrong card blocked (customer had two cards) |
| U4 | "Paise kaat liye, refund kab milega?" | Treated it as a balance query | Wrong intent |
| U5 | "Senior citizen FD rate kya hai?" | Read the rate from a 3-week-old cached page | Outdated answer |
| U6 | "Remind me to pay the electricity bill on the 5th" | Set a reminder; on the 5th offered to pay | Correct |
| U7 | "Pay the minimum due on my credit card" | Paid the full outstanding because balance was enough to avoid interest | Customer complaint |
| U8 | TV in background said "transfer money" | Ignored it: no wake word, no voice-print match | Correct |

## 2. Task 7.1 – PEAS description of Swar

Swar's performance should be judged first on safety of money-moving actions, then on task success, then on speed and convenience.

| PEAS element | Description for Swar |
| --- | --- |
| **Performance measure** | (1) Task success rate: share of requests completed exactly as the customer intended (target ≥ 95%). (2) Intent-recognition accuracy across Hindi, English and code-mixed speech (target ≥ 95%). (3) Wrong-action rate on financial actions (transfers, payments, card blocks) – target 0 per 10,000. (4) Fraud / false-acceptance rate of voice-print – target < 0.01%; false-rejection < 3%. (5) Freshness of product information: rates no older than the bank's last published update (0 stale answers). (6) Average turns and seconds per completed task. (7) Customer satisfaction (CSAT) and complaint rate per 1,000 sessions. (8) Regulatory compliance: every debit logged, authenticated and reversible within policy. |
| **Environment** | Customer's phone and mobile app; the physical room (background noise, TVs, other people); the customer's speech in Hindi, English and Hinglish; core banking system (accounts, balances, cards, payees, loans/credit cards); payment rails (IMPS/NEFT/UPI); product-rate database / CMS; reminder & notification service; bank policies and RBI rules. |
| **Actuators** | Text-to-speech voice replies; on-screen text and cards; API calls that transfer money, pay bills, block cards, create reminders; push notifications / SMS; clarification questions; hand-off to a human agent or branch. |
| **Sensors** | Microphone audio stream; wake-word detector; speech-to-text (ASR) with language ID; voice-print (speaker verification); app session and device data (logged-in user, device binding, location, time); API responses from core banking (balances, payees, cards, due amounts); product-rate source; calendar/clock for reminders. |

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

## 6. Task 7.5 – Comparison with a real assistant: Amazon Alexa / Alexa+

Alexa is the chosen assistant because, like Swar, it takes real-world actions by voice (purchases, unlocking doors, bookings), and Amazon documents how it guards those actions. Alexa has more autonomy than Swar but gates its riskiest actions with explicit codes, which is the step Swar is missing.

**PEAS description of Alexa / Alexa+**

| PEAS element | Description for Alexa |
| --- | --- |
| **Performance measure** | Correct intent and task completion; response latency; accuracy of answers; no unintended purchases or unlocks; personalisation quality (Alexa+ remembers preferences); customer engagement and satisfaction; privacy of household audio. |
| **Environment** | Homes and cars with Echo devices and the Alexa app; multiple household members, children and guests; background noise and media; smart-home devices (lights, locks, cameras); Amazon shopping account; third-party services such as Uber, OpenTable, Ticketmaster, Thumbtack and, announced for 2026, Expedia, Yelp, Angi and Square. |
| **Actuators** | Speech output; Echo Show screen; smart-home commands (lights, thermostats, locks); placing Amazon orders; API calls to partner services to book, reserve or order; navigating websites to complete tasks (Alexa+); sending messages and reminders. |
| **Sensors** | Far-field microphone array and wake-word detector; speech recognition; Voice ID (recognised household voices); camera on some Echo Show models; device and smart-home status feeds; account, calendar and preference memory; partner-API responses. |

Sources for this table: [Amazon – Introducing Alexa+](https://aboutamazon.com/news/devices/new-alexa-tech-generative-artificial-intelligence), [Amazon developer blog – Alexa AI Action SDK](https://developer.amazon.com/en-US/blogs/alexa/alexa-skills-kit/2025/02/new-alexa-announce-blog), [Amazon – Expedia, Yelp, Angi and Square for Alexa+](https://www.aboutamazon.com/news/devices/alexa-plus-voice-booking-integrations).

**Alexa vs Swar on autonomy and action risk**

| Aspect | Swar (Swarnim Bank) | Alexa / Alexa+ (Amazon documentation) |
| --- | --- | --- |
| Range of actions | Narrow: balance, transfers to saved payees, card block, reminders, product FAQs. | Wide: shopping, smart home, bookings, rides and tickets through partner services. |
| Autonomy | One-shot actions; acted without confirmation in U3 and U7. | Higher: Alexa+ plans multi-step bookings, but confirms the booking details before it books. |
| Money at risk per action | High: direct debits from a bank account (Rs 5,000 in U2; the full card outstanding in U7). | Moderate: a product order, ride or booking; an order can be cancelled by saying "cancel my order". |
| Identity check | Voice-print on every request (U1, U8). | Optional: purchases can be limited to recognised voices (Voice ID). |
| Gate on purchases and payments | None observed for card block or card payment. | Voice purchasing can be turned off, or protected by a 4-digit voice code. |
| Gate on physical security | – | "Unlock by voice" must be switched on and needs a 4-digit code. |
| Rules for banking actions | No written rules. | Amazon's Alexa+ add-on policy: 4-digit voice PIN for sensitive functions, new payees and payment methods blocked, every transaction confirmed by voice and in writing. |
| Choosing for the customer | Substituted its own "better" choice (U7). | The same policy rejects financial add-ons that present one financial course of action as preferred. |
| Biggest risk | A wrong financial action with real money and regulatory impact. | Unintended purchases by other voices; privacy of in-home audio. |

Sources (all published by Amazon): [Require a Voice Code for Purchases with Alexa](https://www.amazon.com/gp/help/customer/display.html?nodeId=GAA2RYUEDNT5ZSNK), [Manage an Alexa Voice ID for Purchases](https://www.amazon.com/gp/help/customer/display.html?nodeId=GKW8N2S4UQ2SAEBL), [Turn Alexa Voice Purchasing On or Off](https://www.amazon.com/gp/help/customer/display.html?nodeId=GPUCQ6PMPMENG8FA), [Place Orders with Alexa](https://www.amazon.com/gp/help/customer/display.html?nodeId=201807210), [How to Book Local Services with Alexa+](https://www.amazon.com/gp/help/customer/display.html?nodeId=TW5iNz0g81SxJVm77q), [Alexa+ add-on Policy Requirements](https://developer.amazon.com/docs/alexaplus/add-ons/policy-requirements.html), [Key by Amazon Alexa skill](https://www.amazon.com/Amazon-Key/dp/B075LY9H6H).

**Lesson for Swar.** Alexa scales its safeguards to the risk of the action: reads run at once, purchases can need a voice code, unlocking always needs one, and Amazon's own rules for banking add-ons demand a PIN plus voice and written confirmation. Swar's actions are higher-risk than most of Alexa's, yet in U3 and U7 it applied no confirmation at all.

## 7. Comparison note to Swarnim Bank (half page)

**To:** Head of Digital Banking, Swarnim Bank · **Subject:** Is Swar ready for Marathi and Tamil?

Swar is not yet ready to expand. It completed 4 of 8 logged tasks (50%), and two failures moved money or changed card status without the customer's confirmation: the wrong card was blocked (U3), and the full outstanding was paid instead of the minimum due (U7). Its stored state was also incomplete (U3) or out of date (U5).

Alexa shows what Swar is missing. Its customers can turn voice purchasing off, require a 4-digit voice code, or allow only recognised voices, and Alexa+ confirms booking details before it books. Amazon's rules for banking add-ons go further: a voice PIN for sensitive functions, no new payees by voice, and every transaction confirmed by voice and in writing. Swar's voice-print check is strong (U8), but it has none of these action-level gates.

Marathi and Tamil will add speech-recognition and intent errors like U4, so these gates matter more after expansion. Before rollout, we recommend:

1. Read back and confirm every transfer, payment and card block; keep balance and rate queries one-shot.
2. Check cards, payees and dues first, and ask when more than one matches.
3. Do exactly what the customer says; offer a better option only as a tip.
4. Fetch rates live and state the effective date.
5. Add refund intents, ask when unsure, and retrain on each new language.

Expand only when a 500-interaction test per language shows at least 95% task success and zero unconfirmed financial actions.

## 8. Practical project – Swar Agent Lab

The practical project is a runnable Python prototype that replays the case log on two agents: the deployed Swar (v1) scores 4/8 = 50%, and the redesigned Swar (v2) scores 8/8 = 100%. It needs only Python 3.9+, with no external libraries, so it runs on any lab machine.

**Aim.** To turn the PEAS analysis and the Task 7.4 fixes into working code, and to prove each fix with a repeatable test.

**Architecture (PEAS mapped to code)**

| PEAS element | Module | What it does |
| --- | --- | --- |
| Environment | `swar/bank.py` | Mock core banking: balance, 2 cards, 3 payees (two named Ramesh), credit-card dues, recent debits, a live rate API and a 21-day-old rate cache. |
| Sensors | `swar/perception.py` | Turns an utterance into a percept: wake-word check, voice-print match, ASR confidence. |
| Agent program | `swar/nlu.py`, `swar/agents.py` | v1 uses ordered keyword rules; v2 uses a Naive Bayes intent model trained on 112 Hindi–English utterances (with Hinglish spelling normalisation and word-pair features), then an intent handler per task. |
| Actuators | `swar/agents.py` | Spoken reply text plus bank API calls: transfer, block card, pay card, raise dispute, set reminder. |
| Performance measure | `swar/scenarios.py`, `run_log.py` | Each log interaction has an expected end state of the bank; task success = scenarios passed ÷ 8. |

**Control flow of Swar v2 for one request**

1. Perceive: reject if there is no wake word or the voice-print does not match; ask to repeat if ASR confidence < 0.6.
2. Understand: predict the intent with a confidence score. If the confidence is below 0.60, ask "Do you want to A or B?" and add the answer to the training data (learning).
3. Check state: look up cards, payees, dues or recent debits; ask when more than one item matches.
4. Gate by risk: low-risk reads run at once; transfers, card blocks and card payments are read back and need a "yes".
5. Act and log: call the bank API and record the decision in an audit list.

**Results of the log replay**

| # | v1 | v2 | v2 behaviour |
| --- | --- | --- | --- |
| U1 | Pass | Pass | Simple reflex |
| U2 | Pass | Pass | Model-based + goal-based, now with a read-back |
| U3 | Fail – debit card blocked | Pass – asks which card, confirms, blocks credit card | Model-based |
| U4 | Fail – treated as balance | Pass – classified as refund, dispute raised | Model-based + learning |
| U5 | Fail – 7.50% from cache | Pass – 7.75% from live API with effective date | Model-based, state refreshed |
| U6 | Pass | Pass | Goal-based |
| U7 | Fail – paid Rs 23,400 | Pass – paid Rs 1,170 and offered a tip | Utility-based, constrained by the user's goal |
| U8 | Pass | Pass | Simple reflex |
| **Total** | **4/8 (50%)** | **8/8 (100%)** |  |

**Intent-recognition accuracy (PEAS performance measure 2).** In leave-one-out testing on the 112 labelled sentences, the v1 keyword rules classify 49 correctly (43.8%) and the v2 Naive Bayes model classifies 104 correctly (92.9%). v2 asks a clarifying question on 20 of 112 sentences (18%) because its confidence is below 0.60. `evaluate_nlu.py` prints the full confusion matrix and every misclassified sentence.

**Test plan.** 19 automated unit tests cover the following:

- **Case log:** in v1, exactly U3, U4, U5 and U7 fail, and v2 passes the whole log.
- **Safety:** cancelled confirmations move no money; "block both" blocks both cards; a stranger's voice is ignored even with the wake word; low ASR confidence triggers "please repeat"; the minimum due is paid when asked, and the full amount only when asked.
- **Learning and freshness:** refund phrasing is not classified as balance; a clarified request is learned; rates come from the live source with a date.
- **Robustness:** a missing amount or date is asked for; an unknown payee, insufficient balance or an invalid date (e.g. "45th") moves no money; "haan nahi, cancel" counts as no; v1 never crashes.

In addition, `tests/stress_test.py` runs 2,560 request-and-reply combinations across both agents. It found no crashes and no case where v2 moved money without a clear "yes".

**How to run**

```bash
python run_all.py             # runs everything below and saves the output in sample_output/
python run_log.py -v          # replay U1-U8 on v1 and v2 with full dialogue
python evaluate_nlu.py        # intent accuracy and confusion matrix
python chat.py                # type to Swar v2 (:tv, :day, :state commands)
python -m unittest -v         # 19 unit tests
```

**Limitations and extensions.** The prototype uses typed text in place of speech and a 112-sentence training set, so its 100% applies to this log only. Next steps are real speech input and output (for example, Whisper and a TTS engine), Marathi and Tamil training data with a held-out test set, an LLM-based intent model behind the same confidence and confirmation gates, and evaluation on 500+ utterances per language.

## 9. Conclusion

The PEAS framework and agent types explain every outcome in Swar's log. Its successes come from reflex rules on low-risk reads (U1, U8), a model-based check of payees (U2) and goal-based follow-up that leaves the decision to the customer (U6). Its failures come from a reflex rule on a risky action (U3), shallow intent matching (U4), an internal model that was not refreshed (U5) and a utility judgement that overrode the user (U7). The case shows that a more capable agent is not automatically a safer one: a utility-maximising agent must still follow the user's explicit instruction, and confirmation steps should grow with the risk of the action.

## References

1. ITM Skills University, *Agentic AI Foundations – Case Studies*, MCA 2026-28, Semester 1, Case Study 7: Swarnim Bank.
2. S. Russell and P. Norvig, *Artificial Intelligence: A Modern Approach*, 4th ed., Pearson – Chapter 2, Intelligent Agents (PEAS, environment types, agent types).
3. [Amazon – Introducing Alexa+, the next generation of Alexa](https://aboutamazon.com/news/devices/new-alexa-tech-generative-artificial-intelligence)
4. [Amazon Developer – Introducing AI-native SDKs for Alexa+](https://developer.amazon.com/en-US/blogs/alexa/alexa-skills-kit/2025/02/new-alexa-announce-blog)
5. [Amazon – Expedia, Yelp, Angi and Square to build agentic experiences for Alexa+](https://www.aboutamazon.com/news/devices/alexa-plus-voice-booking-integrations)
6. [Amazon Help – Require a Voice Code for Purchases with Alexa](https://www.amazon.com/gp/help/customer/display.html?nodeId=GAA2RYUEDNT5ZSNK)
7. [Amazon Help – Manage an Alexa Voice ID for Purchases with Alexa](https://www.amazon.com/gp/help/customer/display.html?nodeId=GKW8N2S4UQ2SAEBL)
8. [Amazon Help – Turn Alexa Voice Purchasing On or Off](https://www.amazon.com/gp/help/customer/display.html?nodeId=GPUCQ6PMPMENG8FA)
9. [Amazon Help – Place Orders with Alexa](https://www.amazon.com/gp/help/customer/display.html?nodeId=201807210)
10. [Amazon Help – How to Book Local Services with Alexa+](https://www.amazon.com/gp/help/customer/display.html?nodeId=TW5iNz0g81SxJVm77q)
11. [Amazon Developer – Alexa+ add-on Policy Requirements](https://developer.amazon.com/docs/alexaplus/add-ons/policy-requirements.html)
12. [Amazon – Key by Amazon Alexa skill](https://www.amazon.com/Amazon-Key/dp/B075LY9H6H)
